# Profiles

Status: in preparation, starting with the small provider. Nothing in this directory is normative yet. The outlines below are sketches for discussion.

## What a profile is

A profile selects existing specifications, fixes their options and defines levels of conformance. It answers one question for one kind of participant: *what exactly do I have to implement, and how do I know I did it right?*

Rules for every profile in this project:

1. **No new wire formats.** A profile references existing specifications. Where it needs something that does not exist, it records a gap in the [gap register](../docs/gaps.md) and, at most, proposes a small convention on top of an existing specification.
2. **Levels.** Conformance is graded so that the first level costs close to nothing.
3. **Tests.** Every requirement has a conformance test. A requirement without a test is a recommendation.
4. **Reference implementation.** Each profile ships with running code that passes its own tests.
5. **Pinned versions.** A profile names the exact version of every specification it uses and is revised when they change.

## Small provider

**For:** a business, freelancer, public body or individual who offers information, services or products and is not on a large commerce platform.

**Question:** what is the least I have to publish and run so that any agent can find me and act on my offer?

| Level | The provider runs | Candidate building blocks | Addresses |
|---|---|---|---|
| 0 · Described | Static, signed manifest files on its own domain. No server logic. | AI Catalog, A2A Agent Card, MCP Server Card, schema.org markup | `GAP-COM-01`, `GAP-DISC-02` |
| 1 · Queryable | One stateless endpoint with read-only capabilities and no login. | MCP (stateless HTTP), capability classes | `GAP-COM-01`, `GAP-SEM-02` |
| 2 · Transactional | Authenticated capabilities, offers, receipts and optional presentation. | OAuth 2.1 as profiled by MCP, UCP where it fits, MCP Apps or A2UI | `GAP-SEM-01`, `GAP-TXN-02`, `GAP-UI-01` |

Design constraints:

- Level 0 must be producible by a generator from an existing website, and by the site builders and hosts that small providers already use.
- Whatever influences an agent's selection is a typed, checkable field. Free-text self-description carries no weight.
- No level requires the provider to run a language model.

Planned tooling: a validator for published manifests, a generator for level 0, and a reference endpoint for levels 1 and 2.

## User-owned agent

**For:** developers of personal agents that a person chooses themselves, whether self-hosted or hosted.

**Question:** how does such an agent behave so that providers can rely on it and the person stays in control?

| Area | Requirement in outline | Candidate building blocks | Addresses |
|---|---|---|---|
| Identification | The agent signs its requests and publishes its keys and operator. | Web Bot Auth, Client ID Metadata Documents | `GAP-ID-01`, `GAP-COM-02` |
| Approval modes | The person chooses whether the agent needs confirmation for every consequential action, for those that meet criteria the person has set, or for none. | The three choices that Article 26(2) of the EU proposal for a Digital Fairness Act gives a consumer on first use of an automated system for contracting ([European Commission](https://commission.europa.eu/document/0575d59f-554f-4a9e-b54b-e6b717175809_en), read 2026-12-02) | `GAP-UI-03` |
| Receipts | Every consequential action leaves a durable record that the person can inspect and export. | Signed provider responses, mandates | `GAP-ID-03`, `GAP-UI-03` |
| Rendering | The agent hosts provider-authored UI in a sandbox and draws declarative UI from a published basic catalogue. | MCP Apps, A2UI | `GAP-UI-05` |
| Containment | Credentials are unreadable to the model; provider text is treated as data; tools run sandboxed by default; the agent is not reachable from the internet by default. | OWASP guidance, MCP security best practices | `GAP-SEC-02` |
| Portability | Memory, delegations and receipts can be exported and imported in a documented format. | To be determined | `GAP-DATA-02` |

Planned tooling: a conformance suite that a user agent can be run against, starting with identification and rendering.

## Proposing a profile

Open an issue that names the participant, the question the profile answers, the specifications it would compose and the gaps it would address. A profile is accepted into this directory when a reference implementation and tests exist.
