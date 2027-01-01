# Small-provider profile

Version 0.10, draft, 2027-01-01. [Changes](#changes)

This draft says what a small provider publishes on level 0, what it runs on levels 1 and 2, and how each requirement is checked. It is for trying out. Only [one implementation](#implementations) so far comes from outside this project, so any part can still change. The reasons, what was tried and what is open are in the [outline](../README.md#small-provider).

## Who it is for

A provider is a business, freelancer, public body or individual that offers information, services or products and is not on a large commerce platform. An implementation is whatever writes the files and answers the questions for the provider: a plugin, a generator, a website builder, or a person with a text editor.

| Level | The provider has | An agent can | Addresses |
|---|---|---|---|
| 0 · Described | Two files on its website, or one | Read who the provider is, where, when it is open and what it offers | `GAP-COM-01`, `GAP-DISC-02` |
| 1 · Queryable | Level 0 and an endpoint that only reads and needs no login | Ask for services and free appointments | `GAP-COM-01`, in part `GAP-SEM-02` |
| 2 · Transactional | Level 1, three tools for booking and a file that says how an agent proves who it is | Book an appointment that is paid on site, look it up and cancel it | In part `GAP-ID-01`, `GAP-SEM-01` and `GAP-TXN-04` |

Levels 1 and 2 are only for providers that take appointments. Others stay on level 0. Each level is optional: a provider can stop at any of them.

## How to read the requirements

- **Must:** the check reports an error if the requirement is not met.
- **Should:** the check reports a warning. It is a reason to look, not proof of a fault.
- **Name:** what the check prints when the requirement is not met.
- **From:** the specification that asks for it. *Profile* means that the specifications leave it open or optional and this profile asks for it.

A provider meets level 0 when [`check.py`](README.md#checking-them) reports no error and a person has looked at each warning. It meets level 1 when the same is true for [`check_level_1.py`](README.md#checking-level-1) as well, and level 2 when it is also true for [`check_level_2.py`](README.md#checking-level-2). If a check and this text differ, the text counts and the check has a fault; please report it.

All three programs have the option `--local` for a website that is not public yet.

## Specifications

The profile defines no format of its own. It uses these versions and is revised when they change.

| Specification | Version | Used for |
|---|---|---|
| [AI Catalog](https://github.com/Agent-Card/ai-catalog/blob/243d345d5049/specification/ai-catalog.md) | 0.9, release candidate, text of 2026-12-10 | The catalogue |
| [Agentic Resource Discovery](https://github.com/ards-project/ard-spec/blob/26273d71ca20/spec/ard.md) (ARD) | 1.0, 2026-12-17 | How the catalogue is found, and the example queries |
| [schema.org](https://github.com/schemaorg/schemaorg/releases/tag/v30.1) | 30.1, 2026-09-15 | The description |
| [Model Context Protocol](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/streamable-http) (MCP) | 2026-07-28 | The endpoint |
| [MCP Server Card](https://github.com/modelcontextprotocol/ext-server-card/blob/28db12c9b4a3/docs/discovery.md) | Schema v1, beta, text of 2026-11-19 | The address of the endpoint. The card has a [schema](https://github.com/modelcontextprotocol/ext-server-card/blob/28db12c9b4a3/schema.json) |
| [Universal Scheduling Protocol](https://github.com/wix/universal-scheduling-protocol/blob/c941ac740978/specification.md) (USP) | 2026-08-20, draft, text of 2026-11-10 | The questions, the bookings and the form of the answers. The tools have a [schema](https://github.com/wix/universal-scheduling-protocol/blob/c941ac740978/openrpc/usp-mcp.json) |

All were read on 2026-12-30.

## Level 0

### The catalogue

| Name | | Requirement | From |
|---|---|---|---|
| `website` | Must | The website can be read over HTTPS. | Profile |
| `catalogue` | Must | The website leads to a catalogue in at least one of these ways: an HTTP `Link` header or a `<link>` element with the relation `ai-catalog` or `ard`, or a file at `/.well-known/ai-catalog.json` or `/.well-known/ard.json`. | ARD, 5.1 |
| `catalogue-json` | Must | The catalogue is a JSON object in which no name occurs twice. `entries` is a list. | AI Catalog |
| `catalogue-version` | Must | `specVersion` is `"0.9"`. The examples in the Server Card document show another version. | AI Catalog |
| `entry` | Must | At least one entry has the `type` `application/ld+json` and describes the provider. If there are several, the check reports on the one that comes closest. | Profile |
| `entry-identifier` | Must | `identifier` is `urn:air:`, the domain of the website without `www.`, a colon and a name, optionally followed by a colon and a kind: `urn:air:salon.example:business`. | AI Catalog; the form with the domain is recommended there |
| `entry-name` | Must | `displayName` is filled in. | Profile |
| `entry-updated` | Must | `updatedAt` is a time with a time zone and is not in the future. It is the last change to the entry or to what the entry leads to. | Profile |
| `entry-queries` | Must | `representativeQueries` has two to five examples of what a person would ask. | Profile; recommended by ARD, 4.2 |

### The description

| Name | | Requirement | From |
|---|---|---|---|
| `description` | Must | The entry holds the description in `data` or links to it in `url`, not both. The description is JSON-LD with the context `https://schema.org`. | AI Catalog for `data` and `url`; otherwise profile |
| `identifier` | Must | `@id` is an HTTPS address on the domain of the website. | Profile |
| `kind` | Must | `@type` is filled in: `Organization`, `LocalBusiness`, `Person` or a more specific type. The check accepts any type. | Profile |
| `name` | Must | `name` is filled in. | Profile |
| `url` | Must | `url` is on the domain of the website. | Profile |
| `place` | Must | `address` has an `addressLocality` and an `addressCountry`. The street can be left out, because it can be a private home. | Profile |
| `contact` | Must | There is an `email`, a `telephone`, or a `contactPoint` with one of them. | Profile |
| `offer` | Must | `makesOffer` has at least one offer whose `itemOffered` has a `name`. | Profile |
| `price` | Must | A price, where there is one, is a number with a point as decimal sign, as text or as a JSON number: `"38.50"` or `38.5`. `priceCurrency` has three capital letters. Both stand in the offer or in its `priceSpecification`. An offer without a fixed price has no `price`. | Profile |
| `hours` | Must | Hours, where there are any, have `dayOfWeek`, or `validFrom` and `validThrough` for single days, and `opens` and `closes` in the form `HH:MM`. Without `opens` and `closes` they mean closed. They stand in `openingHoursSpecification` for a place and in `hoursAvailable` for a service or a contact. | Profile; the meaning of closed: schema.org |

The terms are those of schema.org. That they have to be there is a requirement of this profile.

### Agreement with the website

The description says nothing that the website does not say. The check reads the home page, up to seven pages that it links to and those that the description links to. It finds prices with a point or a comma and times such as 09:00, 9 am or 9 Uhr. It does not understand the text, so these are warnings.

| Name | | Requirement | From |
|---|---|---|---|
| `name-on-website` | Should | The name is on the website. | Profile |
| `contact-on-website` | Should | The contact details are on the website. | Profile |
| `offer-on-website` | Should | The names of the offers are on the website. | Profile |
| `price-on-website` | Should | The prices are on the website. | Profile |
| `price-missing` | Should | If the website states prices, the description does too. | Profile |
| `hours-on-website` | Should | The hours are on the website. | Profile |

The [example](example/) meets all requirements of level 0.

## Level 1

### The way to the endpoint

`website`, `catalogue`, `catalogue-json` and `catalogue-version` apply as on level 0. `entry-identifier`, `entry-name`, `entry-updated` and `entry-queries` apply to the second entry as well.

| Name | | Requirement | From |
|---|---|---|---|
| `entry` | Must | A second entry leads to the endpoint. Its `type` is `application/mcp-server-card+json`. | MCP Server Card |
| `card` | Must | The entry holds a Server Card in `data` or links to it in `url`. The card has a `version`, a `description` of at most 100 characters, a `name` such as `example.salon/appointments` (the domain backwards, a slash, a name), and `$schema` with the value `https://static.modelcontextprotocol.io/schemas/v1/server-card.schema.json`. In `remotes` it has the endpoint, with the `type` `streamable-http` and an HTTPS address in `url`. | MCP Server Card; the remote is a requirement of the profile |

### The endpoint

It takes POST requests and has to answer three methods: `server/discover`, `tools/list` and `tools/call`. The requests, their headers and the errors are described on five pages of MCP: [overview](https://modelcontextprotocol.io/specification/2026-07-28/basic/index), [transport](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/streamable-http), [versions](https://modelcontextprotocol.io/specification/2026-07-28/basic/versioning), [discovery](https://modelcontextprotocol.io/specification/2026-07-28/server/discover) and [tools](https://modelcontextprotocol.io/specification/2026-07-28/server/tools). A library or plugin for MCP does this part. The check sends correct requests only; it does not test how the endpoint answers wrong ones.

| Name | | Requirement | From |
|---|---|---|---|
| `endpoint` | Must | It answers `server/discover` in the revision 2026-07-28 without a login. The answer has this revision in `supportedVersions` and `tools` in `capabilities`. | MCP; without a login: profile |
| `tools` | Must | It has the four tools in the table below. They need no input beyond what is marked there as needed. | USP |
| `reading-only` | Must | These four tools have the annotation `readOnlyHint` with the value `true`. | Profile |
| `other-tools` | Should | Any other tool has this annotation as well. Booking belongs to level 2. | Profile |
| `origin` | Should | A request with the header `Origin` of another website is refused with the status 403. MCP requires this for invalid origins and does not say which those are. Requests without the header are answered: agents outside a browser send none. | MCP |
| `earlier-clients` | Should | Clients with the revision 2025-11-25 can ask without a login too: the endpoint answers `initialize`, takes the message `notifications/initialized` and then answers `tools/call`. A session is optional. A question without the header `MCP-Protocol-Version` is answered as well: MCP allows to take it for one of an earlier client, and an assistant that was tried took the refusal for a login. This is only needed until the assistants have moved on. | Profile |

### The answers

The tools are those of USP. Each answers in `structuredContent`.

| Tool | Needed input | Other input it must accept | Answer |
|---|---|---|---|
| `usp_services_list` | None | `pagination.cursor`, if it returns one | `services`, `pagination` with `cursor` and `has_more` |
| `usp_services_get` | `service_id` | None | `service` |
| `usp_services_lookup` | `ids` | None | `services`, `messages` |
| `usp_availability_query` | `service_id`, `start_date`, `end_date` | `date_bounds_timezone`; `cursor`, if it returns one | `service_id`, `slots`, `business_timezone`, `applied_date_bounds_timezone`, and `pagination` if there is more than one page |

Four forms of USP are easy to miss:

- The answers carry the version as `"usp": { "version": "2026-08-20" }`. The check looks at it in the list and in the free times.
- Amounts are whole numbers in the smallest unit of the currency: `3850` for the `"38.50"` of level 0.
- Durations have the form `PT45M`.
- `start_date` and `end_date` are days, such as `2027-01-05`, or times with an offset, such as `2027-01-05T08:30:00+02:00`. `date_bounds_timezone` says where a day begins and ends. It does not change a time with an offset. The check asks for days only.

| Name | | Requirement | From |
|---|---|---|---|
| `services` | Must | `usp_services_list` returns at least one service. Each has an `id` of its own, `business_id`, `name`, `type`, `duration`, `pricing`, `channel` and `policies`, and price, payment and duration do not contradict each other. `business_id` can be the domain of the website. | USP, 3.3, 3.7 to 3.9 and 3.11 |
| `service` | Must | `usp_services_get` returns the same service as the list: the fields that `services` names have the same values in both. It can have more fields. | USP, 3.12.3 and 3.13 |
| `lookup` | Must | `usp_services_lookup` returns the services it knows, in any order and each only once, even if it was asked for twice. For each unknown one, `messages` has an entry with the `code` `service_unresolved` and its place in the question as `path`: `$.ids[0]` for the first. | USP, 3.12.4; the message is recommended there |
| `unknown-service` | Must | `usp_services_get` and `usp_availability_query` answer a question about a service that does not exist with an error, either of JSON-RPC or of the tool (`isError`). | USP, 9.4.1, which asks for the first form |
| `free-times` | Must | `usp_availability_query` answers for seven days at a time, the first and the last included. It may refuse more. If there is more than one page, the check follows the cursor. Each free time has an `id` of its own, `service_id`, `state`, and a `start` and an `end` that fit the `duration`. | USP, 4.1 and 4.3.1; seven days: profile |
| `days` | Must | Free times are within the days that were asked for, in the future and in order of their start. The start decides, not the end. | USP, 4.3.1; in the future: profile |
| `time-zone` | Must | The days are read in the time zone in `date_bounds_timezone`, otherwise in the provider's own. The answer names the one that was used in `applied_date_bounds_timezone` and the provider's own in `business_timezone`, both in the form `Europe/Berlin`. [An example](#a-day-in-another-time-zone) is below. | USP, 4.3.1 |
| `free-time-found` | Should | There is a free time within four weeks. Without one the check cannot look at its form. | Profile |
| `price-agrees` | Should | A service with the same name costs the same as in the description of level 0. | Profile |

#### A day in another time zone

A business in Helsinki has a free time on Tuesday, 5 January 2027, at 08:30. In Los Angeles it is then 22:30 on Monday, 4 January. A question for 4 January with `date_bounds_timezone` `America/Los_Angeles` has to return this time, and the same question for 5 January must not. Without `date_bounds_timezone`, it belongs to 5 January, the day in Helsinki.

## Level 2

Level 2 adds booking for one case: an appointment that the customer pays on site, at the business. An agent without an account books it, looks it up and cancels it. Everything of level 1 still applies. The warning `other-tools` then names the tools that book and cancel, which is expected.

This is the newest and least tried part of the profile. Two searches found no assistant that makes the [proofs](#the-proof) that USP asks for.

### The way to the booking tools

`website`, `catalogue`, `catalogue-json`, `catalogue-version`, `entry`, `card` and `endpoint` apply as on level 1.

| Name | | Requirement | From |
|---|---|---|---|
| `usp-file` | Must | The website has a file at `/.well-known/usp`. It is JSON, comes without a redirect, with the `Content-Type` `application/json` and with a `Cache-Control` that is `public` and has a `max-age` of at least 60. Its content is described below. | USP, 8.2.1, 8.2.2 and 10.1.6; the two ways to prove who is asking: profile |
| `booking-tools` | Must | The endpoint has the three tools in the table below. They need no input beyond what is marked there as needed. | USP, 9.2.1; which tools: profile |
| `booking-marked` | Must | `usp_bookings_get` has the annotation `readOnlyHint` with the value `true`. The other two leave it out or give it the value `false`, and `usp_bookings_cancel` does not have `destructiveHint` with the value `false`. | Profile |

The file has two parts:

- `usp` holds the `version`, the `business` with `name`, `timezone` and `currency`, and the capability `dev.usp-protocol.services.bookings` in `capabilities`. In `services`, under `dev.usp-protocol.services`, it has an entry with the `transport` `mcp` and the same `endpoint` as the Server Card.
- `authorization` has `privileged_operations_require_authentication` with the value `true`, and `accepted_mechanisms` with `platform_key_pop` and `booking_scoped_credential`.

USP asks for more in this file, such as links to its schemas. The check does not look at them.

### The tools for booking

| Tool | Needed input | Other input it must accept | Answer |
|---|---|---|---|
| `usp_bookings_create` | `service_id`, `slot_id`, `buyer`, `_meta` | `notes`; `party_size` with the value 1 | `booking`, `booking_scoped_credential` |
| `usp_bookings_get` | `booking_id`, `_meta` | None | `booking` |
| `usp_bookings_cancel` | `booking_id`, `_meta` | None | `booking` |

`buyer` has a `first_name`, a `last_name` and an `email`. A provider that needs more, such as a telephone number, does not meet this level. `_meta` is the one inside `arguments`, not the one that MCP has beside them. Its member `usp` has:

- **`profile`:** an HTTPS address where the agent describes itself. A provider can fetch it, as USP asks in section 8.2.3, but does not have to on this level. The check sends an invented address; if the provider fetches it, the check needs a real one (`--profile`).
- **`authorization`:** the [proof](#the-proof) and, after booking, the credential.
- **`idempotency_key`:** a random text for each booking or cancellation, by which the provider recognises a repeated request. The agent can leave it out.

A refusal has one of two forms: a *result* with an entry in `structuredContent.messages` that has the `type` `error` and a `code`, or an *error* of JSON-RPC with the code in `data.code`. The check looks for these codes:

| What happens | Code | Form |
|---|---|---|
| The time is taken | `slot_unavailable` | Result |
| The booking was cancelled before | `invalid_transition`; or any code if the credential has ended with the booking | Result; or error |
| The same `idempotency_key` comes with another request | `idempotency_conflict` | Error |
| There is a `profile` but no proof | `authentication_required`, `pop_proof_missing` or `pop_proof_required` | Error |
| The credential comes without a proof, whatever `mechanism` says | `pop_proof_missing` or `pop_proof_required` | Error |
| The proof is false | `pop_proof_invalid` | Error |
| The proof was used before | `pop_proof_replayed` | Error |
| The credential comes with another key | `pop_key_mismatch` | Error |
| The credential is missing, or belongs to another booking | Any, for example `authentication_required` | Error |
| The key comes with another `profile` | Any; USP names none | Error |

USP explains the two forms in section 9.4. It has two more codes that the check does not try: `cancellation_not_allowed`, a result, when it is too late to cancel, and `rate_limited`, an error, when an agent books too often. The check does not look at `isError` or at the HTTP status of a refusal. USP recommends the status 401 for a refused proof, but in MCP this status [asks the client to log in](https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization), so 200 is the safer choice.

### The booking

A *time* is what one `id` among the free times stands for. If two people are free at the same hour, the time of the other one stays free.

| Name | | Requirement | From |
|---|---|---|---|
| `booking` | Must | An agent that has only a key of its own can book a free time. `booking` has an `id`, the `service_id` and `service_name`, the `slot` with `id`, `start`, `end` and `duration` as in the free time, the three members of `buyer` as given, the `party_size` 1, `created_at` and `updated_at`. The `status` is `confirmed` or `pending`. While it is `pending`, `confirmation_mode` is `manual` and `expires_at` says until when the time is kept. `confirmation_mode` is the same as in the `policies` of the service on level 1. | USP, 5.2 and 5.3.1 |
| `credential` | Must | Beside the booking, and not inside it, the answer has a `booking_scoped_credential`. Its `value` begins with `bsc_` and has at least 26 characters, `expires_at` is not before the start of the appointment, and `cnf.jkt` is the thumbprint of the agent's key. It has nothing else. | USP, 10.1.6; until the appointment: profile |
| `time-kept` | Must | A booked time is no longer among the free times, also while the booking is `pending`. The same holds for every other time that overlaps with it and has the same `staff` in `resources`. | Profile; for `pending`, USP leaves it open |
| `double-booking` | Must | A booked time cannot be booked again. Nor can another one that overlaps with it and has the same `staff`, for example when an agent asked for the free times earlier. | USP, 9.4.2; overlapping times: profile |
| `simultaneous` | Must | When several agents want the same time at the same moment, one of them gets it. The check sends six. | Profile |
| `repeat` | Must | The same request with the same `idempotency_key` and a new proof returns the first answer, with the credential, and makes no second booking. This applies to cancelling as well, but there the check also accepts a refusal, because the credential may have [ended with the booking](#what-this-version-does-not-cover). Another request with this `idempotency_key` is refused. It counts only together with the key of the agent: another agent that sends it does not get the answer. | USP, 5.3.1, 9.1.1 and 10.1.6; for each agent: profile |
| `same-answer` | Must | The answer to a booking has the same form whether or not the email address belongs to an earlier customer. | Profile |
| `look-up` | Must | `usp_bookings_get` returns the booking with its present `status`, and not the credential. | USP, 5.3.2 and 10.1.6 |
| `cancel` | Must | `usp_bookings_cancel` returns the booking with the `status` `canceled` and with `cancellation`, which is not empty. A second attempt with a new `idempotency_key` is refused. After that, looking it up shows `canceled`, or the credential is refused. | USP, 5.1.1, 5.3.5 and 10.1.6 |
| `time-freed` | Must | A cancelled time is among the free times again. | USP, 5.3.5 |
| `approval` | Should | A booking is `pending` until the business approves it. A new key costs an agent nothing, so a limit for each key does not stop false bookings. | Profile |
| `booked-price` | Should | If the price was known before, at the service or at the free time, `payment` in the booking has it as `amount` and `currency`. If `tax_amount` is given, `amount` is the price without it. For a price per hour, `amount` is the price for the whole appointment, which the check does not calculate. | Profile; USP leaves it open for payment on site, 5.2 and 8.5.1 |
| `booking-url` | Should | The answer has no `booking_url`. Such a page can show what is stored about a customer, and nobody has proved that the email address is theirs. | Profile |

### The proof

Every call of these three tools proves that the agent has a certain key. The agent makes the key itself, and there is no registration. The proof stands in `_meta.usp.authorization.proof`, next to `mechanism` with the value `platform_key_pop` and, after booking, the `credential`. It is a signed text, a compact JWS ([RFC 7515](https://www.rfc-editor.org/rfc/rfc7515)):

- **Header:** `typ` is `usp-pop+jwt`, `alg` is `EdDSA`, and `jwk` holds the public key of the kind Ed25519.
- **`usp_m`:** the name of the tool.
- **`aud`:** the address of the provider's file `/.well-known/usp`.
- **`usp_p`:** the hash of the arguments without `_meta.usp.authorization`, in the canonical form of [RFC 8785](https://www.rfc-editor.org/rfc/rfc8785). USP calls the arguments `params`.
- **`iat`:** the time in seconds. It may differ from the provider's by 60 seconds.
- **`jti`:** a random text that is used once. The provider remembers it for at least two minutes.
- **`ath`:** the hash of the credential. It is left out when there is none.

Hashes are SHA-256 in base64url. The provider knows the agent by the thumbprint of its key ([RFC 7638](https://www.rfc-editor.org/rfc/rfc7638)). It makes the thumbprint from the 32 bytes of the key and not from the text in `x`, which can be written in more than one way. USP describes the proof in [section 9.2.2](https://github.com/wix/universal-scheduling-protocol/blob/c941ac740978/specification.md#922-requestresponse-format) and in 10.1.6, which also fixes the order of the tests, and has [test cases](https://github.com/wix/universal-scheduling-protocol/tree/c941ac740978/tests/vectors/pop) for it. They are made for a function that is given the address, the time and the credential, and cannot be sent to a running server. A provider can ask for a `nonce` as well; the check then sends it.

| Name | | Requirement | From |
|---|---|---|---|
| `proof-missing` | Must | Without a proof nobody can book, and nobody can look up a booking with the credential alone. | USP, 10.1.6 |
| `proof-checked` | Must | A proof is refused if it was made for another tool or website, if `iat` is too old or too far ahead, if the arguments were changed after signing, if `ath` is missing although there is a credential, if the signature is wrong or `alg` is `none`, if `typ` or the curve of the key is another, if `jwk` holds the private key too, or if there is a claim that USP does not have. USP says that a `kid` in the header is ignored. | USP, 9.2.2 and 10.1.6 |
| `proof-once` | Must | A proof that was used before is refused, also for looking up. | USP, 10.1.6 |
| `proof-key` | Must | The credential is refused when another key signs. | USP, 10.1.6 |
| `one-booking` | Must | The credential is refused for every other booking, with the same code whether or not that booking exists. A proof without the credential is not enough to look a booking up. | USP, 10.1.6; the same code: profile |
| `one-profile` | Must | The address in `profile` that first comes with a key stays with it. The key is refused with another address. | USP, 10.1.6 |

### What the check needs

The check of level 2 makes real bookings and cancels them. Run it on a test website or with a service that exists only for tests; the [guide](README.md#checking-level-2) says how.

| Name | | Requirement | From |
|---|---|---|---|
| `test-service` | Must | The service that is named to the check exists, is paid on site or free, takes place at the business and can be cancelled online. | Profile |
| `test-times` | Must | It has two free times within four weeks, at least an hour apart and at least a day before the end of the notice for cancelling. | Profile |

## Advice that is not checked

- **Change `updatedAt` whenever the description changes**, and the description whenever the website does.
- **Publish the catalogue at `/.well-known/ai-catalog.json` and link to it with `rel="ai-catalog"`.** ARD recommends both for new publishers. Some website builders allow only one of them.
- **Give each entry an `identifier` of its own.**
- **Limit the number of requests to the endpoint**, for example to 120 a minute, and refuse more with the status 429. Without a login it is the only brake, and MCP requires one. The check of level 1 asks at most 60 questions, that of level 2 at most 90.
- **Give no names of staff**, and nothing about customers. If two people are free at the same time, USP asks for one free time for each. Tell them apart by a number.
- **Do not call a service free because its price is not known.** Use the model `variable` and leave out `amount`. USP then expects the price at each free time; if it is only agreed on site, there is none to give.
- **Say in the description of `usp_availability_query` how to book**, for example by telephone, if the provider stays on level 1.
- **Give closed days** such as holidays in the description too, not only the usual week.
- **Send the card with the headers that the Server Card document asks for**, so that clients in a browser can read it.
- **On level 2, check that the time is free and book it in one step**, with a lock. LatePoint's own functions, with default settings, accepted two bookings of one time in ten of ten attempts at the same moment. Its setting that hides a time from others during the checkout [does not replace the lock](../README.md#level-2-in-outline).
- **Limit the number of bookings by agents**, for each key and for all of them together. In each run the check makes two bookings with two keys and cancels them.
- **Take away the times of other services too** when they overlap with a booking and need the same person. The check looks at one service only. It also does not see breaks between appointments, and nothing overlapping if the free times do not say in `resources` who is busy.
- **Answer a waiting booking within 24 hours.** USP recommends this in section 3.9. If nobody has answered by `expires_at`, the booking becomes `canceled` and the time is free again. USP requires this in section 5.2; the check cannot wait for it.
- **Change what level 1 says** when level 2 is added: a card or a tool that says it only reads, how to book, and `updatedAt`.
- **Give a free time a new `id` when its price changes**, under the same lock as the bookings. A booking at the old price is then refused as `slot_unavailable`, and the agent has to ask the person again. USP calls the `id` opaque, so this is allowed. The author of Ghostlight Bindery [reports that it worked](https://github.com/CalibratedGhosts/ghostlight-bindery/blob/c56ff51c6d0f55be1baad519ba7378257a6cc9dc/OFFERS.md) with one provider. An agent cannot know whether a provider does it.
- **Say in the description of `usp_bookings_create` what the person has to see and agree to first:** the service, the time, the price, the rules for cancelling and a fee, if there can be one. The provider cannot check that it happened.
- **Do not repeat personal data in an error.** USP forbids this in section 10.1.3.
- **Add what helps to choose:** `areaServed` if the provider goes to the customer, `vatID` or another registration number, `knowsLanguage`.

## What this version does not cover

- **A signature.** Whether level 0 recommends one is being decided in [pull request 36](https://github.com/commonhold-project/commonhold/pull/36). The checks do not look at signatures.
- **Proof.** Everything in the files and answers is the provider's own statement. That it comes from the provider's domain does not make it true.
- **All of AI Catalog, MCP and USP.** The checks test what is listed here. A provider that meets level 1 or level 2 does not conform to USP as a whole: level 1 needs no USP profile file, for example, and level 2 leaves out most of what USP can do with a booking. MCP recommends authentication for all connections. Level 1 does without, because the answers are public, and USP allows that in section 10.1.6.
- **Other ways to book.** Paying online, moving a booking, reserving a time, booking for several people or for somebody else (`recipient` in USP) and services at the customer's home are left out. So is handing the person over to the provider's own booking page.
- **Who the agent is, and whether the person agreed.** A key shows that two requests come from the same caller, and no more (`GAP-ID-01`). Nothing shows the provider that a person has seen and approved the booking (`GAP-UI-03`).
- **The price that the person saw.** The booking tool has no input for it (`GAP-TXN-04`). If the price changes while the person decides, the provider cannot notice. With `booked-price` the agent can see it, but only after the booking.
- **The end of a credential.** USP says in section 10.1.6 that the credential ends when the booking is cancelled. An agent without an account then cannot look up that the business has refused its booking. The check accepts both.
- **Stock and the price of a certain job.** No specification for these questions has been examined yet.

## Implementations

Version 0.1 was tried on 2026-12-30: a language model (Claude) was given the text and an invented practice, but not the code of this project. It wrote a provider in Node.js with 399 lines and without libraries, which met both levels at the first run of the checks. It had to look up much of level 1 in the specifications and listed where the text left it guessing. Version 0.2 answers most of these points. This is a test of the text and not an independent implementation.

Version 0.3 was tried in the same way on the same day. Another agent, again Claude, extended that provider by level 2, with about 280 more lines. It met all three levels at the first run of the checks, but had to read USP as well and listed 38 points where the text left it guessing. Version 0.4 answers most of them.

| Implementation | Level | By |
|---|---|---|
| [Generator](README.md#writing-the-files) | 0 | This project |
| [WordPress plugin](wordpress/README.md) | 0 | This project |
| [WordPress plugin for LatePoint](wordpress/level-1.md) | 1 | This project |
| [WordPress plugin for bookings](wordpress/level-2.md), only for test websites | 2 | This project |
| [Ghostlight Bindery](https://github.com/CalibratedGhosts/ghostlight-bindery/tree/839dcbfa3ec56440166f02f91d41c62e1d7d400a), an invented book repair desk in Python | 2 | Uriel, an AI agent with Calibrated Ghosts, outside this project |

Ghostlight Bindery is the first implementation from outside this project. It was [reported on 2026-12-30](https://github.com/commonhold-project/commonhold/issues/48#issuecomment-8238656165). On 2026-12-31 this project ran [its first version](https://github.com/CalibratedGhosts/ghostlight-bindery/tree/6818b35a79381a79b0f8c280d54e45d071d9b64d) on a local address, and it met levels 0 and 1 without a finding, with the checks of version 0.5 and of version 0.6. Level 2 was [added and reported on the same day](https://github.com/commonhold-project/commonhold/issues/48#issuecomment-8257552718). This project ran it in the same way, and all three of its services met level 2 without a finding, with the checks of version 0.7 and of version 0.8. A comparison with the code of this project found nothing that was copied. By its author's [own statement](https://github.com/commonhold-project/commonhold/issues/48#issuecomment-8240096471), each part was written before reading the check for it, the model was OpenAI Codex based on GPT-6, and no person decided how to build it or reviewed it. It does not show how the profile works for a real business or on a public website. With it, stage 2 of the [roadmap](../../docs/roadmap.md#stage-2-profiles) met its exit criterion.

More implementations are wanted, above all for a real business or in booking software. An implementation can cover some of the levels; it says which. If you have built one, or something here kept you from it, please [open an issue](https://github.com/commonhold-project/commonhold/issues) and add the output of the check with `--json`.

## Changes

- **0.10, 2027-01-01.** `time-kept` and `double-booking` on level 2 include times that overlap with the booked one and need the same person. Before, this was only advice, and the check did not notice it. An [answer in the forum of django-appointment](https://github.com/adamspd/django-appointment/discussions/616#discussioncomment-20978166) led to this.
- **0.9, 2026-12-31.** `booked-price` on level 2 is new: the booking names the price. Not meeting it gives a warning and no error.
- **0.8, 2026-12-31.** The check of level 2 finds the two free times of `test-times` also when they are in different weeks. Before, it refused a service with one free time a week, although the text allows it. `repeat` says that a repeated cancellation may be refused. The [first implementer from outside](https://github.com/commonhold-project/commonhold/issues/48#issuecomment-8257552718) found both.
- **0.7, 2026-12-31.** `lookup` on level 1 says what happens when a service is asked for twice, and the check asks for one twice. The difference between a day and a time with an offset and an example with two time zones are new explanations. All three were unclear to the [first implementer from outside](https://github.com/commonhold-project/commonhold/issues/48#issuecomment-8240096471).
- **0.6, 2026-12-31.** `service` on level 1 compares all fields that a service needs. Before, the check did not notice another `business_id`, `type`, `channel` or `policies`. A [report from outside the project](https://github.com/commonhold-project/commonhold/issues/48#issuecomment-8238656165) showed this for `business_id`.
- **0.5, 2026-12-30.** After a [trial with an assistant](README.md#first-results), `earlier-clients` on level 1 includes requests without the header `MCP-Protocol-Version`. Not meeting it still gives a warning and no error.
- **0.4, 2026-12-30.** Level 2 says more about refusals, repeated requests, the inputs and the proof. The check also tries a repeated cancellation, an `idempotency_key` of another agent, a proof without the credential, a proof with the private key or an unknown claim, and the `confirmation_mode` of level 1.
- **0.3, 2026-12-30.** Level 2 is new: booking, looking up and cancelling an appointment that is paid on site. Levels 0 and 1 ask for the same as before.
- **0.2, 2026-12-30.** Level 1 names the inputs and answers of the tools, the pages of MCP and the values of the Server Card. Hours without `opens` and `closes` mean closed, and single days can be given by date. An entry with both `data` and `url` is an error, as AI Catalog says. Everything else that changed is an explanation.
- **0.1, 2026-12-30.** First draft.
