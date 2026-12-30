# SPDX-License-Identifier: Apache-2.0
"""Tests for generate.py: python3 -m unittest"""

import contextlib
import io
import json
import tempfile
import time
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

import check
import generate
from test_check import HERE, NOW, SITE, Pages

QUERIES = ["hairdresser in Berlin open on Tuesday", "price of a haircut in Berlin"]
SALON = {
    "@context": "https://schema.org",
    "@type": ["LocalBusiness", "HairSalon"],
    "name": "Cut &amp; Go",
    "url": "https://www.salon.example",
    "address": {
        "@type": "PostalAddress",
        "streetAddress": "Example Street 1",
        "addressLocality": "Berlin",
        "addressCountry": {"@type": "Country", "name": "DE"},
    },
    "telephone": "+49 30 1234567",
    "openingHours": ["Tu-Fr 09:00-18:00"],
    "hasOfferCatalog": {
        "@type": "OfferCatalog",
        "itemListElement": [
            {"@type": "Offer", "price": 32, "priceCurrency": "EUR", "itemOffered": {"@type": "Service", "name": "Haircut"}}
        ],
    },
}
TEXT = "<h1>Cut &amp; Go</h1><p>Tel. 030 1234567, Tuesday to Friday 9:00-18:00</p><p>Haircut 32 €</p>"


def website(*data, text=TEXT):
    scripts = "".join(f'<script type="application/ld+json">{json.dumps(item)}</script>' for item in data)
    return {SITE: f"<html><head>{scripts}</head><body>{text}</body></html>"}


def found_in(*data):
    pages = generate.read_website(Pages(website(*data)), SITE, generate.Page)
    return generate.from_structured_data(generate.top_nodes(pages), "salon.example")


