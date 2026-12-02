# Vision

## The thesis

Many systems built in the past decades exist only as an interface between the digital world and a human. Websites and web apps are the clearest case: they take a provider's structured data (information, services, products) and present it so that people can read it and act on it. An AI agent that can retrieve, reason, act and render makes that per-provider presentation layer optional. The same reasoning extends to any exchange of information between people, or between a person and a machine.

From this follow six statements.

1. **One agent per person, at least.** Every person has a personal agent that acts on their behalf.
2. **Uniform interfaces.** Agents and data providers exchange information through shared interfaces and protocols that are built for that purpose alone.
3. **The agent is the human interface.** Depending on the task it shows text, images or interactive surfaces, up to something that behaves like an app.
4. **Technical layers beneath.** Databases, a typed mapping between data and agent capabilities (an "agent ORM"), backend logic and authentication are necessary layers. They are not what the person sees.
5. **Every provider serves the same interfaces.** Anyone who offers information, services or products implements them, and is thereby found through an index by everyone else.
6. **It covers the ordinary cases.** Websites, services, e-commerce, information exchange and messaging.

In the end, a single dynamic system is enough for any digital exchange between people, or between people and machines.

## Strong form and working assumption

The **strong form** of the thesis says that human-facing websites and apps become unnecessary. This project treats the strong form as a direction, not as a forecast.

The **working assumption** is coexistence. Published research on the agentic web expects the human web to continue, and the evidence of 2026 shows agents as a research and referral channel far more than as a buying channel (see [prior-art.md](prior-art.md)). Everything specified here must therefore work while most providers still run websites, and must give a provider a benefit on the first day at close to zero cost.

## Where this project stands

The field has two possible outcomes.

- **Centralised.** A few assistant vendors each own the agent, the directory of providers, the ranking, the wallet and the advertising. This variant is shipping and growing.
- **Open.** A person chooses and owns their agent, any provider can be reached by any agent, and the index is plural. All building blocks for this exist, but nobody assembles them on the user's side.

This project works for the open outcome. It takes the side of the two parties that have no seat in the existing forums: the **person who wants to choose and own their agent**, and the **small provider** that is not on a large platform.

## Principles

1. **Compose, do not invent.** Use existing specifications wherever one exists. A new format needs proof that nothing existing can be profiled to do the job.
2. **Decentralised by publication.** Every participant publishes a self-description under an identifier they control. Nobody needs permission to take part.
3. **Plural index.** Indexing is a role that many parties can fill behind a common interface. No design may depend on a single index.
4. **The user agent belongs to the person.** Its keys, delegations, memory and receipts are portable. Switching agents must not mean starting over.
5. **Selection happens on the user's side.** The agent ranks and chooses according to the person's interests, using verifiable evidence in preference to a provider's own description of itself.
6. **Structured before free text.** Whatever influences an agent's choice or action should be typed and checkable. Free text from a provider is data, never an instruction.
7. **Consent and receipts are first-class.** Every consequential action has an approval mode the person chose and leaves a durable record.
8. **Neutral towards payment rails.** Cards, bank transfers and stablecoins are interchangeable rails. None is structural.
9. **No ledger dependency.** Signatures, DNS and web PKI, federation and transparency logs provide what is needed. A blockchain is one optional settlement rail. See [architecture.md](architecture.md#decentralisation-and-the-ledger-question).
10. **Running code decides.** Normative text needs a reference implementation and a conformance test.
11. **Evidence over enthusiasm.** Claims are dated and sourced, vendor-reported figures are marked, and unknowns are named.

## Use cases

| Use case | What already works (December 2026) | What is missing |
|---|---|---|
| Information (the classic website) | Agents read pages; providers can publish machine-readable manifests and MCP endpoints | A minimal profile for small providers; a way to be found that does not depend on one assistant's directory |
| Services (appointments, quotes, bookings) | Retail checkout protocols exist | Semantics for availability, quotes, deposits and cancellation |
| E-commerce | UCP, ACP, AP2 and card-network programmes, mostly inside large platforms | A seller endpoint independent of those platforms; a payment credential for a self-chosen agent |
| Information exchange between organisations | A2A in enterprise use | Delegation across trust domains |
| Messaging between people | Email as a universal substrate; A2A between organisational agents | Any specification for "my agent talks to your agent on our behalf", including sender accountability and admission control |

Details and sources are in [landscape.md](landscape.md) and [gaps.md](gaps.md).

## What would count as success

- A second, independent party implements one of the [profiles](../profiles/README.md) and passes its tests.
- A standards body cites or absorbs the map or a profile.
- A small provider becomes reachable by more than one independent agent by publishing a handful of files.

Stars are not a criterion.
