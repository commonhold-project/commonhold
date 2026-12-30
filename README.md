<img src="assets/logo.svg" width="96" alt="Commonhold logo">

# Commonhold

**An open architecture and profiles for the agent web.**

Commonhold is a vendor-neutral reference architecture, standards map and gap register for an internet whose human interface is a personal AI agent. It is written from the side of user-owned agents and small providers. Why it is called that is explained in [About the name](#about-the-name).

Status: early draft, request for comments. Landscape data is a snapshot of **2026-12-22**.

## The thesis

Most websites and apps are a presentation layer between a provider's structured data and a human. Once a person has an AI agent that can retrieve, act and render, that layer no longer has to be built once per provider.

1. Every person has at least one personal agent.
2. Providers of information, services and products expose uniform, agent-facing interfaces.
3. The agent is the human interface. It renders text, images and interactive UI on demand.
4. Providers are found through an open index, not through one company's catalogue.
5. Identity, delegation, data and business logic are the layers beneath: necessary, standardised, invisible.

Taken to its end, one dynamic system carries any digital exchange between people, and between people and machines. The full statement is in [docs/vision.md](docs/vision.md).

## Why this repository exists

The thesis is not new, and most of its building blocks exist. The field it belongs to is usually called the agentic web. What is missing is the open, user-side assembly.

- **The protocol core has consolidated.** MCP (agent to tool) and A2A (agent to agent) are both governed by the Agentic AI Foundation under the Linux Foundation.
- **The edges are fragmented or unowned.** Open search and ranking, identity and delegation for a *personal* agent, a portable presentation contract, semantics for services and quotes, neutral access to payment rails, and person-to-person messaging through agents have no settled standard.
- **Standards bodies scope several of these out.** IETF DAWN excludes internet-wide indexing in its initial phase, IETF agentproto excludes human-to-agent UI, the draft W3C Agentic Web charter excludes agents that call a site directly, without a browser, and NIST has deferred consumer-owned agents.
- **The centralised variant already ships.** One assistant, its own directory, its own ranking, its own wallet.

Sources for each statement are in [docs/landscape.md](docs/landscape.md) and [docs/prior-art.md](docs/prior-art.md).

## What this project does

| Deliverable | State |
|---|---|
| [Reference architecture](docs/architecture.md): roles, layers, flows | Draft |
| [Standards landscape](docs/landscape.md): which specification covers which layer, with status, governance and reported adoption | Draft, dated snapshot |
| [Gap register](docs/gaps.md): what no specification covers, with evidence and who has scoped it out | Draft |
| [Profiles](profiles/README.md): conformance profiles composed only from existing specifications, for small providers and for user-owned agents | In preparation; [first draft](profiles/small-provider/profile.md) for small providers |
| Reference implementations and conformance tests for each profile | Started with a [generator, a check](profiles/small-provider/README.md) and a [WordPress plugin](profiles/small-provider/wordpress/README.md) for level 0 of the small-provider profile, and a [second plugin](profiles/small-provider/wordpress/level-1.md) and a [check](profiles/small-provider/README.md#checking-level-1) for level 1. For level 2 there are a [third plugin](profiles/small-provider/wordpress/level-2.md), only for test websites, and a [check](profiles/small-provider/README.md#checking-level-2) |

## What this project does not do

- It does not define a new wire protocol, agent format, token or ledger.
- It does not operate a central index.
- It does not compete with MCP, A2A or the work at AAIF, IETF and W3C. It maps that work and builds on it.
- It does not assume that the human web disappears. Everything here has to work while most providers still run websites.

## Architecture at a glance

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

| Layer | Question it answers | Existing building blocks | Main open gap |
|---|---|---|---|
| Identity and delegation | Who acts for whom, with what authority? | OAuth 2.1 (MCP profile), Web Bot Auth, DIDs and VCs, signed mandates | The personal agent as a principal; scoped, revocable, auditable delegation |
| Communication | How do agents talk to providers and to each other? | MCP, A2A, WebMCP | A minimal provider profile; messaging between people through agents |
| Description and semantics | What does a provider offer, in machine terms? | Agent Cards, Server Cards, AI Catalog, schema.org | Services, quotes, availability; shared vocabularies |
| Discovery | How is a provider found? | `.well-known` publication, MCP Registry, ARD, DAWN, ANS | Open search and ranking; evidence; manipulation resistance |
| Transactions | How are orders placed and paid? | UCP, ACP, AP2, x402, card-network agent programmes | Non-retail flows; neutral access to payment credentials |
| Presentation | How does the person see and act? | MCP Apps, A2UI, AG-UI | A portable presentation contract; consent and receipt objects; an open reference user agent |
| Data and logic | What sits behind the endpoint, and what does the person own? | MCP database toolkits, Linked Web Storage, AT Protocol | Binding delegation to data rules; portable memory |
| Security and trust | What goes wrong, and who is accountable? | OWASP guidance, protocol security sections | Reputation; containment of prompt injection |

## Documents

- [Vision](docs/vision.md): the thesis, the working assumptions and the principles.
- [Architecture](docs/architecture.md): roles, layers, reference flows, the position on decentralisation and ledgers.
- [Landscape](docs/landscape.md): the standards map.
- [Gaps](docs/gaps.md): the gap register.
- [Reviewing the landscape](docs/review.md): what a check against the primary sources involves, and the record of reviews.
- [Prior art](docs/prior-art.md): who stated the thesis before, what failed earlier and why, and the strongest objections.
- [Roadmap](docs/roadmap.md): stages and exit criteria.
- [Glossary](docs/glossary.md).

## Contributing

Corrections to the landscape are the most useful contribution right now: a stale version number, a missing specification, a claim without a primary source. Confirming that an entry is correct helps just as much; [docs/review.md](docs/review.md) describes how. Comments on the draft of the [small-provider profile](profiles/small-provider/profile.md) are welcome as well, and so is a second implementation of it. See [CONTRIBUTING.md](CONTRIBUTING.md) and [GOVERNANCE.md](GOVERNANCE.md).

## Licence

Code and schemas are licensed under [Apache-2.0](LICENSE). Documentation and specification prose are licensed under [CC-BY-4.0](LICENSE-docs).

## About the name

Commonhold is a form of property ownership in England and Wales. Each owner holds their own unit outright, and the parts everyone shares are owned and managed by an association of those owners. There is no landlord above them.

That is the arrangement this project wants for the agent web. A person owns their agent, with its keys, memory and records. A provider owns its presence, under an identifier it controls. The protocols and profiles between them are the common parts, and no single company is the landlord.
