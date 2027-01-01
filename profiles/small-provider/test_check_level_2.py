# SPDX-License-Identifier: Apache-2.0
"""Tests for check_level_2.py: python3 -m unittest"""

import base64
import copy
import hashlib
import json
import secrets
import threading
import time
import unittest
from datetime import datetime, timedelta
from email.message import Message
from unittest import mock

import check
import check_level_1 as level_1
import check_level_2 as level_2
import ed25519
from test_check import CATALOGUE, DELETE, NOW, SITE, change, names
from test_check_level_1 import CARD, URL, Salon

FILE = SITE + ".well-known/usp"
CREATE, GET, CANCEL = level_2.TOOLS
KNOWN = "customer@people.example"


def usp_file():
    return {
        "usp": {
            "version": "2026-08-20",
            "services": {"dev.usp-protocol.services": [{"transport": "mcp", "endpoint": URL}]},
            "capabilities": {"dev.usp-protocol.services.bookings": [{"version": "2026-08-20"}]},
            "business": {"name": "Example Salon", "timezone": "Europe/Berlin", "currency": "EUR"},
        },
        "authorization": {
            "privileged_operations_require_authentication": True,
            "accepted_mechanisms": ["platform_key_pop", "booking_scoped_credential"],
        },
    }


def decoded(text):
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def hashed(data):
    return base64.urlsafe_b64encode(hashlib.sha256(data).digest()).decode().rstrip("=")


class Refusal(Exception):
    """`protocol` says whether it is an error of the call or a result of it."""

    def __init__(self, code, protocol=True, **more):
        super().__init__(code)
        self.code, self.protocol, self.more = code, protocol, more


