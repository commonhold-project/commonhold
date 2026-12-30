# Tools for level 0

Two programs for level 0 of the [small-provider profile](../README.md#level-0-in-outline). `generate.py` writes the files from an existing website, `check.py` checks them. For websites on WordPress there is a [plugin](wordpress/README.md) with a form instead, and [another](wordpress/level-1.md) for level 1. The profile is an outline, so the fields are a proposal and can change.

Both need Python 3.11 or later and nothing else. They read public HTTPS addresses only, at most 40 documents, use no proxy and stop after two minutes. Addresses with `salon.example` are placeholders; `--dir example` runs a program on the [example](example/) in this folder.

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

- **Errors: a proposed field is missing or malformed.** The program finds the catalogue through the `<link>` element, the HTTP `Link` header or the well-known files, reads the entries of type `application/ld+json` and reports on the one that comes closest to the profile.
- **Warnings: the description says something that the website does not.** It looks for the name, the contact details, the offers, the prices and the hours in the visible text of the same pages that the generator reads, and of those that the description links to under `url`.

`--json` prints the findings as JSON. The exit code is 1 if there is an error and 2 if the check could not finish.

It does not check:

- **Signatures and the full catalogue format.** The [tools of the AI Catalog and ARD projects](../README.md#level-0-in-outline) do that.
- **Pages that build their text with a script.** They look empty to the program, so everything on them leads to a warning.
- **Hours or a service area that only the website states.** For prices it does look: if the website shows an amount and the description has no price, there is a warning.
- **The meaning of the text.** A price counts as found if the number is on a page, even if it belongs to another service.

A warning is therefore a reason to look, not proof of an error.

## Tests

`python3 -m unittest` runs them. The requirements are listed at the top of [`check.py`](check.py), and [`test_check.py`](test_check.py) has a failing example for each of them.

## First results

Both on 2026-12-30.

**The check** was run on five websites that the registries Ora and Desvela list with an entry of this type. None passes. All five lack an offer and three lack `updatedAt`. The websites were not built for this profile, and two of the five entries describe data and not a provider.

**The generator** was run on a sample of small businesses: hairdressers, crafts, cafés, opticians and similar trades in Leipzig and Graz whose website stands at exactly one entry in [OpenStreetMap](https://www.openstreetmap.org/copyright). Of 120 drawn at random, 101 could be read over HTTPS. It worked on saved copies of the home page and up to four further pages of each.

| Of 101 websites | |
|---|---|
| say enough in schema.org terms for the files to be written without a person | 6 |
| lack only the offer | 14 |
| name the provider in schema.org terms, but lack more than the offer | 19 |
| do not name the provider in schema.org terms | 62 |

An email address could be suggested for 67 websites, a town for 89 and offers with a price for 11. The suggestions were compared with the structured data where a website had both: all 11 email addresses agreed; of 21 towns 15 agreed, 3 differed and 3 were not found. The sample covers two German-speaking cities and says nothing about other countries.
