# Reference architecture

Status: draft. This document describes roles, layers and flows. It is descriptive: it names what each part must do and points to the specifications that already do it ([landscape.md](landscape.md)) and to what nobody does yet ([gaps.md](gaps.md)). It defines no wire formats.

## Roles

| Role | What it is | Who can fill it |
|---|---|---|
| **Person** | The human on whose behalf everything happens. | Anyone. |
| **User agent** | The person's agent. It takes intent, plans, calls providers, renders results, asks for consent and keeps records. It is to this architecture what the browser is to the web. | Self-hosted software, a hosted service, a device. The person chooses and can switch. |
| **Provider** | Anyone who offers information, services or products. A provider is reached through a **provider endpoint** and keeps its **data and logic** behind it. | A company, a freelancer, a public body, another person. |
| **Indexer** | A service that crawls published provider manifests and answers searches. | Many parties, interchangeable behind a common interface. |
| **Trust service** | A party that issues or checks identity, attestations or logs. | Certificate authorities, identity providers, eID schemes, transparency logs, accreditation bodies. |
| **Settlement rail** | A system that moves money. | Card networks, banks, stablecoin networks. |

A person can be a provider and a provider can run a user agent. The roles describe behaviour in an interaction, not kinds of organisation.

## System overview

```mermaid
flowchart LR
    person(["Person"])
    subgraph agent["User agent, owned by the person"]
        direction TB
        surface["Interaction surface<br/>intent · consent · rendered UI"]
        core["Planner and policy<br/>delegations · receipts · memory"]
    end
    subgraph providers["Providers, anyone"]
        direction TB
        endpoint["Provider endpoint<br/>manifest · capabilities · presentation"]
        backend["Data and logic<br/>databases · business rules"]
    end
    indexers["Indexers<br/>many, replaceable"]
    peers["Other people's user agents"]
    trust["Trust services<br/>identity · attestation · logs"]
    rails["Settlement rails<br/>cards · bank · stablecoin"]

    person <--> surface
    surface <--> core
    core -->|"search"| indexers
    indexers -->|"crawl"| endpoint
    core <-->|"capabilities, UI, transactions"| endpoint
    endpoint --- backend
    core <-->|"messages"| peers
    core -.-> trust
    endpoint -.-> trust
    core -.-> rails
    endpoint -.-> rails
```

## Layers

The layers are concerns, not a strict stack. Each has a short code that the [gap register](gaps.md) uses.

| Code | Layer | Responsibility |
|---|---|---|
| `ID` | Identity and delegation | Identify the person, the agent and the provider. Express, limit, revoke and audit what the agent may do for the person. |
| `COM` | Communication | Carry requests and results between a user agent and a provider endpoint, between agents, and between a user agent and an ordinary website. |
| `SEM` | Description and semantics | Describe what a provider offers and what a capability does, costs and changes, in terms a machine can check. |
| `DISC` | Discovery | Publish provider descriptions, resolve names, index, search, and supply evidence for selection. |
| `TXN` | Transactions | Agree on an offer, authorise payment, settle, issue a receipt, handle disputes. |
| `UI` | Presentation | Turn provider data into something the person can see and operate, and collect consent. |
| `DATA` | Data and logic | Bind the provider endpoint to databases and business rules; keep the person's own data and memory. |
| `SEC` | Security and trust | Cross-cutting: threat containment, reputation, accountability. |

### Identity and delegation (`ID`)

Three identities appear in every interaction: the person, the user agent acting for them, and the provider. The layer must let a provider answer four questions: which software is calling, for which person, with what authority, and can that authority be checked and withdrawn.

Existing specifications cover the simple case well: a named client may call one server with given scopes for one user (OAuth 2.1 as profiled by MCP), and an agent can sign its HTTP requests (Web Bot Auth). They cover the enterprise case, where both sides trust one authorisation server.

The cases beyond that are open. A person's self-chosen agent can identify itself under several specifications, one of them with reported adoption, but each provider decides whether to accept it (`GAP-ID-01`). Limits by amount or purpose exist for single settings such as payments, not in a form common to all providers (`GAP-ID-02`). Nothing settled was found for one place to see and revoke every delegation (`GAP-ID-03`) or for a way for a small operator's agent to be recognised as legitimate (`GAP-ID-04`).

### Communication (`COM`)

Three paths exist.

- **User agent to provider endpoint.** MCP for capabilities and resources. This is the default path.
- **Agent to agent.** A2A for tasks that another autonomous agent carries out.
- **User agent to website.** Reading pages, operating them, or calling page-declared tools (WebMCP). This is the fallback for providers without an endpoint, and it will remain common.

Open points are a minimal conformance tier for providers (`GAP-COM-01`), agents that act without a browser session (`GAP-COM-02`), and messaging between people through their agents (`GAP-COM-03`).