class Bookable(Salon):
    """A provider held in memory that takes bookings and meets every requirement.

    Each name in `faults` leaves out one thing that it should do.
    """

    def __init__(self, *faults, alter=None, mode="manual"):
        super().__init__(alter)
        self.faults, self.mode, self.lock = set(faults), mode, threading.RLock()
        self.pages[FILE] = usp_file()
        self.kind, self.cache = "application/json", "public, max-age=3600"
        for service in self.services:
            service["policies"]["confirmation_mode"] = mode
        self.bookings, self.used, self.repeated, self.profiles, self.customers = {}, set(), {}, {}, {KNOWN}

    def look(self, url):
        headers = Message()
        headers["Content-Type"], headers["Cache-Control"] = self.kind, self.cache
        try:
            return 200, headers, self.read(url)[0]
        except check.Unreadable:
            return 404, headers, ""

    def answer(self, body, headers):
        name = body["params"].get("name")
        if name not in level_2.TOOLS:
            status, answer = super().answer(body, headers)
            if body["method"] == "tools/list" and answer:
                tools = answer["result"]["tools"]
                tools += [self.tool(key, needed) for key, needed in level_2.TOOLS.items() if key not in self.faults]
                for tool in tools[4:]:
                    tool["annotations"] = {"readOnlyHint": tool["name"] == GET or "all-reading" in self.faults}
                self.alter("booking tools", None, tools)
            return status, answer
        try:
            content = {"usp": {"version": "2026-08-20"}, **copy.deepcopy(getattr(self, name)(body["params"]["arguments"]))}
            changed = self.alter(name, body["params"]["arguments"], content)
            return 200, {"result": {"structuredContent": content if changed is None else changed, "content": []}}
        except Refusal as refusal:
            if refusal.protocol and "soft" not in self.faults:
                return 200, {"error": {"code": -32001, "message": "no", "data": {"code": refusal.code, **refusal.more}}}
            messages = [{"type": "error", "code": refusal.code, "content": "no"}]
            return 200, {"result": {"structuredContent": {"usp": {}, "messages": messages}, "content": []}}

    def but(self, fault, problem):
        """Whether there is a problem that is not overlooked."""
        return problem and fault not in self.faults

    def who(self, tool, arguments, credential=None, key=None):
        """The thumbprint of the key that signed the call."""
        usp = arguments["_meta"]["usp"]
        way = usp.get("authorization") or {}
        if "proof" not in way:
            if (credential and "bearer" in self.faults) or (not credential and "no-proof" in self.faults):
                return key
            raise Refusal("pop_proof_missing" if way else "authentication_required")
        first, second, third = way["proof"].split(".")
        header, claims = json.loads(decoded(first)), json.loads(decoded(second))
        jwk = dict(header["jwk"])
        if self.but("any-curve", jwk["crv"] != "Ed25519"):
            raise Refusal("pop_proof_invalid")
        jwk["crv"] = "Ed25519"
        name = hashed(json.dumps({name: jwk[name] for name in ("crv", "kty", "x")}, separators=(",", ":")).encode())
        signed = {**arguments, "_meta": {"usp": {name: value for name, value in usp.items() if name != "authorization"}}}
        text = json.dumps(signed, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        known = {"usp_m", "aud", "usp_p", "iat", "jti", "ath", "nonce"}
        if self.but("any-claim", claims.keys() - known) or self.but("private-key", "d" in jwk):
            raise Refusal("pop_proof_invalid")
        if self.but("any-typ", header["typ"] != "usp-pop+jwt") or self.but("any-alg", header["alg"] != "EdDSA"):
            raise Refusal("pop_proof_invalid")
        if self.but("any-key", key and name != key):
            raise Refusal("pop_key_mismatch")
        if (
            self.but("any-signature", header["alg"] == "EdDSA" and not self.signed(jwk, f"{first}.{second}", third))
            or self.but("any-website", claims["aud"] != FILE)
            or self.but("any-tool", claims["usp_m"] != tool)
            or self.but("any-arguments", claims["usp_p"] != hashed(text.encode()))
            or self.but("any-credential", claims.get("ath") != (hashed(credential.encode()) if credential else None))
            or self.but("any-time", abs(claims["iat"] - NOW.timestamp()) > 60)
        ):
            raise Refusal("pop_proof_invalid")
        if "nonce" in self.faults and claims.get("nonce") != "n-1":
            raise Refusal("proof_nonce_required", nonce="n-1")
        with self.lock:
            if self.but("any-number", claims["jti"] in self.used):
                raise Refusal("pop_proof_replayed")
            self.used.add(claims["jti"])
            if self.but("any-profile", self.profiles.setdefault(name, usp["profile"]) != usp["profile"]):
                raise Refusal("authentication_required")
        return name

    @staticmethod
    def signed(jwk, text, signature):
        return ed25519.verify(decoded(jwk["x"]), text.encode(), decoded(signature))

    def taken(self):
        return {item["slot"]["id"] for item in self.bookings.values() if item["status"] in ("pending", "confirmed")}

    def free(self, number):
        return number not in self.taken()

    def usp_availability_query(self, **asked):
        found = super().usp_availability_query(**asked)
        gone = self.taken() if "not-kept" not in self.faults else set()
        if "not-freed" in self.faults:
            gone = {item["slot"]["id"] for item in self.bookings.values()}
        return {**found, "slots": [slot for slot in found["slots"] if slot["id"] not in gone]}

    def usp_bookings_create(self, arguments):
        agent = self.who(CREATE, arguments)
        usp = arguments["_meta"]["usp"]
        repeat = ("" if "any-agent" in self.faults else agent, usp.get("idempotency_key"))
        order = json.dumps({key: value for key, value in arguments.items() if key != "_meta"}, sort_keys=True)
        if "no-lock" in self.faults:
            free = self.free(arguments["slot_id"])
            time.sleep(0.05)
            return self.book(agent, arguments, free)
        with self.lock:
            if repeat[1] and repeat in self.repeated and "forgets" not in self.faults:
                before, answer = self.repeated[repeat]
                if self.but("any-order", before != order):
                    raise Refusal("idempotency_conflict")
                return {"booking": answer["booking"]} if "loses-credential" in self.faults else answer
            answer = self.book(agent, arguments, "double" in self.faults or self.free(arguments["slot_id"]))
            self.repeated[repeat] = order, answer
            return answer

    def book(self, agent, arguments, free):
        service = self.find(arguments["service_id"])
        day = f"{arguments['slot_id'][-12:-8]}-{arguments['slot_id'][-8:-6]}-{arguments['slot_id'][-6:-4]}"
        slots = super().usp_availability_query(service["id"], day, day)["slots"]
        slot = next(slot for slot in slots if slot["id"] == arguments["slot_id"])
        if not free:
            raise Refusal("slot_unavailable", protocol=False)
        number, value = f"b{len(self.bookings) + 1}-{secrets.token_hex(4)}", "bsc_" + secrets.token_urlsafe(24)
        booking = {
            "id": number,
            "service_id": service["id"],
            "service_name": service["name"],
            "slot": {key: slot[key] for key in ("id", "start", "end", "duration")},
            "buyer": arguments["buyer"],
            "party_size": 1,
            "status": "pending" if self.mode == "manual" else "confirmed",
            "confirmation_mode": self.mode,
            "payment": self.payment(service, slot),
            "created_at": NOW.isoformat(),
            "updated_at": NOW.isoformat(),
        }
        if self.mode == "manual":
            booking["expires_at"] = (NOW + timedelta(days=2)).isoformat()
        self.bookings[number] = {**booking, "key": agent, "credential": value}
        answer = {"booking": booking}
        if "tells-customers" in self.faults and arguments["buyer"]["email"] in self.customers:
            answer["messages"] = [{"type": "info", "code": "welcome_back", "content": "Hello again"}]
        self.customers.add(arguments["buyer"]["email"])
        credential = {"value": value, "expires_at": slot["end"], "cnf": {"jkt": agent}}
        return {**answer, "booking_scoped_credential": credential}

    @staticmethod
    def payment(service, slot):
        price = slot.get("pricing", service["pricing"])
        paid = {key: price[key] for key in ("amount", "currency")} if "amount" in price else {}
        return {"status": "not_required", "timing": "at_service", **paid}

    def own(self, tool, arguments):
        """The booking that the credential is for."""
        credential = arguments["_meta"]["usp"].get("authorization", {}).get("credential")
        booking = self.bookings.get(arguments["booking_id"])
        if credential is None and "no-credential" in self.faults:
            self.who(tool, arguments)
            return booking
        owner = next((item for item in self.bookings.values() if item["credential"] == credential), None)
        if booking is None and "tells-bookings" in self.faults:
            raise Refusal("booking_not_found")
        if not owner or booking is None or self.but("any-booking", owner is not booking):
            raise Refusal("authentication_required")
        self.who(tool, arguments, credential, owner["key"])
        return booking

    @staticmethod
    def public(booking):
        return {"booking": {key: value for key, value in booking.items() if key not in ("key", "credential")}}

    def usp_bookings_get(self, arguments):
        return self.public(self.own(GET, arguments))

    def usp_bookings_cancel(self, arguments):
        booking = self.own(CANCEL, arguments)
        repeat = CANCEL, booking["key"], arguments["_meta"]["usp"].get("idempotency_key")
        if repeat[2] and repeat in self.repeated and "forgets-cancelling" not in self.faults:
            return self.repeated[repeat]
        if self.but("twice", booking["status"] == "canceled"):
            raise Refusal("slot_unavailable" if "other-code" in self.faults else "invalid_transition", protocol=False)
        answer = self.public({**booking, "status": "canceled", "cancellation": {"canceled_by": "buyer"}})
        if "still-booked" not in self.faults:
            booking.update(answer["booking"])
        self.repeated[repeat] = answer
        return answer


def checked(salon, service="s1"):
    one = level_2.Check(SITE, salon, service, NOW)
    one.run()
    return one


def faulty(*faults, **more):
    return lambda: Bookable(*faults, **more)


def page(document, path, value):
    """A change to a document of the website."""

    def make():
        salon = Bookable()
        change(salon.pages if document is None else salon.pages[document], path, value)
        return salon

    return make


def answer(name, path, value):
    """A change to the answers of a tool."""
    return lambda: Bookable(alter=lambda called, _, found: change(found, path, value) if called == name else None)


def rule(path, value):
    """A change to the services."""

    def make():
        salon = Bookable()
        change(salon.services[0], path, value)
        return salon

    return make


def served(**headers):
    """A change to the headers of the file that says how to book."""

    def make():
        salon = Bookable()
        vars(salon).update(headers)
        return salon

    return make


class Few(Bookable):
    """Has only the free times that start at the given moments."""

    def __init__(self, *starts):
        super().__init__()
        self.starts = starts

    def usp_availability_query(self, **asked):
        slots, more = [], {}
        while more is not None:
            found = super().usp_availability_query(**{**asked, **more})
            slots += [slot for slot in found["slots"] if slot["start"][:16] in self.starts]
            more = {"cursor": found["pagination"]["cursor"]} if found["pagination"]["has_more"] else None
        return {**found, "slots": slots}


class Stepped(Bookable):
    """One person who takes 45 minutes, with a start every quarter of an hour."""

    every, page = 15, 100

    def clashes(self, number):
        start, *others = (datetime.strptime(item[-12:], "%Y%m%d%H%M") for item in (number, *self.taken()))
        return any(abs(start - other) < timedelta(minutes=45) for other in others)

    def free(self, number):
        return super().free(number) and not self.but("books-overlap", self.clashes(number))

    def usp_availability_query(self, **asked):
        found = super().usp_availability_query(**asked)
        slots = [slot for slot in found["slots"] if not self.but("offers-overlap", self.clashes(slot["id"]))]
        return {**found, "slots": [{**slot, "resources": [{"id": "p1", "type": "staff"}]} for slot in slots]}


POLICY = ("authorization", "accepted_mechanisms")
BOOKING, CREDENTIAL = ("booking",), ("booking_scoped_credential",)
FAILING = [
    ("website", page(None, (SITE,), DELETE)),
    ("catalogue", page(None, (CATALOGUE,), DELETE)),
    ("catalogue-json", page(None, (CATALOGUE,), "{")),
    ("catalogue-version", page(CATALOGUE, ("specVersion",), "1.0")),
    ("entry", page(CATALOGUE, ("entries", 1), DELETE)),
    ("card", page(None, (CARD,), DELETE)),
    ("endpoint", lambda: Bookable(alter=lambda called, *_: 401 if called == "tools/list" else None)),
    ("usp-file", page(None, (FILE,), DELETE)),
    ("usp-file", page(None, (FILE,), "[]")),
    ("usp-file", page(None, (FILE,), "{")),
    ("usp-file", page(FILE, ("usp", "version"), "2026-08-14")),
    ("usp-file", page(FILE, ("usp", "services", "dev.usp-protocol.services", 0, "endpoint"), SITE + "other")),
    ("usp-file", page(FILE, ("usp", "services", "dev.usp-protocol.services", 0, "transport"), "rest")),
    ("usp-file", page(FILE, ("usp", "capabilities"), {})),
    ("usp-file", page(FILE, ("usp", "business", "timezone"), "+01:00")),
    ("usp-file", page(FILE, ("authorization",), DELETE)),
    ("usp-file", page(FILE, POLICY, ["platform_key_pop"])),
    ("usp-file", served(cache="no-store")),
    ("usp-file", served(cache="public, max-age=30")),
    ("usp-file", served(kind="text/plain")),
    ("booking-tools", faulty(CANCEL)),
    ("booking-tools", answer("booking tools", (4, "inputSchema", "required"), ["service_id", "customer_number"])),
    ("booking-marked", faulty("all-reading")),
    ("booking-marked", answer("booking tools", (5, "annotations"), {})),
    ("booking-marked", answer("booking tools", (6, "annotations"), {"destructiveHint": False})),
    ("test-service", rule(("id",), "s9")),
    ("test-service", rule(("policies", "payment_timing"), "at_booking")),
    ("test-service", rule(("channel", "type"), "at_buyer_location")),
    ("test-service", rule(("policies", "cancellation"), {"allowed": False})),
    ("test-times", lambda: Few()),
    ("test-times", lambda: Few("2027-01-05T09:00")),
    ("test-times", lambda: Few("2027-01-05T09:00", "2027-01-05T09:45")),
    ("test-times", lambda: Few("2027-01-05T09:00", "2027-02-02T09:00")),
    ("test-times", answer("usp_availability_query", ("business_timezone",), "+01:00")),
    ("booking", answer(CREATE, BOOKING, DELETE)),
    ("booking", answer(CREATE, ("usp",), DELETE)),
    ("booking", answer(CREATE, (*BOOKING, "service_name"), DELETE)),
    ("booking", answer(CREATE, (*BOOKING, "service_id"), "s2")),
    ("booking", answer(CREATE, (*BOOKING, "slot"), {})),
    ("booking", answer(CREATE, (*BOOKING, "buyer"), {})),
    ("booking", answer(CREATE, (*BOOKING, "party_size"), 2)),
    ("booking", answer(CREATE, (*BOOKING, "status"), "requires_action")),
    ("booking", answer(CREATE, (*BOOKING, "confirmation_mode"), "auto")),
    ("booking", answer(CREATE, (*BOOKING, "expires_at"), DELETE)),
    ("booking", answer(CREATE, (*BOOKING, "payment"), {"status": "pending"})),
    ("booking", rule(("policies", "confirmation_mode"), "auto")),
    ("booking", answer(CREATE, (*BOOKING, "created_at"), "today")),
    ("credential", answer(CREATE, CREDENTIAL, DELETE)),
    ("credential", answer(CREATE, (*CREDENTIAL, "cnf"), DELETE)),
    ("credential", answer(CREATE, (*CREDENTIAL, "cnf"), {"jkt": "x"})),
    ("credential", answer(CREATE, (*CREDENTIAL, "expires_at"), "2027-01-01T00:00:00Z")),
    ("credential", answer(CREATE, (*CREDENTIAL, "scope"), "all")),
    ("credential", lambda: Bookable(alter=lambda called, _, found: found["booking"].update(secret=found["booking_scoped_credential"]["value"]) if called == CREATE else None)),
    ("time-kept", faulty("not-kept")),
    ("time-kept", lambda: Stepped("offers-overlap")),
    ("double-booking", lambda: Stepped("books-overlap")),
    ("double-booking", faulty("double")),
    ("simultaneous", faulty("no-lock")),
    ("repeat", faulty("forgets")),
    ("repeat", faulty("any-order")),
    ("repeat", faulty("any-agent")),
    ("repeat", faulty("loses-credential")),
    ("repeat", faulty("forgets-cancelling")),
    ("same-answer", faulty("tells-customers")),
    ("look-up", answer(GET, (*BOOKING, "status"), "confirmed")),
    ("look-up", answer(GET, BOOKING, {})),
    ("proof-missing", faulty("no-proof")),
    ("proof-missing", faulty("bearer")),
    *[("proof-checked", faulty(f"any-{what}")) for what in ("typ", "alg", "curve", "signature", "website", "tool", "arguments", "credential", "time", "claim")],
    ("proof-checked", faulty("private-key")),
    ("proof-checked", faulty("soft")),
    ("proof-once", faulty("any-number")),
    ("proof-key", faulty("any-key")),
    ("one-booking", faulty("any-booking")),
    ("one-booking", faulty("tells-bookings")),
    ("one-booking", faulty("no-credential")),
    ("one-profile", faulty("any-profile")),
    ("cancel", answer(CANCEL, (*BOOKING, "status"), "pending")),
    ("cancel", answer(CANCEL, (*BOOKING, "cancellation"), DELETE)),
    ("cancel", faulty("still-booked")),
    ("cancel", faulty("twice")),
    ("cancel", faulty("other-code")),
    ("time-freed", faulty("not-freed")),
    ("approval", faulty(mode="auto")),
    ("booked-price", answer(CREATE, (*BOOKING, "payment"), DELETE)),
    ("booked-price", answer(CREATE, (*BOOKING, "payment", "amount"), DELETE)),
    ("booked-price", answer(CREATE, (*BOOKING, "payment", "amount"), 4500)),
    ("booked-price", answer(CREATE, (*BOOKING, "payment", "currency"), "CHF")),
    ("booked-price", answer("usp_availability_query", ("slots", 0, "pricing"), {"amount": 2500, "currency": "EUR"})),
    ("booking-url", answer(CREATE, (*BOOKING, "booking_url"), SITE + "b?key=1")),
]
# Faults that show in more than one place.
ALSO = {
    "double": {"simultaneous", "time-freed"},
    "books-overlap": {"time-freed"},
    "no-lock": {"repeat"},
    "still-booked": {"time-freed"},
    "soft": {"repeat", "proof-missing", "proof-once", "proof-key", "one-booking", "one-profile"},
}


class Quick(unittest.TestCase):
    """Replaces the signatures, because they take most of the time of these tests."""

    def setUp(self):
        public = lambda seed: hashlib.sha256(seed).digest()
        sign = lambda seed, message: hashlib.sha512(public(seed) + message).digest()
        verify = lambda key, message, signature: signature == hashlib.sha512(key + message).digest()
        patch = mock.patch.multiple(ed25519, public=public, sign=sign, verify=verify)
        patch.start()
        self.addCleanup(patch.stop)


class Real(unittest.TestCase):
    def test_the_digest_of_a_test_case_of_usp(self):
        # tests/vectors/pop/001-jcs-nested-buyer.json at commit c941ac7 of the USP repository
        asked = {
            "service_id": "svc_haircut_001",
            "slot_id": "slot_20260315_0900",
            "buyer": {"first_name": "Alice", "last_name": "Williams", "email": "alice@example.com"},
            "party_size": 1,
            "_meta": {
                "usp": {
                    "profile": "https://agent.example/p.json",
                    "idempotency_key": "550e8400-e29b-41d4-a716-446655440000",
                }
            },
        }
        self.assertEqual(level_2.digest(level_2.canonical(asked)), "WDxSfP48R8em4k8OttUIlHoeshJAf_vLZhf4h3TROCo")

    def test_with_real_signatures(self):
        self.assertEqual(checked(Bookable()).findings, [])
        self.assertEqual(names(checked(Bookable("any-signature")).findings), {"proof-checked"})


class Requirements(Quick):
    def test_example_passes(self):
        salon = Bookable()
        one = checked(salon)
        self.assertEqual((one.findings, one.booked), ([], {}))
        self.assertEqual({item["status"] for item in salon.bookings.values()}, {"canceled"})
        self.assertEqual(len(salon.bookings), 2)
        self.assertLess(len(salon.asked), 60)

    def test_each_fault_is_found(self):
        for number, (requirement, make) in enumerate(FAILING):
            with self.subTest(requirement, number=number):
                self.assertIn(requirement, names(checked(make()).findings))

    def test_each_fault_is_found_alone(self):
        for requirement, make in FAILING:
            salon = make()
            for fault in salon.faults - {CANCEL}:
                with self.subTest(fault):
                    self.assertEqual(names(checked(salon).findings), {requirement} | ALSO.get(fault, set()))

    def test_every_requirement_has_a_failing_example(self):
        self.assertEqual({requirement for requirement, _ in FAILING}, {*level_2.ERRORS, *level_2.WARNINGS})

    def test_nothing_stays_booked(self):
        for number, (requirement, make) in enumerate(FAILING):
            salon = make()
            one = checked(salon)
            left = {key for key, item in salon.bookings.items() if item["status"] != "canceled"}
            with self.subTest(requirement, number=number):
                if requirement not in ("booking", "credential", "cancel", "endpoint"):
                    self.assertEqual(left, set(one.booked))


class Variants(Quick):
    """Other ways to do the same must pass too."""

    def test_a_provider_that_wants_a_nonce(self):
        one = checked(Bookable("nonce"))
        self.assertEqual((one.findings, one.booked), ([], {}))

    def test_two_free_times_in_different_weeks(self):
        for starts in (("2027-01-05T09:00", "2027-01-12T09:00"), ("2027-01-05T09:00", "2027-01-26T09:00"), ("2027-01-12T09:00", "2027-01-12T09:45", "2027-01-19T09:00")):
            with self.subTest(starts):
                salon = Few(*starts)
                self.assertEqual(checked(salon).findings, [])
                self.assertEqual({item["slot"]["start"][:16] for item in salon.bookings.values()}, {starts[0], starts[-1]})

    def test_overlapping_times(self):
        salon = Stepped()
        one = checked(salon)
        self.assertEqual((one.findings, one.booked), ([], {}))
        self.assertTrue(one.clashing)
        self.assertEqual(len(salon.bookings), 2)

    def test_times_that_do_not_clash(self):
        def slot(start, end, *who):
            at = lambda clock: f"2027-01-05T{clock}:00+01:00"
            return {"start": at(start), "end": at(end), "resources": [{"type": kind, "id": name} for kind, name in who]}

        anna, room = ("staff", "1"), ("room", "1")
        booked = slot("10:00", "10:45", anna, room)
        for expected, other in (
            (True, slot("10:15", "11:00", anna)),
            (True, slot("09:30", "10:15", anna)),
            (False, slot("10:45", "11:30", anna)),
            (False, slot("09:15", "10:00", anna)),
            (False, slot("10:15", "11:00", ("staff", "2"), room)),
            (False, slot("10:15", "11:00")),
        ):
            with self.subTest(other=other):
                self.assertIs(level_2.clash(booked, other), expected)

    def test_prices_that_do_not_have_to_be_compared(self):
        booking = lambda **payment: {"payment": {"status": "not_required", "timing": "at_service", **payment}}
        euros = lambda model, *amount: {"pricing": {"model": model, "currency": "EUR", **dict(zip(["amount"], amount))}}
        for case, made, slot, service in (
            ("free", {}, {}, euros("free")),
            ("not known", booking(), {}, euros("variable")),
            ("only a starting price", booking(), {}, euros("variable", 3000)),
            ("tax apart", booking(amount=2689, tax_amount=511, currency="EUR"), {}, euros("fixed", 3200)),
            ("as text", booking(amount="3200", currency="EUR"), {}, euros("fixed", 3200)),
            ("three quarters of an hour", booking(amount=4500, currency="EUR"), {}, euros("hourly", 6000)),
        ):
            with self.subTest(case):
                self.assertEqual(list(level_2.price_problems(made, slot, service)), [])

    def test_the_price_of_a_time_counts_more_than_that_of_the_service(self):
        slot, service = {"pricing": {"amount": 2500, "currency": "EUR"}}, {"pricing": {"model": "variable", "currency": "EUR"}}
        for amount, problems in ((2500, 0), (3200, 1), (None, 1)):
            with self.subTest(amount=amount):
                found = level_2.price_problems({"payment": {"amount": amount, "currency": "EUR"}}, slot, service)
                self.assertEqual(len(list(found)), problems)

    def test_notice_for_cancelling(self):
        salon = Bookable()
        salon.services[0]["policies"]["cancellation"]["no_cancellation_after"] = "P10D"
        self.assertEqual(checked(salon).findings, [])
        first = min(item["slot"]["start"] for item in salon.bookings.values())
        self.assertGreater(first, "2027-01-11")

    def test_other_servers_in_the_catalogue(self):
        salon = Bookable()
        entries = salon.pages[CATALOGUE]["entries"]
        entries.insert(1, {**entries[1], "url": SITE + "other-card"})
        self.assertEqual(checked(salon).findings, [])

    def test_nothing_is_booked_where_the_website_does_not_say_so(self):
        salon = page(FILE, ("usp", "services", "dev.usp-protocol.services", 0, "endpoint"), SITE + "other")()
        self.assertEqual((names(checked(salon).findings), salon.bookings, salon.asked), ({"usp-file"}, {}, []))


class Stopping(Quick):
    def test_strange_answers_do_not_stop_the_check(self):
        for value in (None, 7, "x", [], [[]], {}, {"a": []}, True, "\ud800"):
            for tool in level_2.TOOLS:
                checked(Bookable(alter=lambda called, *_: {"result": value} if called == tool else None))
                for key in ("booking", "booking_scoped_credential", "messages", "usp"):
                    checked(Bookable(alter=lambda called, _, found: found.update({key: value}) if called == tool else None))
            for path in (("id",), ("slot",), ("buyer",), ("expires_at",)):
                checked(answer(CREATE, (*BOOKING, *path), value)())
            for path in (("value",), ("expires_at",), ("cnf",)):
                checked(answer(CREATE, (*CREDENTIAL, *path), value)())
            for path in ((), ("usp",), ("authorization",), ("usp", "services"), POLICY):
                checked(page(None if not path else FILE, path or (FILE,), value)())

    def test_a_broken_connection_leaves_nothing_booked(self):
        class Breaking(Bookable):
            def usp_bookings_get(self, arguments):
                raise check.Unreadable("connection closed")

        salon = Breaking()
        one = checked(salon)
        self.assertEqual((names(one.findings), one.booked), ({"endpoint"}, {}))
        self.assertEqual({item["status"] for item in salon.bookings.values()}, {"canceled"})

    def test_after_the_time_is_over_it_only_cancels(self):
        class Slow(Bookable):
            def usp_bookings_get(self, arguments):
                one.started -= level_2.SECONDS
                return super().usp_bookings_get(arguments)

        salon = Slow("any-time")
        one = level_2.Check(SITE, salon, "s1", NOW)
        one.run()
        self.assertIn("seconds are over", one.findings[-1][2])
        self.assertEqual({item["status"] for item in salon.bookings.values()}, {"canceled"})

    def test_after_the_last_question_it_only_cancels(self):
        class Limited(Bookable):
            questions = 30

            def ask(self, *question):
                if len(self.asked) >= self.questions:
                    raise check.Unreadable("the limit")
                return super().ask(*question)

        salon = Limited()
        one = checked(salon)
        self.assertEqual((names(one.findings), one.booked), ({"endpoint"}, {}))
        self.assertEqual({item["status"] for item in salon.bookings.values()}, {"canceled"})

    def test_what_is_left_is_known(self):
        one = checked(answer(CREATE, CREDENTIAL, DELETE)())
        self.assertEqual(len(one.booked), 2)
        one = checked(answer(CANCEL, (*BOOKING, "status"), "pending")())
        self.assertEqual(len(one.booked), 2)

    def test_the_file_is_read_without_redirects(self):
        for url in ("http://salon.example/", "https://127.0.0.1/", "https://localhost/"):
            with self.assertRaises(check.Unreadable):
                level_2.Web().look(url)
        self.assertNotIn("HTTPRedirectHandler", {type(handler).__name__ for handler in level_2.Web().asking.handlers})


if __name__ == "__main__":
    unittest.main()
