# CodeGraph AI — Product Strategy and Architecture Baseline

**Document status:** Approved strategic baseline; product roadmap is an overlay, not the engineering task tracker.

**Assessment date:** 2026-12-27

**Current engineering phase:** Phase 1 — Correctness Foundation (**in progress**)

**Primary audience:** CIO/CTO and engineering or architecture leadership at large enterprises, initially banks and financial institutions.

> **Product promise:** Understand software. Predict change impact. Build with AI. Keep humans in control.

This document records product direction and proposed architecture. It does not make unimplemented capabilities current, change the status of work in [ROADMAP.md](./ROADMAP.md), or authorize later-phase implementation. The existing engineering roadmap remains authoritative for task order and phase gates.

## 1. Executive strategy

CodeGraph AI should become an **evidence-backed engineering intelligence layer** that helps enterprise teams understand the likely impact of software changes across repositories, services, APIs, data structures, tests, and approved business requirements.

The product should complement existing coding assistants rather than compete primarily on general code generation. Claude Code, Cursor, GitHub Copilot, and Sourcegraph products already offer strong codebase context, coding workflows, search, or agent capabilities. CodeGraph AI has no measured basis today for claiming superiority in those areas.

The defensible opportunity is to make change-impact answers more useful to banks by showing:

1. **What may be affected** across a versioned set of repositories and engineering artifacts.
2. **Why it may be affected**, with inspectable source evidence and relationship paths.
3. **How certain the system is**, distinguishing resolved, ambiguous, unsupported, and unresolved links.
4. **Which business requirement or policy is involved**, initially through curated or human-confirmed mappings.
5. **What is permitted**, enforcing repository access before data is indexed, retrieved, explained, or sent to an approved model.

The primary MVP should be a read-only change-impact report for a controlled synthetic banking application. It should demonstrate a fund-transfer validation or approval-rule change, trace possible downstream effects, surface uncertainty, and provide evidence. It should not modify code, claim regulatory compliance, or treat an LLM response as graph evidence.

Correctness is a product feature, not a preparatory detail. Phase 1 must remain open until its correctness and acceptance criteria are met. The latest recorded full backend suite result is **92 passed**. The same-statement duplicate-alias regression now passes; this test result is evidence for that tested case, not a passing product-quality benchmark.

## 2. Vision, customers, and positioning

### 2.1 Product vision

The long-term platform combines two experiences on one intelligence foundation:

- **Enterprise engineering intelligence:** repository and cross-repository structure, service/API/data/test relationships, business-to-code traceability, change impact, provenance, version awareness, and uncertainty.
- **AI-assisted engineering:** repository-grounded explanation, debugging, test generation, and reviewable change proposals, with human approval before applying proposed code changes.

External coding agents should be able to consume the same intelligence through authenticated interfaces. CodeGraph AI should not require a bank to replace the coding tools it already uses.

### 2.2 Customers and buyers

**Initial target customers:** large enterprises with complex, long-lived systems and strict source-code, identity, and data-governance requirements; banks and financial institutions are the first domain focus.

**Initial buyers:** CIO/CTO and engineering or architecture leadership. Likely stakeholders include platform engineering, application architecture, security, risk, data governance, and developer-platform teams. Developers and architects are primary users, but are not assumed to be the sole buyers.

Customer problems to validate include:

- Large and heterogeneous legacy codebases.
- Dependencies distributed across repositories and teams.
- Costly, incomplete change-impact investigations.
- Difficulty tracing policy or requirement changes to code and tests.
- Restrictions on source-code sharing with external services.
- Need to review evidence and uncertainty rather than accept unsupported conclusions.

### 2.3 Positioning

Position CodeGraph AI as a **governed change-impact and traceability layer that works with existing developer tools**. Do not position it as a superior general-purpose code generator, an autonomous production engineer, or a compliance certification product.

The engineering moat must come from demonstrated accuracy, a useful evidence model, version-aware relationships, permission-aware retrieval, and customer-validated mappings—not from the fact that the implementation uses a graph, Tree-sitter, MCP, or an LLM.

## 3. Banking workflows

The following are target use cases, not current capabilities:

