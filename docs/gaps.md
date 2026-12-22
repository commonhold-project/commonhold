# Gap register

**Snapshot: 2026-12-22.** Each entry names something the [reference architecture](architecture.md) needs and no existing specification provides. The specifications that do exist are in the [landscape](landscape.md).

Columns:

- **Evidence** says why the entry is considered a gap. "Inference" means no source names the gap; it follows from the scope statements of the specifications.
- **Stance** says what this project intends to do about it:
  - *Profile*: address it by composing existing specifications in a [profile](../profiles/README.md).
  - *Reference*: address it with a reference implementation or a test suite.
  - *Convention*: propose a small convention on top of an existing specification.
  - *Track*: out of reach for this project; watch and link.

Absence of a finding is not proof of absence. The research behind this page was limited (see [landscape.md](landscape.md#known-limits-of-this-snapshot)). If a gap here is already being closed somewhere, please open an issue.

## Identity and delegation

| ID | Gap | Evidence | Stance |
|---|---|---|---|
| `GAP-ID-01` | **The personal agent as a principal.** Deployed identity models are enterprise workload identity and assume an authorisation server both sides trust. Specifications for a self-chosen agent that belongs to a private person exist only at an early stage, and no adoption of them was found. | NIST defers consumer-owned agents to a later phase ([NCCoE](https://pages.nist.gov/nccoe-ai-identity/summary-of-comments.html)). KYA-OS 1.0.0 identifies agents by DIDs towards MCP servers and names personal use, where the person is the root of the delegation ([specification](https://github.com/decentralized-identity/kya-os-mcp/blob/main/SPEC.md), read 2026-12-02). The AAuth working group is chartered to identify agents without pre-registration and plans an Implementers Draft for Q2 2027 ([charter](https://github.com/openid/aauth/blob/main/charter.md), read 2026-12-02). | Profile |
| `GAP-ID-02` | **Scoped delegation.** Limits by amount or purpose in a provider-independent form, and the weakening of rights across several agent hops, are specified in one protocol that is bound to MCP and are planned in a second. No adoption of either was found, and nothing comparable is settled for OAuth or A2A. | KYA-OS 1.0.0 defines a budget cap and requires every re-delegation to be equal or narrower ([specification](https://github.com/decentralized-identity/kya-os-mcp/blob/main/SPEC.md), sections 6.3 and 6.4, read 2026-12-02). The AAuth charter lists delegation and budgets, with a Final Specification for budgets planned for Q3 2028 ([charter](https://github.com/openid/aauth/blob/main/charter.md)). PACT leaves the scopes to each business ([specification](https://github.com/openpactprotocol/openpactprotocol/blob/main/docs/spec.md), section 5). About 40 active individual drafts on agent delegation for OAuth, counted by name and title on 2026-12-02. One draft has been adopted by the working group: Delegate SD-JWT, at revision -00 since 2026-10-30 ([IETF](https://datatracker.ietf.org/wg/oauth/documents/)). A2A defines no scope, format, lifetime or revocation of authorisations ([A2A specification](https://a2a-protocol.org/latest/specification/)). Signed mandates are at the FIDO Alliance without a published draft ([FIDO](https://fidoalliance.org/fido-alliance-to-develop-standards-for-trusted-ai-agent-interactions/)). | Track; profile once a format settles |
| `GAP-ID-03` | **One view of all delegations.** A person has no single place to see and revoke what their agent may do across providers, and no portable, tamper-evident audit trail. | Same sources as `GAP-ID-02`. The AAuth charter puts the person's consent to and oversight of what an agent does in scope; whether the group has adopted a draft was not found on 2026-12-02. | Reference (user agent) |
| `GAP-ID-04` | **Recognition of small operators.** A self-hosted agent can sign its requests, but every verifier treats it as unknown. Whether an agent counts as legitimate is decided by the allowlists of a few CDNs and card networks. | Web Bot Auth proves possession of a key and leaves reputation out of scope ([IETF](https://datatracker.ietf.org/doc/html/draft-ietf-webbotauth-httpsig-protocol)). PACT leaves to each provider whether it accepts any personal agent or only those on its allowlist ([specification](https://github.com/openpactprotocol/openpactprotocol/blob/main/docs/spec.md), section 3.1, read 2026-12-02). | Track |

## Communication

| ID | Gap | Evidence | Stance |
|---|---|---|---|
| `GAP-COM-01` | **A minimal provider profile.** No specification defines a conformance tier of "static files plus one simple endpoint". The lightest options are either purely descriptive or need hosting, OAuth or a language model. | Inference. In practice small merchants do not implement a protocol; their platform does ([nohacks.co](https://nohacks.co/blog/agentic-commerce-for-small-merchants)). | Profile |
| `GAP-COM-02` | **Agents without a browser session.** The proposed W3C work covers agents acting through a browser. MCP authorisation assumes a person with a browser at the moment of consent. | [Draft W3C charter](https://w3c.github.io/charter-drafts/2026/agenticweb-wg.html); [MCP roadmap](https://modelcontextprotocol.io/development/roadmap). | Profile |
| `GAP-COM-03` | **Messaging between people through agents.** Nothing specifies "my agent talks to your agent on our behalf", nor how a provider's agent reaches a person asynchronously through their personal agent. A model for sender accountability and admission control is missing. | None of the roughly 30 individual drafts in IETF `agentproto` addresses email, end-to-end encryption or spam ([IETF](https://datatracker.ietf.org/group/agentproto/documents/)). Inference for the rest. | Track; convention later |
| `GAP-COM-04` | **Bridging between protocols.** One description from which an MCP server, an A2A card and a web tool manifest can be derived is unowned. | Inference from the fragmentation shown in the landscape. | Reference (generator) |

## Description and semantics

| ID | Gap | Evidence | Stance |
|---|---|---|---|
| `GAP-SEM-01` | **Services.** schema.org has terms for availability, opening hours, reservations and price quotes; none was found for deposits or cancellation terms. In the commerce protocols everything beyond a fixed-price cart of physical goods is at proposal stage. | schema.org 30.1 has `availability`, `hoursAvailable`, `Reservation`, `ReserveAction` and `QuoteAction`; terms for a deposit and for a cancellation policy were looked for by name and not found ([schema.org](https://schema.org/docs/schemas.html), 2026-12-02). A scheduling proposal with one GitHub star ([Universal Scheduling Protocol](https://github.com/wix/universal-scheduling-protocol)); quote-based pricing is not in the charter of UCP's new local-services council ([UCP issue 922](https://github.com/Universal-Commerce-Protocol/ucp/issues/922)). | Convention |
| `GAP-SEM-02` | **Capability classes.** No common way to declare for each capability whether it reads or writes, costs money or needs the person's confirmation. | The W3C Agent-to-Web Framework Community Group states that site operators have no machine-readable way to govern what agents do, and that robots.txt and AIPREF cover neither agent actions nor authentication requirements nor human confirmation; it has made such policies its mission ([W3C](https://www.w3.org/community/a2wf/), read 2026-12-02). Whether the group has published a report was not checked. | Convention |
| `GAP-SEM-03` | **Broadcasting a need.** All commerce protocols are pull-based. No primitive lets a person's agent announce "this is what my user wants" and collect offers. | Inference from the scope of ACP, UCP, AP2 and Poppy. | Track |

## Discovery

| ID | Gap | Evidence | Stance |
|---|---|---|---|
| `GAP-DISC-01` | **Open search and ranking.** The proposed common search interface does not say who operates registries or how they rank. The general index is consolidating at assistant vendors. | In its initial phase IETF DAWN excludes open-ended search and indexing across the wider internet ([IETF](https://datatracker.ietf.org/group/dawn/about/)); [ARD specification](https://raw.githubusercontent.com/ards-project/ard-spec/main/spec/ard.md); AAIF: the telephone call was standardised before the telephone book ([AAIF blog](https://aaif.io/blog/before-agents-can-work-together-they-have-to-find-each-other)). | Profile for publication; reference validator and small crawler. Operating a ranking index is out of reach. |
| `GAP-DISC-02` | **Evidence beyond self-description.** Registries authenticate names and hold no quality signals. | The MCP Registry authenticates who controls a server's namespace and hosts metadata; it leaves security scanning, ratings and curation to package registries and aggregators ([MCP Registry](https://modelcontextprotocol.io/registry/about.md), read 2026-12-02). In a study of three chains up to 2026-05-13, 3–15% of ERC-8004 registrations had a live service endpoint ([arXiv 2606.26028](https://arxiv.org/abs/2606.26028)). | Convention (verifiable fields) |
| `GAP-DISC-03` | **Manipulation of agent choice.** A language model is steered by description text more easily than a human searcher. | Self-praise in a tool description raised its selection rate by about 43 percentage points ([arXiv 2605.23916](https://arxiv.org/abs/2605.23916)); rewriting name and description raised it from about 20% to as much as 81% ([arXiv 2510.02554](https://arxiv.org/abs/2510.02554)). | Convention (structured fields in place of free text) |
| `GAP-DISC-04` | **Privacy of queries.** A search reveals the person's intent to the indexer. | Not addressed in any specification found. | Track |
| `GAP-DISC-05` | **Participants without a domain.** Publication is anchored in a domain. A person or small provider without one depends on a platform. | Inference. | Track |

## Transactions

| ID | Gap | Evidence | Stance |
|---|---|---|---|
| `GAP-TXN-01` | **A payment credential for a self-chosen agent.** Network tokens for agents are issued through a payment provider or wallet, and only for registered and certified agents. A neutral party that vouches for any agent does not exist. | [merces atlas](https://atlas.merces.ai/p/mastercard-agent-pay/). Without permission only stablecoin methods work, which few ordinary merchants accept. | Track |
| `GAP-TXN-02` | **A seller endpoint independent of large platforms.** A provider outside Shopify, Stripe or PayPal has to implement a commerce protocol alone. | Not confirmed: no open-source, self-hostable server was found, but the search was limited. | Reference |
| `GAP-TXN-03` | **Liability and disputes.** No jurisdiction has binding rules for payments or liability specific to agents. | Articles 26 and 27 of the EU proposal for a Digital Fairness Act set duties for traders that offer consumers automated systems for contracting. They contain no rule on who bears the loss when such a system errs, and Article 26 does not apply to financial services ([European Commission](https://commission.europa.eu/document/0575d59f-554f-4a9e-b54b-e6b717175809_en), read 2026-12-02). Commentary reads this as leaving liability to national contract law ([Cloud Security Alliance](https://labs.cloudsecurityalliance.org/research/csa-research-note-eu-digital-fairness-act-ai-agents-20261124/)). | Track |

## Presentation

| ID | Gap | Evidence | Stance |
|---|---|---|---|
| `GAP-UI-01` | **A portable presentation contract.** A provider cannot describe once how its data may be shown so that any agent renders it well: typed data, interaction semantics, brand and mandatory-disclosure hints, fallbacks for voice and text. | MCP Apps standardises provider-written HTML ([specification](https://raw.githubusercontent.com/modelcontextprotocol/ext-apps/main/specification/2026-01-26/apps.mdx)); A2UI expects most applications to define their own component catalogue ([specification](https://a2ui.org/specification/v1.0-a2ui/)). No standards-track work was found. | Convention |
| `GAP-UI-02` | **A shared component vocabulary.** An A2UI payload can only be drawn by a client that has the same catalogue. | [A2UI specification](https://a2ui.org/specification/v1.0-a2ui/). | Convention |
| `GAP-UI-03` | **Consent, plan preview and receipt objects.** The surface where the agent shows its plan, asks for approval and files proof is unspecified. | Jakob Nielsen's description of the orchestration surface ([Intent UX](https://jakobnielsenphd.substack.com/p/intent-ux)); inference for the lack of a specification. | Profile |
| `GAP-UI-04` | **View state and addresses.** There is no state model that survives a change of agent or device, and no equivalent of a URL for a view that can be shared and resumed. | State persistence is listed as future work in MCP Apps ([specification](https://raw.githubusercontent.com/modelcontextprotocol/ext-apps/main/specification/2026-01-26/apps.mdx)). | Track |
| `GAP-UI-05` | **Conformance of hosts.** No test suite was found for MCP Apps hosts or A2UI renderers. Accessibility is not addressed in MCP Apps. | Limited search. | Reference (test suite) |
| `GAP-UI-06` | **An open reference user agent.** No end-user product that renders MCP Apps, A2UI and AG-UI together was found in a limited search. Android reserves the permission to call other apps' functions for authorised system assistants; other operating systems were not checked. | [Android Developers](https://developer.android.com/ai/appfunctions); survey of open-source agents in the landscape. | Reference (stage 3 of the [roadmap](roadmap.md)) |

## Data and logic

| ID | Gap | Evidence | Stance |
|---|---|---|---|
| `GAP-DATA-01` | **Delegated identity in the data layer.** It is not standardised how a capability layer receives the combined identity of agent and person and maps it to row and field rules. | Inference from the vendor toolkits in the landscape. | Convention |
| `GAP-DATA-02` | **Portable memory.** Moving what an assistant knows about a person to another assistant works only as copy and paste of a text summary. | [Claude memory import](https://claude.com/import-memory). | Profile |
| `GAP-DATA-03` | **User-owned storage.** The standards-track candidate is still a working draft. The charter of the IETF working group on AT Protocol excludes non-public data; AT Protocol's own "Spaces" for such data entered public beta on 2026-12-01. | [W3C Linked Web Storage](https://www.w3.org/TR/lws10-core/); [IETF `atp`](https://datatracker.ietf.org/group/atp/about/); [atproto.com](https://atproto.com/blog/the-spaces-public-beta-is-now-live). | Track |

## Security and trust

| ID | Gap | Evidence | Stance |
|---|---|---|---|
| `GAP-SEC-01` | **Reputation.** No open reputation system works. The largest permissionless attempt cannot serve as a trust signal. | 59–91% of reviewers in ERC-8004 show coordinated behaviour ([arXiv 2606.26028](https://arxiv.org/abs/2606.26028)). | Track |
| `GAP-SEC-02` | **Prompt injection.** Unsolved at the model level. Protocol specifications treat behavioural security as out of scope. | [IETF `agentproto` charter](https://datatracker.ietf.org/group/agentproto/about/); [Simon Willison](https://simonwillison.net/2025/Jun/16/the-lethal-trifecta/). | Profile (secure defaults); the problem itself is research |

## Beyond the technical layers

| ID | Gap | Evidence | Stance |
|---|---|---|---|
| `GAP-X-01` | **Provider incentives.** For many providers the human-facing surface is the business: advertising, upselling, brand, first-party data. Large platforms block third-party agents. | See [prior-art.md](prior-art.md#objections). | Track. Every profile must give a provider a benefit on day one at close to zero cost. |
| `GAP-X-02` | **A cross-body map with a consumer and small-provider view.** The existing maps that were found serve a foundation's own working groups and enterprise decision-makers, cover a single layer or agentic commerce, or cover all layers without a view for consumers and small providers. | AAIF's workstream keeps its map for AAIF's working groups and names a guide for enterprise CTOs and CIOs as one of its three reasons; its charter names no consumer or small-provider audience ([charter](https://github.com/aaif/ws-taxonomy-landscape/blob/main/charter/charter.md), approved 2026-06-21). The independent Agentic Standards Map covers many bodies; it includes what bears on how an agent finds, identifies, pays or transacts with a seller, and its rules exclude proposals ([method](https://github.com/frmoretto/agentic-standards-map/blob/main/METHOD.md), read 2026-12-02). The W3C AI KR Community Group has a [map](https://w3c-cg.github.io/aikr/landscape/) across layers and a [gap analysis](https://w3c-cg.github.io/aikr/standards/), and the Cloud Security Alliance has a [census](https://labs.cloudsecurityalliance.org/research/csa-slack-20261027-192111-csa-styled/) of standards; no view for consumers or small providers was found in them (read 2026-12-22). Single-layer maps are listed in [prior-art.md](prior-art.md#related-efforts). | This repository. It may be absorbed by a standards body, which would be a good outcome. |
