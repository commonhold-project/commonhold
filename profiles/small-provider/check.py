#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check the description that a small provider publishes on level 0.

It checks what the tools of the AI Catalog and ARD projects do not: whether the
description meets the requirements of level 0 in profile.md, and whether it
agrees with the website. It does not verify signatures.

    python3 check.py https://salon.example/
    python3 check.py https://salon.example/ --dir example
    python3 check.py https://salon.example/ --local 127.0.0.1:8080

The second form reads the files of the website from a folder, the third from a
server on your own computer.
"""

import argparse
import http.client
import ipaddress
import json
import os
import re
import socket
import ssl
import subprocess
import sys
import traceback
import urllib.request
from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit

LIMIT = 2_000_000  # bytes per document
PAGES = 8  # pages of the website to read, with the home page
LINKED = 20  # further pages to read because the description links to them
TIMEOUT = 15  # seconds without an answer
DEADLINE = 120  # seconds for the whole check
REQUESTS = 40  # documents for the whole check
CONTEXT = ssl.create_default_context()
WORKER = "LEVEL_0_WORKER"  # set in the process that does the work
WELL_KNOWN = ("/.well-known/ai-catalog.json", "/.well-known/ard.json")
RELATIONS = {"ai-catalog", "ard"}
CATALOGUE_VERSION = "0.9"

# Every requirement of level 0, as in profile.md. test_check.py has a failing
# example for each of them.
ERRORS = {
    "website": "The website can be read over HTTPS.",
    "catalogue": "The website leads to a catalogue, by a link or a well-known file.",
    "catalogue-json": "The catalogue is JSON without duplicate names and has a list of entries.",
    "catalogue-version": f"The catalogue has the specVersion {CATALOGUE_VERSION}.",
    "entry": "The catalogue has an entry of type application/ld+json.",
    "entry-identifier": "The entry's identifier is urn:air:<domain of the website>:<name>.",
    "entry-name": "The entry has a displayName.",
    "entry-updated": "The entry has an updatedAt with a time zone that is not in the future.",
    "entry-queries": "The entry has two to five representativeQueries.",
    "description": "The entry holds the description or links to it, in schema.org terms.",
    "identifier": "The description has an @id, an HTTPS address on the provider's domain.",
    "kind": "The description has an @type.",
    "name": "The description has a name.",
    "url": "The description has a url on the provider's domain.",
    "place": "The address has an addressLocality and an addressCountry.",
    "contact": "There is an email, a telephone or a contactPoint with one of them.",
    "offer": "There is an offer with a named itemOffered.",
    "price": "A price is a plain number with a currency code.",
    "hours": "Hours have days or dates, and times in the form HH:MM or none for closed.",
}
WARNINGS = {
    "name-on-website": "The name is on the website.",
    "contact-on-website": "The contact details are on the website.",
    "offer-on-website": "The names of the offers are on the website.",
    "price-on-website": "The prices are on the website.",
    "price-missing": "The website states prices, and so does the description.",
    "hours-on-website": "The hours are on the website.",
}


class Unreadable(Exception):
    """A document could not be read."""


# --- Reading documents ------------------------------------------------------


class PublicConnection(http.client.HTTPSConnection):
    """Connects to public addresses only.

    A stranger's file decides what is fetched. The address that was checked is
    the one that is used, so a second DNS answer cannot change it.
    """

    def connect(self):
        found = socket.getaddrinfo(self.host, self.port, type=socket.SOCK_STREAM)
        if not all(ipaddress.ip_address(item[4][0]).is_global for item in found):
            raise OSError("not a public address")
        for position, (*kind, _, address) in enumerate(found, 1):
            plain_socket = socket.socket(*kind)
            try:
                plain_socket.settimeout(self.timeout)
                plain_socket.connect(address)
                break
            except OSError:
                plain_socket.close()
                if position == len(found):
                    raise
        self.sock = CONTEXT.wrap_socket(plain_socket, server_hostname=self.host)


class PublicHandler(urllib.request.HTTPSHandler):
    def https_open(self, req):
        return self.do_open(PublicConnection, req)


class Web:
    """Reads documents over HTTPS, each one once, and not more than REQUESTS."""

    def __init__(self):
        # Only these handlers: no other scheme than HTTPS, and no proxy.
        self.opener = urllib.request.OpenerDirector()
        for handler in (
            PublicHandler,
            urllib.request.HTTPRedirectHandler,
            urllib.request.HTTPErrorProcessor,
            urllib.request.HTTPDefaultErrorHandler,
            urllib.request.UnknownHandler,
        ):
            self.opener.add_handler(handler())
        self.known = {}

    def read(self, url):
        if url not in self.known:
            if len(self.known) >= REQUESTS:
                raise Unreadable(f"{url}: not read, the limit is {REQUESTS} requests")
            try:
                self.known[url] = self.fetch(url)
            except Unreadable as error:
                self.known[url] = error
        if isinstance(self.known[url], Unreadable):
            raise self.known[url]
        return self.known[url]

    def fetch(self, url):
        try:
            request = urllib.request.Request(url, headers={"User-Agent": "level-0-check/0.1"})
            with self.opener.open(request, timeout=TIMEOUT) as response:
                body = response.read(LIMIT + 1)
                charset = response.headers.get_content_charset() or "utf-8"
                links = response.headers.get_all("Link") or []
                final = response.url
        except (http.client.HTTPException, OSError, ValueError) as error:
            raise Unreadable(f"{url}: {error}") from error
        if len(body) > LIMIT:
            raise Unreadable(f"{url} is larger than {LIMIT} bytes")
        try:
            return body.decode(charset, "replace"), final, links
        except LookupError:
            return body.decode("utf-8", "replace"), final, links


def receive(url, response):
    """The status, the headers and the text of an answer."""
    body = response.read(LIMIT + 1)
    if len(body) > LIMIT:
        raise Unreadable(f"{url} is larger than {LIMIT} bytes")
    return response.status, response.headers, body.decode("utf-8", "replace")


class Local(Web):
    """Sends the requests for one website to a server on this computer."""

    def __init__(self, website, address):
        super().__init__()
        self.host, self.address = urlsplit(website).netloc, address

    def exchange(self, method, url, body=None, headers=None):
        parts = urlsplit(url)
        if parts.scheme != "https" or parts.netloc != self.host:
            raise Unreadable(f"{url} is not part of the website")
        connection = http.client.HTTPConnection(self.address, timeout=TIMEOUT)
        try:
            path = (parts.path or "/") + ("?" + parts.query if parts.query else "")
            connection.request(method, path, body, {"Host": self.host, "X-Forwarded-Proto": "https", **(headers or {})})
            return receive(url, connection.getresponse())
        finally:
            connection.close()

    def fetch(self, url):
        try:
            status, headers, text = self.exchange("GET", url)
        except (http.client.HTTPException, OSError, ValueError) as error:
            raise Unreadable(f"{url}: {error}") from error
        if status != 200:
            raise Unreadable(f"{url}: HTTP status {status}")
        return text, url, headers.get_all("Link") or []


class Folder:
    """Reads the documents of one website from a folder."""

    def __init__(self, folder, website):
        self.folder = Path(folder).resolve()
        self.host = urlsplit(website).hostname

    def read(self, url):
        parts = urlsplit(url)
        if parts.scheme != "https" or parts.hostname != self.host:
            raise Unreadable(f"{url} is not part of the folder")
        path = (self.folder / parts.path.lstrip("/")).resolve()
        if path.is_dir():
            path = path / "index.html"
        if not path.is_relative_to(self.folder) or not path.is_file():
            raise Unreadable(f"{url} is not in the folder")
        return path.read_text("utf-8"), url, []


class Page(HTMLParser):
    """The visible text of a page, its links and its catalogue link."""

    def __init__(self, html, url=None):
        super().__init__()
        self.url, self.links, self.label = url, [], None
        self.skipping, self.words, self.catalogues = 0, [], []
        try:
            self.feed(html)
        except AssertionError:
            pass  # HTMLParser gives up on some malformed declarations; keep what was read
        self.text = " ".join(" ".join(self.words).split())

    def handle_starttag(self, tag, attrs):
        attrs = {name: value or "" for name, value in attrs}
        if tag in ("script", "style", "template"):
            self.skipping += 1
        if tag == "link" and RELATIONS & set(attrs.get("rel", "").lower().split()):
            self.catalogues.append(attrs.get("href", ""))
        if tag == "a" and attrs.get("href"):
            self.label = []
            self.links.append((attrs["href"], self.label))
            if attrs["href"].lower().startswith(("mailto:", "tel:")):
                self.words.append(attrs["href"].split(":", 1)[1])

    def handle_endtag(self, tag):
        if tag in ("script", "style", "template") and self.skipping:
            self.skipping -= 1
        if tag == "a":
            self.label = None

    def handle_data(self, data):
        if not self.skipping:
            self.words.append(data)
            if self.label is not None:
                self.label.append(data)


def links_in_header(values):
    """The catalogue addresses in HTTP Link headers."""
    for value in values:
        for target, parameters in re.findall(r"<([^<>]*)>([^<]*)", value):
            relation = re.search(r'rel\s*=\s*"?([^";,]+)', parameters, re.I)
            if relation and RELATIONS & set(relation.group(1).lower().split()):
                yield target


def parse(text):
    def unique(pairs):
        names = [name for name, _ in pairs]
        if len(names) != len(set(names)):
            raise ValueError("a name occurs twice in one object")
        return dict(pairs)

    return json.loads(text, object_pairs_hook=unique)


# Words in the address or the text of a link that lead to contact details, prices
# or services, in a few languages. Other pages are read after these.
TELLING = re.compile(
    r"impressum|imprint|legal|kontakt|contact|contatti|about|ueber|über|preis|price|pricing|tarif|prix|prezzi|"
    r"precio|prijs|leistung|angebot|service|servizi|servicio|dienst|offer|prestation",
    re.I,
)

def read_website(source, website, kind=None):
    """The home page and the most telling pages that it links to."""
    kind = kind or Page
    text, address, _ = source.read(website)
    pages = [kind(text, address)]
    found = {}
    for href, label in pages[0].links:
        try:
            url = urljoin(address, href).split("#")[0]
            path = urlsplit(url).path
        except ValueError:
            continue
        if domain(url) == domain(address) and not re.search(r"\.(?!html?$|php$|aspx?$)\w{2,5}$", path):
            found[url] = found.get(url) or bool(TELLING.search(path + " " + " ".join(label)))
    found.pop(address, None)
    for url in sorted(found, key=lambda url: not found[url])[: PAGES - 1]:
        try:
            text, final, _ = source.read(url)
        except Unreadable:
            continue
        if domain(final) == domain(address) and final not in [page.url for page in pages]:
            pages.append(kind(text, final))
    return pages


# --- Comparing with the website ---------------------------------------------


def as_list(value):
    return value if isinstance(value, list) else [] if value is None else [value]


def objects(value):
    return [item for item in as_list(value) if isinstance(item, dict)]


def filled(value):
    return isinstance(value, str) and bool(value.strip())


def domain(url):
    """The host of an HTTPS address, without a leading www."""
    try:
        parts = urlsplit(url if isinstance(url, str) else "")
        host = (parts.hostname or "").lower()
    except ValueError:
        return None
    return host.removeprefix("www.") if parts.scheme == "https" and host else None


def printable(text):
    """A text from a stranger's file, so that it cannot control the terminal."""
    return "".join(c if c.isprintable() else "\N{REPLACEMENT CHARACTER}" for c in str(text))


