# Standards landscape

**Snapshot: 2026-12-02.** This page maps existing specifications to the layers of the [reference architecture](architecture.md). What none of them covers is in the [gap register](gaps.md).

How to read it:

- "Status" is the latest version or maturity that could be found on the snapshot date.
- "Reported adoption" marked † is reported by the vendor or by a party with a commercial interest and has not been independently confirmed.
- The page was compiled from desk research. Entries have not yet been checked against the primary source by a second reader. Corrections are welcome; see [CONTRIBUTING.md](../CONTRIBUTING.md).

## Communication (`COM`)

| Specification | Purpose | Status | Governance, licence | Reported adoption | Source |
|---|---|---|---|---|---|
| Model Context Protocol (MCP) | Agent to tool and data | Spec `2026-07-28`, a stateless redesign with breaking changes; next revision targeted for 2027-03-30 | Agentic AI Foundation (AAIF), Linux Foundation; two lead maintainers decide, seats held by individuals; Apache-2.0 | More than 5 billion SDK downloads † | [MCP blog](https://blog.modelcontextprotocol.io/posts/mcp-turns-two/), [changelog](https://modelcontextprotocol.io/specification/2026-07-28/changelog), [governance](https://modelcontextprotocol.io/community/governance) |
| Agent2Agent (A2A) | Agent to agent, task-based | v1.0.0 (2026-03-12), current v1.0.1 | AAIF since August 2026; technical steering committee of company representatives; Apache-2.0 | More than 150 supporting organisations † | [Linux Foundation](https://www.linuxfoundation.org/press/a2a-protocol-surpasses-150-organizations-lands-in-major-cloud-platforms-and-sees-enterprise-production-use-in-first-year), [governance](https://github.com/a2aproject/A2A/blob/main/GOVERNANCE.md) |
| Agent Network Protocol (ANP) | Agent to agent over DIDs, with protocol negotiation | "ANP 1.2"; meta-protocol and authorisation parts still draft | ANP community with a W3C Community Group (not standards-track); Apache-2.0 | No third-party adopters documented | [ANP](https://github.com/agent-network-protocol/AgentNetworkProtocol), [W3C CG](https://www.w3.org/community/agentprotocol/) |
| AGNTCY (OASF, Directory, SLIM, Identity) | Infrastructure around A2A and MCP: schema, directory, messaging, identity | OASF 1.1.0, SLIM 1.0 | Linux Foundation project started by Cisco, outside AAIF; Apache-2.0 | Webex, Splunk † | [AGNTCY docs](https://docs.agntcy.org/) |
| WebMCP | A web page declares tools to an agent in the browser | W3C Community Group draft (2026-11-13); Chrome origin trial | W3C Web Machine Learning CG; input to a proposed Agentic Web Working Group | Little production use; not implemented in Firefox or Safari | [Chrome for Developers](https://developer.chrome.com/docs/ai/webmcp), [draft charter](https://w3c.github.io/charter-drafts/2026/agenticweb-wg.html) |
| NLWeb | Natural-language endpoint for a website | Unversioned proof of concept; last push 2026-08-11 | Microsoft repository; MIT | Limited | [NLWeb](https://github.com/nlweb-ai/NLWeb) |
| llms.txt | A text file that points language models to a site's content | Informal proposal | No body | On roughly 6–12% of sites; 97% of files were never requested | [Ahrefs study](https://ahrefs.com/blog/llmstxt-study/), [llmstxt.org](https://llmstxt.org/) |
| Agent Skills, AGENTS.md | File formats for agent instructions | Unversioned | AAIF | AGENTS.md in more than 60,000 projects † | [agents.md](https://agents.md/) |
| IETF `agentproto` | Dialogue management beneath MCP and A2A | Working group chartered October 2026; proposed standard planned for March 2028 | IETF | None yet | [IETF](https://datatracker.ietf.org/group/agentproto/about/) |

Dormant or absorbed: IBM's Agent Communication Protocol merged into A2A in August 2025 ([LF AI & Data](https://lfaidata.foundation/?p=7689)). Agent Protocol (AI Engineer Foundation), AITP, agents.json, Agora and AGNTCY's own Agent Connect Protocol show no current activity.

## Description and discovery (`SEM`, `DISC`)

| Specification | Purpose | Status | Governance, licence | Reported adoption | Source |
|---|---|---|---|---|---|
| A2A Agent Card | Self-description of an agent at `/.well-known/agent-card.json` | Stable in A2A 1.0, can be signed | AAIF; Apache-2.0 | 811 agents in the only public A2A registry found (2026-12-01) | [A2A specification](https://a2a-protocol.org/latest/specification/), [a2aregistry.org](https://a2aregistry.org/) |
| MCP Server Cards | Self-description of an HTTP MCP server, readable before connecting | SEP-2127 is final on the extensions track; the extension itself is listed as beta | MCP at AAIF | Not known | [SEP-2127](https://modelcontextprotocol.io/seps/2127-mcp-server-cards.md) |
| AI Catalog | One file per domain at `/.well-known/ai-catalog.json` that lists a publisher's agents, servers and other artefacts | v0.9, release candidate for 1.0 | Working repository maintained by the Linux Foundation | Not known | [AAIF blog](https://aaif.io/blog/the-missing-layer-in-ai-interoperability-discovery) |
| Agentic Resource Discovery (ARD) | Common search interface for registries that crawl manifests | v0.91, "proposal" | Started by Google; Apache-2.0 | Not known | [ARD specification](https://raw.githubusercontent.com/ards-project/ard-spec/main/spec/ard.md) |
| MCP Registry | Namespace and metadata for MCP servers | Still "preview" | MCP project (AAIF) | About 53,000 names, 70 with a verified publisher | [MCP Registry](https://modelcontextprotocol.io/registry/about.md), [API Tracker](https://apitracker.io/mcp-statistics/2026-11-01) |
| AGNTCY Agent Directory | Peer-to-peer directory on a distributed hash table | v1.x | Linux Foundation, Cisco | One Cisco instance, Webex † | [AGNTCY blog](https://blogs.agntcy.org/technical/2026/02/19/dir-v1.html) |
| NANDA Index | Lean index that resolves to verifiable agent facts | Reference implementation | Led by MIT | Not known | [arXiv 2507.14263](https://arxiv.org/abs/2507.14263) |
| IETF DAWN | Name-based first discovery over DNS | Working group chartered October 2026; excludes open-ended search and internet-wide indexing | IETF | None yet | [IETF](https://datatracker.ietf.org/group/dawn/about/) |
| Agent Name Service (ANS), DNS-AID | Names, certificates and a public log for agents | Individual Internet-Drafts; ANS is a Linux Foundation project since 2026-11-10 | IETF (not adopted by a working group); Linux Foundation | A GoDaddy service † | [Linux Foundation](https://www.linuxfoundation.org/press/linux-foundation-welcomes-agent-name-service-to-bring-verifiable-identity-and-discovery-to-ai-agents) |
| ERC-8004 | On-chain identity, reputation and validation registries | EIP status "Draft"; on Ethereum mainnet since 2026-01-29 | Permissionless smart contracts | 2.24 million registrations; 3–15% have a reachable endpoint; 59–91% of reviewers show coordinated behaviour | [arXiv 2606.26028](https://arxiv.org/abs/2606.26028), [EIP-8004](https://eips.ethereum.org/EIPS/eip-8004) |

Hyperscaler agent registries (Google, AWS, Microsoft) are catalogues of one organisation's own agents, not public indexes ([Microsoft Learn](https://learn.microsoft.com/en-us/entra/agent-id/agent-registry-convergence)).

Who provides the index in practice: general web search APIs are being withdrawn in favour of grounding features tied to the vendors' own agent platforms ([The Register](https://www.theregister.com/2025/05/15/bing_search_apis_retired/)); for commerce the index is a feed that merchants submit to each assistant ([OpenAI](https://developers.openai.com/commerce/specs/feed), [Shopify](https://www.shopify.com/news/ai-commerce-at-scale)). Each assistant is a closed ranking authority.

## Identity and delegation (`ID`)

| Specification | Purpose | Status | Governance | Reported adoption | Source |
|---|---|---|---|---|---|
| OAuth 2.1 with the MCP profile (Client ID Metadata Documents, RFC 9728, RFC 8707) | A named client calls one server with scopes for one user | OAuth 2.1 still a draft (-17); normative in MCP | IETF OAuth WG; MCP | Wherever MCP authorisation is used | [MCP specification](https://modelcontextprotocol.io/specification/latest/basic/authorization) |
| Identity Assertion Grant (ID-JAG), Cross App Access | Enterprise-managed authorisation across applications | IETF working-group document; stable MCP extension | IETF; Okta | More than 25 adopters † | [Okta](https://www.okta.com/newsroom/press-releases/okta-announces-cross-app-access-partners/) |
| WIMSE AIMS | Profile of workload identity for agents (SPIFFE, OAuth, token exchange); defines no new protocol | Working-group draft -01, informational | IETF WIMSE | Not known | [IETF](https://datatracker.ietf.org/doc/html/draft-ietf-wimse-aims) |
| Vendor agent identity: Microsoft Entra Agent ID, Google Agent Identity, AWS AgentCore Identity | Enterprise identity for agents as workloads | Entra Agent ID is generally available | Proprietary | Enterprise use; no independent figures | [Microsoft Learn](https://learn.microsoft.com/en-us/entra/agent-id/whats-new-agent-id) |
| Web Bot Auth | An agent signs its HTTP requests; keys are published in a directory | Working-group draft -01 (2026-10-29) | IETF `webbotauth` | Cloudflare, Visa, OpenAI's agent † | [IETF](https://datatracker.ietf.org/doc/html/draft-ietf-webbotauth-httpsig-protocol) |
| W3C DID 1.1, Verifiable Credentials 2.0 | Decentralised identifiers and signed claims | DID 1.1 is a Candidate Recommendation; VC 2.0 is a Recommendation | W3C | Profiles for agents exist only as community drafts | [W3C](https://www.w3.org/standards/history/did-1.1/) |
| AP2 with Verifiable Intent | Signed mandates as proof of what the person authorised | AP2 v0.2.0 (2026-04-28); handed to the FIDO Alliance, which has published no specification yet | Google repository, Apache-2.0; FIDO Alliance | Mastercard pilots † | [FIDO Alliance](https://fidoalliance.org/fido-alliance-to-develop-standards-for-trusted-ai-agent-interactions/) |

The NIST project on agent identity starts with an enterprise scenario and defers consumer-owned agents to a later phase ([NCCoE](https://pages.nist.gov/nccoe-ai-identity/summary-of-comments.html)). The OAuth working group lists 17 competing individual drafts on agent delegation, none adopted ([IETF OAuth WG](https://datatracker.ietf.org/wg/oauth/documents/)).

## Transactions (`TXN`)

| Specification | Purpose | Status | Governance, licence | Reported adoption | Source |
|---|---|---|---|---|---|
| Universal Commerce Protocol (UCP) | Commerce verbs: catalogue, cart, checkout, order | `v2026-08-25` | Google and Shopify hold permanent seats; Google holds proxy votes for open council seats until December 2028; Apache-2.0; no foundation | Checkout in Google AI Mode and Gemini in the US and, since 2026-11-04, rolling out in Canada; active by default for eligible Shopify stores †. A scan by Originality.ai, reported in May 2026, found 26 public implementations among more than 3 million websites | [ucp.dev](https://ucp.dev/), [governance](https://github.com/Universal-Commerce-Protocol/.github/blob/main/GOVERNANCE.md), [Google](https://blog.google/intl/en-ca/products/explore-get-answers/a-new-way-to-shop-introducing-a-more-intuitive-agentic-shopping-experience-for-consumers-and-retailers-in-canada/), [Shopify](https://help.shopify.com/en/manual/online-sales-channels/agentic-storefronts/google), [PPC Land](https://ppc.land/only-26-sites-have-implemented-ucp-and-the-big-names-arent-among-them/) |
| Agentic Commerce Protocol (ACP) | Product feed, cart, checkout and orders between an assistant and a merchant | `2026-04-17`, "beta" | OpenAI and Stripe as founding maintainers, who appoint the steering committee and hold a veto; Meta is listed as a third maintainer; Apache-2.0; no foundation | OpenAI said on 2026-03-24 that the first version of ChatGPT Instant Checkout was not flexible enough, and lets merchants use their own checkout | [ACP](https://github.com/agentic-commerce-protocol/agentic-commerce-protocol), [OpenAI](https://openai.com/index/powering-product-discovery-in-chatgpt/) |
| Personal Agent Protocol ("Poppy") | Relationship between a personal agent and a business | 1.0 (2026-11-14); draft 1.1 in progress | Announced by Sierra with design partners that include Meta, Shopify, Stripe and Walmart; Apache-2.0; no foundation or governance process stated | Enabled for every Shopify merchant and for all users of Meta's agent Muse, according to Sierra † | [specification](https://personalagentprotocol.org/docs/changelog), [licence](https://personalagentprotocol.org/license), [Sierra](https://sierra.ai/blog/releasing-poppy) |
| x402 | Payment over HTTP status 402 with stablecoins | v2 (2025-12-11) | x402 Foundation at the Linux Foundation (2026-07-14); Apache-2.0 | More than 200 million transactions by June 2026, according to a third-party tracker cited by Forkast. In March 2026 CoinDesk reported about 131,000 transactions and 28,000 US dollars of volume per day, with roughly half of the transactions classed as artificial by Artemis | [x402.org](https://www.x402.org/writing/x402-v2-launch), [Linux Foundation](https://www.linuxfoundation.org/press/linux-foundation-announces-operational-launch-of-x402-foundation-to-standardize-internet-native-payments-for-ai-agents-and-applications), [CoinDesk](https://www.coindesk.com/markets/2026/03/11/coinbase-backed-ai-payments-protocol-wants-to-fix-micropayment-but-demand-is-just-not-there-yet), [Forkast](https://forkast.news/the-x402-foundation-activated-a-27-year-old-internet-code-200-million-transactions-later-the-real-volume-is-still-tiny/) |
| Visa Trusted Agent Protocol, Mastercard Agent Pay | Network tokens and agent recognition for card payments | Mastercard Agent Pay: regional pilots and early live use through partners; Mastercard says its European issuers are enabled at network level † (as compiled by the merces atlas, 2026-11-28). Visa: no status found | Proprietary; Mastercard issues tokens to registered agents; Visa's sample code is under the Visa Developer Center terms | "Not yet significant in the grand scheme" according to Mastercard's CEO (2026-10-29); no figure found for Visa | [merces atlas](https://atlas.merces.ai/p/mastercard-agent-pay/), [earnings call transcript](https://www.fool.com/earnings/call-transcripts/2026/10/29/mastercard-ma-q3-2026-earnings-call-transcript/), [Visa](https://github.com/visa/trusted-agent-protocol) |

Regulation: the European Commission's proposal for a Digital Fairness Act (COM(2026) 1100 final, 2026-11-11) is the first legislative text found that addresses a consumer's purchasing agent directly. Under Article 26(2), a trader that offers consumers an automated system for concluding contracts has to make them choose, on first use, between confirming every contract, confirming only contracts that meet criteria they set, such as a maximum price and a time limit, and no confirmation. Article 26 also requires the system to disclose payments for proposing a contract and conflicts of interest, and to ask for confirmation in those cases. It does not apply to financial services. Article 27 allows pre-contractual information in machine-readable form when a contract is concluded solely through automated systems ([European Commission](https://commission.europa.eu/document/0575d59f-554f-4a9e-b54b-e6b717175809_en), read 2026-12-02; commentary: [Cloud Security Alliance](https://labs.cloudsecurityalliance.org/research/csa-research-note-eu-digital-fairness-act-ai-agents-20261124/)).

## Presentation (`UI`)

| Specification | Purpose | Status | Governance, licence | Reported adoption | Source |
|---|---|---|---|---|---|
| MCP Apps | Provider-authored HTML in a sandboxed frame inside the agent | SEP-1865 final; stable spec `2026-01-26` | MCP at AAIF; Apache-2.0 | Claude, ChatGPT, Microsoft 365 Copilot, VS Code, Goose | [SEP-1865](https://modelcontextprotocol.io/seps/1865-mcp-apps-interactive-user-interfaces-for-mcp), [specification](https://raw.githubusercontent.com/modelcontextprotocol/ext-apps/main/specification/2026-01-26/apps.mdx) |
| A2UI | Declarative component tree that the client draws natively | 1.0 (2026-11-11) | Led by Google; Apache-2.0; no foundation | Atlassian, ByteDance, Gemini † | [Google Developers Blog](https://developers.googleblog.com/a2ui-10-build-delightful-fast-reliable-agentic-experiences/), [specification](https://a2ui.org/specification/v1.0-a2ui/) |
| AG-UI | Event protocol between an agent and a front end | 1.0, 31 event types | CopilotKit; MIT; no foundation | 22,400 GitHub stars; many framework integrations | [AG-UI](https://github.com/ag-ui-protocol/ag-ui) |

No open end-user agent was found that renders all three. Operating-system integration is closed to self-chosen agents: Android grants the permission to call other apps' functions only to authorised system assistants ([Android Developers](https://developer.android.com/ai/appfunctions)).

## Data and logic (`DATA`)

| Specification or tool | Purpose | Status | Governance | Source |
|---|---|---|---|---|
| Data API builder, SQL MCP Server | Typed MCP tools generated from declared entities, with role and field permissions | 2.0 | Microsoft, open source | [Microsoft Learn](https://learn.microsoft.com/en-us/azure/data-api-builder/mcp/overview) |
| MCP Toolbox for Databases | MCP tools defined as parameterised SQL | v1.18.0 | Google, open source | [genai-toolbox](https://github.com/googleapis/genai-toolbox) |
| Apollo MCP Server | GraphQL operations exposed as MCP tools under existing authorisation rules | Released | Apollo | [Apollo](https://www.apollographql.com/docs/apollo-mcp-server) |
| Linked Web Storage (successor to Solid) | User-owned storage | Working draft (2026-11-23) | W3C | [W3C](https://www.w3.org/standards/history/lws10-core/) |
| AT Protocol | Signed repositories, portable identity, federation | IETF working group `atp` active; public data only | IETF | [IETF](https://datatracker.ietf.org/group/atp/about/), [atproto.com](https://atproto.com/guides/overview) |

## Standards bodies and umbrella efforts

| Body or effort | What it covers | What it leaves out |
|---|---|---|
| Agentic AI Foundation (AAIF), Linux Foundation | Ten projects including MCP, A2A, Agent Skills and AGENTS.md; 305 member organisations † ([Linux Foundation](https://www.linuxfoundation.org/press/agentic-ai-foundation-surpasses-300-members-in-less-than-one-year)); a "Taxonomy & Landscape" workstream for enterprise decision-makers ([charter](https://github.com/aaif/ws-taxonomy-landscape/blob/main/charter/charter.md)) | A consumer and small-provider view |
| IETF `agentproto` | Dialogue management; an informational reference architecture with an adoption milestone in February 2027 ([charter](https://datatracker.ietf.org/group/agentproto/about/)) | Human-to-agent UI; behavioural security |
| IETF DAWN | Name-based discovery ([charter](https://datatracker.ietf.org/group/dawn/about/)) | Open-ended search, internet-wide indexing, identity, trust |
| W3C, proposed Agentic Web Working Group | Site capabilities for agents, based on WebMCP ([draft charter](https://w3c.github.io/charter-drafts/2026/agenticweb-wg.html)) | Agent-specific server protocols such as MCP; agents that act outside a browser |
| FIDO Alliance | Agent payment mandates: AP2, Verifiable Intent ([announcement](https://fidoalliance.org/fido-alliance-to-develop-standards-for-trusted-ai-agent-interactions/)) | No published draft yet |
| NIST NCCoE | Agent identity in enterprises ([summary of comments](https://pages.nist.gov/nccoe-ai-identity/summary-of-comments.html)) | Consumer-owned agents (deferred) |
| Ecma, ITU-T | NLIP suite, ECMA-430 to 434, December 2025 ([Ecma](https://ecma-international.org/news/ecma-international-approves-nlip-standards-suite-for-universal-ai-agent-communication/)); ITU-T F.748.93, August 2026, text not yet public ([ITU-T](https://www.itu.int/rec/T-REC-F.748.93-202608-I/en)) | — |
| World Wide Agentic Web (Cognizant AI Lab; lists Mozilla and Project NANDA among its supporters) | An MVP profile (0.3, 2026-11-18) for user-chosen agents and small businesses ([repository](https://github.com/cognizant-ai-labs/agentic-web)) | Tied to one vendor's agent-definition format; no governance documents |

## Known limits of this snapshot

- Trademark registers were not checked for any of the names on this page.
- Sources in Chinese were not covered, which affects the entries on ANP in particular.
- ISO/IEC JTC 1/SC 42 and IEEE were not checked.
- Open Banking and instant payments as a rail for agents were not researched.
- DIDComm, Matrix and ActivityPub as substrates for agent messaging were not researched.
- Several figures differ between sources: ERC-8004 registrations (170,000 in May 2026 to 2.24 million in December 2026), the date A2A joined AAIF (17, 20 or 27 August 2026), and the participant count of the W3C AI Agent Protocol Community Group (182 or 291).
