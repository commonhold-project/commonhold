# SPDX-License-Identifier: Apache-2.0
"""Tests for check.py: python3 -m unittest"""

import copy
import json
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

import check

HERE = Path(__file__).parent
SITE = "https://salon.example/"
CATALOGUE = SITE + ".well-known/ai-catalog.json"
BUSINESS = SITE + "business.jsonld"
NOW = datetime(2026, 12, 31, tzinfo=timezone.utc)
DELETE = object()


class Pages:
    """A website held in memory."""

    def __init__(self, pages, headers=()):
        self.pages, self.headers = pages, headers

    def read(self, url):
        if url not in self.pages:
            raise check.Unreadable(url)
        page = self.pages[url]
        text = page if isinstance(page, str) else json.dumps(page)
        return text, url, list(self.headers) if url == SITE else []


def example():
    return {
        SITE: (HERE / "example/index.html").read_text("utf-8"),
        CATALOGUE: json.loads((HERE / "example/.well-known/ai-catalog.json").read_text("utf-8")),
        BUSINESS: json.loads((HERE / "example/business.jsonld").read_text("utf-8")),
    }


def change(document, path, value):
    *parents, last = path
    for key in parents:
        document = document[key]
    if value is DELETE:
        del document[last]
    else:
        document[last] = value


def run(pages, headers=()):
    return check.Check(SITE, Pages(pages, headers), NOW).run()


def names(findings):
    return {requirement for _, requirement, _ in findings}


ENTRY = ("entries", 0)
OFFER = ("makesOffer", 0)
HOURS = ("openingHoursSpecification",)
# requirement, document, path to change, new value
FAILING = [
    ("website", None, (SITE,), DELETE),
    ("catalogue", None, (CATALOGUE,), DELETE),
    ("catalogue-json", None, (CATALOGUE,), '{"entries": [], "entries": []}'),
    ("catalogue-json", None, (CATALOGUE,), "[]"),
    ("catalogue-json", CATALOGUE, ("entries",), {}),
    ("catalogue-version", CATALOGUE, ("specVersion",), DELETE),
    ("catalogue-version", CATALOGUE, ("specVersion",), "1.0"),
    ("entry", CATALOGUE, (*ENTRY, "type"), "text/html"),
    ("entry-identifier", CATALOGUE, (*ENTRY, "identifier"), "urn:air:other.example:business"),
    ("entry-identifier", CATALOGUE, (*ENTRY, "identifier"), DELETE),
    ("entry-name", CATALOGUE, (*ENTRY, "displayName"), " "),
    ("entry-updated", CATALOGUE, (*ENTRY, "updatedAt"), DELETE),
    ("entry-updated", CATALOGUE, (*ENTRY, "updatedAt"), "2026-12-30T12:00:00"),
    ("entry-updated", CATALOGUE, (*ENTRY, "updatedAt"), "2027-06-01T12:00:00Z"),
    ("entry-queries", CATALOGUE, (*ENTRY, "representativeQueries"), ["only one"]),
    ("description", CATALOGUE, (*ENTRY, "data"), {"@context": "https://schema.org"}),
    ("description", None, (BUSINESS,), DELETE),
    ("description", BUSINESS, ("@context",), "https://other.example"),
    ("identifier", BUSINESS, ("@id",), "https://other.example/#business"),
    ("identifier", BUSINESS, ("@id",), "http://salon.example/#business"),
    ("kind", BUSINESS, ("@type",), DELETE),
    ("name", BUSINESS, ("name",), DELETE),
    ("url", BUSINESS, ("url",), "https://salon.example.other.example/"),
    ("place", BUSINESS, ("address", "addressCountry"), DELETE),
    ("place", BUSINESS, ("address",), "Berlin"),
    ("contact", BUSINESS, ("email",), DELETE),
    ("offer", BUSINESS, ("makesOffer",), DELETE),
    ("offer", BUSINESS, ("makesOffer",), [{"@type": "Offer", "itemOffered": {"@type": "Service"}}]),
    ("price", BUSINESS, (*OFFER, "price"), "32,00"),
    ("price", BUSINESS, (*OFFER, "price"), True),
    ("price", BUSINESS, (*OFFER, "priceCurrency"), "€"),
    ("hours", BUSINESS, (*HOURS, "opens"), "9"),
    ("hours", BUSINESS, (*HOURS, "closes"), DELETE),
    ("hours", BUSINESS, (*HOURS, "dayOfWeek"), DELETE),
    ("name-on-website", BUSINESS, ("name",), "Best Salon in Berlin"),
    ("contact-on-website", BUSINESS, ("email",), "someone@salon.example"),
    ("contact-on-website", BUSINESS, ("telephone",), "+49 30 1234567"),
    ("offer-on-website", BUSINESS, (*OFFER, "itemOffered", "name"), "Beard trim"),
    ("price-on-website", BUSINESS, (*OFFER, "price"), "29.00"),
    ("hours-on-website", BUSINESS, (*HOURS, "closes"), "20:00"),
]


