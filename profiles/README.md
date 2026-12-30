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
| 0 · Described | Static manifest files on its own domain, preferably signed. No server logic. | AI Catalog with the discovery terms of ARD, a schema.org description, optionally `did:web` signatures | `GAP-COM-01`, `GAP-DISC-02` |
| 1 · Queryable | One stateless endpoint with read-only capabilities and no login. | MCP (stateless HTTP) with an MCP Server Card, or A2A with an Agent Card; capability classes | `GAP-COM-01`, `GAP-SEM-02` |
| 2 · Transactional | Authenticated capabilities, offers, receipts and optional presentation. | OAuth 2.1 as profiled by MCP, UCP where it fits, MCP Apps or A2UI | `GAP-SEM-01`, `GAP-TXN-02`, `GAP-UI-01` |

Design constraints:

- Level 0 must be producible by a generator from an existing website, and by the site builders and hosts that small providers already use.
- Whatever influences an agent's selection is a typed, checkable field. Free-text self-description carries no weight.
- No level requires the provider to run a language model.

### Level 0 in outline

Everything in this section was read, and the example tried, on 2026-12-30.

**The catalogue.** The provider publishes an [AI Catalog](https://github.com/Agent-Card/ai-catalog/blob/main/specification/ai-catalog.md) (v0.9, release candidate) and points to it from its website with `<link rel="ai-catalog">`, at `/.well-known/ai-catalog.json`, or both. `representativeQueries` from [ARD](https://github.com/ards-project/ard-spec/blob/main/spec/ard.md) 1.0 makes the entry searchable.

**The entry.** An Agent Card has to name at least one interface ([A2A](https://github.com/a2aproject/A2A/blob/main/specification/a2a.proto)), and a Server Card describes how to connect to a remote server ([MCP](https://github.com/modelcontextprotocol/ext-server-card)). A provider without an endpoint can use neither, so both belong to level 1. On level 0 the entry points to a description of the provider in schema.org terms: who it is, where, when it is open, what it offers and at what price. The entry's type is `application/ld+json`. Both specifications accept any media type, and neither lists this one among its known types.

**The signature.** AI Catalog defines a profile that signs an entry or the whole catalogue with a key published in the provider's `did:web` document. All of it is static files.

A signature is recommended on level 0, not required. A file read from the provider's own domain over HTTPS already shows where it comes from, and a signature costs the provider a key to keep and a file to renew before it expires. What a signature adds is that a copy can be trusted. Without one, a user agent that gets the entry from an index reads the provider's own file before it relies on it.

**What was tried.** A catalogue for a fictional hair salon without an endpoint, signed as the specification describes. It is valid against ARD's JSON Schema. A changed price, a changed entry, an expired signature and a withdrawn key were each detected. The check used a script written for this purpose; the official tools have not been run on it yet.

**Tools that exist.** The profile should use them and not repeat them. The AI Catalog project has a [command-line validator](https://github.com/Agent-Card/ai-catalog-cli), a [TypeScript SDK](https://github.com/Agent-Card/ai-catalog-typescript) that verifies signatures, and an [explorer](https://github.com/Agent-Card/ai-catalog-explorer) that writes a catalogue from a form. ARD has a [conformance tool](https://github.com/ards-project/ard-spec/tree/main/conformance), which does not verify signatures.

**Planned tooling.** What remains is a generator that builds the description and the catalogue from an existing website, and a check of what the tools above do not cover: whether the description holds the fields that the profile requires, and whether it agrees with the website. For levels 1 and 2, a reference endpoint.

**Open questions:**

1. *From which level is a signature required?* Level 2 involves orders and payment, and receipts have to be signed there in any case. Level 1 is open.
2. *Is the description a file of its own or part of the catalogue?* AI Catalog allows both. One file is simpler to host; two files let the website keep the description it may already have.
3. *Which fields are required?* Services, prices and opening hours have schema.org terms. No terms were found for deposits and cancellation (`GAP-SEM-01`).
4. *Can small providers host these files?* It has not been checked which site builders and hosts allow a file under `/.well-known/`, a `<link>` element in the page head or a JSON file of the provider's own.
5. *Does any index use such an entry?* It has not been checked what the existing registries do with an entry of this type.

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
