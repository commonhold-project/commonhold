# Contributing

Thank you for considering a contribution. This project is a map first, so the most valuable contributions right now are facts with sources.

## What helps most

1. **Corrections to the [landscape](docs/landscape.md).** A version that has moved on, a governance change, an adoption figure that is wrong, a specification that is missing.
2. **Evidence for or against a [gap](docs/gaps.md).** A gap that someone is already closing, or a gap nobody has listed.
3. **Critique of the [architecture](docs/architecture.md).** A role or layer that does not hold up, a flow that cannot work as drawn.
4. **Verification.** Reading a landscape entry against its primary source and confirming or correcting it. [docs/review.md](docs/review.md) says what to check and how to report it.

For anything larger than a correction, please open an issue first.

## Rules for factual content

- **Every claim has a source.** Prefer the specification, the repository or the announcement of the governing body over commentary.
- **Every claim has a date.** Write dates as `YYYY-MM-DD`. When you update an entry, update the snapshot date of the page if you reviewed the whole page, otherwise note the date in the entry.
- **Mark who reported a number.** Adoption figures from a vendor or from a party with a commercial interest get a †.
- **Say what is not known.** "Not found in a limited search" is an acceptable statement. A guess presented as a fact is not.
- **Paraphrase.** Quote only when the wording matters, and only after reading the source yourself.
- **No promotion.** An entry describes a specification or product in the same neutral terms as its neighbours, including when you work on it. Please disclose such a connection in the pull request.

## Rules for normative content

Profiles will contain requirements. From that point on:

- A normative requirement is accepted only together with a reference implementation and a conformance test for it.
- A profile composes existing specifications. A proposal for a new format must show why no existing specification can be profiled to do the job.

## How to submit

1. Fork the repository and create a branch.
2. Make your change. Keep one topic per pull request.
3. Sign off your commits (`git commit -s`). By signing off you certify the [Developer Certificate of Origin](https://developercertificate.org/).
4. Open a pull request and fill in the template.

A maintainer reviews pull requests. Corrections with a primary source are normally merged quickly. Changes to the architecture, the principles or the roadmap stay open for at least seven days so that others can comment.

## Style

- English, plain and specific. Short sentences. No marketing language.
- Use the layer codes and gap IDs from the [architecture](docs/architecture.md) and the [gap register](docs/gaps.md). Do not renumber existing gap IDs; retired IDs stay retired.
- Use the terms in the [glossary](docs/glossary.md).
- Diagrams are written in Mermaid so that they can be reviewed as text.

## Licence of contributions

Contributions to code and schemas are licensed under [Apache-2.0](LICENSE). Contributions to documentation and specification prose are licensed under [CC-BY-4.0](LICENSE-docs). You keep the copyright in your contribution; no assignment is asked for.

## Conduct

Participation is governed by the [Code of Conduct](CODE_OF_CONDUCT.md).