def plain(text):
    return " ".join(str(text).casefold().split())


def digits(text):
    return re.sub(r"\D", "", str(text))


def numbers(text):
    """Every number in a text, read with a point and with a comma as decimal sign."""
    found = set()
    for token in re.findall(r"\d[\d.,'\u00a0\u202f]*", text):
        token = re.sub(r"['\u00a0\u202f]", "", token).rstrip(".,")
        for group, decimal in ((",", "."), (".", ",")):
            try:
                found.add(Decimal(token.replace(group, "").replace(decimal, ".")))
            except InvalidOperation:
                pass
    return found


def shows_time(text, value):
    """Whether a text states a time, in 24 or 12 hours, with or without minutes."""
    hour, minute = (int(part) for part in value.split(":")[:2])
    half_day = r"\s*[ap]\.?m\b"
    own_half = r"\s*a\.?m\b" if hour < 12 else r"\s*p\.?m\b"
    twelve = hour % 12 or 12
    patterns = [
        rf"(?<![\d:.,])0?{hour}[:.]{minute:02}(?!\d|{half_day})",
        rf"(?<![\d:.,])0?{twelve}[:.]{minute:02}{own_half}",
    ]
    if not minute:
        patterns += [
            rf"(?<![\d:.,])0?{hour}\s*(?:uhr|h)\b",
            rf"(?<![\d:.,])0?{hour}\s*[-–—]\s*\d",  # 9–18
            rf"\d\s*[-–—]\s*0?{hour}(?![\d:.,]\d|\d|{half_day})",
            rf"(?<![\d:.,])0?{twelve}{own_half}",
        ]
    return any(re.search(pattern, text, re.I) for pattern in patterns)


