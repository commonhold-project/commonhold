# Prior art

**Snapshot: 2026-12-02.** The thesis of this project is not new. This page records who stated it before, which earlier attempts failed and why, what the strongest objections are, and how this project relates to the efforts closest to it.

Statements are paraphrased. Please read the linked source before quoting anyone.

## Who has stated the thesis

| When | Who | What they said | Source |
|---|---|---|---|
| 2023-11 | Bill Gates | People will not need different apps for different tasks; agents will replace search sites and many e-commerce sites; no standard protocol for agents exists yet. | [GatesNotes](https://www.gatesnotes.com/AI-agents) |
| 2025-05 | Microsoft (Build) | An "open agentic web" as the guiding vision; NLWeb positioned to play a role similar to HTML. | [Microsoft blog](https://blogs.microsoft.com/blog/2025/05/19/microsoft-build-2025-the-age-of-ai-agents-and-building-the-open-agentic-web/) |
| 2025-05 | The Browser Company | Web pages will no longer be the primary interface. | [Letter to Arc members](https://browsercompany.substack.com/p/letter-to-arc-members-2025) |
| 2025-07 | Yang et al. | "Agentic Web: Weaving the Next Web with AI Agents", the paper that named the field. It describes agent-readable services, agent registries and an economy in which services compete to be chosen by agents. | [arXiv 2507.21206](https://arxiv.org/abs/2507.21206) |
| 2025 | ANP authors | A white paper on agents replacing traditional software and on universal interconnection of agents. | [arXiv 2508.00007](https://arxiv.org/abs/2508.00007) |
| 2025 | MIT Project NANDA | A lean index that resolves to verifiable facts about an agent. | [arXiv 2507.14263](https://arxiv.org/abs/2507.14263) |
| 2025 | Academic authors | An "Agentic Web Interface" in place of human GUIs. | [arXiv 2506.10953](https://arxiv.org/abs/2506.10953) |
| 2026 | Academic authors | An agent-first web with a dual-layer architecture; states that the human web does not disappear. | [arXiv 2606.19116](https://arxiv.org/abs/2606.19116) |
| 2026 | Cloudflare, a16z | Agents as a "second audience" of the web; a "B2A economy". | [Cloudflare](https://blog.cloudflare.com/agentic-web/), [a16z](https://a16z.com/welcome-to-the-b2a-economy/) |
| 2026-11 | MIT Technology Review | "The agentic web is here." | [MIT Technology Review](https://www.technologyreview.com/2026/11/02/1147846/the-agentic-web-is-here/) |

Two observations.

- **Almost all academic work describes coexistence, not replacement.** The plain replacement statements come from parties without a web business of their own. Platform operators speak of a complement.
- **No project was found that combines every element** (a personal agent per person, a uniform provider protocol, an open index, generative UI, explicit replacement of web and apps, decentralisation) under one name. The search was limited, and sources in Chinese were not covered.

## Earlier attempts

| Period | Attempt | What it promised | What happened |
|---|---|---|---|
| 1987 | Apple Knowledge Navigator | A software agent that manages calls and assembles data. | Stayed a concept video. ([Wikipedia](https://en.wikipedia.org/wiki/Knowledge_Navigator)) |
| 1990–2002 | General Magic, Telescript | Mobile agents travelling between servers. | Devices did not sell; the supporting infrastructure did not exist. ([Wikipedia](https://en.wikipedia.org/wiki/General_Magic)) |
| 1996–2005 | FIPA standards | Interoperable multi-agent systems. | Never gained the commercial support that was expected. ([Wikipedia](https://en.wikipedia.org/wiki/Foundation_for_Intelligent_Physical_Agents)) |
| 2001 | Semantic Web | Personal agents that book appointments across providers using annotated data. | Large-scale annotation was expensive and no economic model paid for it. ([arXiv 2507.10644](https://arxiv.org/html/2507.10644v4), [Metacrap](https://people.well.com/user/doctorow/metacrap.htm)) |
| 2000–2006 | UDDI public registry | A global directory of web services, run by IBM, Microsoft and SAP. | Shut down in January 2006 with about 50,000 entries; survived only inside companies. ([InfoWorld](https://www.infoworld.com/article/2215182/microsoft-ibm-sap-discontinue-uddi-registry-effort.html)) |
| 2016–2017 | Chatbots, conversational commerce | Bots as the new apps. | Language ability was too weak; the hype collapsed. ([The Ringer](https://www.theringer.com/2017/4/18/16044558/the-chatbot-revolution-is-on-hold-2235b937f75c)) |
| 2017– | WeChat Mini Programs | One interface, thin provider modules, built-in identity and payment. | Works at very large scale, as one vendor's closed platform. ([Wikipedia](https://en.wikipedia.org/wiki/WeChat)) |
| 2022– | ONDC and Beckn (India) | An open, decentralised commerce network. | About 14 million transactions a month in October 2024; retail orders fell when subsidies were cut. ([Business Standard](https://www.business-standard.com/companies/news/ondc-retail-decline-incentive-cuts-service-fee-growth-mobility-logistics-125032700419_1.html)) |

### Lessons

1. **Earlier attempts failed on incentives, not on technology.** Language models remove one historical cause entirely (agents were too weak) and soften a second (manual annotation). Provider incentives, discovery, trust and the economic layer remain open.
2. **The index failed in every generation.** A survey calls this the discovery-centralisation trap: directory facilitators, UDDI, schema.org with SPARQL, the MCP Registry and A2A Agent Cards are successive centralised discovery attempts, and none has scaled on the open web ([arXiv 2507.10644](https://arxiv.org/html/2507.10644v4)).
3. **A registry needs a consumer that resolves through it by default.** UDDI had none. Package registries and podcast directories lasted because a tool used them on every run.
4. **Closed platforms prove demand and show the price.** The pattern works when one party owns everything.

## Objections

**The human-facing surface is the business.** Advertising inventory, upselling, brand and first-party data live on the page. Benedict Evans argues that nobody wants to be someone else's API call ([Benedict Evans](https://www.ben-evans.com/benedictevans/2026/2/19/how-will-openai-compete-nkg2x)). Eric Seufert calls independent shopping agents mostly a mirage ([Mobile Dev Memo](https://mdm.co/agentic-commerce-is-a-mirage/)). Platforms act accordingly: Amazon blocked a large third-party shopping agent in September 2026 ([PPC Land](https://ppc.land/amazon-blocks-metas-muse-ai-agent-from-shopping-on-its-site/)), and Walmart ended a pilot of in-chat checkout because it converted about a third as well as a click through to its own site ([The Paypers](https://thepaypers.com/payments/news/walmart-drops-openai-checkout-and-deploys-sparky-on-ai-platforms)).

**The agent vendor becomes the new gatekeeper.** Ben Thompson expects most people to have exactly one agent, which then aggregates demand the way search did ([Stratechery](https://stratechery.com/2026/apps-agents-and-aggregation/)).

**A universal personal agent is the worst case for security.** Access to private data, exposure to untrusted content and an outbound channel together are what Simon Willison calls the lethal trifecta ([Simon Willison](https://simonwillison.net/2025/Jun/16/the-lethal-trifecta/)). Prompt injection has no general fix.

**Liability is unsettled.** No established legal framework covers damage along chains of agents across borders.

**People still want to look.** Jakob Nielsen expects the GUI to be demoted, not to disappear ([Intent UX](https://jakobnielsenphd.substack.com/p/intent-ux)). In a Google study, generated interfaces were preferred over plain markdown in most comparisons, but pages designed by people were still chosen more often than generated ones, and generation took a minute or two ([paper](https://generativeui.github.io/static/pdfs/paper.pdf)).

**The data show a research channel, not yet a buying channel.**

- AI-referred traffic to US retailers rose by 393% year on year in the first quarter of 2026 ([TechCrunch](https://techcrunch.com/2026/04/16/ai-traffic-to-us-retailers-rose-393-in-q1-and-its-boosting-their-revenue-too/)).
- Purchases completed by agents were well under 1% of transactions on Black Friday 2026, and about 80% of those went through ordinary checkout pages instead of agent protocols ([Agent Commerce newsletter](https://agentcommerce.substack.com/p/black-friday-2026-what-the-agentic)). These figures come from fraud-prevention vendors with undisclosed samples.
- Bots made up 57% of HTML requests in mid-2026, but most of them are crawlers, not agents acting for a user ([The Decoder](https://the-decoder.com/cloudflare-ceo-says-the-webs-future-is-pay-to-crawl-as-bots-overtake-human-traffic/)).

**Agents can use ordinary websites.** In August 2026 a US appeals court vacated an injunction against a browser agent, reasoning on the facts of that case that a user-directed agent in the user's own browser is the user's access ([Jones Day](https://www.jonesday.com/en/insights/2026/09/ninth-circuit-vacates-cfaa-injunction-against-perplexitys-comet-ai-agent)). An agent that drives a browser needs no cooperation from providers, which weakens the case for uniform provider interfaces.

This project's answer to these objections is in [vision.md](vision.md#strong-form-and-working-assumption) and [architecture.md](architecture.md#coexistence-with-the-human-web): plan for coexistence, concentrate on what a browser-driving agent cannot provide, and require that each profile pays off for a provider on the first day.

## Related efforts

| Effort | What it is | Relation to this project |
|---|---|---|
| [Agent Network Protocol](https://github.com/agent-network-protocol/AgentNetworkProtocol) | An open agent-to-agent protocol on W3C DIDs with `.well-known` discovery. | Closest on the decentralised side. A protocol; this project is a map and profiles. No generative UI. |
| [World Wide Agentic Web](https://github.com/cognizant-ai-labs/agentic-web) (Cognizant AI Lab; lists Mozilla and Project NANDA among its supporters) | An MVP profile for user-chosen agents and discoverable small businesses, published November 2026. | Closest in goal. Authored by one vendor and tied to its agent-definition format. Worth following and contributing to. |
| [Personal Agent Protocol "Poppy"](https://sierra.ai/blog/releasing-poppy) (Sierra, with Meta among the design partners) | A protocol for the relationship between a personal agent and a business. | Covers the same relationship from the side of a large agent vendor. Apache-2.0; no foundation or governance process stated at the time of the snapshot. |
| [AAIF Taxonomy & Landscape](https://github.com/aaif/ws-taxonomy-landscape/blob/main/charter/charter.md) | Glossary and ecosystem map for AAIF's working groups, also meant as a guide for enterprise CTOs and CIOs. | Overlaps with the landscape here. Contributions should flow upstream where possible. |
| [IETF `agentproto`](https://datatracker.ietf.org/group/agentproto/about/) | Dialogue management and an informational reference architecture. | Covers one layer; excludes human-to-agent UI. |
| [W3C Agentic Web Working Group (proposed)](https://w3c.github.io/charter-drafts/2026/agenticweb-wg.html) | Site capabilities for agents in the browser. | Narrower definition of "agentic web" than the scope here. |
| [agentic-standards-map](https://frmoretto.github.io/agentic-standards-map/) | An independent tracker of agent standards. | A comparable map. Its scope and maintenance state were not reviewed. |