class Requirements(unittest.TestCase):
    def test_example_passes(self):
        self.assertEqual(run(example()), [])

    def test_example_folder_passes(self):
        self.assertEqual(check.Check(SITE, check.Folder(HERE / "example", SITE), NOW).run(), [])

    def test_each_change_is_found(self):
        for requirement, document, path, value in FAILING:
            with self.subTest(requirement=requirement, path=path):
                pages = copy.deepcopy(example())
                change(pages if document is None else pages[document], path, value)
                self.assertEqual(names(run(pages)), {requirement})

    def test_missing_price(self):
        pages = example()
        for offer in pages[BUSINESS]["makesOffer"]:
            del offer["price"], offer["priceCurrency"]
        self.assertEqual(names(run(pages)), {"price-missing"})
        pages[SITE] = pages[SITE].replace("€", "")
        self.assertEqual(run(pages), [])

    def test_every_requirement_has_a_failing_example(self):
        tested = {case[0] for case in FAILING} | {"price-missing"}
        self.assertEqual(tested, set(check.ERRORS) | set(check.WARNINGS))


class Variants(unittest.TestCase):
    """Other forms that the specifications allow."""

    def test_inline_description(self):
        pages = example()
        entry = pages[CATALOGUE]["entries"][0]
        del entry["url"]
        entry["data"] = pages.pop(BUSINESS)
        self.assertEqual(run(pages), [])

    def test_graph(self):
        pages = example()
        node = pages[BUSINESS]
        site = {"@type": "WebSite", "name": "Example Salon"}
        pages[BUSINESS] = {"@context": node.pop("@context"), "@graph": [site, node]}
        self.assertEqual(run(pages), [])

    def test_link_header_and_other_address(self):
        pages = example()
        pages[SITE] = pages[SITE].replace('rel="ai-catalog"', 'rel="other"')
        pages[SITE + "catalogue.json"] = pages.pop(CATALOGUE)
        self.assertEqual(names(run(pages)), {"catalogue"})
        self.assertEqual(run(pages, ['</a>; rel="other", </catalogue.json>; rel="ai-catalog"']), [])

    def test_contact_details_on_another_page(self):
        pages = example()
        pages[SITE] = pages[SITE].replace('<a href="mailto:hello@salon.example">Write to us</a>', '<a href="/imprint">Imprint</a>')
        self.assertEqual(names(run(pages)), {"contact-on-website"})
        pages[SITE + "imprint"] = "<p>hello@salon.example</p>"
        self.assertEqual(run(pages), [])

    def test_other_entries_of_the_same_type(self):
        pages = example()
        entry = pages[CATALOGUE]["entries"][0]
        pages[CATALOGUE]["entries"].insert(0, {**entry, "url": SITE + "missing.jsonld"})
        self.assertEqual(run(pages), [])

    def test_closed_days(self):
        pages = example()
        hours = pages[BUSINESS]["openingHoursSpecification"]
        holiday = {"@type": "OpeningHoursSpecification", "validFrom": "2027-01-01", "validThrough": "2027-01-01"}
        pages[BUSINESS]["openingHoursSpecification"] = [hours, holiday, {**holiday, "opens": "09:00", "closes": "18:00"}]
        self.assertEqual(run(pages), [])
        del holiday["validThrough"]
        self.assertEqual(names(run(pages)), {"hours"})

    def test_price_specification_and_contact_point(self):
        pages = example()
        node = pages[BUSINESS]
        offer = node["makesOffer"][0]
        offer["priceSpecification"] = {"price": offer.pop("price"), "priceCurrency": offer.pop("priceCurrency")}
        node["contactPoint"] = {"@type": "ContactPoint", "email": node.pop("email")}
        self.assertEqual(run(pages), [])


