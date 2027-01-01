# SPDX-License-Identifier: Apache-2.0
"""Tests for check_level_1.py: python3 -m unittest"""

import copy
import json
import threading
import unittest
from datetime import datetime, time, timedelta, timezone
from email.message import Message
from http.server import BaseHTTPRequestHandler, HTTPServer
from zoneinfo import ZoneInfo

import check
import check_level_1 as level_1
from test_check import BUSINESS, CATALOGUE, DELETE, NOW, SITE, Pages, change, example, names

URL = SITE + "mcp"
CARD = URL + "/server-card"
BERLIN = ZoneInfo("Europe/Berlin")
ENTRY = {
    "identifier": "urn:air:salon.example:appointments",
    "displayName": "Example Salon",
    "type": "application/mcp-server-card+json",
    "url": CARD,
    "updatedAt": "2026-12-30T12:00:00Z",
    "representativeQueries": ["haircut in Berlin", "Example Salon Berlin"],
}
SERVER_CARD = {
    "$schema": "https://static.modelcontextprotocol.io/schemas/v1/server-card.schema.json",
    "name": "example.salon/appointments",
    "version": "1.0.0",
    "description": "Free appointments of Example Salon",
    "remotes": [{"type": "streamable-http", "url": URL}],
}


def service(number, name, amount):
    return {
        "id": f"s{number}",
        "business_id": "salon.example",
        "name": name,
        "type": "appointment",
        "duration": {"fixed": "PT45M"},
        "pricing": {"model": "fixed", "amount": amount, "currency": "EUR"},
        "channel": {"type": "at_business_location"},
        "policies": {
            "cancellation": {"allowed": True},
            "rescheduling": {"allowed": False},
            "confirmation_mode": "auto",
            "requires_payment": True,
            "payment_timing": "at_service",
        },
    }


