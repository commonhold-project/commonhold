# Profiles

Status: in preparation, starting with the small provider. There is a [first draft](small-provider/profile.md) of that profile, with levels 0 and 1. The outlines below are sketches for discussion: they give the reasons, what was tried and what is open. Nothing in this directory is final.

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

**Requirements:** the [draft of the profile](small-provider/profile.md), version 0.10, says what is needed on levels 0, 1 and 2 and how it is checked. Level 2 covers appointments that are paid on site.

| Level | The provider runs | Candidate building blocks | Addresses |
|---|---|---|---|
| 0 · Described | Static manifest files on its own domain, preferably signed. No server logic. | AI Catalog with the discovery terms of ARD, a schema.org description, optionally `did:web` signatures | `GAP-COM-01`, `GAP-DISC-02` |
| 1 · Queryable | One stateless endpoint with read-only capabilities and no login. | MCP (stateless HTTP) with an MCP Server Card, or A2A with an Agent Card; capability classes | `GAP-COM-01`, `GAP-SEM-02` |
| 2 · Transactional | Authenticated capabilities, offers, receipts and optional presentation. | USP for appointments, UCP where it fits; the proofs of identity that USP names, or OAuth 2.1 as profiled by MCP; MCP Apps or A2UI | `GAP-ID-01`, `GAP-SEM-01`, `GAP-TXN-02`, `GAP-UI-01`, `GAP-UI-03` |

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

