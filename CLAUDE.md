# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this repository is

Commonhold is a documentation project: a reference architecture, a dated map of existing standards and a register of gaps for the agent web. The project is in stage 2 of `docs/roadmap.md`, which adds profiles with reference implementations and conformance tests. The only code so far is in `profiles/small-provider/`: the generator, the check and a WordPress plugin for level 0, a check and a second WordPress plugin for level 1, and a third WordPress plugin that tries out a part of level 2, with a check. There is no build.

"Commonhold" is the name of the project. "Agent web" and "agentic web" name the field, not the project.

The project deliberately defines no new wire protocol, agent format, token or ledger, and operates no index. Do not add or propose such things. Record the need as a gap instead.

## Where the project stands

The project is in stage 2 of `docs/roadmap.md`, the profiles. Work starts with the small-provider profile: `profiles/small-provider/profile.md` is the draft with the requirements, `profiles/README.md` the outline with the reasons and open questions. The stage ends when a second, independent implementation of a profile passes its test suite.

Stage 1, the map, ended with a check of every entry by the author's side, recorded in `docs/review.md`. That check is not a review: no one outside the project has confirmed the map yet. `docs/review.md` keeps the two in separate tables, and only a report through the form goes into the review record. Read an entry against its primary source again before a profile relies on it.

When someone from outside asks how to help, a review is still the most useful answer:

- Take one section or one entry of `docs/landscape.md` that matches the person's expertise, not the whole page.
- Follow `docs/review.md`. For each entry it asks about status, governance, purpose, reported adoption and source, and about specifications that are missing.
- Read the entries of `docs/gaps.md` for the same layer as well. A gap that an existing specification already covers is the most useful finding.
- Do the check against the primary source: fetch it and quote the passage that confirms or contradicts the entry. Do not confirm an entry from memory. A review done this way counts, as `docs/review.md` says. Show the person the result before it is reported, ask what they know from their own work that the sources do not show, and say in the report that a model helped.
- Report through the "Landscape review" form in the issue chooser, or open a pull request with the correction and its source.

Do not start on the reference user agent of stage 3 before the exit criterion of stage 2 is met. The roadmap says that a stage which does not meet its exit criterion is not followed by the next. If such work is wanted earlier, the roadmap has to change first.

## Commands

There is nothing to build. The Python tools have tests: `cd profiles/small-provider && python3 -m unittest`. They use only Python's standard library; keep it that way. The WordPress plugins have their own: `php profiles/small-provider/wordpress/test.php` for level 0, `test-level-1.php` in the same folder for level 1 and `test-level-2.php` for level 2. The profile does not cover level 2 yet; what `check_level_2.py` asks for is a proposal, listed in the program. It makes real bookings, so run it only against a test website. The requirements are the tables in `profiles/small-provider/profile.md`. Each has the name that `check.py` or `check_level_1.py` prints, and `test_profile.py` fails when they differ. Change the profile, the check, its failing example and the implementations together, and the version of the profile with them.

Three checks run on pull requests:

- **Tests** (`.github/workflows/tests.yml`): the tests above, when something in `profiles/small-provider/` changes.
- **DCO** (`.github/workflows/dco.yml`): every commit needs a `Signed-off-by` trailer that matches its author or committer. Commit with `git commit -s`.
- **Links** (`.github/workflows/links.yml`): lychee checks the links in all Markdown files, including anchors between documents. With lychee installed, the same check runs locally as `lychee --config .github/lychee.toml "./**/*.md"`. Sites that refuse requests from CI runners are excluded in `.github/lychee.toml`. Add to that list only after confirming by hand that the page exists.

Do not assume that a Mermaid diagram renders. After changing one, look at the rendered file on GitHub; the branch view is enough.

## How changes reach main

- `main` is protected: no direct pushes and no force pushes. Work on a branch and open a pull request. Merging is the maintainer's step.
- One topic per pull request.
- Changes to the architecture, the principles, the roadmap or `GOVERNANCE.md` stay open for at least seven days. Corrections with a primary source can be merged quickly.
- Commit messages and pull request descriptions are public. Do not put links to agent sessions or other private resources in them.

## How the documents depend on each other

- `docs/architecture.md` is the source of the vocabulary: six roles and eight layer codes (`ID`, `COM`, `SEM`, `DISC`, `TXN`, `UI`, `DATA`, `SEC`). The "Architecture at a glance" diagram and layer table in `README.md` are a condensed copy and must be kept in step with it.
- `docs/landscape.md` maps existing specifications to those layers. `docs/gaps.md` lists what none of them covers. A statement that something is missing belongs in the gap register, with evidence from the landscape or from a specification's own scope statement.
- Gap IDs have the form `GAP-<LAYER>-NN`, plus `GAP-X-NN` for cross-cutting gaps. They are referenced from `docs/architecture.md`, `docs/glossary.md` and `profiles/README.md`. Never renumber or reuse an ID; retired IDs stay retired.
- Each gap has a stance (*Profile*, *Reference*, *Convention* or *Track*) that says what the project intends to do about it. A profile names the gaps it addresses.
- `docs/landscape.md`, `docs/gaps.md` and `docs/prior-art.md` each carry a snapshot date, and `README.md` repeats the landscape's. Move a page's date only when the whole page was reviewed; otherwise date the entry.
- `docs/glossary.md` fixes the terms. "User agent" means the person's own agent, not a browser.

## Rules for factual content

`CONTRIBUTING.md` has the full rules. These are the ones that are easy to get wrong:

- Every claim has a primary source and a date (`YYYY-MM-DD`). The listed standards move quickly, so read the specification, repository or announcement itself before adding or changing an entry. Do not write versions, governance facts or adoption figures from memory.
- Mark figures reported by a vendor or by a party with a commercial interest with †.
- Say what is not known. "Not found in a limited search" is acceptable; a guess presented as a fact is not.
- Describe every specification and product in the same neutral terms, whoever backs it.
- A profile composes existing specifications and introduces no new wire format. A normative requirement is accepted only together with a reference implementation and a conformance test.

## Style

- English with British spelling (licence, organisation, decentralisation). Plain and specific, short sentences, no marketing language.
- Diagrams are written in Mermaid so that they can be reviewed as text.
- Code and schemas are licensed under Apache-2.0, documentation and specification prose under CC-BY-4.0.

## Assets

`assets/logo.svg` is the master of the mark. `assets/avatar.png` and `assets/social-preview.png` are derived from it. Colours: green `#133d2e`, cream `#f3efe4`, amber `#f0a63a`.

## Local material

`research_notes/` and `reports/` are ignored by Git. They hold the raw research behind the first snapshot and are not part of the published project. Treat them as leads: a claim taken from them still has to be checked against its primary source.
