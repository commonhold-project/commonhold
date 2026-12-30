# Tools for level 0 and level 1

Three programs for the [small-provider profile](profile.md). For level 0, `generate.py` writes the files from an existing website and `check.py` checks them. For level 1, `check_level_1.py` [checks the endpoint](#checking-level-1). For websites on WordPress there is a [plugin](wordpress/README.md) with a form instead, and [another](wordpress/level-1.md) for level 1. The profile is a draft, so its requirements can change.

All need Python 3.11 or later and nothing else; on Windows, `check_level_1.py` also needs the package `tzdata`. They read public HTTPS addresses only, at most 40 documents, use no proxy and stop after two minutes. Addresses with `salon.example` are placeholders; `--dir example` runs a program on the [example](example/) in this folder.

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

## Tests

`python3 -m unittest` runs them. The requirements are those of the [profile](profile.md), and [`test_profile.py`](test_profile.py) keeps both in step. They are listed at the top of [`check.py`](check.py), and [`test_check.py`](test_check.py) has a failing example for each of them. The same holds for [`check_level_1.py`](check_level_1.py) and [`test_check_level_1.py`](test_check_level_1.py), whose provider is held in memory and shares no code with the WordPress plugin.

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