MONEY = re.compile(r"(?:€|£|\$|\bEUR|\bCHF|\bUSD|\bGBP)\s*\d|\d\s*(?:€|£|EURO?\b|[Ee]uro\b|CHF\b|USD\b|GBP\b)")


# --- The check --------------------------------------------------------------


def weight(findings):
    """Errors first, then warnings."""
    return [sum(level == wanted for level, _, _ in findings) for wanted in ("error", "warning")]


class Check:
    errors, warnings = ERRORS, WARNINGS

    def __init__(self, website, source, now=None):
        self.website, self.source = website, source
        self.now = now or datetime.now(timezone.utc)
        self.findings = []  # (level, requirement, detail)

    def fail(self, requirement, detail=""):
        level = "error" if requirement in self.errors else "warning"
        assert requirement in self.errors or requirement in self.warnings
        self.findings.append((level, requirement, printable(detail)))

    def find_entries(self):
        """The entries of the catalogue that the website leads to, and its address."""
        try:
            html, self.website, headers = self.source.read(self.website)
        except Unreadable as error:
            self.fail("website", str(error))
            return None
        self.domain = domain(self.website)
        return self.find_catalogue([*links_in_header(headers), *Page(html).catalogues])

    def run(self):
        found = self.find_entries()
        if not found:
            return self.findings
        entries, address = found
        candidates = [entry for entry in entries if entry.get("type") == "application/ld+json"]
        if not candidates:
            self.fail("entry", f"in {address}")
            return self.findings
        text = " ".join(page.text for page in read_website(self.source, self.website))
        # A catalogue can list other data in this format. The provider's own
        # entry is the one that comes closest to the profile.
        results = [self.check_entry(entry, address, text) for entry in candidates]
        self.findings += min(results, key=weight)
        return self.findings

    def find_catalogue(self, links):
        problems = []
        for link in [*links, *WELL_KNOWN]:
            try:
                text, address, _ = self.source.read(urljoin(self.website, link))
            except (Unreadable, ValueError) as error:
                problems.append(str(error))
                continue
            try:
                catalogue = parse(text)
                entries = catalogue["entries"]
                if not isinstance(entries, list):
                    raise ValueError("entries is not a list")
            except (ValueError, KeyError, TypeError, RecursionError) as error:
                self.fail("catalogue-json", f"{address}: {error!r}")
                return None
            if catalogue.get("specVersion") != CATALOGUE_VERSION:
                self.fail("catalogue-version", f"found {catalogue.get('specVersion')!r}")
            return objects(entries), address
        self.fail("catalogue", "; ".join(problems))
        return None

    def check_entry(self, entry, address, text):
        part = Check(self.website, self.source, self.now)
        part.domain = self.domain
        part.check_listing(entry)
        nodes = part.read_description(entry, address)
        if nodes:
            results = []
            for node in nodes:
                one = Check(self.website, self.source, self.now)
                one.domain = self.domain
                one.check_description(node)
                one.compare(node, text)
                results.append(one.findings)
            part.findings += min(results, key=weight)
        return part.findings

    def check_listing(self, entry):
        match = re.fullmatch(r"urn:air:([^:]+):[^:]+(?::[^:]+)?", str(entry.get("identifier")))
        if not match or match.group(1).lower().removeprefix("www.") != self.domain:
            self.fail("entry-identifier", f"found {entry.get('identifier')!r}")
        if not filled(entry.get("displayName")):
            self.fail("entry-name")
        try:
            updated = datetime.fromisoformat(entry["updatedAt"])
            if updated.tzinfo is None or updated > self.now + timedelta(minutes=5):
                raise ValueError
        except (KeyError, TypeError, ValueError):
            self.fail("entry-updated", f"found {entry.get('updatedAt')!r}")
        queries = entry.get("representativeQueries")
        if not isinstance(queries, list) or not 2 <= len(queries) <= 5 or not all(map(filled, queries)):
            self.fail("entry-queries")

    def read_description(self, entry, address):
        """The schema.org objects at the top of the description."""
        try:
            if "data" in entry and "url" in entry:
                raise ValueError("the entry has both data and url")
            if "data" in entry:
                document = entry["data"]
            else:
                text, _, _ = self.source.read(urljoin(address, entry["url"]))
                document = parse(text)
        except (Unreadable, KeyError, TypeError, ValueError, RecursionError) as error:
            self.fail("description", f"{error!r}")
            return []
        nodes = []
        for top in objects(document):
            if re.search(r"https?://schema\.org", json.dumps(top.get("@context"))):
                nodes += objects(top["@graph"]) if "@graph" in top else [top]
        if not nodes:
            self.fail("description", "no object with the context https://schema.org")
        return nodes

    def check_description(self, node):
        if domain(node.get("@id")) != self.domain:
            self.fail("identifier", f"found {node.get('@id')!r}")
        kinds = as_list(node.get("@type"))
        if not kinds or not all(map(filled, kinds)):
            self.fail("kind")
        if not filled(node.get("name")):
            self.fail("name")
        if domain(node.get("url")) != self.domain:
            self.fail("url", f"found {node.get('url')!r}")
        if not any(filled(a.get("addressLocality")) and country(a) for a in objects(node.get("address"))):
            self.fail("place")
        if not contacts(node):
            self.fail("contact")
        if not any(offer_names(offer) for offer in objects(node.get("makesOffer"))):
            self.fail("offer")
        for price in prices(node):
            value, currency = price.get("price"), price.get("priceCurrency")
            plain_number = re.fullmatch(r"[0-9]+(\.[0-9]+)?", str(value)) and not isinstance(value, bool)
            if not plain_number or not re.fullmatch(r"[A-Z]{3}", str(currency)):
                self.fail("price", f"found {value!r} {currency!r}")
        for hours in opening_hours(node):
            times = [str(hours.get("opens")), str(hours.get("closes"))]
            # In schema.org, hours without opens mean closed.
            closed = "opens" not in hours and "closes" not in hours
            dated = filled(hours.get("validFrom")) and filled(hours.get("validThrough"))
            if not (as_list(hours.get("dayOfWeek")) or dated) or not (closed or all(map(is_time, times))):
                self.fail("hours", f"found {hours.get('dayOfWeek')!r} {' to '.join(times)}")

    def compare(self, node, text):
        """Whether the description says only what the website says.

        Not every page is read, and a page that builds its text with a script
        looks empty here, so a difference is a warning.
        """
        addresses = [node.get("url"), *(offer.get("url") for offer in objects(node.get("makesOffer")))]
        for address in list(dict.fromkeys(filter(filled, addresses)))[:LINKED]:
            if domain(address) == self.domain and address != self.website:
                try:
                    text += " " + Page(self.source.read(address)[0]).text
                except (Unreadable, ValueError):
                    pass
        folded, shown, numerals = plain(text), numbers(text), digits(text)
        if filled(node.get("name")) and plain(node["name"]) not in folded:
            self.fail("name-on-website", node["name"])
        for contact in contacts(node):
            number = digits(contact)[-7:]
            if plain(contact) not in folded and ("@" in contact or not number or number not in numerals):
                self.fail("contact-on-website", contact)
        for offer in objects(node.get("makesOffer")):
            for name in offer_names(offer):
                if plain(name) not in folded:
                    self.fail("offer-on-website", name)
        stated = prices(node)
        for price in stated:
            try:
                if Decimal(str(price.get("price"))) not in shown:
                    self.fail("price-on-website", str(price["price"]))
            except InvalidOperation:
                pass  # reported as "price"
        offered = any(offer_names(offer) for offer in objects(node.get("makesOffer")))
        if offered and not stated and MONEY.search(text):
            self.fail("price-missing")
        for hours in opening_hours(node):
            for time in (str(hours.get("opens")), str(hours.get("closes"))):
                if is_time(time) and not shows_time(text, time):
                    self.fail("hours-on-website", time)


