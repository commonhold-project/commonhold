#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check the endpoint that a small provider opens on level 1.

It finds the endpoint through the catalogue of the website, asks the questions
that an agent of a customer would ask, and checks the answers: their form
according to the Universal Scheduling Protocol (USP), and whether they agree
with each other and with the description of level 0. It books nothing.

    python3 check_level_1.py https://salon.example/
    python3 check_level_1.py https://salon.example/ --local 127.0.0.1:8080

The second form sends every request to a server on your own computer.
"""

import argparse
import http.client
import itertools
import json
import re
import sys
import urllib.error
import urllib.request
from datetime import datetime, time, timedelta, timezone
from decimal import Decimal, InvalidOperation
from urllib.parse import urljoin, urlsplit
from zoneinfo import ZoneInfo

import check
from check import Unreadable, filled, objects

QUESTIONS = 60  # questions for the whole check
CARDS = 3  # entries with a Server Card to look at
SERVICES = 3  # services to ask free times for
WEEKS = 4  # weeks to look for a free time
PAGES = 5  # pages of one answer to read
CARD = "application/mcp-server-card+json"
REVISION = "2026-07-28"
EARLIER = "2025-11-25"
USP = "2026-08-20"
CARD_SCHEMA = "https://static.modelcontextprotocol.io/schemas/v1/server-card.schema.json"
META = "io.modelcontextprotocol/"
# The four tools, and what a client has to send with each.
TOOLS = {
    "usp_services_list": set(),
    "usp_services_get": {"service_id"},
    "usp_services_lookup": {"ids"},
    "usp_availability_query": {"service_id", "start_date", "end_date"},
}
UNKNOWN = "no-such-service-7f3a"
NO_MINOR_UNIT = {"CLP", "ISK", "JPY", "KRW", "PYG", "UGX", "VND", "XAF", "XOF"}

# Every requirement of level 1, as in profile.md. test_check_level_1.py has a
# failing example for each of them.
ERRORS = {
    **{key: check.ERRORS[key] for key in ("website", "catalogue", "catalogue-json", "catalogue-version")},
    "entry": f"The catalogue has an entry of type {CARD}.",
    **{key: check.ERRORS[key] for key in ("entry-identifier", "entry-name", "entry-updated", "entry-queries")},
    "card": "The entry holds a Server Card or links to it, and the card has the address of an endpoint.",
    "endpoint": f"The endpoint answers server/discover in the revision {REVISION} of MCP without a login.",
    "tools": "The endpoint has the four reading tools of USP, and they ask for nothing that USP does not.",
    "reading-only": "The four tools are marked as reading only.",
    "services": "usp_services_list returns at least one service, in the form of USP.",
    "service": "usp_services_get returns the same service as the list.",
    "lookup": "usp_services_lookup returns the known services and names the unknown ones.",
    "unknown-service": "A question about an unknown service is answered with an error.",
    "free-times": "usp_availability_query returns free times in the form of USP, for seven days at a time.",
    "days": "Free times are within the days that were asked for, in the future and in order.",
    "time-zone": "Days are read in the time zone that was asked for.",
}
WARNINGS = {
    "free-time-found": f"A free time was found within {WEEKS} weeks, so that its form could be checked.",
    "price-agrees": "A service costs the same as in the description of level 0.",
    "earlier-clients": f"Clients with the revision {EARLIER} of MCP can ask without a login too.",
    "other-tools": "Other tools of the endpoint are marked as reading only too; booking belongs to level 2.",
    "origin": "Requests from the pages of other websites are refused with the status 403.",
}


# --- Asking -----------------------------------------------------------------


class Web(check.Web):
    """Also asks questions, and does not follow redirects with them."""

    def __init__(self):
        super().__init__()
        self.asking = urllib.request.OpenerDirector()
        for handler in (check.PublicHandler, urllib.request.UnknownHandler):
            self.asking.add_handler(handler())
        self.asked = 0

    def ask(self, url, body, headers):
        """The status, the headers and the text of the answer to a POST."""
        if self.asked >= QUESTIONS:
            raise Unreadable(f"{url}: not asked, the limit is {QUESTIONS} questions")
        self.asked += 1
        try:
            return self.post(url, json.dumps(body).encode(), {"User-Agent": "level-1-check/0.1", **headers})
        except (http.client.HTTPException, OSError, ValueError) as error:
            raise Unreadable(f"{url}: {error}") from error

    def post(self, url, body, headers):
        with self.asking.open(urllib.request.Request(url, body, headers), timeout=check.TIMEOUT) as response:
            return self.receive(url, response)

    @staticmethod
    def receive(url, response):
        text = response.read(check.LIMIT + 1)
        if len(text) > check.LIMIT:
            raise Unreadable(f"{url}: the answer is larger than {check.LIMIT} bytes")
        return response.status, response.headers, text.decode("utf-8", "replace")


class Local(Web):
    """Sends the requests for one website to a server on this computer."""

    def __init__(self, website, address):
        super().__init__()
        self.host, self.address = urlsplit(website).netloc, address

    def exchange(self, method, url, body=None, headers=None):
        parts = urlsplit(url)
        if parts.scheme != "https" or parts.netloc != self.host:
            raise Unreadable(f"{url} is not part of the website")
        connection = http.client.HTTPConnection(self.address, timeout=check.TIMEOUT)
        try:
            path = (parts.path or "/") + ("?" + parts.query if parts.query else "")
            connection.request(method, path, body, {"Host": self.host, "X-Forwarded-Proto": "https", **(headers or {})})
            return self.receive(url, connection.getresponse())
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

    def post(self, url, body, headers):
        return self.exchange("POST", url, body, headers)


def message(text, headers, number):
    """The answer with this number, from plain JSON or from a stream of events."""
    texts = [text]
    if (headers.get("Content-Type") or "").lower().startswith("text/event-stream"):
        events = re.split(r"\r?\n\r?\n", text)
        texts = ["\n".join(re.findall(r"^data: ?(.*?)\r?$", event, re.M)) for event in events]
    for part in filter(str.strip, texts):
        value = check.parse(part)
        if isinstance(value, dict) and value.get("id") == number:
            return value
    raise ValueError("no answer to the question")


class Endpoint:
    """An MCP endpoint, asked in one revision and without a login."""

    def __init__(self, source, url, revision=REVISION, headers=None):
        self.source, self.url, self.revision = source, url, revision
        self.headers, self.numbers = dict(headers or {}), itertools.count(1)

    def send(self, method, params, number):
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
            "MCP-Protocol-Version": self.revision,
            **self.headers,
        }
        if self.revision == REVISION:
            client = {"name": "level-1-check", "version": "0.1"}
            meta = {"protocolVersion": REVISION, "clientInfo": client, "clientCapabilities": {}}
            params = {**params, "_meta": {META + key: value for key, value in meta.items()}}
            headers["Mcp-Method"] = method
            if "name" in params:
                headers["Mcp-Name"] = params["name"]
        body = {"jsonrpc": "2.0", "method": method, "params": params}
        return self.source.ask(self.url, body if number is None else {**body, "id": number}, headers)

    def ask(self, method, params=None):
        """The result; raises Unreadable if there is none."""
        number = next(self.numbers)
        status, headers, text = self.send(method, params or {}, number)
        if status in (401, 403):
            raise Unreadable(f"{method}: HTTP status {status}, so a login seems to be needed")
        try:
            answer = message(text, headers, number)
        except (ValueError, RecursionError) as error:
            raise Unreadable(f"{method}: HTTP status {status}, {error}") from error
        if not isinstance(answer.get("result"), dict):
            raise Unreadable(f"{method}: {json.dumps(answer.get('error'))[:200]}")
        return answer["result"]

    def call(self, tool, arguments):
        """The structured answer of a tool; raises Refused if it is an error."""
        result = self.ask("tools/call", {"name": tool, "arguments": arguments})
        if result.get("isError"):
            texts = [str(item.get("text")) for item in objects(result.get("content"))]
            raise Refused(f"{tool}: {' '.join(texts)[:200]}")
        content = result.get("structuredContent")
        if not isinstance(content, dict):
            raise Unreadable(f"{tool}: the answer has no structuredContent")
        return content


class Refused(Unreadable):
    """A tool answered with an error."""


# --- The form of the answers ------------------------------------------------


def whole(value):
    """An amount in the smallest unit of a currency, or None."""
    if isinstance(value, bool) or not re.fullmatch(r"-?[0-9]{1,15}", str(value)):
        return None
    return int(value)


def moment(value):
    """A time with an offset, or None."""
    pattern = r"\d{4}-\d\d-\d\d[Tt]\d\d:\d\d:\d\d(\.\d{1,6})?\d*([Zz]|[+-]\d\d:\d\d)"
    try:
        return datetime.fromisoformat(value.upper()) if re.fullmatch(pattern, value) else None
    except (AttributeError, TypeError, ValueError):
        return None


def duration(value):
    """An ISO 8601 duration without months and years, or None."""
    pattern = r"P(?=.)(?:(\d{1,4})W|(?:(\d{1,5})D)?(?:T(?=.)(?:(\d{1,6})H)?(?:(\d{1,7})M)?(?:(\d{1,8})S)?)?)"
    match = re.fullmatch(pattern, value) if isinstance(value, str) else None
    if not match:
        return None
    weeks, days, hours, minutes, seconds = (int(part or 0) for part in match.groups())
    return timedelta(weeks=weeks, days=days, hours=hours, minutes=minutes, seconds=seconds)


def zone(value):
    """A time zone with a name such as Europe/Berlin, or None."""
    try:
        return ZoneInfo(value) if filled(value) and re.fullmatch(r"[A-Za-z0-9_+/-]+", value) else None
    except (OSError, ValueError, KeyError):
        return None


def part(value, key):
    found = value.get(key) if isinstance(value, dict) else None
    return found if isinstance(found, dict) else {}


def envelope_problems(content):
    version = part(content, "usp").get("version")
    if version != USP:
        yield f"usp.version is {version!r}, not {USP}"


def service_problems(service):
    """What is wrong with a service, in the terms of USP."""
    for key in ("id", "business_id", "name"):
        if not filled(service.get(key)):
            yield f"{key} is missing"
    kind = str(service.get("type"))
    if kind not in ("appointment", "group", "reservation", "rental", "field_service") and "." not in kind:
        yield f"type is {kind!r}"
    if kind in ("group", "reservation") and not isinstance(service.get("capacity"), dict):
        yield "capacity is missing"
    lengths = part(service, "duration")
    given = [key for key in ("fixed", "range", "undetermined") if key in lengths]
    if len(given) != 1:
        yield "duration needs exactly one of fixed, range and undetermined"
    elif "fixed" in given and not duration(lengths["fixed"]):
        yield f"duration.fixed is {lengths['fixed']!r}"
    elif "undetermined" in given and lengths["undetermined"] is not True:
        yield "duration.undetermined is not true"
    if part(service, "channel").get("type") not in ("at_business_location", "at_buyer_location", "virtual", "phone", "hybrid"):
        yield f"channel.type is {part(service, 'channel').get('type')!r}"
    yield from price_problems(part(service, "pricing"), part(service, "policies"), "undetermined" in lengths)


def price_problems(pricing, policies, undetermined):
    model, amount = pricing.get("model"), pricing.get("amount")
    if model not in ("fixed", "hourly", "per_person", "variable", "free"):
        yield f"pricing.model is {model!r}"
    if not re.fullmatch(r"[A-Z]{3}", str(pricing.get("currency"))):
        yield f"pricing.currency is {pricing.get('currency')!r}"
    if model in ("fixed", "hourly", "per_person") and (whole(amount) or 0) <= 0:
        yield f"pricing.amount is {amount!r}, not a whole number in the smallest unit of the currency"
    if model == "hourly" and undetermined:
        yield "pricing.model is 'hourly' although the duration is undetermined"
    if model == "free" and ("amount" in pricing or "price_range" in pricing):
        yield "pricing has an amount although the service is free"
    if "price_range" in pricing:
        low, high = (whole(part(pricing, "price_range").get(key)) for key in ("min", "max"))
        if low is None or high is None or low > high:
            yield "pricing.price_range has no min and max in this order"
    for key in ("cancellation", "rescheduling"):
        if not isinstance(part(policies, key).get("allowed"), bool):
            yield f"policies.{key}.allowed is missing"
    if policies.get("confirmation_mode") not in ("auto", "manual"):
        yield f"policies.confirmation_mode is {policies.get('confirmation_mode')!r}"
    paid, timing = policies.get("requires_payment"), policies.get("payment_timing")
    if not isinstance(paid, bool):
        yield "policies.requires_payment is missing"
    elif paid == (model == "free"):
        yield "policies.requires_payment and pricing.model contradict each other"
    elif paid and timing not in ("at_booking", "at_service", "deposit_required"):
        yield f"policies.payment_timing is {timing!r}"
    elif not paid and "payment_timing" in policies:
        yield "policies.payment_timing is given although nothing is to be paid"
    if timing == "deposit_required" and not part(pricing, "deposit"):
        yield "pricing.deposit is missing"


def slot_problems(slot, service):
    """What is wrong with a free time, in the terms of USP."""
    if not filled(slot.get("id")):
        yield "a free time has no id"
    if slot.get("service_id") != service["id"]:
        yield f"a free time belongs to the service {slot.get('service_id')!r}"
    start, end, length = moment(slot.get("start")), moment(slot.get("end")), duration(slot.get("duration"))
    if not start or not end:
        yield f"start {slot.get('start')!r} or end {slot.get('end')!r} is not a time with an offset"
    elif not length or end - start != length:
        yield f"from {slot['start']} to {slot['end']} is not {slot.get('duration')!r}"
    if slot.get("state") not in ("available", "limited", "waitlist"):
        yield f"state is {slot.get('state')!r}"


# --- The check --------------------------------------------------------------


class Check(check.Check):
    errors, warnings = ERRORS, WARNINGS

    def fresh(self):
        """A check of the same website with findings of its own."""
        other = type(self)(self.website, self.source, self.now)
        other.domain = self.domain
        return other

    def run(self):
        found = self.find_entries()
        if not found:
            return self.findings
        entries, address = found
        cards = [entry for entry in entries if entry.get("type") == CARD]
        if not cards:
            self.fail("entry", f"in {address}")
            return self.findings
        # A catalogue can list other servers. The one that comes closest counts.
        results = [self.check_card(entry, address, self.offers(entries, address)) for entry in cards[:CARDS]]
        self.findings += min(results, key=check.weight)
        return self.findings

    def offers(self, entries, address):
        """The names and prices in the description of level 0."""
        known = {}
        for entry in [entry for entry in entries if entry.get("type") == "application/ld+json"][:CARDS]:
            level_0 = check.Check(self.website, self.source, self.now)
            for node in level_0.read_description(entry, address):
                for offer in objects(node.get("makesOffer")):
                    for name in check.offer_names(offer):
                        known.setdefault(check.plain(name), []).append((offer.get("price"), offer.get("priceCurrency")))
        return known

    def check_card(self, entry, address, offers):
        one = self.fresh()
        one.check_listing(entry)
        url = one.read_card(entry, address)
        if url:
            one.check_endpoint(url, offers)
        return one.findings

    def read_card(self, entry, address):
        """The address of the endpoint."""
        try:
            if "data" in entry:
                card = entry["data"]
            else:
                card = check.parse(self.source.read(urljoin(address, entry["url"]))[0])
            missing = [key for key in ("name", "version", "description") if not filled(card.get(key))]
            if missing:
                raise ValueError(f"without {', '.join(missing)}")
            if card.get("$schema") != CARD_SCHEMA:
                raise ValueError(f"$schema is {card.get('$schema')!r}")
            if not re.fullmatch(r"[a-zA-Z0-9.-]+/[a-zA-Z0-9._-]+", card["name"]) or len(card["description"]) > 100:
                raise ValueError("name has not the form example.com/name, or description is longer than 100 characters")
            for remote in objects(card.get("remotes")):
                url = remote.get("url")
                if remote.get("type") == "streamable-http" and check.domain(url) and "{" not in url:
                    return url
            raise ValueError("no remote of type streamable-http with an HTTPS address")
        except (Unreadable, AttributeError, KeyError, TypeError, ValueError, RecursionError) as error:
            self.fail("card", f"{error!r}")
            return None

    def check_endpoint(self, url, offers):
        self.endpoint = Endpoint(self.source, url)
        try:
            about = self.endpoint.ask("server/discover")
            if REVISION not in check.as_list(about.get("supportedVersions")) or "tools" not in part(about, "capabilities"):
                raise Unreadable(f"server/discover names neither tools nor the revision: {json.dumps(about)[:200]}")
        except Unreadable as error:
            self.fail("endpoint", str(error))
            return
        self.check_origin(url)
        if self.check_tools():
            services = self.check_services()
            if services:
                self.check_prices(services, offers)
                self.check_one(services)
                self.check_free_times(services)
            self.check_earlier(url)

    def check_origin(self, url):
        try:
            Endpoint(self.source, url, headers={"Origin": "https://other-website.invalid"}).ask("server/discover")
            self.fail("origin")
        except Unreadable as error:
            if "HTTP status 403" not in str(error):
                self.fail("origin", str(error))

    def check_tools(self):
        """Whether the tools are there to go on with."""
        tools, cursor = [], None
        try:
            for _ in range(PAGES):
                answer = self.endpoint.ask("tools/list", {"cursor": cursor} if cursor else {})
                tools += objects(answer.get("tools"))
                cursor = answer.get("nextCursor")
                if not cursor:
                    break
        except Unreadable as error:
            self.fail("tools", str(error))
            return False
        known = {str(tool.get("name")): tool for tool in tools}
        missing = [name for name in TOOLS if name not in known]
        if missing:
            self.fail("tools", f"missing: {', '.join(missing)}")
        for name in TOOLS.keys() & known.keys():
            more = [str(key) for key in check.as_list(part(known[name], "inputSchema").get("required"))]
            if set(more) - TOOLS[name]:
                self.fail("tools", f"{name} also asks for {', '.join(sorted(set(more) - TOOLS[name]))}")
        for name, tool in known.items():
            if part(tool, "annotations").get("readOnlyHint") is not True:
                self.fail("reading-only" if name in TOOLS else "other-tools", name)
        return not missing

    def check_services(self):
        services, cursor = [], None
        try:
            for _ in range(PAGES):
                answer = self.endpoint.call("usp_services_list", {"pagination": {"cursor": cursor}} if cursor else {})
                for problem in envelope_problems(answer):
                    self.fail("services", problem)
                services += objects(answer.get("services"))
                pages = part(answer, "pagination")
                if "cursor" not in pages or not isinstance(pages.get("has_more"), bool):
                    self.fail("services", "pagination has no cursor and has_more")
                cursor = pages.get("cursor")
                if not pages.get("has_more") or not cursor:
                    break
        except Unreadable as error:
            self.fail("services", str(error))
            return []
        if not services:
            self.fail("services", "the list is empty")
        for service in services:
            for problem in service_problems(service):
                self.fail("services", f"{service.get('id')!r}: {problem}")
        names = [service["id"] for service in services if filled(service.get("id"))]
        if len(names) != len(set(names)):
            self.fail("services", "two services have the same id")
        return [service for service in services if filled(service.get("id"))]

    def check_prices(self, services, offers):
        for service in services:
            pricing = part(service, "pricing")
            stated = offers.get(check.plain(service.get("name")))
            amount = whole(pricing.get("amount"))
            if not stated or amount is None or pricing.get("model") != "fixed":
                continue
            currency = pricing.get("currency")
            price = Decimal(amount) / (1 if currency in NO_MINOR_UNIT else 100)
            known = [same_price(value, price) and other == currency for value, other in stated if value is not None]
            if known and not any(known):
                self.fail("price-agrees", f"{service['name']}: {price} {currency}")

    def check_one(self, services):
        first = services[0]
        try:
            found = part(self.endpoint.call("usp_services_get", {"service_id": first["id"]}), "service")
            different = [key for key in ("id", "name", "duration", "pricing") if found.get(key) != first.get(key)]
            if different:
                self.fail("service", f"{first['id']!r}: {', '.join(different)}")
        except Unreadable as error:
            self.fail("service", str(error))
        try:
            answer = self.endpoint.call("usp_services_lookup", {"ids": [UNKNOWN, first["id"]]})
            found = [service.get("id") for service in objects(answer.get("services"))]
            named = [item.get("path") for item in objects(answer.get("messages")) if item.get("code") == "service_unresolved"]
            if found != [first["id"]]:
                self.fail("lookup", f"found {found!r}")
            if named != ["$.ids[0]"]:
                self.fail("lookup", "no message service_unresolved with the path $.ids[0]")
        except Unreadable as error:
            self.fail("lookup", str(error))
        day = (self.now + timedelta(days=1)).date().isoformat()
        for tool, more in (("usp_services_get", {}), ("usp_availability_query", {"start_date": day, "end_date": day})):
            try:
                self.endpoint.call(tool, {"service_id": UNKNOWN, **more})
                self.fail("unknown-service", tool)
            except Refused:
                pass
            except Unreadable as error:
                if "HTTP status" in str(error) or "structuredContent" in str(error):
                    self.fail("unknown-service", str(error))

    def check_free_times(self, services):
        today = self.now.date()
        for service in services[:SERVICES]:
            for week in range(WEEKS):
                first = today + timedelta(days=1 + 7 * week)
                slots = self.free_times(service, first, first + timedelta(days=6))
                if slots is None:
                    return
                if slots:
                    self.free_times(service, today - timedelta(days=9), today - timedelta(days=3))
                    self.check_time_zone(service, slots[0])
                    return
        self.fail("free-time-found")

    def check_time_zone(self, service, slot):
        """Ask for the day of a free time, as people far away count it."""
        start = moment(slot["start"])
        if start:
            name = "Pacific/Auckland" if start.utcoffset() < timedelta(hours=6) else "America/New_York"
            day = start.astimezone(ZoneInfo(name)).date()
            slots = self.free_times(service, day, day, name)
            if slots is not None and slot["id"] not in [other.get("id") for other in slots]:
                self.fail("time-zone", f"{slot['start']} is on {day} in {name}, but is not in the answer")

    def free_times(self, service, first, last, name=None):
        """The free times on some days, or None if there is no usable answer."""
        question = {"service_id": service["id"], "start_date": first.isoformat(), "end_date": last.isoformat()}
        if name:
            question["date_bounds_timezone"] = name
        asked, slots, cursor = f"{first} to {last}", [], None
        before = len(self.findings)
        for _ in range(PAGES):
            try:
                answer = self.endpoint.call("usp_availability_query", {**question, **({"cursor": cursor} if cursor else {})})
            except Unreadable as error:
                self.fail("free-times", f"{asked}: {error}")
                return None
            applied, own = answer.get("applied_date_bounds_timezone"), answer.get("business_timezone")
            for problem in envelope_problems(answer):
                self.fail("free-times", problem)
            if answer.get("service_id") != service["id"] or not isinstance(answer.get("slots"), list):
                self.fail("free-times", "service_id or slots is missing")
            if not zone(own):
                self.fail("free-times", f"business_timezone is {own!r}")
            elif applied != (name or own):
                self.fail("time-zone", f"asked for {name or own}, applied {applied!r}")
            if len(self.findings) > before:
                return None
            slots += objects(answer["slots"])
            pages = part(answer, "pagination")
            cursor = pages.get("cursor") if pages.get("has_more") else None
            if not filled(cursor):
                break
        for slot in slots:
            for problem in slot_problems(slot, service):
                self.fail("free-times", problem)
                return None
        if len({slot["id"] for slot in slots}) != len(slots):
            self.fail("free-times", f"{asked}: two free times have the same id")
        bounds = zone(applied)
        start = datetime.combine(first, time(), bounds)
        end = datetime.combine(last + timedelta(days=1), time(), bounds)
        starts = [moment(slot["start"]) for slot in slots]
        outside = [slot["start"] for slot, at in zip(slots, starts) if not max(start, self.now) <= at < end]
        if outside:
            self.fail("time-zone" if name else "days", f"asked for {asked} in {applied}, got {outside[0]}")
        elif starts != sorted(starts):
            self.fail("days", f"{asked}: not in order")
        return slots

    def check_earlier(self, url):
        """Ask as the clients do that most assistants had at the end of 2026."""
        endpoint = Endpoint(self.source, url, EARLIER)
        client = {"name": "level-1-check", "version": "0.1"}
        try:
            number = next(endpoint.numbers)
            hello = {"protocolVersion": EARLIER, "capabilities": {}, "clientInfo": client}
            status, headers, text = endpoint.send("initialize", hello, number)
            result = message(text, headers, number).get("result") if status == 200 else None
            if part({"result": result}, "result").get("protocolVersion") != EARLIER:
                raise Unreadable(f"initialize: HTTP status {status}")
            if headers.get("Mcp-Session-Id"):
                endpoint.headers["Mcp-Session-Id"] = headers["Mcp-Session-Id"]
            endpoint.send("notifications/initialized", {}, None)
            if not objects(endpoint.call("usp_services_list", {}).get("services")):
                raise Unreadable("usp_services_list: no services")
        except (Unreadable, ValueError, RecursionError) as error:
            self.fail("earlier-clients", str(error))


def same_price(value, price):
    try:
        return Decimal(str(value)) == price
    except InvalidOperation:
        return False


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("website", help="address of the website, starting with https://")
    parser.add_argument("--local", metavar="HOST:PORT", help="send every request to this server, over HTTP")
    parser.add_argument("--json", action="store_true", help="print the findings as JSON")
    options = parser.parse_args()
    source = Local(options.website, options.local) if options.local else Web()
    return check.report(Check(options.website, source), options.json)


if __name__ == "__main__":
    sys.exit(check.within_deadline(main))