class Generate(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def generate(self, source, **options):
        self.output = io.StringIO()
        with contextlib.redirect_stdout(self.output):
            return generate.generate(SITE, source, self.folder, **{"now": NOW, **options})

    def written(self, name):
        return json.loads((self.folder / name).read_text("utf-8"))

    def test_structured_data_is_enough(self):
        self.assertTrue(self.generate(Pages(website(SALON))))
        description = self.written("business.jsonld")
        self.assertEqual(description["@type"], "HairSalon")
        self.assertEqual(description["name"], "Cut & Go")
        self.assertEqual(description["makesOffer"][0]["price"], "32")
        self.assertEqual(description["openingHoursSpecification"][0]["dayOfWeek"], ["Tuesday", "Wednesday", "Thursday", "Friday"])
        self.assertNotIn("streetAddress", description["address"])
        pages = website(SALON)
        for name in ("business.jsonld", ".well-known/ai-catalog.json"):
            pages[SITE + name] = self.written(name)
        self.assertEqual(check.Check(SITE, Pages(pages), NOW).run(), [])

    def test_text_is_only_suggested(self):
        source = check.Folder(HERE / "example", SITE)
        self.assertFalse(self.generate(source))
        self.assertEqual([path.name for path in self.folder.iterdir()], ["answers.json"])
        answers = self.written("answers.json")
        self.assertEqual(answers["name"], "Example Salon")
        self.assertEqual(answers["email"], "hello@salon.example")
        self.assertEqual([offer["price"] for offer in answers["makesOffer"]], ["32.00", "45.00"])
        self.assertEqual(answers["@type"], "")
        self.assertIn("openingHoursSpecification", answers)

    def test_answers_complete_the_example(self):
        source = check.Folder(HERE / "example", SITE)
        answers = json.loads((HERE / "example-answers.json").read_text("utf-8"))
        now = datetime(2026, 12, 30, 12, tzinfo=timezone.utc)
        self.assertTrue(self.generate(source, answers=answers, queries=QUERIES, now=now))
        for name in ("business.jsonld", ".well-known/ai-catalog.json"):
            self.assertEqual(self.written(name), json.loads((HERE / "example" / name).read_text("utf-8")))

    def test_blank_answers_change_nothing(self):
        self.assertFalse(self.generate(Pages(website(text=TEXT))))
        answers = self.written("answers.json")
        self.assertFalse(self.generate(Pages(website(text="<p>Nothing</p>")), answers=answers))
        self.assertEqual(generate.without_blanks({"a": "", "b": [{"@type": "Offer", "price": ""}], "@type": "Person"}), {"@type": "Person"})

    def test_existing_answers_are_kept(self):
        (self.folder / "answers.json").write_text("mine", "utf-8")
        self.assertFalse(self.generate(Pages(website())))
        self.assertEqual((self.folder / "answers.json").read_text("utf-8"), "mine")

    def test_updated_only_when_the_entry_changed(self):
        updated = lambda: self.written(".well-known/ai-catalog.json")["entries"][0]["updatedAt"]
        for inline in (False, True):
            with self.subTest(inline=inline):
                self.generate(Pages(website(SALON)), inline=inline)
                first = updated()
                self.generate(Pages(website(SALON)), inline=inline, now=NOW + timedelta(days=1))
                self.assertEqual(updated(), first)
                self.generate(Pages(website(SALON)), inline=inline, now=NOW + timedelta(days=1), queries=QUERIES)
                self.assertNotEqual(updated(), first)
                first = updated()
                self.generate(Pages(website({**SALON, "telephone": "+49 30 7654321"})), inline=inline, now=NOW + timedelta(days=2))
                self.assertNotEqual(updated(), first)

    def test_inline_needs_one_file(self):
        self.assertTrue(self.generate(Pages(website(SALON)), inline=True))
        self.assertFalse((self.folder / "business.jsonld").exists())
        self.assertEqual(self.written(".well-known/ai-catalog.json")["entries"][0]["data"]["name"], "Cut & Go")

    def test_other_catalogue_is_mentioned(self):
        pages = website(SALON) | {SITE + ".well-known/ai-catalog.json": {"entries": [{"identifier": "urn:air:salon.example:other"}]}}
        self.assertTrue(self.generate(Pages(pages)))
        self.assertIn("do not replace it", self.output.getvalue())


class StructuredData(unittest.TestCase):
    def test_other_organisations_are_left_out(self):
        partner = {"@context": "https://schema.org", "@type": "Organization", "name": "Agency", "url": "https://agency.example", "email": "a@agency.example"}
        self.assertEqual(found_in(partner), {})
        self.assertEqual(found_in(partner, SALON)["name"], "Cut & Go")

    def test_person_is_not_taken_over(self):
        self.assertEqual(found_in({"@type": "Person", "name": "An Author", "url": SITE + "author/"}), {})

    def test_graph_and_publisher(self):
        node = {key: value for key, value in SALON.items() if key != "@context"}
        self.assertEqual(found_in({"@graph": [{"@type": "WebSite", "publisher": node}]})["name"], "Cut & Go")

    def test_products_and_services_on_the_page(self):
        product = {"@type": "Product", "name": "Shampoo", "offers": {"@type": "Offer", "price": "9.50", "priceCurrency": "EUR"}}
        names = [offer["itemOffered"]["name"] for offer in found_in(SALON, product, {"@type": "Service", "name": "Colouring"})["makesOffer"]]
        self.assertEqual(names, ["Haircut", "Shampoo", "Colouring"])

    def test_hours(self):
        for text, days, opens in [
            ("Mo-Fr 08:30-12:00", 5, "08:30"), ("Monday,Tuesday 09:00-12:00", 2, "09:00"),
            ("Sa-Mo 9:00 - 12:00", 3, "09:00"), ("Su 10:00-12:00", 1, "10:00"),
        ]:
            (hours,) = generate.text_hours(text)
            self.assertEqual((len(hours["dayOfWeek"]), hours["opens"]), (days, opens), text)
        for text in ["daily", "Mo-Su", "Xx 09:00-12:00", "Mo 25:00-26:00", "- 09:00-10:00"]:
            self.assertEqual(generate.text_hours(text), [None], text)
        item = {"dayOfWeek": "http://schema.org/Monday", "opens": "12:00 PM", "closes": "06:00 PM"}
        self.assertEqual(generate.clean_hours(item)["closes"], "18:00")
        self.assertIsNone(generate.clean_hours({**item, "opens": "noon"}))


class Text(unittest.TestCase):
    def test_offers(self):
        for line, name, price in [
            ("Haircut, short hair: 32 €", "Haircut, short hair", "32.00"),
            ("Haarschnitt 32,50 Euro", "Haarschnitt", "32.50"),
            ("Kitchen 1.250,- €", "Kitchen", "1250.00"),
            ("Repair £12.5 per hour", "Repair", "12.50"),
            ("Colour from 45 €", "Colour", None),
            ("Farbe ab € 45", "Farbe", None),
        ]:
            offer = generate.suggest_offer(line)
            self.assertEqual((offer["itemOffered"]["name"], offer.get("price")), (name, price), line)
        for line in ["32 €", "Haircut 0 €", "Haircut 20 € instead of 30 €", "Haircut", "5 € off when you book your next appointment with us"]:
            self.assertIsNone(generate.suggest_offer(line), line)

    def test_amount_in_a_cell_or_on_the_next_line(self):
        text = "<table><tr><td>Cut</td><td>20 €</td></tr></table><h3>Colour</h3><p>40 €</p>"
        page = generate.Page(text, SITE)
        self.assertEqual(generate.join_amounts(page.lines), ["Cut 20 €", "Colour 40 €"])

    def test_long_input_takes_no_long_time(self):
        start = time.monotonic()
        generate.text_hours("Mo" + " " * 200_000 + "x")
        generate.suggestions([generate.Page("<title>" + " " * 200_000 + "x</title><p>" + "1" * 200_000 + "</p>", SITE)])
        self.assertEqual(list(check.links_in_header(["<" * 60_000])), [])
        self.assertLess(time.monotonic() - start, 5)

    def test_place(self):
        page = generate.Page("<p>© 2026 Salon</p><p>Example Street 1<br>D-10115 Berlin</p>", "https://salon.de/")
        self.assertEqual(generate.suggestions([page])["address"], {"@type": "PostalAddress", "addressLocality": "Berlin", "addressCountry": "DE"})

    def test_pages_with_contact_details_come_first(self):
        links = "".join(f'<a href="/{number}">News</a>' for number in range(20)) + '<a href="/x">Impressum</a><a href="/a.pdf">Prices</a>'
        pages = {SITE: links + '<a href="https://other.example/">Contact</a>', SITE + "x": "x"} | {f"{SITE}{n}": "n" for n in range(20)}
        read = [page.url for page in generate.read_website(Pages(pages), SITE)]
        self.assertEqual(read[:2], [SITE, SITE + "x"])
        self.assertEqual(len(read), check.PAGES)


if __name__ == "__main__":
    unittest.main()