def country(address):
    value = address.get("addressCountry")
    return filled(value) or any(filled(item.get("name")) for item in objects(value))


def contacts(node):
    sources = [node, *objects(node.get("contactPoint"))]
    values = (value for item in sources for key in ("email", "telephone") for value in as_list(item.get(key)))
    return list(dict.fromkeys(value.removeprefix("mailto:") for value in values if filled(value)))


def offer_names(offer):
    return [item["name"] for item in objects(offer.get("itemOffered")) if filled(item.get("name"))]


def prices(node):
    found = []
    for offer in objects(node.get("makesOffer")):
        for item in [offer, *objects(offer.get("priceSpecification"))]:
            if "price" in item:
                found.append({"priceCurrency": offer.get("priceCurrency"), **item})
    return found


def opening_hours(node):
    found = objects(node.get("openingHoursSpecification"))
    for contact in objects(node.get("contactPoint")):
        found += objects(contact.get("hoursAvailable"))
    for offer in objects(node.get("makesOffer")):
        for item in objects(offer.get("itemOffered")):
            found += objects(item.get("hoursAvailable"))
    return found


def is_time(value):
    return bool(re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d(:[0-5]\d)?", value))


def within_deadline(main):
    """Run a program in a process of its own, which can be stopped at any point.

    A server can answer slowly for ever, and a document can keep a parser busy.
    """
    if os.environ.get(WORKER):
        try:
            return main()
        except Exception:
            traceback.print_exc()
            return 2
    try:
        return subprocess.run([sys.executable, *sys.argv], env={**os.environ, WORKER: "1"}, timeout=DEADLINE).returncode
    except subprocess.TimeoutExpired:
        print(f"stopped: it took longer than {DEADLINE} seconds", file=sys.stderr)
        return 2


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("website", help="address of the website, starting with https://")
    place = parser.add_mutually_exclusive_group()
    place.add_argument("--dir", help="read the website's files from this folder")
    place.add_argument("--local", metavar="HOST:PORT", help="send every request to this server, over HTTP")
    parser.add_argument("--json", action="store_true", help="print the findings as JSON")
    options = parser.parse_args()
    if options.dir:
        source = Folder(options.dir, options.website)
    else:
        source = Local(options.website, options.local) if options.local else Web()
    return report(Check(options.website, source), options.json)


def report(check, as_json):
    """Run a check and print what it found."""
    findings = check.run()
    errors = sum(level == "error" for level, _, _ in findings)
    if as_json:
        print(json.dumps([dict(zip(("level", "requirement", "detail"), f)) for f in findings], indent=2))
    else:
        for level, requirement, detail in findings:
            text = {**check.errors, **check.warnings}[requirement]
            print(f"{level}: {requirement}. Not met: {text}" + (f" ({detail})" if detail else ""))
        print(f"{errors} errors, {len(findings) - errors} warnings")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(within_deadline(main))
