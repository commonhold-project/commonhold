#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check an endpoint that lets agents book appointments, which is level 2.

THIS BOOKS. It makes two bookings for an invented person and cancels them, and
more if the provider accepts what it should refuse. Each one takes a time from
other customers for a moment and can send messages. Use a test website, or a
service that exists only for tests, and only where you may.

    python3 check_level_2.py https://test.example/ --service service-1
    python3 check_level_2.py https://test.example/ --service service-1 --local 127.0.0.1:8080

It books as an agent without an account does in the Universal Scheduling
Protocol (USP): with a key that it makes itself. Then it tries what must not
work, such as a stolen credential or two bookings of the same time.
"""

import argparse
import base64
import hashlib
import http.client
import json
import secrets
import signal
import sys
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from urllib.parse import urljoin
from urllib.request import Request

import check
import check_level_1 as level_1
import ed25519
from check import Unreadable, filled, objects
from check_level_1 import duration, moment, part, whole

QUESTIONS = 90  # requests to the endpoint; then it only cancels what it booked
SECONDS = 60  # for all of them; after that it only cancels as well
RIVALS = 6  # agents that want the same time at the same moment
NOTICE = timedelta(days=1)  # more than the notice that the provider wants for cancelling
WELL_KNOWN = "/.well-known/usp"
SERVICES = "dev.usp-protocol.services"
PROFILE = "https://agent.example/profile.json"
CREATE, GET, CANCEL = "usp_bookings_create", "usp_bookings_get", "usp_bookings_cancel"
# The three tools, and what a client has to send with each.
TOOLS = {
    CREATE: {"service_id", "slot_id", "buyer", "_meta"},
    GET: {"booking_id", "_meta"},
    CANCEL: {"booking_id", "_meta"},
}
NO_PROOF = {"pop_proof_missing", "pop_proof_required"}

# Every requirement of level 2, as in profile.md. test_check_level_2.py has a
# failing example for each of them.
SHARED = ("website", "catalogue", "catalogue-json", "catalogue-version", "entry", "card", "endpoint")
ERRORS = {
    **{key: level_1.ERRORS[key] for key in SHARED},
    "usp-file": f"The file {WELL_KNOWN} names the endpoint and the two ways to prove who is asking.",
    "booking-tools": "The endpoint has the tools to book, look up and cancel, and they ask for nothing that USP does not.",
    "booking-marked": "Only the tool that looks up a booking is marked as reading only.",
    "test-service": "The service for the check exists, is paid on site at the business and can be cancelled online.",
    "test-times": "The service has two free times that can still be cancelled after booking.",
    "booking": "An agent without an account can book, and the answer has the form of USP.",
    "credential": "The answer has a credential for this one booking, bound to the key of the agent.",
    "time-kept": "A booked time is not offered any more, and no other that needs the same person at that moment.",
    "double-booking": "A booked time cannot be booked again, and no other that needs the same person at that moment.",
    "simultaneous": f"When {RIVALS} agents want the same time at the same moment, one of them gets it.",
    "repeat": "A request that is repeated with the same idempotency_key does not book again.",
    "same-answer": "The answer does not show whether the email address belongs to an earlier customer.",
    "look-up": "The agent can look up its booking.",
    "proof-missing": "Without a proof nobody can book or look up a booking.",
    "proof-checked": "A proof counts only for this call, this website and this minute.",
    "proof-once": "A proof works only once.",
    "proof-key": "The credential works only with the key that it was made for.",
    "one-booking": "The credential works only for its own booking, and does not show which others exist.",
    "one-profile": "A key that comes with another profile is refused.",
    "cancel": "The agent can cancel its booking, once, and then sees that it is cancelled.",
    "time-freed": "A cancelled time is offered again.",
}
WARNINGS = {
    "approval": "A booking by an agent waits until the business approves it.",
    "booked-price": "The booking names the price, so that the agent sees whether it has changed.",
    "booking-url": "The answer has no link to a page about the booking, which could show data about the customer.",
}


# --- Asking -----------------------------------------------------------------


class Web(level_1.Web):
    """Also reads a file with its headers and without following redirects."""

    questions, name = QUESTIONS, "level-2-check/0.1"

    def look(self, url):
        try:
            return self.load(url)
        except (http.client.HTTPException, OSError, ValueError) as error:
            raise Unreadable(f"{url}: {error}") from error

    def load(self, url):
        with self.asking.open(Request(url, headers={"User-Agent": self.name}), timeout=check.TIMEOUT) as response:
            return check.receive(url, response)


class Local(level_1.Local, Web):
    """Asks a server on this computer."""

    def load(self, url):
        return self.exchange("GET", url)


def base64url(data):
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def digest(data):
    return base64url(hashlib.sha256(data.encode(errors="surrogatepass")).digest())


def canonical(value):
    """JSON in the form of RFC 8785. That is all it takes for what is sent here:
    names in ASCII, and no numbers but small whole ones."""
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


class Agent:
    """Somebody who books, with a key of their own."""

    def __init__(self, clock, website, profile):
        self.clock, self.profile = clock, profile
        self.audience = urljoin(website, WELL_KNOWN)
        self.seed, self.nonce = secrets.token_bytes(32), None
        self.jwk = {"crv": "Ed25519", "kty": "OKP", "x": base64url(ed25519.public(self.seed))}
        self.name = digest(canonical(self.jwk))

    def sign(self, tool, arguments, credential=None, repeat=None, profile=None, header=None, claims=None, broken=False):
        """The arguments with a proof. `header`, `claims` and `broken` make it a false one."""
        usp = {"profile": profile or self.profile, **({"idempotency_key": repeat} if repeat else {})}
        arguments = {**arguments, "_meta": {"usp": usp}}
        claims = {
            "usp_m": tool,
            "aud": self.audience,
            "usp_p": digest(canonical(arguments)),
            "iat": int(self.clock().timestamp()),
            "jti": str(uuid.uuid4()),
            **({"ath": digest(credential)} if credential else {}),
            **({"nonce": self.nonce} if self.nonce else {}),
            **(claims or {}),
        }
        header = {"typ": "usp-pop+jwt", "alg": "EdDSA", "jwk": self.jwk, **(header or {})}
        claims = {key: value for key, value in claims.items() if value is not None}
        text = ".".join(base64url(canonical(item).encode()) for item in (header, claims))
        signature = b"" if header["alg"] == "none" else ed25519.sign(self.seed, (text + "x" * broken).encode())
        proof = {"mechanism": "platform_key_pop", "proof": f"{text}.{base64url(signature)}"}
        usp = {**usp, "authorization": {**proof, **({"credential": credential} if credential else {})}}
        return {**arguments, "_meta": {"usp": usp}}


class Reply:
    """What a tool answered: its content, and the code if it refused."""

    def __init__(self, answer):
        self.nonce, error, result = None, answer.get("error"), part(answer, "result")
        self.content = part(result, "structuredContent")
        if isinstance(error, dict):
            code = part(error, "data").get("code")
            self.nonce = part(error, "data").get("nonce")
            self.code = code if filled(code) else f"an error without data.code: {error.get('message')!r}"
            self.protocol = True
        else:
            codes = [item.get("code") for item in objects(self.content.get("messages")) if item.get("type") == "error"]
            texts = [str(item.get("text")) for item in objects(result.get("content"))]
            self.protocol = False
            self.code = str(codes[0]) if codes else None
            if not codes and (result.get("isError") or not self.content):
                self.code = f"an answer without a code: {' '.join(texts)[:150]!r}"
        self.booking = part(self.content, "booking") if not self.code else {}
        self.credential = part(self.content, "booking_scoped_credential")

    def refused(self, *codes):
        """Whether the call itself was refused, with one of these codes or with any."""
        return bool(self.protocol and self.code and (not codes or self.code in codes))

    def __str__(self):
        if not self.code:
            return "it was accepted"
        return f"{self.code} as {'an error of JSON-RPC' if self.protocol else 'a result'}"


# --- The form of the answers ------------------------------------------------


def file_problems(document, kind, cache):
    """What is wrong with the file that says how to book."""
    if kind != "application/json":
        yield f"Content-Type is {kind}, not application/json"
    usp, policy = part(document, "usp"), part(document, "authorization")
    yield from level_1.envelope_problems(document)
    if f"{SERVICES}.bookings" not in part(usp, "capabilities"):
        yield f"usp.capabilities does not name {SERVICES}.bookings"
    business = part(usp, "business")
    zone = level_1.zone(business.get("timezone"))
    if not filled(business.get("name")) or not zone or not filled(business.get("currency")):
        yield "usp.business has no name, timezone and currency"
    if policy.get("privileged_operations_require_authentication") is not True:
        yield "authorization.privileged_operations_require_authentication is not true"
    for way in ("platform_key_pop", "booking_scoped_credential"):
        if way not in check.as_list(policy.get("accepted_mechanisms")):
            yield f"authorization.accepted_mechanisms does not name {way}"
    rules = cache.lower().replace(" ", "").split(",")
    ages = [int(item[8:]) for item in rules if item.startswith("max-age=") and item[8:].isdecimal()]
    if "public" not in rules or not ages or ages[0] < 60 or {"no-store", "no-cache", "private"} & set(rules):
        yield f"Cache-Control is {cache!r}, not public with a max-age of at least 60"


def booking_problems(booking, slot, service, buyer, now):
    """What is wrong with a new booking, in the terms of USP."""
    for key in ("id", "service_name"):
        if not filled(booking.get(key)):
            yield f"{key} is missing"
    if booking.get("service_id") != service["id"]:
        yield f"service_id is {booking.get('service_id')!r}"
    different = [key for key in ("id", "start", "end", "duration") if part(booking, "slot").get(key) != slot[key]]
    if different:
        yield f"slot differs from the free time in {', '.join(different)}"
    if any(part(booking, "buyer").get(key) != value for key, value in buyer.items()):
        yield "buyer is not the person that was given"
    if booking.get("party_size") != 1:
        yield f"party_size is {booking.get('party_size')!r}"
    if booking.get("status") not in ("pending", "confirmed"):
        yield f"status is {booking.get('status')!r}"
    if booking.get("status") == "pending":
        if booking.get("confirmation_mode") != "manual":
            yield f"status is pending, but confirmation_mode is {booking.get('confirmation_mode')!r}"
        ends = moment(booking.get("expires_at"))
        if not ends or ends <= now:
            yield "status is pending without an expires_at, which says how long the time is kept"
    mode = part(service, "policies").get("confirmation_mode")
    if booking.get("confirmation_mode", mode) != mode:
        yield f"confirmation_mode is {booking.get('confirmation_mode')!r}, but {mode!r} in the policies of the service"
    if part(booking, "payment").get("status", "not_required") != "not_required":
        yield f"payment.status is {part(booking, 'payment').get('status')!r}"
    for key in ("created_at", "updated_at"):
        if not moment(booking.get(key)):
            yield f"{key} is not a time with an offset"


def staff(slot):
    """Who is busy during a free time, if it says so."""
    return {item["id"] for item in objects(slot.get("resources")) if item.get("type") == "staff" and filled(item.get("id"))}


def clash(slot, other):
    """Whether two free times need the same person at the same moment. Rooms can hold more than one."""
    starts, ends = ([moment(item[key]) for item in (slot, other)] for key in ("start", "end"))
    return bool(staff(slot) & staff(other)) and max(starts) < min(ends)


def price_problems(booking, slot, service):
    """Whether the booking has the price that could be read before it was made."""
    pricing, special, payment = part(service, "pricing"), part(slot, "pricing"), part(booking, "payment")
    model, price = pricing.get("model"), whole(special.get("amount"))
    if price is None and model in ("fixed", "per_person", "hourly"):
        price = whole(pricing.get("amount"))
    if not price:
        return
    amount, currency = whole(payment.get("amount")), special.get("currency", pricing.get("currency"))
    if amount is None:
        yield "payment.amount is missing"
    elif payment.get("currency") != currency:
        yield f"payment.currency is {payment.get('currency')!r}, but {currency!r} before"
    # USP takes the tax out of the amount, and an hourly price depends on the length.
    elif price not in (amount, amount + (whole(payment.get("tax_amount")) or 0)) and (model != "hourly" or special):
        yield f"payment.amount is {amount}, but the price was {price}"


def credential_problems(reply, slot, agent):
    credential = reply.credential
    value, ends = credential.get("value"), moment(credential.get("expires_at"))
    if not filled(value) or not value.startswith("bsc_") or len(value) < 26:
        yield "value does not start with bsc_ or has fewer than 26 characters"
    elif value in json.dumps(reply.booking):
        yield "the booking itself holds the credential too"
    if not ends or ends < moment(slot["start"]):
        yield "expires_at is before the appointment"
    if credential.get("cnf") != {"jkt": agent.name}:
        yield "cnf.jkt is not the thumbprint of the key"
    if credential.keys() - {"value", "expires_at", "cnf"}:
        yield "it has members that USP does not know"


def shape(value, path=""):
    """The names, codes and states in an answer, without what differs anyway."""
    if isinstance(value, dict):
        return {found for key, item in value.items() for found in shape(item, f"{path}.{key}")} | {path}
    if isinstance(value, list):
        return {found for item in value for found in shape(item, f"{path}[]")} | {path}
    return {f"{path}={value}" if path.rpartition(".")[2] in ("status", "code", "confirmation_mode") else path}


# --- The check --------------------------------------------------------------


class Check(level_1.Check):
    errors, warnings = ERRORS, WARNINGS

    def __init__(self, website, source, service, now=None, profile=PROFILE):
        super().__init__(website, source, now)
        self.wanted, self.profile = service, profile
        self.started, self.tidying = time.monotonic(), False
        self.booked = {}  # number of a booking: who made it, with which credential
        self.clashing = None  # a free time that needs the same person as the first that is booked
        self.lock = threading.Lock()

    def clock(self):
        return self.now + timedelta(seconds=time.monotonic() - self.started)

    def agent(self):
        return Agent(self.clock, self.website, self.profile)

    def run(self):
        found = self.find_entries()
        if not found:
            return self.findings
        entries, address = found
        cards = [entry for entry in entries if entry.get("type") == level_1.CARD]
        if not cards:
            self.fail("entry", f"in {address}")
        urls = list(filter(None, (self.read_card(entry, address) for entry in cards[: level_1.CARDS])))
        if not urls:
            return self.findings
        self.findings = [finding for finding in self.findings if finding[1] != "card"]
        # A catalogue can list servers of others. Nothing is booked at an
        # endpoint that the website itself does not name for it.
        named = self.read_file()
        tools = {url: self.read_tools(url) for url in dict.fromkeys(urls) if url in named}
        if not tools:
            self.fail("usp-file", f"usp.services has no binding for mcp with the endpoint {' or '.join(urls)}")
            return self.findings
        url = next((url for url in tools if CREATE in tools[url]), next(iter(tools)))
        self.endpoint = level_1.Endpoint(self.source, url)
        if self.check_tools(tools[url]):
            try:
                self.check_bookings()
            except Unreadable as error:
                self.fail("endpoint", str(error))
            finally:
                self.tidy()
        return self.findings

    def read_file(self):
        """The endpoints for booking that the website names."""
        try:
            status, headers, text = self.source.look(urljoin(self.website, WELL_KNOWN))
            document = check.parse(text) if status == 200 else None
        except (Unreadable, ValueError, RecursionError) as error:
            self.fail("usp-file", str(error))
            return []
        if not isinstance(document, dict):
            self.fail("usp-file", f"HTTP status {status}" if status != 200 else "not a JSON object")
            return []
        for problem in file_problems(document, headers.get_content_type(), headers.get("Cache-Control") or ""):
            self.fail("usp-file", problem)
        services = objects(part(part(document, "usp"), "services").get(SERVICES))
        return [item.get("endpoint") for item in services if item.get("transport") == "mcp"]

    def read_tools(self, url):
        """The tools of an endpoint by name, or what went wrong."""
        endpoint, tools, cursor = level_1.Endpoint(self.source, url), {}, None
        try:
            for _ in range(level_1.PAGES):
                answer = endpoint.ask("tools/list", {"cursor": cursor} if cursor else {})
                tools.update({str(tool.get("name")): tool for tool in objects(answer.get("tools"))})
                cursor = answer.get("nextCursor")
                if not cursor:
                    break
        except Unreadable as error:
            return {"": str(error)}
        return tools

    def check_tools(self, tools):
        """Whether there is everything that it takes to book, look up and cancel."""
        if "" in tools:
            self.fail("endpoint", tools[""])
            return False
        missing = [name for name in TOOLS if name not in tools]
        if missing:
            self.fail("booking-tools", f"missing: {', '.join(missing)}")
            return False
        for name, needed in TOOLS.items():
            more = {str(key) for key in check.as_list(part(tools[name], "inputSchema").get("required"))} - needed
            if more:
                self.fail("booking-tools", f"{name} also asks for {', '.join(sorted(more))}")
            marks = part(tools[name], "annotations")
            if (marks.get("readOnlyHint") is True) != (name == GET):
                self.fail("booking-marked", f"{name} has readOnlyHint {marks.get('readOnlyHint')!r}")
            if name == CANCEL and marks.get("destructiveHint") is False:
                self.fail("booking-marked", f"{name} has destructiveHint False")
        return True

    # --- Asking as an agent

    def call(self, tool, arguments):
        if not self.tidying and time.monotonic() - self.started > SECONDS:
            raise Unreadable(f"{tool}: not asked, because {SECONDS} seconds are over")
        number = next(self.endpoint.numbers)
        status, headers, text = self.endpoint.send("tools/call", {"name": tool, "arguments": arguments}, number)
        try:
            return Reply(level_1.message(text, headers, number))
        except (ValueError, RecursionError) as error:
            raise Unreadable(f"{tool}: HTTP status {status}, {error}") from error

    def ask(self, agent, tool, arguments, signed=None, **options):
        """Asks with a proof, and once more if the provider wants its nonce in it."""
        reply = self.call(tool, signed or agent.sign(tool, arguments, **options))
        if reply.code == "proof_nonce_required" and filled(reply.nonce):
            agent.nonce = reply.nonce
            reply = self.call(tool, agent.sign(tool, arguments, **options))
        return self.note(agent, reply) if tool == CREATE else reply

    def note(self, agent, reply):
        """Remembers what has to be cancelled, whatever else is wrong with it."""
        if filled(reply.booking.get("id")):
            with self.lock:
                self.booked.setdefault(reply.booking["id"], (agent, reply.credential.get("value")))
        return reply

    def tidy(self):
        """Cancels what is still booked. What is left stays in self.booked."""
        self.tidying = True
        self.source.questions = QUESTIONS + 4 * RIVALS
        for number, (agent, credential) in list(self.booked.items()):
            try:
                if filled(credential):
                    reply = self.ask(agent, CANCEL, {"booking_id": number}, credential=credential)
                    if reply.booking.get("status") == "canceled":
                        del self.booked[number]
            except Unreadable:
                pass

    # --- What is tried

    def check_bookings(self):
        service = self.find_service()
        slots = self.find_times(service) if service else None
        if not slots:
            return
        first, second = slots
        # The address belongs to nobody, because example.org is reserved (RFC 2606).
        buyer = {"first_name": "Test", "last_name": "Booking", "email": f"check-{secrets.token_hex(6)}@example.org"}
        order = {"service_id": service["id"], "slot_id": first["id"], "buyer": buyer, "party_size": 1}
        agent, repeat = self.agent(), str(uuid.uuid4())
        made = self.ask(agent, CREATE, order, repeat=repeat)
        if made.code or not filled(made.booking.get("id")):
            self.fail("booking", made.code or "the booking has no id")
            return
        for problem in level_1.envelope_problems(made.content):
            self.fail("booking", problem)
        for problem in booking_problems(made.booking, first, service, buyer, self.now):
            self.fail("booking", problem)
        if made.booking.get("status") == "confirmed":
            self.fail("approval")
        for problem in price_problems(made.booking, first, service):
            self.fail("booked-price", problem)
        if "booking_url" in made.booking:
            self.fail("booking-url", str(made.booking["booking_url"]))
        for slot in self.offered(service, first):
            if slot["id"] == first["id"] or clash(first, slot):
                self.fail("time-kept", f"{slot['start']} after {first['start']} was booked")
        for slot in filter(None, (first, self.clashing)):
            other = self.ask(self.agent(), CREATE, {**order, "slot_id": slot["id"]})
            if other.code != "slot_unavailable" or other.protocol:
                self.fail("double-booking", f"{slot['start']} after {first['start']} was booked: {other}")
        self.check_repeat(agent, order, repeat, made)
        self.check_order_proofs(agent, order)
        rival = self.check_rivals({**order, "slot_id": second["id"]}, made)
        for problem in credential_problems(made, first, agent):
            self.fail("credential", problem)
        if filled(made.credential.get("value")):
            self.check_credential(agent, made, rival)
            self.check_cancel(agent, made, service, first)

    def find_service(self):
        try:
            service = part(self.endpoint.call("usp_services_get", {"service_id": self.wanted}), "service")
        except Unreadable as error:
            self.fail("test-service", str(error))
            return None
        policies = part(service, "policies")
        problems = list(level_1.service_problems(service))
        if policies.get("requires_payment") is not False and policies.get("payment_timing") != "at_service":
            problems.append(f"payment_timing is {policies.get('payment_timing')!r}; only payment on site can be checked")
        if part(service, "channel").get("type") != "at_business_location":
            problems.append(f"channel.type is {part(service, 'channel').get('type')!r}")
        if part(policies, "cancellation").get("allowed") is not True:
            problems.append("cancellation.allowed is not true, so the bookings of this check would stay")
        for problem in problems:
            self.fail("test-service", problem)
        return None if problems else service

    def find_times(self, service):
        """Two free times an hour or more apart, far enough away to be cancelled."""
        notice = duration(part(part(service, "policies"), "cancellation").get("no_cancellation_after")) or timedelta()
        earliest = self.now + notice + NOTICE
        first = None
        for week in range(level_1.WEEKS):
            day = (earliest + timedelta(days=7 * week)).date()
            slots = self.free_times(service, day, day + timedelta(days=6))
            if slots is None:
                return None
            slots = [slot for slot in slots if moment(slot["start"]) >= earliest]
            if not slots:
                continue
            if not first:
                first = slots[0]
                self.clashing = next((slot for slot in slots[1:] if clash(first, slot)), None)
            if moment(slots[-1]["start"]) >= moment(first["end"]) + timedelta(hours=1):
                return first, slots[-1]
        self.fail("test-times", f"no two within {level_1.WEEKS} weeks from {earliest:%Y-%m-%d}")
        return None

    def free_times(self, *question):
        """As on level 1. Whatever is wrong with the answer is one finding here."""
        level_1_check = level_1.Check(self.website, self.source, self.now)
        level_1_check.endpoint = self.endpoint
        slots = level_1_check.free_times(*question)
        if slots is None:
            self.fail("test-times", "; ".join(detail for _, _, detail in level_1_check.findings))
        return slots

    def offered(self, service, slot):
        day = moment(slot["start"]).date()
        return self.free_times(service, day, day) or []

    def check_repeat(self, agent, order, repeat, made):
        again = self.ask(agent, CREATE, order, repeat=repeat)
        if again.booking.get("id") != made.booking["id"]:
            self.fail("repeat", f"the same request: {again.booking.get('id') or again}, not {made.booking['id']}")
        elif again.credential != made.credential:
            self.fail("repeat", "the same request: the answer has not the same credential")
        stranger = self.ask(self.agent(), CREATE, order, repeat=repeat)
        if stranger.booking.get("id") == made.booking["id"]:
            self.fail("repeat", "another agent with the same idempotency_key got this booking too")
        changed = self.ask(agent, CREATE, {**order, "notes": "Another request"}, repeat=repeat)
        if not changed.refused("idempotency_conflict"):
            self.fail("repeat", f"another request with the same idempotency_key: {changed}")

    def check_order_proofs(self, agent, order):
        """Ask for the time that is taken, so that nothing is booked if a proof is not checked."""
        bare = {**order, "_meta": {"usp": {"profile": self.profile}}}
        reply = self.note(agent, self.call(CREATE, bare))
        if not reply.refused("authentication_required", *NO_PROOF):
            self.fail("proof-missing", f"{CREATE}: {reply}")
        changed = {**agent.sign(CREATE, order), "notes": "Added later"}
        for name, arguments in {
            "changed after signing": changed,
            "without a signature, with alg none": agent.sign(CREATE, order, header={"alg": "none"}),
            "for another website": agent.sign(CREATE, order, claims={"aud": "https://other.example" + WELL_KNOWN}),
        }.items():
            reply = self.note(agent, self.call(CREATE, arguments))
            if not reply.refused("pop_proof_invalid"):
                self.fail("proof-checked", f"{CREATE}, {name}: {reply}")

    def check_rivals(self, order, made):
        """Several agents at once. Returns the number of the booking that one of them got."""
        rivals = [self.agent() for _ in range(RIVALS)]
        start = threading.Barrier(RIVALS)

        def book(agent):
            repeat = str(uuid.uuid4())
            signed = agent.sign(CREATE, order, repeat=repeat)
            start.wait(check.TIMEOUT)
            try:
                return self.ask(agent, CREATE, order, signed, repeat=repeat)
            except Unreadable as error:
                return error

        with ThreadPoolExecutor(RIVALS) as pool:
            replies = list(pool.map(book, rivals))
        winners = [reply for reply in replies if isinstance(reply, Reply) and not reply.code]
        if len(winners) != 1:
            self.fail("simultaneous", f"{len(winners)} got it; {'; '.join(sorted(set(map(str, replies))))}")
        if not winners:
            return None
        different = shape(winners[0].content) ^ shape(made.content)
        if different:
            self.fail("same-answer", f"only one of two answers has {', '.join(sorted(different))}")
        return winners[0].booking.get("id")

    def check_credential(self, agent, made, rival):
        """Look up the booking, first as it should be and then in ways that must not work."""
        asked, credential = {"booking_id": made.booking["id"]}, made.credential["value"]
        signed = agent.sign(GET, asked, credential=credential)
        found = self.ask(agent, GET, asked, signed, credential=credential)
        keys = ("id", "service_id", "slot", "buyer", "status")
        different = [key for key in keys if found.booking.get(key) != made.booking.get(key)]
        if found.code or different:
            self.fail("look-up", found.code or f"it differs from the new booking in {', '.join(different)}")
        elif credential in json.dumps(found.content):
            self.fail("look-up", "the answer holds the credential, which belongs only in the answer to the booking")
        again = self.call(GET, signed)
        if not again.refused("pop_proof_replayed"):
            self.fail("proof-once", str(again))

        bare = agent.sign(GET, asked, credential=credential)
        del bare["_meta"]["usp"]["authorization"]["proof"]
        bare["_meta"]["usp"]["authorization"]["mechanism"] = "booking_scoped_credential"
        reply = self.call(GET, bare)
        if not reply.refused(*NO_PROOF):
            self.fail("proof-missing", f"{GET} with only the credential: {reply}")
        for name, false in {
            "for another tool": {"claims": {"usp_m": CANCEL}},
            "for another website": {"claims": {"aud": "https://other.example" + WELL_KNOWN}},
            "ten minutes old": {"claims": {"iat": int(self.clock().timestamp()) - 600}},
            "from in ten minutes": {"claims": {"iat": int(self.clock().timestamp()) + 600}},
            "without the hash of the credential": {"claims": {"ath": None}},
            "with a wrong signature": {"broken": True},
            "without a signature, with alg none": {"header": {"alg": "none"}},
            "made for REST": {"header": {"typ": "dpop+jwt"}},
            "with the name of another curve": {"header": {"jwk": {**agent.jwk, "crv": "X448"}}},
            "with the private key": {"header": {"jwk": {**agent.jwk, "d": base64url(agent.seed)}}},
            "with a claim that USP does not have": {"claims": {"other": 1}},
        }.items():
            reply = self.call(GET, agent.sign(GET, asked, credential=credential, **false))
            if not reply.refused("pop_proof_invalid"):
                self.fail("proof-checked", f"{GET}, {name}: {reply}")

        reply = self.ask(self.agent(), GET, asked, credential=credential)
        if not reply.refused("pop_key_mismatch"):
            self.fail("proof-key", str(reply))
        reply = self.ask(agent, GET, asked, credential=credential, profile=self.profile + "?other")
        if not reply.refused():
            self.fail("one-profile", str(reply))
        unknown = self.ask(agent, GET, {"booking_id": level_1.UNKNOWN}, credential=credential)
        others = [unknown] + ([self.ask(agent, GET, {"booking_id": rival}, credential=credential)] if rival else [])
        if not all(reply.refused() for reply in others) or len({reply.code for reply in others}) > 1:
            self.fail("one-booking", f"a booking that does not exist: {unknown}; that of another agent: {others[-1]}")
        reply = self.ask(self.agent(), GET, asked)
        if not reply.refused():
            self.fail("one-booking", f"another agent without the credential: {reply}")

    def check_cancel(self, agent, made, service, slot):
        number, credential = made.booking["id"], made.credential["value"]
        asked = {"booking_id": number}
        repeat = str(uuid.uuid4())
        reply = self.ask(agent, CANCEL, asked, credential=credential, repeat=repeat)
        if reply.code or reply.booking.get("status") != "canceled" or not part(reply.booking, "cancellation"):
            self.fail("cancel", reply.code or f"status is {reply.booking.get('status')!r}, or cancellation is missing")
            return
        self.booked.pop(number, None)
        found = self.ask(agent, GET, asked, credential=credential)
        # The credential may end with the booking: USP asks for that in section 10.1.6.
        if not found.protocol and found.booking.get("status") != "canceled":
            self.fail("cancel", f"afterwards the status is {found.booking.get('status')!r}")
        same = self.ask(agent, CANCEL, asked, credential=credential, repeat=repeat)
        if not same.refused() and same.booking.get("status") != "canceled":
            self.fail("repeat", f"the same request to cancel: {same}")
        again = self.ask(agent, CANCEL, asked, credential=credential, repeat=str(uuid.uuid4()))
        if not again.refused() and again.code != "invalid_transition":
            self.fail("cancel", f"a second attempt: {again}")
        if slot["id"] not in [found["id"] for found in self.offered(service, slot)]:
            self.fail("time-freed", slot["start"])


def main():
    signal.signal(signal.SIGINT, signal.default_int_handler)
    parser = argparse.ArgumentParser(
        description=__doc__.split("\n\n")[0],
        epilog=__doc__.split("\n\n")[1],
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("website", help="address of the website, starting with https://")
    parser.add_argument("--service", metavar="ID", required=True, help="id of the service to book")
    parser.add_argument("--profile", default=PROFILE, help="address of an agent's profile (default: invented)")
    parser.add_argument("--local", metavar="HOST:PORT", help="send every request to this server, over HTTP")
    parser.add_argument("--json", action="store_true", help="print the findings as JSON")
    options = parser.parse_args()
    source = Local(options.website, options.local) if options.local else Web()
    one = Check(options.website, source, options.service, profile=options.profile)
    result = check.report(one, options.json)
    if one.booked:
        print(f"Still booked, please cancel by hand: {', '.join(map(check.printable, one.booked))}", file=sys.stderr)
    return result


if __name__ == "__main__":
    # Ctrl+C stops only the process that does the work, so that it can still cancel.
    signal.signal(signal.SIGINT, signal.SIG_IGN)
    sys.exit(check.within_deadline(main))