class Reading(unittest.TestCase):
    def test_times(self):
        for text, value in [
            ("9:00–18:00", "09:00"), ("9:00–18:00", "18:00"), ("9–18 Uhr", "09:00"),
            ("9–18 Uhr", "18:00"), ("9.30 Uhr", "09:30"), ("9 am to 6 pm", "18:00"),
            ("9 a.m.", "09:00"), ("6:30pm", "18:30"), ("12 am", "00:00"), ("Di 9-18", "18:00"),
        ]:
            self.assertTrue(check.shows_time(text, value), (text, value))
        for text, value in [
            ("19:00", "09:00"), ("9:00 pm", "09:00"), ("18:00", "08:00"), ("9:30", "09:00"),
            ("109 rooms", "09:00"), ("9 euros", "09:00"),
        ]:
            self.assertFalse(check.shows_time(text, value), (text, value))

    def test_numbers(self):
        for text, value in [("1.250,00 €", "1250"), ("$1,250.00", "1250"), ("32 €", "32.00"), ("CHF 1'250.-", "1250")]:
            self.assertIn(check.Decimal(value), check.numbers(text), text)

    def test_script_is_not_text(self):
        page = check.Page("<p>Open</p><script>price = 32</script><style>a{}</style><p>daily</p>")
        self.assertEqual(page.text, "Open daily")

    def test_malformed_html_is_read_as_far_as_possible(self):
        self.assertIn("Open", check.Page("<p>Open</p><![x y]><p>daily</p>").text)

    def test_details_do_not_control_the_terminal(self):
        pages = example()
        pages[BUSINESS]["name"] = "Salon\x1b[2J\ud800"
        ((_, requirement, detail),) = run(pages)
        self.assertEqual(requirement, "name-on-website")
        self.assertTrue(detail.isprintable())

    def test_private_addresses_are_refused(self):
        for url in ["https://127.0.0.1/", "https://[::1]/", "https://169.254.169.254/", "http://example.org/", "file:///etc/passwd"]:
            with self.assertRaises(check.Unreadable):
                check.Web().read(url)

    def test_names_of_private_addresses_are_refused(self):
        answer = [(check.socket.AF_INET, check.socket.SOCK_STREAM, 6, "", ("127.0.0.1", 443))]
        with mock.patch("check.socket.getaddrinfo", return_value=answer):
            with self.assertRaisesRegex(check.Unreadable, "not a public address"):
                check.Web().read(SITE)

    def test_requests_are_limited_and_not_repeated(self):
        web = check.Web()
        with mock.patch.object(web, "fetch", return_value=("", SITE, [])) as fetch:
            for _ in range(2):
                for number in range(check.REQUESTS):
                    web.read(f"{SITE}{number}")
            self.assertEqual(fetch.call_count, check.REQUESTS)
            with self.assertRaises(check.Unreadable):
                web.read(SITE + "one-more")

    def test_work_that_hangs_or_fails_is_stopped(self):
        # The first one keeps a regular expression busy, which stops all threads of a process.
        for work, status in [('re.match("(a+)+$", "a" * 60 + "b")', 2), ("1 / 0", 2), ("7", 7)]:
            with self.subTest(work=work), tempfile.TemporaryDirectory() as folder:
                program = Path(folder) / "program.py"
                program.write_text(
                    f"import re, sys\nsys.path.insert(0, {str(HERE)!r})\nimport check\ncheck.DEADLINE = 2\n"
                    f"sys.exit(check.within_deadline(lambda: {work}))\n"
                )
                self.assertEqual(subprocess.run([sys.executable, program], capture_output=True).returncode, status)

    def test_folder_does_not_leave_the_website(self):
        source = check.Folder(HERE / "example", SITE)
        for url in [SITE + "../check.py", "https://other.example/index.html", SITE + "missing"]:
            with self.assertRaises(check.Unreadable):
                source.read(url)


if __name__ == "__main__":
    unittest.main()
