# Check for level 0

This program checks the description that a small provider publishes on level 0 of the [small-provider profile](../README.md#level-0-in-outline). The profile is an outline, so the fields it asks for are a proposal and can change.

It needs Python 3.11 or later and nothing else.

```sh
python3 check.py https://salon.example/                 # reads a website
python3 check.py https://salon.example/ --dir example   # reads its files from a folder
```

The first address is a placeholder; the second line runs on the [example](example/) in this folder. `--json` prints the findings as JSON. The exit code is 1 if there is an error and 2 if the check could not finish within two minutes. The program reads public HTTPS addresses only, at most 40 documents, and uses no proxy.

## What it checks

- **Errors: a proposed field is missing or malformed.** The program finds the catalogue through the `<link>` element, the HTTP `Link` header or the well-known files, reads the entries of type `application/ld+json` and reports on the one that comes closest to the profile.
- **Warnings: the description says something that the website does not.** It looks for the name, the contact details, the offers, the prices and the hours in the visible text.

The requirements are listed at the top of [`check.py`](check.py). [`test_check.py`](test_check.py) has a failing example for each of them. Run the tests with `python3 -m unittest`.

## What it does not check

- **Signatures and the full catalogue format.** The [tools of the AI Catalog and ARD projects](../README.md#level-0-in-outline) do that.
- **The whole website.** It reads the home page and the pages that the description links to under `url`. Contact details that stand only on another page lead to a warning.
- **Pages that build their text with a script.** They look empty to the program, so everything on them leads to a warning.
- **Hours or a service area that only the website states.** For prices it does look: if the website shows an amount and the description has no price, there is a warning.
- **The meaning of the text.** A price counts as found if the number is on the page, even if it belongs to another service.

A warning is therefore a reason to look, not proof of an error.

## First results

On 2026-12-30 the program was run on five websites that the registries Ora and Desvela list with an entry of this type. None passes. All five lack an offer and three lack `updatedAt`. The websites were not built for this profile, and two of the five entries describe data and not a provider.
