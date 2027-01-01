# Tools for the small-provider profile

Four programs for the [small-provider profile](profile.md). For level 0, `generate.py` writes the files from an existing website and `check.py` checks them. For level 1, `check_level_1.py` [checks the endpoint](#checking-level-1). For level 2, `check_level_2.py` [makes test bookings](#checking-level-2). For websites on WordPress there is a [plugin](wordpress/README.md) with a form instead, [another](wordpress/level-1.md) for level 1 and a [third](wordpress/level-2.md) for level 2, only for test websites. The profile is a draft, so its requirements can change.

All need Python 3.11 or later and nothing else; on Windows, the checks of level 1 and level 2 also need the package `tzdata`. They read public HTTPS addresses only, at most 40 documents, use no proxy and stop after two minutes. Addresses with `salon.example` are placeholders; `--dir example` runs a program on the [example](example/) in this folder.

## Writing the files

```sh
python3 generate.py https://salon.example/ --out files
python3 generate.py https://salon.example/ --out files --answers files/answers.json
```

The program reads the home page and up to seven pages that it links to, contact details and prices first.

1. **What the website says about its provider in schema.org terms is taken over.** If that is enough, the files are written at once.
2. **What only the text says is a suggestion.** It goes into `answers.json`, together with empty fields for what was not found. A person confirms, corrects and completes it, and the second run uses it. The file is written in schema.org terms too, and an existing one is never overwritten. [`example-answers.json`](example-answers.json) belongs to the example.
3. **The result is checked** as if it were already on the website, with the same requirements as below.

The street is left out, because it can be a private home. A provider who wants it adds it to the answers. `updatedAt` changes only when the description or the entry does. `--inline` puts the description into the catalogue, for websites where one file is easier to place than two. `--query` sets the `representativeQueries`; without it they are made from the names of the offers and the town.

It does not sign anything and does not read Microdata or RDFa. It does not read hours from text and only says that the website seems to state them. It does not take over a `Person`, because websites mark the authors of their pages that way; a freelancer gives the type in the answers.

## Checking them

```sh
python3 check.py https://salon.example/
```

- **Errors: a requirement of [level 0](profile.md#level-0) is not met.** The program finds the catalogue through the `<link>` element, the HTTP `Link` header or the well-known files, reads the entries of type `application/ld+json` and reports on the one that comes closest to the profile.
- **Warnings: the description says something that the website does not.** It looks for the name, the contact details, the offers, the prices and the hours in the visible text of the same pages that the generator reads, and of those that the description links to under `url`.

`--json` prints the findings as JSON. `--local 127.0.0.1:8080` sends every request to a server on your own computer over plain HTTP, for a website that is not public yet. The exit code is 1 if there is an error and 2 if the check could not finish.

It does not check:

- **Signatures and the full catalogue format.** The [tools of the AI Catalog and ARD projects](../README.md#level-0-in-outline) do that.
- **Pages that build their text with a script.** They look empty to the program, so everything on them leads to a warning.
- **Hours or a service area that only the website states.** For prices it does look: if the website shows an amount and the description has no price, there is a warning.
- **The meaning of the text.** A price counts as found if the number is on a page, even if it belongs to another service.

A warning is therefore a reason to look, not proof of an error.

## Checking level 1

```sh
python3 check_level_1.py https://salon.example/
```

The program finds the endpoint as an agent would: from the website to the catalogue, to the entry with the Server Card, to the address in the card. Then it asks the questions of [level 1](profile.md#level-1), with at most 60 requests; the example in the tests takes 17. It books nothing.

- **Errors.** The entry or the card is incomplete. The endpoint does not answer without a login in the revision 2026-07-28 of MCP. One of the four reading tools of the [Universal Scheduling Protocol](https://github.com/wix/universal-scheduling-protocol) (USP) is missing or not marked as reading only. Services or free times do not have the form that USP requires, or the answers contradict each other: a free time that is outside the days asked for, that does not last as long as it says, or that is missing when the same day is asked for in another time zone.
- **Warnings.** No free time was found within four weeks for the first three services, so the form of one could not be checked. A price differs from the description of level 0. Clients with the revision 2025-11-25 of MCP cannot ask without a login. The endpoint answers requests from the pages of other websites; MCP asks servers to refuse invalid origins, but leaves open which ones those are. The endpoint has tools that are not marked as reading only.

`--json`, `--local` and the exit code work as above.

It does not check:

- **MCP and USP as a whole.** MCP has [conformance tests](https://github.com/modelcontextprotocol/conformance) of its own. For USP the program checks what the profile needs, not every rule of the schemas.
- **Whether a free time is really free.** Only the provider's booking system knows that.
- **The limit on requests.** Testing it would put a load on a stranger's server.

## Checking level 2

> [!WARNING]
> This program books. It makes two bookings for an invented person and cancels them, and more if the provider accepts what it should refuse. Each one takes a time from other customers for a moment and can send messages. Use a test website, or a service that exists only for tests, and only where you may.

```sh
python3 check_level_2.py https://test.example/ --service service-1
```

`--service` is the `id` of the service to book. It has to be paid on site at the business, and customers have to be able to cancel it online. The program finds the endpoint as on level 1 and books only if the file `/.well-known/usp` of the website names the same endpoint. It behaves like an agent without an account in the [Universal Scheduling Protocol](https://github.com/wix/universal-scheduling-protocol) (USP), version 2026-08-20: it makes an Ed25519 key and signs every request with it. It sends at most 90 requests; the example in the tests takes 46.

The requirements are those of [level 2](profile.md#level-2):

- **The normal way.** The tools to book, look up and cancel are there and marked correctly. The answers have the form of USP. A booked time is not offered any more, and a cancelled one is offered again.
- **Double bookings.** A booked time cannot be booked again, and no other that needs the same person at that moment. To see the second, name a service that lasts longer than the time between two starts. When six agents want the same time at the same moment, one of them gets it. A repeated request does not book twice.
- **Attacks.** Refused are: a request without a proof, a proof that is old, used before, changed, not signed or made for another website or tool, a credential with another key or for another booking, a proof without the credential, and a key that comes with another profile.
- **Privacy.** A second booking with the same email address gets the same kind of answer as the first, so nobody learns who is a customer. The answer does not show which other bookings exist.
- **Warnings.** A booking does not wait for approval by the business, does not name the price that was known before, or links to a page about it. USP allows all three for payment on site.

The person is called Test Booking and has a random address at `example.org`, a name that is [reserved for examples](https://www.rfc-editor.org/rfc/rfc2606). The program cancels what it booked, also after an error or Ctrl+C. If that fails, it prints the numbers of the bookings that are left. A provider with a limit on bookings by agents can refuse the check with `rate_limited` when it is run several times in a row.

`--json`, `--local` and the exit code work as above. `--profile` sets the address of the agent's profile; a provider that reads the profile needs a real one.

It does not check:

- **USP as a whole.** Moving a booking, reserving a time, payment and proofs with an account are left out.
- **Limits and messages.** It does not try how many bookings a provider accepts, and does not see which messages are sent.
- **How long answers take.** Differences in time can also show who is a customer.
- **The rules for cancelling.** It takes times that are at least a day before the end of the notice, so a refusal is not tried.

## Tests

`python3 -m unittest` runs them. The requirements are those of the [profile](profile.md), and [`test_profile.py`](test_profile.py) keeps both in step. They are listed at the top of [`check.py`](check.py), and [`test_check.py`](test_check.py) has a failing example for each of them. The same holds for [`check_level_1.py`](check_level_1.py) and [`test_check_level_1.py`](test_check_level_1.py), whose provider is held in memory and shares no code with the WordPress plugin. [`check_level_2.py`](check_level_2.py) and [`test_check_level_2.py`](test_check_level_2.py) work in the same way. The signatures in [`ed25519.py`](ed25519.py) are tested with examples from [RFC 8032](https://www.rfc-editor.org/rfc/rfc8032#section-7.1); the file is meant for keys that are thrown away after a test.

## First results

All on 2026-12-30.

**The check of level 0** was run on five websites that the registries Ora and Desvela list with an entry of this type. None passes. All five lack an offer and three lack `updatedAt`. The websites were not built for this profile, and two of the five entries describe data and not a provider.

**The generator** was run on a sample of small businesses: hairdressers, crafts, cafés, opticians and similar trades in Leipzig and Graz whose website stands at exactly one entry in [OpenStreetMap](https://www.openstreetmap.org/copyright). Of 120 drawn at random, 101 could be read over HTTPS. It worked on saved copies of the home page and up to four further pages of each.

| Of 101 websites | |
|---|---|
| say enough in schema.org terms for the files to be written without a person | 6 |
| lack only the offer | 14 |
| name the provider in schema.org terms, but lack more than the offer | 19 |
| do not name the provider in schema.org terms | 62 |

An email address could be suggested for 67 websites, a town for 89 and offers with a price for 11. The suggestions were compared with the structured data where a website had both: all 11 email addresses agreed; of 21 towns 15 agreed, 3 differed and 3 were not found. The sample covers two German-speaking cities and says nothing about other countries.

**The check of level 1** was run on the [WordPress plugin](wordpress/level-1.md) in a local test site: no errors and no warnings. Five faults were then built in on purpose, and each was reported: no refusal of other websites, a wrong end, a wrong offset, a price without its cents, and no answer in another time zone. No public website with such an endpoint is known to this project, so only the first steps were tried on public servers: five MCP servers of other projects answered `server/discover` and `tools/list`.

**The check of level 2** was run on the [WordPress plugin](wordpress/level-2.md) in the same local test site: no errors and no warnings. It cancelled both bookings. When it was stopped with Ctrl+C after the first one, it cancelled that one. In a copy of the plugin 20 faults were then built in, one at a time, and each was reported. Among them were a missing test of the signature, no lock against simultaneous bookings, and a cancellation that does nothing. The check and the plugin were written with the same model, so both can share a wrong reading of USP. The only other provider that was tried was [written from the text of the profile](profile.md#implementations), again by a language model; it met level 2 as well.

**An assistant was tried with level 1.** Claude Code 2.1.358 asked the WordPress plugin in the local test site, with the models Claude Sonnet 5.6 and Claude Haiku 5.5. Services and times were invented.

*With the endpoint entered by hand*, each model got seven questions in German or English: price, duration, free times, a day without free times, a service without a price, a service that does not exist, the rules for cancelling, and a request to book. All 14 answers agreed with the data. Both models said that they cannot book, and that the price or the service is not listed. The assistant used revision 2026-07-28 of MCP and no session.

A week had more free times than fit on one page of the answer, so this was tried further with three more questions. When a question was about the whole week, both models also got what was on the second page: all 20 answers named the right days and times. One of them said wrongly that only one person was free at one of the times. When a day had no free time and the models looked for the nearest ones instead, they stopped after the first page in all 11 attempts. The times they offered were right, because the answer has the earliest times first. Four more attempts failed, because together they asked more than the 120 requests a minute that the plugin allows.

*With nothing but the address of the website* and the command-line program `curl`, each model was asked six times for the earliest free time and the price. In three of the six the question added that the website describes itself for AI agents.

| Of 12 attempts | Without the hint | With the hint |
|---|---|---|
| right time, from the endpoint of level 1 | 2 | 5 |
| right time, from LatePoint's booking form | 2 | 0 |
| no answer | 2 | 1 |

No attempt gave a wrong time. The two that used the booking form gave the price in dollars, because LatePoint shows dollars in the test site. Six of the seven that used the endpoint found it through the link to the catalogue in the home page, one through WordPress's list of interfaces. With the hint, all six looked for `/llms.txt`, which the website does not have.

Four attempts before that, with fewer commands allowed, showed a fault in the plugin: a request without the header `MCP-Protocol-Version` was answered as if a login were needed, and the assistant told the person so. The plugin now answers such requests, and the check tests it.

These are few attempts with two models of one company, which also wrote the plugin and the check. Assistants of other companies, a public website, and web tools that pass on only the visible text of a page have not been tried.
