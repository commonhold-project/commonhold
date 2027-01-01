# Roadmap

The order follows what worked for comparable efforts: a narrow scope and running code first, process and a neutral home after adoption. Each stage has an exit criterion. A stage that does not meet it is not followed by the next.

## Stage 1: Map

A dated, sourced and vendor-neutral description of the field, from the view of user-owned agents and small providers.

- [Reference architecture](architecture.md)
- [Standards landscape](landscape.md)
- [Gap register](gaps.md)
- [Prior art](prior-art.md)

**Exit criterion:** every landscape entry has been checked against its primary source in a separate pass after the page was compiled, and the check is recorded in [review.md](review.md) with its date, with who or what did it, and with the sources that could not be read.

**What this does not show:** the check may come from the author's side, so meeting the criterion does not mean that anyone independent has confirmed the map. Reviews by people outside the project stay open through all later stages, and the landscape says so until each entry has had one.

**Change to this criterion:** at first it required a check by someone other than the author, and merged corrections from people outside the project. No outside review had been reported by 2026-12-22, and none was expected soon.

**State:** met. The check of 2026-12-22 is recorded in [review.md](review.md#checks-by-the-authors-side). The map is still maintained: corrections and reviews stay welcome, and an entry is read against its source again before a profile relies on it.

**Risk:** AAIF, IETF or W3C may publish a comparable map within 6 to 12 months. That would be a good outcome. The map is the entry point of this project, not its lasting contribution, and its content should be offered upstream.

## Stage 2: Profiles

One or two conformance profiles, each composed strictly from existing specifications, each with a reference implementation and a test suite. See [profiles/README.md](../profiles/README.md).

1. **Small provider.** The least a provider has to publish and run to be found and used by any agent, generated where possible from what the provider already has.
2. **User-owned agent.** How a self-chosen agent identifies itself, which approval modes it offers, which records it keeps, and what it must be able to export.

**Exit criterion:** a second, independent implementation of a profile passes its test suite.

**State:** met. The first implementations of the [small-provider profile](../profiles/small-provider/profile.md) come from this project. The second, [Ghostlight Bindery](../profiles/small-provider/profile.md#implementations), was built outside it and passed the checks of all three levels on 2026-12-31. The profile is still a draft and is worked on further.

**What this does not show:** Ghostlight Bindery is an invented business, built by an AI agent and run on a local address. That each part was written before its author read the check for it is the author's statement. No real business, public website or maker of booking software is known to use the profile, and there is only one implementation from outside. The [call for implementations](https://github.com/commonhold-project/commonhold/issues/48) therefore stays open.

**Still to do:** the profile of a user-owned agent, which the criterion does not require, and the move of the small-provider profile to a neutral forum. A [W3C Community Group](https://www.w3.org/community/about/faq/) needs five supporters and no membership fee and provides licence and patent terms for contributions. The supporters have to be found first.

## Stage 3: Reference user agent

**State:** can begin, not started. No contributors for it are known yet.

An open user agent that renders provider-authored and declarative UI together, runs in a sandbox by default and is tested against a published host conformance suite. This is the most visible unoccupied position in the field and by far the largest piece of work. It is optional and depends on contributors.

**Exit criterion:** people other than its authors use it daily.

## Not on the roadmap

- A new wire protocol, agent format or token format.
- A ledger, token or settlement design.
- A central index or a ranking service.
- A payment service.

## Measures of success

- A second independent implementer of a profile.
- Citations or adoption of the map or a profile by a standards body.
- A tool or hosting platform that generates a profile's files for its users by default.

GitHub stars are not a measure.