1. **Fund-transfer policy change.** Identify affected transfer validation and approval rules, API handlers, services, ledger interactions, and tests. Show the evidence path and distinguish confirmed from unresolved connections.
2. **Payment routing or settlement change.** Trace affected payment APIs, routing and settlement components, data contracts, downstream services, and test suites. Show version-specific evidence and missing links.
3. **Customer onboarding/KYC workflow change.** Connect a curated policy or requirement to onboarding APIs, eligibility or verification logic, customer-data structures, screening integrations, and tests.

These are engineering decision-support workflows. They do not establish regulatory compliance, prove that a system is safe, or replace accountable legal, risk, control, or engineering review.

## 4. Current implementation inventory

This inventory distinguishes current code from roadmap statements. The worktree can contain uncommitted implementation and documentation changes; consult `git status` for its current state.

| Classification | Evidence-based status |
|---|---|
| **Implemented** | Python-only repository indexing; Tree-sitter Python parsing; repository/file limits and exclusions; extraction of files, classes, functions, imports, calls, inheritance, potential instantiations, assignments, and source spans; Python AST-based import resolution for tested common forms; in-memory graph construction with `File`, `Class`, and `Function` nodes and `CONTAINS`, `DEFINES`, `IMPORTS`, `CALLS`, `INHERITS`, and `INSTANTIATES` relationships; local FastAPI health, index, graph, and placeholder chat routes. |
| **Partially implemented** | Import and call resolution, bounded function-local binding flow, graph/API contracts, and VS Code integration. Resolution remains incomplete and can produce false or missed `CALLS` edges for unsupported or dynamic Python semantics. The same-statement duplicate-alias regression is fixed and passing; other unsupported import and control-flow cases remain. |
| **Planned in the engineering roadmap** | A language-neutral intermediate representation, Java and JavaScript/TypeScript indexing, persistence and graph queries, retrieval, model gateway and agents, controlled changes, and enterprise governance. These entries are plans, not delivered features. |
| **Strategic proposal / not started** | Cross-repository impact reports; APIs, database schemas, services, tests, and business rules as connected evidence; curated business-to-code links; repository revision snapshots; confidence/uncertainty presentation; MCP; enterprise identity and repository authorization; audit service; private-cloud/on-premises product packaging. |

The `/chat` route is a placeholder; it does not call an LLM. `/workspace/index` and `/workspace/graph` are local API surfaces; the graph is built in memory and is not persisted. The extension provides a chat webview and indexing summary but does not present a graph or impact report. Its current workspace detection is repository-specific. There is no Java or JavaScript/TypeScript parser, MCP server, persistent enterprise graph, model gateway, authorization system, or change-execution system.

The test suite is unit/API coverage, not a labeled accuracy benchmark. The latest recorded full backend suite is **92 passed**; it includes the duplicate-alias regression, which failed before the fix and passed afterward. Neither this result nor the focused regression establishes enterprise-scale accuracy.

The engineering tracker is [ROADMAP.md](./ROADMAP.md), which describes a six-phase engineering plan and keeps Phase 1 in progress. This seven-phase strategy is an overlay only. The README and runbook have been synchronized with the latest recorded implementation and test evidence; the roadmap and work log remain authoritative for task status and verification.

## 5. Competitive landscape

The following comparison is based on official product documentation checked on 2026-12-27. Vendor pages describe their own products; they are not independent performance evaluations.