### Description and semantics (`SEM`)

A provider describes itself in a **manifest**: who it is, which endpoints it runs, which capabilities they offer. Several manifest formats exist (A2A Agent Card, MCP Server Card, AI Catalog) next to schema.org markup on ordinary pages.

What a capability *means* is less settled. schema.org has terms for services, availability, reservations and price quotes; none was found for deposits or cancellation terms, and in the commerce protocols appointments and quotes are at proposal stage (`GAP-SEM-01`). Side effects and required approval of a capability are declared in part and in different terms, and its cost is not (`GAP-SEM-02`). No protocol was found in which a person's agent broadcasts a need and receives offers (`GAP-SEM-03`).

### Discovery (`DISC`)

Discovery splits into three separable roles. Today's search engines perform all three at once; this architecture keeps them apart.

```mermaid
flowchart LR
    subgraph sPublish["1 · Publish: decentralised"]
        p1["Provider A<br/>own domain"]
        p2["Provider B<br/>own domain"]
        p3["Provider C<br/>hosted by a platform"]
    end
    subgraph sIndex["2 · Index: plural, replaceable"]
        i1["Indexer X"]
        i2["Indexer Y"]
    end
    subgraph sSelect["3 · Select: on the user's side"]
        ua["User agent<br/>policy · evidence · preferences"]
    end
    p1 --> i1
    p2 --> i1
    p2 --> i2
    p3 --> i2
    i1 -->|"common search API"| ua
    i2 -->|"common search API"| ua
    ua -.->|"verify at source"| p1
```

1. **Publish.** Each provider publishes a manifest under an identifier it controls, normally its own domain. HTTPS shows that it comes from there; a signature keeps that verifiable when others pass it on. No registration is needed. This is where the system is decentralised.
2. **Index.** Indexers crawl manifests and answer searches through a common interface. Indexing at scale needs capital and operations, so it will be done by a limited number of parties. The architecture requires that they are interchangeable, not that there are many.
3. **Select.** The user agent queries one or more indexers, verifies candidates at the source and chooses according to the person's interests. This is where neutrality is enforced: an agent that can switch indexers is not bound to any one ranking.

The lesson of earlier registries is that a directory survives only when a consuming tool resolves through it by default. Here the user agent is that consumer, on every task.

Open points are who runs open search and how it ranks (`GAP-DISC-01`), evidence beyond self-description (`GAP-DISC-02`), resistance to manipulation of agent choice (`GAP-DISC-03`), privacy of queries (`GAP-DISC-04`), and participants who have no domain (`GAP-DISC-05`).

### Transactions (`TXN`)

A transaction needs an agreed offer, proof that the person authorised it, a payment credential with limits, settlement, and a receipt. Offer and checkout verbs for retail goods exist (UCP, ACP). Proof of authorisation exists as signed mandates (AP2). Payment credentials for agents exist inside card-network programmes that require registered agents, and as stablecoin payments over HTTP (x402) that need no registration. A person can also hand the agent a virtual card with a limit; the card network then does not know that an agent is paying.

Open points are a payment credential for a self-chosen agent (`GAP-TXN-01`), a mature seller endpoint that does not depend on a large platform (`GAP-TXN-02`), and rules for liability and disputes (`GAP-TXN-03`).

### Presentation (`UI`)

Three ways of producing an interface are in use, and a user agent should support all of them.

| Approach | Who authors the pixels | Existing specification | Trade-off |
|---|---|---|---|
| Provider-authored UI | The provider ships HTML that runs in a sandbox inside the agent. | MCP Apps | Full brand control and rich interaction; works only on visual hosts; the provider still builds a UI. |
| Declarative UI | The provider or agent sends a component tree; the agent draws it with its own components. | A2UI | Native look, safer, adaptable to voice or small screens; needs a component catalogue both sides share. |
| Agent-generated UI | The agent generates the interface from typed data. | None | No provider effort at all; slow and inconsistent today; the provider has no say in presentation. |

The thesis of this project points at the third approach as the long-term default, with the first two as the provider's way to influence presentation. For that, a provider needs a portable way to say how its data may be shown (`GAP-UI-01`) and agents need a shared component vocabulary (`GAP-UI-02`).

Presentation is also where consent happens. A user agent has three kinds of surface:

- an **intent surface**, where the person says what they want;
- an **orchestration surface**, where the agent shows its plan, asks for approval and files receipts;
- a **direct-manipulation surface**, where the person operates rendered provider UI.

Parts of the orchestration surface are specified in single protocols, such as approval in AG-UI and receipts for purchases in AP2; no common form was found (`GAP-UI-03`). Further open points are view state and addressable views (`GAP-UI-04`), conformance of MCP Apps hosts (`GAP-UI-05`) and the lack of an open reference user agent (`GAP-UI-06`).

