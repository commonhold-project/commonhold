# Small-provider profile

Version 0.2, draft, 2026-12-30. [Changes](#changes)

This draft says what a small provider publishes on level 0, what it runs on level 1, and how each requirement is checked. It is for trying out. Every implementation so far comes from this project, so any part can still change. The reasons, what was tried and what is open are in the [outline](../README.md#small-provider).

## Who it is for

A provider is a business, freelancer, public body or individual that offers information, services or products and is not on a large commerce platform. An implementation is whatever writes the files and answers the questions for the provider: a plugin, a generator, a website builder, or a person with a text editor.

| Level | The provider has | An agent can | Addresses |
|---|---|---|---|
| 0 · Described | Two files on its website, or one | Read who the provider is, where, when it is open and what it offers | `GAP-COM-01`, `GAP-DISC-02` |
| 1 · Queryable | Level 0 and an endpoint that only reads and needs no login | Ask for services and free appointments | `GAP-COM-01`, in part `GAP-SEM-02` |

Level 1 is only for providers that take appointments. Others stay on level 0. Level 2, which covers booking and paying, is not part of this version.

## How to read the requirements

- **Must:** the check reports an error if the requirement is not met.
- **Should:** the check reports a warning. It is a reason to look, not proof of a fault.
- **Name:** what the check prints when the requirement is not met.
- **From:** the specification that asks for it. *Profile* means that the specifications leave it open or optional and this profile asks for it.

A provider meets level 0 when [`check.py`](README.md#checking-them) reports no error and a person has looked at each warning. It meets level 1 when the same is true for [`check_level_1.py`](README.md#checking-level-1) as well. If a check and this text differ, the text counts and the check has a fault; please report it.

Both programs have the option `--local` for a website that is not public yet.

## Specifications

The profile defines no format of its own. It uses these versions and is revised when they change.

| Specification | Version | Used for |
|---|---|---|
| [AI Catalog](https://github.com/Agent-Card/ai-catalog/blob/243d345d5049/specification/ai-catalog.md) | 0.9, release candidate, text of 2026-12-10 | The catalogue |
| [Agentic Resource Discovery](https://github.com/ards-project/ard-spec/blob/26273d71ca20/spec/ard.md) (ARD) | 1.0, 2026-12-17 | How the catalogue is found, and the example queries |
| [schema.org](https://github.com/schemaorg/schemaorg/releases/tag/v30.1) | 30.1, 2026-09-15 | The description |
| [Model Context Protocol](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/streamable-http) (MCP) | 2026-07-28 | The endpoint |
| [MCP Server Card](https://github.com/modelcontextprotocol/ext-server-card/blob/28db12c9b4a3/docs/discovery.md) | Schema v1, beta, text of 2026-11-19 | The address of the endpoint. The card has a [schema](https://github.com/modelcontextprotocol/ext-server-card/blob/28db12c9b4a3/schema.json) |
| [Universal Scheduling Protocol](https://github.com/wix/universal-scheduling-protocol/blob/c941ac740978/specification.md) (USP) | 2026-08-20, draft, text of 2026-11-10 | The questions and the form of the answers. The tools have a [schema](https://github.com/wix/universal-scheduling-protocol/blob/c941ac740978/openrpc/usp-mcp.json) |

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
| `earlier-clients` | Should | Clients with the revision 2025-11-25 can ask without a login too: the endpoint answers `initialize`, takes the message `notifications/initialized` and then answers `tools/call`. A session is optional. This is only needed until the assistants have moved on. | Profile |

### The answers

The tools are those of USP. Each answers in `structuredContent`.

| Tool | Needed input | Other input it must accept | Answer |
|---|---|---|---|
| `usp_services_list` | None | `pagination.cursor`, if it returns one | `services`, `pagination` with `cursor` and `has_more` |
| `usp_services_get` | `service_id` | None | `service` |
| `usp_services_lookup` | `ids` | None | `services`, `messages` |
| `usp_availability_query` | `service_id`, `start_date`, `end_date` | `date_bounds_timezone`; `cursor`, if it returns one | `service_id`, `slots`, `business_timezone`, `applied_date_bounds_timezone`, and `pagination` if there is more than one page |

Three forms of USP are easy to miss:

- The answers carry the version as `"usp": { "version": "2026-08-20" }`. The check looks at it in the list and in the free times.
- Amounts are whole numbers in the smallest unit of the currency: `3850` for the `"38.50"` of level 0.
- Durations have the form `PT45M`.

| Name | | Requirement | From |
|---|---|---|---|
| `services` | Must | `usp_services_list` returns at least one service. Each has an `id` of its own, `business_id`, `name`, `type`, `duration`, `pricing`, `channel` and `policies`, and price, payment and duration do not contradict each other. `business_id` can be the domain of the website. | USP, 3.3, 3.7 to 3.9 and 3.11 |
| `service` | Must | `usp_services_get` returns the same service as the list. | USP, 3.12.3 |
| `lookup` | Must | `usp_services_lookup` returns the services it knows. For each unknown one, `messages` has an entry with the `code` `service_unresolved` and its place in the question as `path`: `$.ids[0]` for the first. | USP, 3.12.4; the message is recommended there |
| `unknown-service` | Must | `usp_services_get` and `usp_availability_query` answer a question about a service that does not exist with an error, either of JSON-RPC or of the tool (`isError`). | USP, 9.4.1, which asks for the first form |
| `free-times` | Must | `usp_availability_query` answers for seven days at a time, the first and the last included. It may refuse more. If there is more than one page, the check follows the cursor. Each free time has an `id` of its own, `service_id`, `state`, and a `start` and an `end` that fit the `duration`. | USP, 4.1 and 4.3.1; seven days: profile |
| `days` | Must | Free times are within the days that were asked for, in the future and in order of their start. The start decides, not the end. | USP, 4.3.1; in the future: profile |
| `time-zone` | Must | The days are read in the time zone in `date_bounds_timezone`, otherwise in the provider's own. The answer names the one that was used in `applied_date_bounds_timezone` and the provider's own in `business_timezone`, both in the form `Europe/Berlin`. | USP, 4.3.1 |
| `free-time-found` | Should | There is a free time within four weeks. Without one the check cannot look at its form. | Profile |
| `price-agrees` | Should | A service with the same name costs the same as in the description of level 0. | Profile |

## Advice that is not checked

- **Change `updatedAt` whenever the description changes**, and the description whenever the website does.
- **Publish the catalogue at `/.well-known/ai-catalog.json` and link to it with `rel="ai-catalog"`.** ARD recommends both for new publishers. Some website builders allow only one of them.
- **Give each entry an `identifier` of its own.**
- **Limit the number of requests to the endpoint**, for example to 120 a minute, and refuse more with the status 429. Without a login it is the only brake, and MCP requires one. The check asks at most 60 questions.
- **Give no names of staff**, and nothing about customers. If two people are free at the same time, USP asks for one free time for each. Tell them apart by a number.
- **Do not call a service free because its price is not known.** Use the model `variable` and leave out `amount`. USP then expects the price at each free time; if it is only agreed on site, there is none to give.
- **Say in the description of `usp_availability_query` how to book**, for example by telephone. This version ends at the free time.
- **Give closed days** such as holidays in the description too, not only the usual week.
- **Send the card with the headers that the Server Card document asks for**, so that clients in a browser can read it.
- **Add what helps to choose:** `areaServed` if the provider goes to the customer, `vatID` or another registration number, `knowsLanguage`.

## What this version does not cover

- **A signature.** Whether level 0 recommends one is being decided in [pull request 36](https://github.com/commonhold-project/commonhold/pull/36). The checks do not look at signatures.
- **Proof.** Everything in the files and answers is the provider's own statement. That it comes from the provider's domain does not make it true.
- **All of AI Catalog, MCP and USP.** The checks test what is listed here. A provider that meets level 1 does not conform to USP as a whole: it needs no USP profile file, for example. MCP recommends authentication for all connections. This profile does without, because the answers are public, and USP allows that in section 10.1.6.
- **Stock and the price of a certain job.** No specification for these questions has been examined yet.

## Implementations

Version 0.1 was tried on 2026-12-30: a language model (Claude) was given the text and an invented practice, but not the code of this project. It wrote a provider in Node.js with 399 lines and without libraries, which met both levels at the first run of the checks. It had to look up much of level 1 in the specifications and listed where the text left it guessing. Version 0.2 answers most of these points. This is a test of the text and not an independent implementation.

| Implementation | Level | By |
|---|---|---|
| [Generator](README.md#writing-the-files) | 0 | This project |
| [WordPress plugin](wordpress/README.md) | 0 | This project |
| [WordPress plugin for LatePoint](wordpress/level-1.md) | 1 | This project |

Stage 2 of the [roadmap](../../docs/roadmap.md) ends when a second, independent implementation passes the checks. If you have built one, or something here kept you from it, please [open an issue](https://github.com/commonhold-project/commonhold/issues) and add the output of the check with `--json`.

## Changes

- **0.2, 2026-12-30.** Level 1 names the inputs and answers of the tools, the pages of MCP and the values of the Server Card. Hours without `opens` and `closes` mean closed, and single days can be given by date. An entry with both `data` and `url` is an error, as AI Catalog says. Everything else that changed is an explanation.
- **0.1, 2026-12-30.** First draft.