| Product | Officially described capabilities relevant here | Implication for CodeGraph AI |
|---|---|---|
| **Claude Code** | Anthropic describes an agentic coding tool that reads codebases, edits files, runs commands, and is available through terminal, IDE, desktop, and browser surfaces. [Official overview](https://code.claude.com/docs/en/overview) | Do not compete on generic multi-file coding or agent workflow alone. Offer trustworthy enterprise impact evidence that the customer can also expose to existing tools. |
| **Cursor** | Cursor’s own [homepage](https://cursor.com/) describes coding agents, autonomous work, and reviewable results. Its [enterprise page](https://cursor.com/enterprise) describes enterprise use and administrative controls, including model access and MCP controls. | Treat agentic development and enterprise controls as existing market capabilities, not unique CodeGraph claims. **Research limitation:** legacy Cursor documentation paths can redirect to Grok Build pages. No Grok Build content is attributed to Cursor in this document. |
| **GitHub Copilot** | GitHub describes repository questions, planning and code changes, reviews, automations, and sessions across GitHub and local clients. The documentation also describes repository/branch and other attached context. [Official overview](https://docs.github.com/en/copilot/concepts/copilot-surfaces/copilot-on-github) | GitHub workflow integration and coding assistance are established capabilities. CodeGraph should provide a complementary evidence/impact service rather than duplicate them. |
| **Sourcegraph Cody** | Sourcegraph describes Cody as using its Search API for context from local and remote codebases, with chat, completions, code edits, and repository context. [Official Cody overview](https://sourcegraph.com/docs/cody) | This is the closest comparison on code intelligence and codebase context. Any distinction must be measured on change-impact accuracy, business traceability, provenance, versioning, and uncertainty—not asserted from graph use. |

**Research limits:** This is a strategic comparison, not a feature-by-feature procurement analysis. Public pages change; enterprise entitlements, deployment terms, data handling, and actual customer configurations require current vendor verification during procurement. No benchmark was run against these products. MCP is an open integration standard supported by multiple AI clients, including VS Code and Cursor; MCP itself is not a differentiator. See the [MCP introduction](https://modelcontextprotocol.io/docs/getting-started/intro) and [VS Code MCP documentation](https://code.visualstudio.com/docs/agent-customization/mcp-servers).

## 6. Differentiation and proof obligations

Potential differentiation is valuable only if the product proves it:

1. **Cross-repository impact:** find affected components across a versioned repository set, with measurable precision and recall.
2. **Business-to-code traceability:** link policy or requirement artifacts to code and tests through curated or human-confirmed relationships, with ownership and review status.
3. **Evidence and provenance:** every material graph claim identifies its source repository, revision, file, symbol or artifact, location, analyzer, and derivation.
4. **Explicit uncertainty:** unresolved, ambiguous, stale, and unsupported relationships are visible and are not silently converted into confident edges.
5. **Version-aware intelligence:** answers are tied to the indexed revision and show when evidence is stale relative to a branch or commit.
6. **Permission-aware retrieval:** a user or agent cannot retrieve evidence from a repository it is not authorized to access.

No superiority claim should be made until these are evaluated on agreed datasets against baselines. “Graph-backed,” “enterprise-ready,” “banking-specific,” “compliant,” and “more accurate” are not substantiated product claims today.

## 7. Read-only MVP

### 7.1 Scope

The first MVP is a **read-only Banking Change Impact Assistant** over a controlled synthetic banking application. It starts with Python, local repository ingestion, and a fixed, versioned test fixture. It is not a production-bank pilot.

The synthetic fixture should contain a small set of related local Python repositories representing transfer API, transfer rules/service, and ledger or downstream processing. API contracts, database/schema artifacts, tests, and business requirements must be represented by parsers or explicit, reviewed fixture metadata; the current indexer does not extract all these artifact types.

For a proposed change to a fund-transfer validation or approval rule, the MVP should:

- identify potentially affected functions, APIs, services, data/schema artifacts, and tests;
- show direct and transitive evidence paths and source locations;
- distinguish supported/resolved, ambiguous, unsupported, and unresolved links;
- show the indexed repository revision and freshness;
- generate a structured impact report suitable for engineering review;
- optionally ask an approved LLM to explain already-retrieved evidence, without allowing it to create graph relationships.

Business-to-code edges begin as curated or human-confirmed mappings with an accountable source and review record.

### 7.2 Explicit exclusions

- No real customer code or live banking-system integration.
- No claim of regulatory compliance or control effectiveness.
- No automatic creation of authoritative business-to-code mappings.
- No source-code edits, patch application, command execution, merge, or deployment.
- No autonomous agent loop.
- No assumption that external LLM APIs may receive source or business data.
- No Java or JavaScript/TypeScript support in the first Python MVP.
- No Git-provider ingestion integration in the first local-ingestion milestone.

### 7.3 Architecture principle

Keep the MVP read-only and deterministic at its core. The report may say “unknown” or “unresolved.” An LLM may phrase evidence for a human, but the graph, relationship status, and impact paths remain produced by the evidence services.

## 8. Proposed system architecture

### 8.1 Modular monolith

Start with one deployable application divided into internal modules. Do not introduce microservices without measured operational or scaling evidence.

```mermaid
flowchart LR
    User[VS Code / future web UI / approved clients] --> API[REST API]
    Client[MCP clients - future] --> MCP[MCP adapter - future]
    MCP --> API
    API --> Auth[Identity and repository authorization]
    Auth --> UseCases[Application use cases]

    Local[Local repository snapshots] --> Ingest[Ingestion and revision tracking]
    Ingest --> Parsers[Language parser and semantic adapters]
    Parsers --> IR[Versioned language-neutral IR]
    IR --> Evidence[Graph and evidence repository]

    UseCases --> Impact[Change-impact engine]
    UseCases --> Retrieval[Graph/evidence retrieval]
    Impact --> Evidence
    Retrieval --> Evidence
    Retrieval -. optional, approved explanation .-> Gateway[Model gateway]
    Gateway --> Models[Self-hosted or customer-approved external models]

    Auth -. policy .-> Ingest
    Auth -. policy .-> Evidence
    Auth -. policy .-> Retrieval
    Audit[Audit and policy events] -. cross-cutting .-> API
    Audit -. cross-cutting .-> Ingest
    Audit -. cross-cutting .-> Gateway
```

### 8.2 Module responsibilities

| Module | Responsibility and boundary |
|---|---|
| **VS Code / future web UI** | Select local repository scope, display evidence and uncertainty, navigate to source, and request reports. The present extension is only a basic chat/indexing surface. |
| **API layer** | Versioned request/response contracts; authentication and authorization before data access; stable error and pagination behavior. Existing FastAPI endpoints are prototypes, not a complete enterprise API contract. |
| **Ingestion** | Read only approved local repository snapshots; enforce path boundaries, size/limit policies, and revision identity; record indexing status and analyzer versions. Git-provider connectors remain future work. |
| **Parser/analyzer adapters** | Use Tree-sitter for syntax structure and source locations where suitable; add language-specific semantic analyzers where syntax alone cannot resolve references. Tree-sitter is an incremental parser, not proof of semantic relationships ([official project documentation](https://tree-sitter.github.io/tree-sitter/)). |
| **Language-neutral IR** | Normalize repository, revision, file, symbol, scope, API, schema, test, business artifact, relationship, and evidence records. Python is the first adapter; Java and JavaScript/TypeScript are future adapters. |
| **Graph/evidence repository** | Persist or project versioned graph facts and provenance. Keep persistence behind an interface until PostgreSQL versus Neo4j has been benchmarked on representative workloads. |
| **Impact engine** | Apply explicit, relation-specific traversal and impact rules; return evidence paths and uncertainty. It must not convert arbitrary transitive reachability into a claim of causal impact. |
| **Retrieval** | Retrieve only authorized evidence; combine graph and optional semantic retrieval later. Search relevance must not silently become a graph edge. |
| **Model gateway** | Enforce customer policy, provider allowlists, data classification, and logging rules for self-hosted models and approved external APIs. External transmission is opt-in, never assumed. |
| **MCP adapter** | Later adapter over the same authorized read-only use cases; no duplicated business logic. MCP is an interface, not a trust boundary or authorization system. |
| **Audit/governance** | Record indexing, repository access, report requests, policy decisions, model/provider use, human confirmations, approvals, and later execution events without unnecessarily recording source content. |
| **Sandbox** | Not part of the MVP. If introduced later, isolate file/network/process access and require explicit authorization. |

### 8.3 Persistence decision

**Open technical decision:** PostgreSQL versus Neo4j for graph persistence. Benchmark both after the correctness foundation and workload definition. PostgreSQL recursive queries may be sufficient for initial traversals; Neo4j provides a property-graph model and Cypher. Neither is selected by this strategy. PostgreSQL may still be appropriate for transactional metadata, identity, policy, and audit regardless of graph-store choice. References: [PostgreSQL recursive queries](https://www.postgresql.org/docs/current/queries-with.html), [Neo4j getting started](https://neo4j.com/docs/getting-started/).

Compare representative operations, not vendor feature lists: cross-repository forward/backward traversal, version snapshot lookup, impact path retrieval, relationship filtering by evidence/status/permissions, incremental updates, storage growth, backup/restore, operating cost, and customer deployment fit. Keep an adapter boundary so the result can be changed without redesigning product semantics.

### 8.4 Build versus integrate

**Build:** the correctness-tested IR and identity rules; evidence/provenance model; explicit unresolved/ambiguous semantics; business mapping workflow; impact rules; benchmark corpus and report contract.

**Integrate or adopt:** Tree-sitter and suitable language tools; PostgreSQL and/or a graph database after benchmarking; an identity provider rather than custom authentication; model-provider adapters; the MCP standard; and existing coding assistants as clients. LangGraph is optional future orchestration, not a prerequisite for deterministic impact reports.

## 9. Evidence, identity, uncertainty, and versioning

Every graph fact intended to support an answer should be traceable to:

- repository identity and indexed revision (commit SHA when available; otherwise a content fingerprint and explicit local-snapshot identifier);
- normalized repository-relative path and language;
- symbol/artifact identity and enclosing scope;
- exact source span or artifact locator, with source/content hash;
- parser/analyzer name, version, and derivation rule;
- relationship status: `resolved`, `ambiguous`, `unresolved`, `unsupported`, or `stale`;
- confidence only when calibrated against labeled evidence; absence of confidence is not certainty;
- for curated business links: source requirement/policy version, curator or approver, timestamp, rationale, and review state.

Line numbers alone are not stable identities. A version-specific declaration key should include repository, revision, path, language, declaration kind, lexical scope, and a disambiguator/source anchor. Mapping identities across revisions is a separate inference and must retain uncertainty. Repeated declarations must not collapse merely because their qualified names match.

The answer layer must keep direct evidence separate from derived paths. A report should say which edges are observed, inferred, manually curated, or unresolved. If a parser cannot support a construct, the system should abstain or mark uncertainty rather than silently emitting a high-confidence relationship. LLM text is an explanation layer only; it cannot establish or alter provenance, relationship status, or graph truth.

## 10. Security, governance, and deployment

Private cloud and on-premises support are strategic requirements, not current capabilities. Deployment design should avoid mandatory outbound calls and make external model use an explicit customer policy choice.

Required controls before multi-user or remote use:

- OIDC/SSO integration or an approved enterprise identity provider.
- Tenant isolation and repository-level authorization enforced during ingestion, graph queries, retrieval, caches, MCP/REST calls, and model-context assembly.
- Canonical local-root boundaries, path traversal protection, symlink policy, size limits, and safe handling of untrusted repository content.
- Encryption in transit and at rest, customer-managed secret/key options where required, retention and deletion controls, and a documented telemetry policy.
- Append-only or tamper-evident audit events for access, indexing, queries, model routing, human mapping confirmations, proposed changes, approvals, and later execution.
- Data minimization: do not put source code, secrets, or sensitive business data in logs by default.
- Model allowlists, deployment/data-residency policy, self-hosted model support, and explicit approval before sending data to external APIs.
- Human approval tied to an exact proposed diff before applying code changes. Merge and deployment must require separate authorization and approval.
- Sandboxed execution only in a later phase, with explicit command, filesystem, network, time, and resource controls.

Read-only MVP reports do not need code-write authorization, but repository access still needs to be constrained and auditable. No workflow should imply regulatory approval or replace bank control owners.

## 11. Seven-phase strategic roadmap overlay

This roadmap is **strategic** and does not replace the task-level phases in [ROADMAP.md](./ROADMAP.md). Dependencies are sequential unless a later phase is explicitly gated by an earlier security prerequisite. In particular, Phase 6 integrations must not be exposed remotely before baseline identity, authorization, and audit controls exist.

| Phase | Objective and deliverables | Dependencies | Proposed exit criteria and verification |
|---|---|---|---|
| **1. Correctness foundation** | Complete supported Python indexing, binding/call resolution, source evidence, graph identity/integrity, API contract, and end-to-end correctness. Conservatively report unsupported cases. | Existing Phase 1 task dependencies. No Phase 2 implementation before current Phase 1 exit criteria are met. | Labeled Python relation corpus meets proposed supported-edge precision/recall targets in §12; zero dangling graph endpoints; duplicate declaration identity tests; evidence spans correct on fixtures; known false-positive/negative regressions pass; full relevant suite and warning-as-error run recorded. |
| **2. Enterprise engineering graph** | Define versioned language-neutral IR; add multi-repository local ingestion; represent services, APIs, schemas, tests, docs, and evidence; implement persistence only after workload comparison. Add Python adapter first and design Java/JavaScript/TypeScript adapters. | Phase 1 exit. Database choice benchmark. Basic repository identity and access boundaries designed before storing enterprise data. | Equivalent Python fixtures preserve Phase 1 behavior; revision-scoped identity and idempotent re-indexing verified; cross-repository edges carry provenance; zero dangling references; documented PostgreSQL/Neo4j benchmark and decision. |
| **3. Change-impact intelligence** | Accept a source or requirement change; traverse explicit dependency rules; produce evidence paths, impact categories, and uncertainty. | Phase 2 graph/evidence model. | On a versioned labeled change set, proposed impact recall and precision targets are met; critical expected impacts are not missed in the fixed evaluation set; unsupported links remain visible; results reproducible for the same graph revision. |
| **4. Banking engineering intelligence** | Deliver the controlled synthetic read-only banking MVP, beginning with fund transfer and then payments/KYC; use curated or human-confirmed policy-to-code mappings. | Phase 3 impact engine; reviewed domain mappings and synthetic fixtures. | Demonstrate the three workflows in §3; every reported impact has revision-bound evidence or an explicit unresolved reason; human reviewers can inspect mappings; no compliance claim or automatic authoritative mapping. |
| **5. AI coding assistant** | Add repository-aware explanation, debugging/test assistance, and reviewable change proposals using the shared graph/evidence engine. Optional model explanation is grounded and policy-controlled. | Phase 4 evaluation; approved model gateway and retrieval; human-approval design. | Factual claims in fixed evaluation link to evidence; unsupported requests receive abstention; proposals are exact reviewable diffs; applying a diff requires explicit approval; merge/deploy remain separately authorized. |
| **6. REST/MCP and external agents** | Harden versioned REST contracts and expose read-only graph/impact use cases through MCP for customer-approved assistants. | Phase 5 interfaces; baseline authentication, authorization, and audit controls must already pass. | Contract tests across supported clients; denied repository access never returns content; all report facts retain evidence; security tests show zero cross-tenant/repository leakage; audit coverage complete for defined actions. |
| **7. Governance and deployment readiness** | Complete private-cloud/on-prem deployment, identity and policy integration, audit, model governance, operations, backup/restore, and supportability. | All earlier phases; deployment requirements and customer policies. | Reproducible private deployment; customer-approved model policy enforced; identity/isolation, audit, retention, recovery, upgrade, and operational tests pass; deployment claims match tested configurations. |

## 12. Benchmark methodology and proposed targets

### 12.1 Measurement plan

Create a versioned gold corpus with manually reviewed expected relationships and change-impact labels. Start with synthetic Python fixtures, then add customer-approved and sanitized examples. Label positive, negative, ambiguous, unsupported, and unresolved cases. Have independent reviewers adjudicate disagreements. Report results separately by relation type, language, syntax feature, repository, and confidence/status category.

Compare CodeGraph AI with existing tools on identical tasks, repository snapshots, prompts, and access constraints. Measure both output quality and evidence quality. Record product/model versions, configuration, latency, human review time, and data-handling assumptions. Vendor marketing statements are not benchmark results.

### 12.2 Proposed targets—not measured results

These are initial targets for review and calibration; none is currently achieved or measured:

- **Resolved relationship quality:** at least **99% precision** and **90% recall** on the explicitly supported relationship/syntax set. Report unresolved and unsupported cases separately; do not improve recall by labeling uncertain edges resolved.
- **Impact quality:** at least **95% recall** over curated known-impact items and **80% precision at 10** on the controlled MVP corpus; **100% of designated critical test impacts** found in that fixed corpus.
- **Evidence:** at least **99.5% exact source-span accuracy** on parser gold fixtures; **100%** of impact claims have a source/revision/evidence path or an explicit unresolved reason.
- **Graph integrity:** **zero dangling endpoints** and **zero duplicate stable identities** in graph validation for the evaluated snapshot.
- **Authorization:** **zero unauthorized disclosures** in the access-control test matrix; all defined repository access, query, and model-routing events produce an audit record.
- **Repeatability:** identical source revision and analyzer version produce an idempotent graph snapshot; changes to source or analyzer version are distinguishable.
- **Performance (provisional):** establish a fixed reference machine and corpus before acceptance. Initial candidate targets are full local indexing of **1M Python LOC in 10 minutes or less**, incremental re-index of **100 changed files in 60 seconds or less**, and MVP impact-report **P95 under 10 seconds**. These are proposals, not measurements, and must be revised if the benchmark workload or hardware is not representative.
- **Explanation grounding:** every factual statement in the fixed LLM explanation evaluation links to retrieved evidence; unsupported claims are counted as failures, not excused by fluent prose.

Current repository tests do not measure these targets. The latest **92-passed** suite result and the passing duplicate-alias regression are documented in §4; they are not measurements of the strategic quality targets above.

## 13. Risks and open decisions

### Risks

- **Accuracy:** name-based resolution, unsupported language semantics, repeated declarations, stale snapshots, and transitive traversal can create false edges or miss impacts. Incorrect confidence is more harmful than an explicit unresolved result.
- **Versioning:** branch drift and unstable symbol identity can make correct evidence refer to the wrong revision.
- **Security:** repository paths, indexed code, caches, MCP tools, model prompts, and logs can leak restricted information without end-to-end authorization.
- **Banking scope:** business mappings require domain ownership and review; automated mappings may appear authoritative without being so.
- **Adoption:** banks may require local deployment, procurement/security review, existing tool integration, and evidence that impact reports reduce investigation time without increasing risk.
- **Commercial:** incumbent assistants may bundle more repository context; a product must prove measurable workflow value, not merely offer another interface.
- **Operational complexity:** selecting and operating a graph database or multiple parser stacks before workload evidence may increase cost without improving outcomes.
- **Overclaiming:** static impact results are decision support, not proof of compliance, completeness, or safety.

### Open technical/product decisions

1. Which real-world repository sizes, languages, and dependency shapes should define the first benchmark corpus?
2. What is the required source-revision identity for local repositories without a remote commit SHA?
3. Which artifact formats should be modeled first beyond Python: OpenAPI, SQL/migrations, test frameworks, or business requirements?
4. Which PostgreSQL and Neo4j deployment configurations are acceptable to target banks, and what workload decides between them?
5. Which identity provider, repository ACL source, tenant model, audit retention, and key-management requirements apply to the first design partner?
6. Which external model providers, if any, may receive source or business data? What data classes are prohibited?
7. Do private-cloud/on-prem requirements include fully air-gapped operation, or is controlled outbound connectivity acceptable?
8. Who owns approval and periodic review of curated business-to-code relationships?
9. What operational benchmark hardware and availability/recovery targets are required for an initial enterprise pilot?
10. Which customer systems should be considered later for Git hosting, requirements, and workflow integrations?

## 14. References

Official product and technical documentation reviewed on **2026-12-27**:

- [Anthropic — Claude Code overview](https://code.claude.com/docs/en/overview)
- [Cursor — product homepage](https://cursor.com/)
- [Cursor — enterprise](https://cursor.com/enterprise)
- [GitHub — Copilot on GitHub and GitHub Mobile](https://docs.github.com/en/copilot/concepts/copilot-surfaces/copilot-on-github)
- [Sourcegraph — Cody](https://sourcegraph.com/docs/cody)
- [Model Context Protocol — introduction](https://modelcontextprotocol.io/docs/getting-started/intro)
- [Visual Studio Code — MCP servers](https://code.visualstudio.com/docs/agent-customization/mcp-servers)
- [Tree-sitter — introduction](https://tree-sitter.github.io/tree-sitter/)
- [PostgreSQL — recursive `WITH` queries](https://www.postgresql.org/docs/current/queries-with.html)
- [Neo4j — getting started](https://neo4j.com/docs/getting-started/)
- [LangGraph — overview](https://docs.langchain.com/oss/python/langgraph/overview)

Competitor documentation is subject to change and does not independently validate product performance. Cursor claims above are based only on Cursor’s own `cursor.com` pages; no Grok Build documentation is used or attributed to Cursor.