### Data and logic (`DATA`)

On the provider side this layer is the "agent ORM" of the thesis. The pattern that has emerged is: declare entities once, generate typed capabilities from them, and enforce permissions in the data layer instead of trusting the model. Open-source toolkits do this for SQL databases and for GraphQL. What is not standardised is how the capability layer receives the combined identity of agent and person and maps it to row and field rules (`GAP-DATA-01`).

On the person's side this layer holds memory, preferences, delegations and receipts. They must be exportable and importable between user agents; today that works mostly as copy and paste (`GAP-DATA-02`). Standards for user-owned storage are still immature (`GAP-DATA-03`).

### Security and trust (`SEC`)

See [Threat model](#threat-model) below. Open points are reputation that resists fake identities (`GAP-SEC-01`) and prompt injection (`GAP-SEC-02`).

## Inside the user agent

```mermaid
flowchart TB
    subgraph agent["User agent"]
        direction TB
        subgraph surfaces["Interaction surfaces"]
            intent["Intent<br/>text · voice"]
            orch["Orchestration<br/>plan preview · consent · receipts"]
            direct["Direct manipulation<br/>rendered provider UI"]
        end
        planner["Planner<br/>pluggable model"]
        policy["Policy engine<br/>approval modes · limits"]
        creds["Credential store<br/>keys · delegations · payment credentials"]
        memory["Personal data and memory<br/>portable"]
        renderer["Renderer<br/>sandboxed provider UI · declarative UI"]
        connectors["Connectors<br/>MCP · A2A · web fallback"]
        log["Audit log<br/>signed receipts"]
    end
    intent --> planner
    memory --> planner
    planner --> policy
    policy --> orch
    policy --> connectors
    creds --> connectors
    connectors --> renderer
    renderer --> direct
    connectors --> log
    log --> orch
```

| Component | Responsibility |
|---|---|
| Planner | Turns intent into steps. The model behind it is replaceable and is never the place where permissions are enforced. |
| Policy engine | Decides for each step whether it may run, needs confirmation or is refused, according to the approval mode and limits the person set. |
| Credential store | Holds the agent's keys, the delegations the person granted and any payment credentials. Nothing in it is readable by the planner. |
| Connectors | Speak MCP and A2A, and fall back to reading or operating websites. |
| Renderer | Displays provider-authored UI in a sandbox and draws declarative UI with the agent's own components. |
| Audit log | Records every consequential action with the provider's signed receipt. |
| Personal data and memory | What the agent knows about the person. Exportable in full. |

## Inside the provider endpoint

Participation is graded, so that a provider can start with files and add behaviour later. The levels are the basis of the planned [small-provider profile](../profiles/README.md).

| Level | What the provider runs | What agents can do |
|---|---|---|
| 0 · Described | Static manifest files on its own domain, next to its existing website. A signature is recommended, not required. | Find the provider, read who it is and what it offers. |
| 1 · Queryable | One stateless endpoint with read-only capabilities and no login. | Ask structured questions: catalogue, prices, opening hours, availability. |
| 2 · Transactional | Authenticated capabilities, offers and receipts, optional presentation. | Book, order and pay on the person's behalf. |

Behind the endpoint, capabilities are generated from declared entities and bound to the data layer's own permission rules. A capability declares whether it reads or writes, whether it costs money and whether it needs the person's confirmation.

## Reference flows

### Finding and booking a service

```mermaid
sequenceDiagram
    autonumber
    actor P as Person
    participant UA as User agent
    participant IX as Indexer
    participant PR as Provider endpoint
    participant TS as Trust service
    participant SR as Settlement rail

    P->>UA: "A plumber for Thursday, at most 150 EUR"
    UA->>IX: Structured search
    IX-->>UA: Candidates with evidence
    UA->>PR: Fetch signed manifest
    UA->>TS: Verify publisher and keys
    UA->>PR: Query availability and price
    PR-->>UA: Typed offer and presentation hints
    UA->>P: Render options and show the plan
    P->>UA: Approve one offer
    UA->>PR: Book, presenting a scoped delegation
    PR->>SR: Take the deposit
    PR-->>UA: Signed receipt
    UA->>P: Confirmation, receipt filed
```

| Step | Layer | Covered today by | Gap |
|---|---|---|---|
| 2–3 | `DISC` | A common search interface (ARD 1.0); vendor directories | `GAP-DISC-01`, `GAP-DISC-02`, `GAP-DISC-03` |
| 4–5 | `SEM`, `ID` | Signed Agent Cards, AI Catalog, web PKI | `GAP-DISC-05` |
| 6–7 | `COM`, `SEM` | MCP | `GAP-SEM-01`, `GAP-COM-01` |
| 8–9 | `UI` | MCP Apps, A2UI | `GAP-UI-01`, `GAP-UI-03` |
| 10 | `ID` | OAuth 2.1 scopes, signed mandates | `GAP-ID-01`, `GAP-ID-02` |
| 11 | `TXN` | Card-network agent programmes, x402 | `GAP-TXN-01` |
| 12–13 | `TXN`, `UI` | Receipts within AP2; nothing common | `GAP-UI-03` |

### A message between two people

```mermaid
sequenceDiagram
    autonumber
    actor A as Alice
    participant UA1 as User agent of Alice
    participant UA2 as User agent of Bob
    actor B as Bob

    A->>UA1: "Ask Bob whether Friday works"
    UA1->>UA1: Resolve the address of Bob's agent
    UA1->>UA2: Signed message on behalf of Alice
    UA2->>UA2: Admission control against Bob's policy
    UA2->>B: Show the request, or answer within the policy
    B->>UA2: Reply
    UA2-->>UA1: Signed reply
    UA1->>A: Present the answer
```

Nothing settled covers this flow (`GAP-COM-03`). Steps 2 to 4 need agent addressing, sender accountability and admission control. An individual Internet-Draft (PACE) and a community protocol (ANP Messaging) specify them, and no use of the draft was found; otherwise they exist as separate pieces (DKIM and DMARC, Web Bot Auth, proof of personhood). The flow also combines private data, untrusted content and an outbound channel, which is the most dangerous configuration in the threat model.

## Decentralisation and the ledger question

"Decentralised" here means three things: anyone can publish without permission, anyone can run any role, and a participant can move between operators without losing identity or data. Email, the web and AT Protocol reach this with open protocols, self-hosting and portability.

A blockchain is not required for any of it. The table states what each need requires and what a ledger would add.

| Need | Sufficient without a ledger | What a ledger adds |
|---|---|---|
| Authenticity of messages, manifests and mandates | Digital signatures (JWS, HTTP Message Signatures, VC Data Integrity); HTTPS for a file read directly at its own domain | Nothing |
| Global names and key discovery | DNS and web PKI, `.well-known`, identifiers of the `did:web` class, Agent Name Service | Something only where independence from DNS and certificate authorities is a hard requirement |
| Key history and audit trail | Transparency logs with witnesses | Little; at most an anchor for a hash |
| Delegation and revocation | The OAuth family, signed mandates, capability tokens, short-lived tokens | Nothing |
| Reputation and resistance to fake identities | Attributable attestations, verified accounts, eID | So far the evidence is negative |
| Payment between strangers without card onboarding | Card-network agent programmes, if both sides are enrolled | Plausible: stablecoin settlement |

The table is a synthesis of the sources in [landscape.md](landscape.md). No direct comparison of cost or latency was found, and the arguments of ledger proponents were not collected. The position that follows from it: signatures on everything that is passed on or has to be proved later, domain-anchored identifiers by default, transparency logs for registries and audit, and stablecoin settlement as one pluggable rail among several.

## Threat model

A personal agent with access to private data, exposure to untrusted content and an outbound channel has all three parts of what Simon Willison named the [lethal trifecta](https://simonwillison.net/2025/Jun/16/the-lethal-trifecta/). Prompt injection has no general fix at the model level. The architecture therefore aims to bound damage, not to prevent the attack.

- **Permissions live outside the model.** The policy engine and the provider's data layer enforce limits. The planner cannot read credentials.
- **Provider text is data.** Free text from manifests, tool results and messages is never treated as instruction. Fields that influence selection or action are typed.
- **Consequential actions need the approval mode the person chose.** Spending, sending and sharing are classified per capability.
- **Provider UI is sandboxed.** It cannot reach the agent's credentials, memory or other providers' views.
- **Everything consequential leaves a receipt.** What happened can be reconstructed and disputed.
- **Secure defaults.** A user agent that is self-hosted must not be reachable from the internet or run tools on the host without a sandbox unless the person changes that deliberately.

## Coexistence with the human web

Most providers will not run an endpoint for years. A user agent therefore needs the web fallback, and a provider profile has to start from what the provider already publishes. The levels above are ordered so that level 0 can be generated from an existing website by the tools the provider already uses.

A user agent that operates ordinary websites needs no cooperation from providers, and that is also why this path creates no uniform provider interfaces. What only a cooperative interface can give is verifiable consent, receipts, structured discoverability and an entry for providers without a platform. Those are the places where this architecture concentrates.

## Open questions

- Should the three presentation approaches be unified under one provider-side contract, or stay separate with bridges?
- Which identifier is the default for a person without a domain?
- What is the smallest evidence set an indexer should expose so that selection does not rest on self-description?
- How does a provider's agent reach a person asynchronously without becoming a spam channel?
- What makes a provider adopt level 0 if no large assistant consumes it yet?