**The fields.** The profile asks for little more than what a provider in the EU has to publish anyway: name, geographic address and electronic contact ([Directive 2000/31/EC](https://eur-lex.europa.eu/eli/dir/2000/31/oj), Article 5), and for services the main features and the price where it is fixed in advance ([Directive 2006/123/EC](https://eur-lex.europa.eu/eli/dir/2006/123/oj), Article 22). For most websites a generator needs a person to confirm the fields, above all the offers: of 101 small businesses sampled on 2026-12-30, [six](small-provider/README.md#first-results) say enough in schema.org terms to do without.

The fields that are needed, and the rules for the catalogue entry, are in the [draft of the profile](small-provider/profile.md#level-0). A description looks like this:

```json
{
  "@context": "https://schema.org",
  "@type": "HairSalon",
  "@id": "https://salon.example/#business",
  "name": "Example Salon",
  "url": "https://salon.example/",
  "address": {
    "@type": "PostalAddress",
    "addressLocality": "Berlin",
    "addressCountry": "DE"
  },
  "email": "hello@salon.example",
  "openingHoursSpecification": {
    "@type": "OpeningHoursSpecification",
    "dayOfWeek": ["Tuesday", "Wednesday", "Thursday", "Friday"],
    "opens": "09:00",
    "closes": "18:00"
  },
  "makesOffer": {
    "@type": "Offer",
    "itemOffered": { "@type": "Service", "name": "Haircut, short hair" },
    "price": "32.00",
    "priceCurrency": "EUR"
  }
}
```

The coffee roaster mentioned below has all fields of the description that are always needed except an offer; its catalogue lists the products in a separate entry, as plain JSON. Its entry has no `updatedAt`.

**What registries do with it.** Five public registries that offer ARD's search were asked through their own interfaces.

| Registry | Entries of type `application/ld+json` |
|---|---|
| [Ora](https://ora.ai/api/ard) | Four. One is a coffee roaster in Bucharest that describes itself in schema.org terms inside [its catalogue](https://guido.ro/.well-known/ai-catalog.json), without a signature |
| [Desvela](https://agenticresourcediscovery.org/ref_implementations/#desvela-ard-registry) | At least one, a dataset. It lists a domain on request, free of charge |
| [GitHub Agent Finder, Hugging Face, Cisco AI Catalog](https://agenticresourcediscovery.org/ref_implementations/) | None found |

So the idea is not new, and two registries accept such entries. Ora returned the coffee roaster first for a query in Romanian that used words from its description. For a similar query in English it was not among the first five results.

**Where small providers can put the files.** According to the providers' own pages, unless noted otherwise:

| Website runs on | File under `/.well-known/` | Element in the page head |
|---|---|---|
| WordPress on own hosting | Yes, by upload or plugin. One [plugin](https://wordpress.org/plugins/galimany-ai-discovery-catalog/) already writes a catalogue, but lists pages, not the business | Yes, by the same plugin |
| WordPress.com | Paid plans have [SFTP](https://wordpress.com/support/sftp/) and [plugins](https://wordpress.com/support/plugins/install-a-plugin/) | Paid plans, by plugin |
| Shopware | [Built in](https://developer.shopware.com/docs/guides/plugins/plugins/storefront/templates/agentic-files.html) since 6.7.12.0, to be switched on per sales channel | Not checked |
| Webflow | [Business plan](https://webflow.com/updates/expanded-well-known-file-support) and higher | Not checked |
| Framer | [Pro plan](https://framer.com/help/articles/well-known-files) and higher | Not checked |
| Squarespace | No statement found | [Core plan](https://support.squarespace.com/hc/en-us/articles/205815908) and higher |
| Wix | No, according to its [community manager](https://forum.wixstudio.com/t/how-to-access-well-known-folder/35173/19) on 2025-05-01; no later answer was found | [Yes](https://support.wix.com/en/article/wix-editor-embedding-custom-code-on-your-site), with a connected domain |

**Tools that exist.** The profile should use them and not repeat them. The AI Catalog project has a [command-line validator](https://github.com/Agent-Card/ai-catalog-cli), a [TypeScript SDK](https://github.com/Agent-Card/ai-catalog-typescript) that verifies signatures, and an [explorer](https://github.com/Agent-Card/ai-catalog-explorer) that writes a catalogue from a form. ARD has a [conformance tool](https://github.com/ards-project/ard-spec/tree/main/conformance), which does not verify signatures.

**Tooling of this project.** The [generator](small-provider/README.md#writing-the-files) builds the description and the catalogue from an existing website and asks for what it does not find. The [check](small-provider/README.md#checking-them) covers what the tools above do not: whether the description meets the requirements of the profile, and whether it agrees with the website. For WordPress there is a [plugin](small-provider/wordpress/README.md) with a form that publishes both files. For level 1 there is a [second plugin](small-provider/wordpress/level-1.md) with a first endpoint, and a [check](small-provider/README.md#checking-level-1). For level 2 there is a [third plugin](small-provider/wordpress/level-2.md) for trying out and a [check](small-provider/README.md#checking-level-2) that makes test bookings.

**Open questions:**

1. *From which level is a signature required?* Level 2 involves orders and payment, and receipts have to be signed there in any case. Level 1 is open.
2. *Is the description a file of its own or part of the catalogue?* AI Catalog allows both. One file is simpler to host; two files let the website keep the description it may already have.
3. *Are these the right fields?* No schema.org terms were found for deposits, for cancellation (`GAP-SEM-01`) or for a price on request.
4. *What about builders without `/.well-known/`?* On Wix only the `<link>` element is left, with the catalogue at another address. ARD requires every consumer to follow that element. Whether the registries do has not been checked. Jimdo, IONOS and Strato have not been checked at all.
5. *Who acts on such an entry?* Registries list it. Whether any agent answers a person with it is not known.
6. *In which languages does a provider write `representativeQueries`?* The two queries above suggest that it matters, but they are not a test.

### Level 1 in outline

Everything in this section was read, and the example tried, on 2026-12-30.

**What it adds.** Level 0 answers who a provider is, where, when it is open and what it charges. Level 1 is for answers that change often or depend on the question: free appointments, stock, the price of a certain job. A provider without such data does not need it.

**The endpoint.** The candidate is MCP over HTTP in its [revision 2026-07-28](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/streamable-http), with tools that only read and need no login. This revision has no sessions, and each request can be answered with a single JSON document. The server has to answer three methods: `server/discover`, `tools/list` and `tools/call`.

A2A is the other candidate in the table above. An MCP tool declares the input it expects as a schema. A skill in an A2A Agent Card has a description and examples, but [no such schema](https://github.com/a2aproject/A2A/blob/main/specification/a2a.proto). A caller then has to write in plain language, and to understand that a provider would in practice run a language model, which no level may require. This is an inference, not a statement of the A2A project.

**The questions.** For appointments the candidate is the reading part of the [Universal Scheduling Protocol](https://github.com/wix/universal-scheduling-protocol) (USP), a draft published by Wix under Apache-2.0 (version 2026-08-20). It names the MCP tools and fixes the form of their answers. Four tools cover this part: `usp_services_list`, `usp_services_get`, `usp_services_lookup` and `usp_availability_query`. Section 10.1.6 of the [specification](https://github.com/wix/universal-scheduling-protocol/blob/master/specification.md) allows them to be open without a login. Holding a time and booking it belong to level 2.

UCP is setting up a [council for local services](https://github.com/Universal-Commerce-Protocol/ucp/issues/922). Its charter recommends USP as the starting point. What the council publishes may differ from the draft.

**The entry.** The catalogue of level 0 gets a second entry of type `application/mcp-server-card+json`. It points to a [Server Card](https://github.com/modelcontextprotocol/ext-server-card/blob/main/docs/discovery.md), which says where the endpoint is. The card does not list the tools. Server Cards are [listed as beta](https://modelcontextprotocol.io/extensions/overview).

**What was tried.** WordPress 7.2 with the official [MCP Adapter](https://github.com/WordPress/mcp-adapter) 0.7.4 and the booking plugin [LatePoint](https://wordpress.org/plugins/latepoint/) 5.7.13. No server had to be written: a [small plugin](small-provider/wordpress/level-1.md) puts LatePoint's answers into the form of USP. They matched the schemas that USP publishes, and the free times were the same as in LatePoint's own booking form. Services, staff and one booking were invented.

USP requires more about a service than level 0 holds: how long it takes, where it is provided, and the rules for cancelling, rescheduling, confirming and paying. LatePoint has all of these except the place.

The adapter refuses requests in the earlier revision 2025-11-25 without a login, because it ties their session to a WordPress user. According to the [open issue](https://github.com/WordPress/mcp-adapter/issues/507) on this, ChatGPT and Claude still use revisions with sessions. A session is [optional](https://modelcontextprotocol.io/specification/2025-11-25/basic/transports#session-management) in that revision, so the plugin answers these requests itself and stores nothing. The official MCP client for Python could then ask without a login. Claude Code 2.1.358 asked in the newer revision and without a session. It [answered questions about services and free times correctly](small-provider/README.md#first-results). Other assistants have not been tried.

**How it is checked.** A [program](small-provider/README.md#checking-level-1) finds the endpoint through the catalogue, asks the four questions and checks the answers. The [draft of the profile](small-provider/profile.md#level-1) lists what it asks for.

**Open questions:**

1. *Is USP settled enough to build on?* It is a draft by one company, and the council may change it (`GAP-SEM-01`). For stock and for the price of a certain job, no candidate has been examined yet.
2. *Does a provider have to show every free time?* Small providers may not want to. An [open proposal in UCP](https://github.com/Universal-Commerce-Protocol/ucp/issues/1034) suggests a few recommended times and a yes or no to a time the customer asks for.
3. *How is the endpoint found?* USP expects a file of its own at `/.well-known/usp`, or an entry in the one of UCP. Level 0 uses the AI Catalog. A provider should not have to maintain both by hand. When an assistant got only the address of a website, it found the endpoint in [seven of twelve attempts](small-provider/README.md#first-results), mostly through the link to the catalogue in the home page.
4. *What about providers without such a booking system?* Free times computed from opening hours alone would be wrong. Whether an ordinary calendar can be the source has not been examined.
5. *How does an open endpoint protect itself?* Without a login, limits on the number of requests are the only brake.
6. *How does an agent know that a tool only reads?* MCP has `readOnlyHint`, on which a client must not rely if it does not trust the server (`GAP-SEM-02`).

### Level 2 in outline

Everything in this section was read, and the booking plugin tried, on 2026-12-30. The second step below, without moving a booking, is [level 2 of the draft](small-provider/profile.md#level-2). A [WordPress plugin](small-provider/wordpress/level-2.md) for test websites implements it.

**What it adds.** Level 1 says which times are free. Level 2 lets an agent take one of them for a person, and later look up, move or cancel the booking. This outline is about appointments. The sale of goods has not been examined for it.

**Three steps.** A provider can stop after each of them.

| Step | What the agent does | What the person does | Candidate |
|---|---|---|---|
| Hand over | Opens the provider's own booking page with the service and the time filled in | Books, and pays if needed, on that page | [Permalinks of UCP](https://github.com/Universal-Commerce-Protocol/ucp/blob/main/docs/specification/permalink.md) |
| Book, pay on site | Books, moves and cancels | Agrees, and pays at the appointment | Booking tools of USP |
| Book, pay online | Books, and passes on the address of the payment page | Pays on the provider's page | The same, with a payment action |

Handing over is the smallest step: the agent needs no proof of who it is, and payment and legal information stay on the provider's page. It cannot be required yet. Permalinks fill in a cart or a checkout, and their use for appointments is an [open proposal](https://github.com/Universal-Commerce-Protocol/ucp/issues/1037) from 2026-11-04 without an answer so far.

The profile therefore starts with the second step. The first can be added when a specification that covers appointments is released.

**Who is asking.** USP requires proof of who is asking for every booking. Section 10.1.6 of its [specification](https://github.com/wix/universal-scheduling-protocol/blob/master/specification.md) names agents of a single person as the reason. These are the ways that matter here:

| Way | What the agent needs | What the provider needs |
|---|---|---|
| Signed requests ([RFC 9421](https://www.rfc-editor.org/rfc/rfc9421)), the default that USP recommends | A public file with its own key | To fetch the file and check the signature |
| Proof of a key that the agent makes itself (`platform_key_pop`) | The key, and a public file that all copies of the same agent can share | To check the proof and remember the key |
| Credential for one booking | One of the two proofs above to book; it then gets the credential with the booking | To issue it, and to accept it for changes to this booking |
| OAuth, as in the [authorization of MCP](https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization) | A login by the person in the browser | An authorisation server, and an account for each customer |

The first three need no registration, and USP says that a provider should not rely on OAuth alone. The second suits an agent that a person runs, because the agent does not have to publish a key of its own. But USP's [notes on its test cases](https://github.com/wix/universal-scheduling-protocol/blob/master/tests/vectors/README.md) from 2026-10-31 say that it is specified for both ways to call USP and "implemented on neither". OAuth is what MCP itself describes, but few small providers have accounts for their customers. The last point is an assumption.

A key shows that two requests come from the same caller. It does not show who that is or for whom it acts (`GAP-ID-01`), so it does not prevent false bookings.

**What the person agrees to.** For payments, section 8.5 of USP is strict: the person must approve the charge on a page or screen with fixed content, and saying yes in a conversation with an agent does not count. For a booking that is paid on site no such rule was found, although it can lead to a fee if the person does not come. MCP lets a server [ask the person](https://modelcontextprotocol.io/specification/2026-07-28/client/elicitation) through the agent, or send them to a page. The server cannot check who answered; this is an inference.

**Payment.** In USP, a booking that has to be paid waits in the state `requires_action` and carries an address, `continue_url`. The person pays there, on the provider's page, with the means the provider already has. The agent never handles card data, and the provider needs no contract with an agent platform. With payment on site, the booking is confirmed without this step.

**The law in the EU.** This is a reading of the texts, not legal advice; national law has not been examined.

- The [Consumer Rights Directive](https://eur-lex.europa.eu/eli/dir/2011/83/oj) says in recital 20 that asking for an appointment from a distance, as with a call to a hairdresser, should not count as a distance contract. This speaks for starting with payment on site.
- If a contract is concluded online and has to be paid, Article 8 applies: the consumer has to acknowledge the obligation to pay, for example with a button that says so, and gets a confirmation on a durable medium, such as an email.
- Where the consumer may withdraw from such a contract, a [function to withdraw](https://eur-lex.europa.eu/eli/dir/2023/2673/oj) is required online since 2026-06-19. Article 16 lists contracts without this right, among them leisure services on a fixed date.

The articles named here do not mention agents. The proposed Digital Fairness Act does; the [landscape](../docs/landscape.md) describes it.

**What was tried.** LatePoint 5.7.13, on the same local test site as for level 1, with invented data. It has a function for agents that creates a booking. An administrator has to switch it on, and it needs a user with the right to create bookings.

- It accepted a second appointment for the same member of staff at a taken time, and one after closing time. The check behind LatePoint's own booking form refuses both. This may be intended for staff, but a plugin for level 2 has to make this check itself.
- The functions behind the form accepted two bookings of the same time at the same moment, in ten of ten attempts. They were called directly, not through the form in a browser. LatePoint has a setting against this since [version 5.6.11](https://wordpress.org/plugins/latepoint/#developers), "Reserve slot while a customer is checking out". It is off by default and was off in the test. With it on, a time is hidden from others once a customer reaches the checkout. The last step of the booking still accepted both when it ran twice at the same moment, in five of five attempts. This was reported to LatePoint on 2026-12-30.

The [plugin for level 2](small-provider/wordpress/level-2.md) was then built and tried on the same site, with an agent written for the test:

- The proof of a key and the credential for one booking were enough to book, look up and cancel without an account. The plugin gave the expected result for USP's test cases for these proofs.
- With a lock in the database around LatePoint's own check, no time was booked twice: not by eight agents at once, and not by an agent and the functions behind the form.
- A new key costs nothing. So a limit per key does not stop false bookings, and the plugin also has a limit for all agents together and asks the provider to approve each booking.

Each booking in LatePoint has an address where the customer can see it without an account. It would fit the `booking_url` of USP, but the plugin does not give it to the agent. The page shows what is stored about the customer, and nobody has proved that the email address in a booking is theirs. No way to fill in the booking form through its address was found in LatePoint's code, so handing over would need a change there.

**How it could be checked.** A check of level 2 creates a real appointment, which takes a time from other customers and may send messages. It should therefore run against a copy of the website or a service that exists only for tests. A first [check](small-provider/README.md#checking-level-2) books twice, tries what must not work, and cancels both bookings. USP publishes [test cases](https://github.com/wix/universal-scheduling-protocol/tree/master/tests/vectors), among them two agents that want the same place.

**Open questions:**

1. *Is handing over enough for most small providers?* It would avoid most of the questions below.
2. *Which proof can a provider ask for that agents can give?* Whether any assistant signs its requests to USP, or uses `platform_key_pop`, is not known; two searches found none (`GAP-ID-01`).
3. *What stops false bookings?* The plugin uses limits and approval by the provider, which USP has as `confirmation_mode: manual`. Approval is work for the provider, and one caller can use up a common limit. A confirmation by email has not been tried.
4. *How does an agent know that a tool books, and that a fee is possible?* (`GAP-SEM-02`)
5. *Where does the person see what will be booked, and agree to it?* In the agent or at the provider (`GAP-UI-03`). In USP the booking tool cannot take the price that the person saw (`GAP-TXN-04`).
6. *What does the person keep as proof?* USP returns the booking, but no signed receipt was found in it (`GAP-UI-03`).
7. *Which data does the provider need?* USP requires first name, last name and email address for every booking. Not every appointment needs all three.
8. *How does an agent without an account learn that the business refused its booking?* USP says in section 10.1.6 that the credential ends when a booking is cancelled, and it requires one, or an equivalent check, to look the booking up. The plugin keeps the credential usable until the appointment, which departs from USP.

## User-owned agent

**For:** developers of personal agents that a person chooses themselves, whether self-hosted or hosted.

**Question:** how does such an agent behave so that providers can rely on it and the person stays in control?

| Area | Requirement in outline | Candidate building blocks | Addresses |
|---|---|---|---|
| Identification | The agent signs its requests and publishes its keys and operator. | Web Bot Auth, Client ID Metadata Documents | `GAP-ID-01`, `GAP-COM-02` |
| Approval modes | The person chooses whether the agent needs confirmation for every consequential action, for those that meet criteria the person has set, or for none. | The three choices that Article 26(2) of the EU proposal for a Digital Fairness Act gives a consumer on first use of an automated system for contracting ([European Commission](https://commission.europa.eu/document/0575d59f-554f-4a9e-b54b-e6b717175809_en), read 2026-12-02) | `GAP-UI-03` |
| Changes before a booking | After the person has agreed, the agent reads the price and the time again before it sends the booking, and stops if something has changed. If the provider refuses the time, the agent says only that, searches again and asks the person before it sends another request: the refusal looks the same whether somebody else took the time or its price changed. | USP; [trials](https://github.com/commonhold-project/commonhold/issues/64) reported by the author of an implementation from outside (read 2027-01-01) | `GAP-UI-03`, `GAP-TXN-04` |
| Receipts | Every consequential action leaves a durable record that the person can inspect and export. | Signed provider responses, mandates | `GAP-ID-03`, `GAP-UI-03` |
| Rendering | The agent hosts provider-authored UI in a sandbox and draws declarative UI from a published basic catalogue. | MCP Apps, A2UI | `GAP-UI-05` |
| Containment | Credentials are unreadable to the model; provider text is treated as data; tools run sandboxed by default; the agent is not reachable from the internet by default. | OWASP guidance, MCP security best practices | `GAP-SEC-02` |
| Portability | Memory, delegations and receipts can be exported and imported in a documented format. | To be determined | `GAP-DATA-02` |

Planned tooling: a conformance suite that a user agent can be run against, starting with identification and rendering.

## Proposing a profile

Open an issue that names the participant, the question the profile answers, the specifications it would compose and the gaps it would address. A profile is accepted into this directory when a reference implementation and tests exist.