class Salon(Pages):
    """A provider held in memory, with an endpoint that meets every requirement.

    `alter` can change each answer: it gets the method or the tool, what was
    asked, and the answer.
    """

    every, page = 45, 20  # minutes between two starts, free times on a page

    def __init__(self, alter=None, stream=False, earlier=(level_1.EARLIER, None)):
        pages = example()
        pages[CATALOGUE]["entries"].append(copy.deepcopy(ENTRY))
        pages[CARD] = copy.deepcopy(SERVER_CARD)
        super().__init__(pages)
        self.alter, self.stream, self.earlier = alter or (lambda *_: None), stream, earlier
        self.services = [service(1, "Haircut, short hair", 3200), service(2, "Haircut, long hair", 4500)]
        self.asked = []

    def ask(self, url, body, headers):
        assert url == URL
        self.asked.append((body, headers))
        status, answer = self.answer(body, headers)
        reply = Message()
        reply["Content-Type"] = "text/event-stream" if self.stream else "application/json"
        text = "" if answer is None else json.dumps({"jsonrpc": "2.0", "id": body.get("id"), **answer})
        if self.stream and text:
            note = json.dumps({"jsonrpc": "2.0", "method": "notifications/message", "params": {}})
            text = f"event: message\ndata: {note}\n\n: a comment\n\nevent: message\ndata: {text}\n\n"
        return status, reply, text

    def answer(self, body, headers):
        method, params = body["method"], body["params"]
        if "Origin" in headers and headers["Origin"] + "/" != SITE and self.alter("origin", None, None) != "ignore":
            return 403, None
        version = headers.get("MCP-Protocol-Version")
        earlier = version != level_1.REVISION
        if earlier and version not in self.earlier:
            return 401, None
        if not earlier:
            assert params["_meta"][level_1.META + "protocolVersion"] == level_1.REVISION
            assert headers["Mcp-Method"] == method and headers.get("Mcp-Name") == params.get("name")
        if "id" not in body:
            return 202, None
        if method == "server/discover":
            result = {"supportedVersions": [level_1.REVISION], "capabilities": {"tools": {}}}
        elif method == "initialize":
            result = {"protocolVersion": params["protocolVersion"], "capabilities": {"tools": {}}}
        elif method == "tools/list":
            result = {"tools": [self.tool(*item) for item in level_1.TOOLS.items()]}
        else:
            try:
                content = getattr(self, params["name"])(**params["arguments"])
                content = {"usp": {"version": "2026-08-20"}, **content}
                changed = self.alter(params["name"], params["arguments"], content)
                result = {"structuredContent": content if changed is None else changed, "content": []}
            except LookupError as error:
                result = {"isError": True, "content": [{"type": "text", "text": str(error)}]}
        changed = self.alter(method, params, result)
        if isinstance(changed, int):
            return changed, None
        return 200, {"result": result if changed is None else changed}

    @staticmethod
    def tool(name, needed):
        schema = {"type": "object", "properties": {key: {} for key in needed}, "required": sorted(needed)}
        return {"name": name, "inputSchema": schema, "annotations": {"readOnlyHint": True}}

    def usp_services_list(self, pagination=None):
        at = int((pagination or {}).get("cursor") or 0)
        more = at + 1 < len(self.services)
        return {
            "services": copy.deepcopy(self.services[at : at + 1]),
            "pagination": {"cursor": str(at + 1) if more else None, "has_more": more},
        }

    def find(self, wanted):
        return next((copy.deepcopy(item) for item in self.services if item["id"] == wanted), None)

    def usp_services_get(self, service_id):
        if not self.find(service_id):
            raise LookupError("service_not_found")
        return {"service": self.find(service_id)}

    def usp_services_lookup(self, ids):
        unknown = [position for position, wanted in enumerate(ids) if not self.find(wanted)]
        messages = [{"type": "warning", "code": "service_unresolved", "path": f"$.ids[{n}]"} for n in unknown]
        return {"services": [self.find(wanted) for wanted in dict.fromkeys(ids) if self.find(wanted)], "messages": messages}

    def usp_availability_query(self, service_id, start_date, end_date, date_bounds_timezone=None, cursor=None):
        """Open from Tuesday to Friday, 9 to 18; a new page after `page` free times."""
        if not self.find(service_id):
            raise LookupError("service_not_found")
        zone = ZoneInfo(date_bounds_timezone or "Europe/Berlin")
        first, last = (datetime.combine(datetime.fromisoformat(day), time(), zone) for day in (start_date, end_date))
        slots, day = [], first.astimezone(BERLIN).date()
        while day <= (last + timedelta(days=1)).astimezone(BERLIN).date():
            for step in range(495 // self.every + 1 if day.weekday() in (1, 2, 3, 4) else 0):
                start = datetime.combine(day, time(9), BERLIN) + step * timedelta(minutes=self.every)
                if max(first, NOW) <= start < last + timedelta(days=1):
                    end = start + timedelta(minutes=45)
                    slot = {"id": f"{service_id}-{start:%Y%m%d%H%M}", "service_id": service_id, "duration": "PT45M"}
                    slots.append({**slot, "start": start.isoformat(), "end": end.isoformat(), "state": "available"})
            day += timedelta(days=1)
        at = int(cursor or 0)
        return {
            "service_id": service_id,
            "applied_date_bounds_timezone": zone.key,
            "business_timezone": "Europe/Berlin",
            "slots": slots[at : at + self.page],
            "pagination": {"cursor": str(at + self.page), "has_more": True} if at + self.page < len(slots) else {"cursor": None, "has_more": False},
        }


def run(salon):
    return level_1.Check(SITE, salon, NOW).run()


def page(document, path, value):
    """A change to a document of the website."""

    def make():
        salon = Salon()
        change(salon.pages if document is None else salon.pages[document], path, value)
        return salon

    return make


def answer(name, path, value, when=lambda asked: True):
    """A change to the answers of a method or a tool."""

    def alter(called, asked, found):
        if called == name and when(asked):
            change(found, path, value)

    return lambda: Salon(alter)


def instead(name, value, when=lambda asked: True):
    """Another answer of a method or a tool."""
    return lambda: Salon(lambda called, asked, _: value(asked) if called == name and when(asked) else None)


def listed(path, value):
    """A change to the services, in every tool."""

    def make():
        salon = Salon()
        change(salon.services[0], path, value)
        return salon

    return make


def slots(edit, when=lambda asked: True):
    """A change to the list of free times."""

    def alter(called, asked, found):
        if called == "usp_availability_query" and found["slots"] and when(asked):
            edit(found["slots"])

    return lambda: Salon(alter)


ADDED = ("entries", 1)
LIST, GET, LOOKUP, FREE = level_1.TOOLS
FAILING = [
    ("website", page(None, (SITE,), DELETE)),
    ("catalogue", page(None, (CATALOGUE,), DELETE)),
    ("catalogue-json", page(None, (CATALOGUE,), "{")),
    ("catalogue-version", page(CATALOGUE, ("specVersion",), "1.0")),
    ("entry", page(CATALOGUE, ADDED, DELETE)),
    ("entry-identifier", page(CATALOGUE, (*ADDED, "identifier"), "urn:air:other.example:appointments")),
    ("entry-name", page(CATALOGUE, (*ADDED, "displayName"), DELETE)),
    ("entry-updated", page(CATALOGUE, (*ADDED, "updatedAt"), "today")),
    ("entry-queries", page(CATALOGUE, (*ADDED, "representativeQueries"), ["one"])),
    ("card", page(CATALOGUE, (*ADDED, "url"), DELETE)),
    ("card", page(CATALOGUE, (*ADDED, "data"), SERVER_CARD)),
    ("card", page(None, (CARD,), DELETE)),
    ("card", page(None, (CARD,), "[]")),
    ("card", page(CARD, ("name",), DELETE)),
    ("card", page(CARD, ("name",), "appointments")),
    ("card", page(CARD, ("description",), "x" * 101)),
    ("card", page(CARD, ("$schema",), DELETE)),
    ("card", page(CARD, ("remotes",), [])),
    ("card", page(CARD, ("remotes", 0, "type"), "sse")),
    ("card", page(CARD, ("remotes", 0, "url"), "http://salon.example/mcp")),
    ("card", page(CARD, ("remotes", 0, "url"), "https://{tenant}.example/mcp")),
    ("endpoint", instead("server/discover", lambda _: 401)),
    ("endpoint", instead("server/discover", lambda _: 500)),
    ("endpoint", answer("server/discover", ("supportedVersions",), [level_1.EARLIER])),
    ("endpoint", answer("server/discover", ("capabilities",), {"prompts": {}})),
    ("tools", instead("tools/list", lambda _: 500)),
    ("tools", answer("tools/list", ("tools", 0), DELETE)),
    ("tools", answer("tools/list", ("tools", 3, "inputSchema", "required"), ["service_id", "api_key"])),
    ("reading-only", answer("tools/list", ("tools", 1, "annotations"), DELETE)),
    ("reading-only", answer("tools/list", ("tools", 1, "annotations", "readOnlyHint"), False)),
    ("other-tools", instead("tools/list", lambda _: {"tools": [*map(Salon.tool, level_1.TOOLS, level_1.TOOLS.values()), {"name": "book"}]})),
    ("services", instead(LIST, lambda _: {"usp": {}})),
    ("services", instead(LIST, lambda _: [])),
    ("services", answer(LIST, ("usp",), DELETE)),
    ("services", answer(LIST, ("usp", "version"), "2026-08-14")),
    ("services", lambda: Salon(lambda called, _, found: found["services"][0].update(duration={"undetermined": True}, pricing={"model": "hourly", "amount": 5, "currency": "EUR"}) if called == LIST else None)),
    ("services", answer(LIST, ("pagination",), DELETE)),
    ("services", listed(("id",), "s2")),
    ("services", listed(("name",), DELETE)),
    ("services", listed(("type",), "haircut")),
    ("services", listed(("type",), "group")),
    ("services", listed(("duration",), {"fixed": "45"})),
    ("services", listed(("duration",), {"fixed": "PT45M", "undetermined": True})),
    ("services", listed(("channel", "type"), "in_person")),
    ("services", listed(("pricing", "amount"), "32.50")),
    ("services", listed(("pricing", "amount"), 0)),
    ("services", listed(("pricing", "currency"), "€")),
    ("services", listed(("pricing", "model"), "free")),
    ("services", listed(("pricing", "price_range"), {"min": 5, "max": 4})),
    ("services", listed(("policies", "cancellation"), DELETE)),
    ("services", listed(("policies", "confirmation_mode"), DELETE)),
    ("services", listed(("policies", "requires_payment"), False)),
    ("services", listed(("policies", "payment_timing"), DELETE)),
    ("services", listed(("policies", "payment_timing"), "deposit_required")),
    ("service", answer(GET, ("service", "pricing", "amount"), 3300)),
    ("service", answer(GET, ("service", "business_id"), "other.example")),
    ("service", answer(GET, ("service", "policies", "confirmation_mode"), "manual")),
    ("service", instead(GET, lambda _: 500)),
    ("lookup", answer(LOOKUP, ("messages",), [])),
    ("lookup", answer(LOOKUP, ("messages", 0, "path"), "$.ids[1]")),
    ("lookup", answer(LOOKUP, ("services",), [])),
    ("lookup", lambda: Repeating()),
    ("unknown-service", lambda: Generous()),
    ("free-times", answer(FREE, ("business_timezone",), "+01:00")),
    ("free-times", answer(FREE, ("service_id",), DELETE)),
    ("free-times", answer(FREE, ("slots",), DELETE)),
    ("free-times", slots(lambda found: found[0].pop("id"))),
    ("free-times", slots(lambda found: found[1].update(id=found[0]["id"]))),
    ("free-times", slots(lambda found: found[0].update(service_id="s2"))),
    ("free-times", slots(lambda found: found[0].update(duration="PT30M"))),
    ("free-times", slots(lambda found: found[0].update(start=found[0]["start"][:19]))),
    ("free-times", slots(lambda found: found[0].update(state="free"))),
    ("days", slots(lambda found: found.reverse())),
    ("days", slots(lambda found: found[0].update(start="2026-12-29T09:00:00+01:00", end="2026-12-29T09:45:00+01:00"))),
    ("time-zone", answer(FREE, ("applied_date_bounds_timezone",), "Europe/Berlin")),
    ("free-time-found", lambda: Closed()),
    ("price-agrees", page(BUSINESS, ("makesOffer", 0, "price"), "30.00")),
    ("earlier-clients", lambda: Salon(earlier=())),
    ("earlier-clients", lambda: Salon(earlier=(level_1.EARLIER,))),
    ("origin", lambda: Salon(lambda called, *_: "ignore" if called == "origin" else None)),
]


class NoZone(Salon):
    """Reads every day in its own time zone, but says otherwise."""

    def usp_availability_query(self, date_bounds_timezone=None, **asked):
        found = super().usp_availability_query(**asked)
        return {**found, "applied_date_bounds_timezone": date_bounds_timezone or "Europe/Berlin"}


class Generous(Salon):
    """Answers for services that do not exist."""

    def find(self, wanted):
        return super().find(wanted) or {**super().find("s1"), "id": wanted}


class Repeating(Salon):
    """Returns a service as often as it was asked for."""

    def usp_services_lookup(self, ids):
        return {**super().usp_services_lookup(ids), "services": [self.find(wanted) for wanted in ids if self.find(wanted)]}


class Closed(Salon):
    """Never has a free time."""

    def usp_availability_query(self, **asked):
        return {**super().usp_availability_query(**asked), "slots": [], "pagination": {"cursor": None, "has_more": False}}


class Requirements(unittest.TestCase):
    def test_example_passes(self):
        salon = Salon()
        self.assertEqual(run(salon), [])
        self.assertLess(len(salon.asked), 30)

    def test_example_passes_as_a_stream(self):
        self.assertEqual(run(Salon(stream=True)), [])

    def test_each_change_is_found(self):
        for number, (requirement, make) in enumerate(FAILING):
            with self.subTest(requirement, number=number):
                self.assertIn(requirement, names(run(make())))

    def test_every_requirement_has_a_failing_example(self):
        self.assertEqual({requirement for requirement, _ in FAILING}, {*level_1.ERRORS, *level_1.WARNINGS})

    def test_a_wrong_reading_of_days_is_found(self):
        self.assertEqual(names(run(NoZone())), {"time-zone"})


class Variants(unittest.TestCase):
    """Other ways to say the same must pass too."""

    def test_card_in_the_catalogue(self):
        salon = Salon()
        entry = salon.pages[CATALOGUE]["entries"][1]
        entry["data"] = salon.pages.pop(CARD)
        del entry["url"]
        self.assertEqual(run(salon), [])

    def test_other_servers_in_the_catalogue(self):
        salon = Salon()
        salon.pages[CATALOGUE]["entries"].insert(0, {**ENTRY, "url": SITE + "other-card"})
        self.assertEqual(run(salon), [])

    def test_other_ways_to_name_length_and_price(self):
        salon = Salon()
        first, second = salon.services
        first.update(duration={"range": {"min": "PT30M", "max": "PT1H"}}, pricing={"model": "variable", "currency": "EUR"})
        second.update(type="com.example.course", pricing={"model": "free", "currency": "EUR"})
        second["policies"] = {**second["policies"], "requires_payment": False}
        del second["policies"]["payment_timing"]
        self.assertEqual(run(salon), [])

    def test_no_description_of_level_0(self):
        salon = Salon()
        del salon.pages[CATALOGUE]["entries"][0]
        self.assertEqual(run(salon), [])


class Reading(unittest.TestCase):
    def test_durations(self):
        for text, minutes in {"PT45M": 45, "PT1H30M": 90, "P1D": 1440, "P1W": 10080, "PT5400S": 90}.items():
            self.assertEqual(level_1.duration(text), timedelta(minutes=minutes), text)
        for text in ("P", "PT", "45", "P1DT", "PT1.5H", "P1M", 45, None):
            self.assertIsNone(level_1.duration(text), text)

    def test_moments(self):
        utc = datetime(2027, 1, 5, 9, tzinfo=timezone.utc)
        for text in ("2027-01-05T09:00:00Z", "2027-01-05t10:00:00.000+01:00", "2027-01-05T09:00:00.000000000Z"):
            self.assertEqual(level_1.moment(text), utc, text)
        for text in ("2027-01-05T09:00:00", "2027-01-05", "2027-02-30T09:00:00Z", 5, None):
            self.assertIsNone(level_1.moment(text), text)

    def test_strange_answers_do_not_stop_the_check(self):
        for value in (None, 7, "x", [], [[]], {}, {"a": []}, True, "\ud800", -1):
            for name in (*level_1.TOOLS, "server/discover", "tools/list"):
                run(Salon(lambda called, *_: {"result": value} if called == name else None))
                for key in ("services", "service", "messages", "slots", "tools", "pagination", "usp", "supportedVersions"):
                    run(Salon(lambda called, asked, found: change(found, (key,), value) if called == name else None))
            for path in (("pricing",), ("policies",), ("duration",), ("id",), ("name",), ("pricing", "amount"), ("type",)):
                run(listed(path, value)())
            for key in ("start", "end", "duration", "id", "state"):
                run(slots(lambda found: found[0].update({key: value}))())
            run(page(None, (CARD,), value)())
            run(page(CARD, ("remotes",), [value, {"type": "streamable-http", "url": value}])())

    def test_questions_are_limited(self):
        web = level_1.Web()
        web.asked = level_1.QUESTIONS
        with self.assertRaisesRegex(check.Unreadable, "limit"):
            web.ask(URL, {}, {})

    def test_private_addresses_are_not_asked(self):
        for url in ("https://127.0.0.1/", "https://[::1]/", "https://localhost/"):
            with self.assertRaisesRegex(check.Unreadable, "not a public address"):
                level_1.Web().ask(url, {}, {})
        with self.assertRaises(check.Unreadable):
            level_1.Web().ask("http://salon.example/", {}, {})

    def test_a_server_on_this_computer(self):
        salon = Salon()

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                try:
                    self.reply(200, "application/json", salon.read("https://" + self.headers["Host"] + self.path)[0])
                except check.Unreadable:
                    self.reply(404, "text/plain", "")

            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                names = {name.lower(): name for name in ("MCP-Protocol-Version", "Mcp-Method", "Mcp-Name", "Origin")}
                headers = {names[key.lower()]: value for key, value in self.headers.items() if key.lower() in names}
                status, reply, text = salon.ask("https://" + self.headers["Host"] + self.path, body, headers)
                self.reply(status, reply["Content-Type"], text)

            def reply(self, status, kind, text):
                self.send_response(status)
                self.send_header("Content-Type", kind)
                self.end_headers()
                self.wfile.write(text.encode())

            def log_message(self, *_):
                pass

        with HTTPServer(("127.0.0.1", 0), Handler) as server:
            threading.Thread(target=server.serve_forever, daemon=True).start()
            source = level_1.Local(SITE, f"127.0.0.1:{server.server_port}")
            self.assertEqual(level_1.Check(SITE, source, NOW).run(), [])
            self.assertEqual(check.Check(SITE, check.Local(SITE, source.address), NOW).run(), [])
            with self.assertRaisesRegex(check.Unreadable, "not part of the website"):
                source.ask("https://other.example/mcp", {}, {})
            server.shutdown()


if __name__ == "__main__":
    unittest.main()
