# Glossary

Terms as this project uses them. Where a term comes from an existing specification, that specification's definition takes precedence.

| Term | Meaning |
|---|---|
| **Agent** | Software that uses a language model to plan and carry out steps towards a goal, calling tools and services on the way. |
| **Agentic web** | The generic term for the field: an internet in which agents act on behalf of people. W3C's draft charter uses it more narrowly, for agents interacting with the web through a browser. |
| **Approval mode** | A setting chosen by the person that decides which actions the user agent may take alone, which need confirmation and which are refused. |
| **Capability** | One thing a provider endpoint can do or return, described by a schema. In MCP terms, a tool or a resource. |
| **Conformance profile** | See *profile*. |
| **Delegation** | Authority a person grants to their user agent, with scope, limits and lifetime. |
| **Evidence** | Information about a provider that does not come from the provider's own description: a verified publisher, measured availability, attestations by a third party. |
| **Indexer** | A service that crawls published manifests and answers searches. One of several, interchangeable behind a common interface. |
| **Manifest** | A machine-readable self-description that a provider publishes under an identifier it controls. Agent Card, Server Card and AI Catalog are manifest formats. |
| **Mandate** | A signed statement of what a person authorised, used as proof in a transaction. |
| **Orchestration surface** | The part of a user agent's interface where it shows its plan, asks for consent and files receipts. |
| **Person** | The human on whose behalf a user agent acts. |
| **Presentation contract** | A provider's description of how its data may be shown and operated, independent of any one agent. Not yet specified; see `GAP-UI-01`. |
| **Profile** | A document that selects existing specifications, fixes their options and defines levels of conformance with tests. A profile defines no new wire format. |
| **Provider** | Anyone who offers information, services or products to agents. |
| **Provider endpoint** | The network interface through which a provider's manifest, capabilities and presentation are reached. |
| **Receipt** | A durable, signed record of a consequential action, issued by the provider and kept by the user agent. |
| **Settlement rail** | A system that moves money: a card network, a bank transfer scheme, a stablecoin network. |
| **Trust service** | A party that issues or checks identities, attestations or logs. |
| **User agent** | The agent that belongs to a person and acts for them. A user agent can be self-hosted or hosted; what matters is that the person chooses it and can leave it. W3C documents use "user agent" for the browser. This project extends the term to any software that acts for a person, because the personal agent takes the role the browser has on the web. |
