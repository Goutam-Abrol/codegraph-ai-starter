# CodeGraph AI Roadmap

This is the repository's task-level roadmap. It expands the six requested product phases using the inspected implementation, tests, and documentation. The root `AGENTS.md` and `WORK_LOG.md` define the working and evidence rules.

## Status and evidence rules

- Allowed task statuses: `NOT STARTED`, `IN PROGRESS`, `BLOCKED`, `COMPLETE`.
- A task is `COMPLETE` only when all of its acceptance criteria are met and its evidence is recorded here or in `WORK_LOG.md`.
- A phase or workstream is complete only when every task in it is complete. Phase 1 must be complete before Phase 2 starts.
- Test names and the latest full-suite result are evidence of the tested scope only; they do not establish untested behavior.
- `BLOCKED` requires a documented external dependency or decision that prevents progress. No task is currently marked blocked.

## Repository evidence snapshot

Snapshot date: **2026-12-15**. Checkout: `main`, commit `73d2372` (`Make repository indexing deterministic and report truncation`); the worktree was clean when this roadmap was prepared.

- The backend is a Python 3.12 FastAPI service. `RepositoryIndexer` uses Tree-sitter Python, applies directory and size limits, and extracts Python files, symbols, imports, calls, inheritance, and potential instantiations.
- `ImportResolver` uses Python AST and currently resolves common normal, `from`, aliased, package, relative, and submodule imports to indexed files.
- `CodeGraphBuilder` produces an in-memory graph with `File`, `Class`, and `Function` nodes and `CONTAINS`, `DEFINES`, `IMPORTS`, `CALLS`, `INHERITS`, and `INSTANTIATES` relationships.
- The most recent complete backend run was `.venv/bin/python -m pytest -v -s`: **39 passed, 1 warning**. The warning is Starlette's deprecation warning about `httpx` with `starlette.testclient`.
- The VS Code extension has a chat webview, backend communication, and repository indexing summary. It does not currently present the graph.
- `/workspace/index` returns index data; `/workspace/graph` returns an in-memory graph. `/chat` is a placeholder. There is no persistent graph database, graph RAG, or LLM agent implementation.
- `README.md` and `runbook.md` contain stale statements that inheritance and instantiation are not implemented and older test totals. Those existing files were not changed as part of creating this roadmap; correcting and synchronizing project documentation remains tracked below.

## Phase 1 — Repository Intelligence

**Phase status: IN PROGRESS.** Several narrow capabilities are implemented and test-verified, but indexing reliability, resolution completeness, graph validation, export, extension visualization, performance, and acceptance evidence remain incomplete.

### P1-INDEX-01 — Python discovery, exclusions, and size protections

- **Status:** COMPLETE
- **Dependencies:** None
- **Acceptance criteria:** Recursively index supported `.py` files; exclude configured generated/dependency directories; skip symlinked directories; enforce per-file and total-byte limits; report indexed and skipped counts for tested cases.
- **Test evidence:** Full backend suite: 39 passed. Focused tests include `test_excluded_directories_are_not_indexed`, `test_symbolic_link_directories_are_not_indexed`, `test_oversized_files_are_skipped`, and `test_total_repository_size_limit_is_enforced`.
- **Remaining limitations:** Symlinked-file handling lacks a dedicated test. Deterministic discovery and file-count truncation are covered by P1-INDEX-02.

### P1-INDEX-02 — Deterministic discovery, file-count cap, and truncation reporting

- **Status:** COMPLETE
- **Dependencies:** P1-INDEX-01
- **Acceptance criteria:** Sort filtered directories and filenames deterministically; enforce `MAX_FILES` without processing beyond-cap candidates; report `truncated`, `truncation_reason`, and `unvisited_files`; distinguish unvisited candidates from skipped files; report no truncation when the cap is reached exactly with no remaining candidates.
- **Test evidence:** `test_max_files_limit_selects_files_deterministically_and_reports_truncation`, `test_max_files_limit_at_exact_end_is_not_truncated`, `test_max_files_limit_sorts_directory_traversal`, and `test_max_files_limit_does_not_stat_or_read_unvisited_files` pass. Full backend suite `.venv/bin/python -m pytest -v -s`: **43 passed, 1 warning** (Starlette `httpx` deprecation).
- **Remaining limitations:** To distinguish symlinks from non-symlink candidates, traversal performs the existing symlink-status check on encountered `.py` paths; it does not perform file-size `stat`, read, or parse on unvisited candidates. Truncation accounting covers remaining non-symlink `.py` candidates discovered during the walk.

### P1-INDEX-03 — File read failures, parser errors, and accounting

- **Status:** COMPLETE
- **Dependencies:** P1-INDEX-01
- **Acceptance criteria:** Define and test behavior for unreadable/disappearing files, invalid source bytes, parser syntax errors, and per-file failures; ensure each case is reported consistently without corrupting summary totals.
- **Test evidence:** `test_syntax_error_file_is_indexed_and_does_not_stop_indexing`, `test_read_failure_skips_file_and_continues_indexing`, `test_invalid_utf8_file_is_handled_without_stopping_indexing`, and `test_extraction_failure_does_not_leave_partial_records_or_corrupt_summary` pass. The extraction-failure test passed individually (**1 passed**); `tests/test_repository_indexer.py` passed (**17 passed**); full backend `.venv/bin/python -m pytest -v` passed (**47 passed, 1 warning**). `git diff --check` exited 0. Final review found no unrelated changes or weakened existing tests.
- **Remaining limitations:** The read-failure test injects an `OSError` from `Path.read_bytes`; a separate test for a file disappearing during traversal was not performed. The existing per-file exception boundary handles `OSError` and `ValueError`; other exception types are not converted into skipped-file results.

### P1-SYMBOL-01 — Python symbols and lexical structure

- **Status:** IN PROGRESS
- **Dependencies:** P1-INDEX-01
- **Acceptance criteria:** Extract classes, functions, methods, and nested scopes with stable qualified names and correct parent relationships; cover async definitions and repeated names explicitly.
- **Test evidence:** Graph-builder fixtures exercise class/function symbols; the indexer suite has no dedicated comprehensive symbol-extraction test.
- **Remaining limitations:** Parameters, signatures, decorators, variables, properties, and other language constructs are not represented as symbols.

### P1-SOURCE-01 — Source locations and traceability

- **Status:** IN PROGRESS
- **Dependencies:** P1-SYMBOL-01
- **Acceptance criteria:** Preserve normalized repository-relative file paths and precise source spans for symbols, imports, and call sites; retain traceability in graph output and exports.
- **Test evidence:** Symbol and call records include file paths and one-based line values; `test_function_calls_are_extracted` checks a call line. Graph relationships do not currently retain call-site locations.
- **Remaining limitations:** Columns, end positions, stable call-site IDs, and edge-to-source traceability are absent.

### P1-IMPORT-01 — Common Python import resolution

- **Status:** COMPLETE
- **Dependencies:** P1-INDEX-01
- **Acceptance criteria:** Resolve tested normal, multiple, aliased, `from`, package, relative, and submodule imports to indexed files; return no targets for invalid import syntax.
- **Test evidence:** Full backend suite: 39 passed. `test_normal_import`, `test_from_import`, `test_multiple_imports`, `test_aliased_import`, `test_package_import`, `test_relative_import`, and `test_invalid_import` pass.
- **Remaining limitations:** Completion is limited to these tested forms; it does not imply complete Python import semantics.

### P1-IMPORT-02 — Import ambiguity, shadowing, and re-exports

- **Status:** IN PROGRESS
- **Dependencies:** P1-IMPORT-01, P1-SYMBOL-01
- **Acceptance criteria:** Detect duplicate module mappings and conflicting bindings; model Python rebinding/shadowing sufficiently to avoid false edges; follow supported re-export chains or explicitly report them unresolved; add tests for each supported rule.
- **Test evidence:** No current tests cover duplicate derived module names, re-export chains, wildcard imports, or local shadowing.
- **Remaining limitations:** The module map stores one file per derived module name; re-export chains are not followed and conflicts are not reported.

### P1-CALL-01 — Core call extraction and verified resolution patterns

- **Status:** COMPLETE
- **Dependencies:** P1-SYMBOL-01, P1-IMPORT-01, P1-SOURCE-01
- **Acceptance criteria:** Extract basic call records and verify unique same-file function calls, same-class `self.method()` calls, direct imported function calls, imported function aliases, module aliases, and the top-level-call-versus-method false-positive guard.
- **Test evidence:** Full backend suite: 39 passed. Relevant tests include `test_function_calls_are_extracted`, `test_function_call_relationship`, `test_self_method_calls_resolve_within_correct_class`, three cross-file call tests, and `test_top_level_call_does_not_resolve_to_class_method`.
- **Remaining limitations:** This is a tested baseline, not complete Python call semantics. It does not establish correctness for nested calls, lexical shadowing, arbitrary receivers, re-exports, or dynamic dispatch.

### P1-CALL-02 — Scope-aware, ambiguous, and advanced call resolution

- **Status:** IN PROGRESS
- **Dependencies:** P1-CALL-01, P1-IMPORT-02
- **Acceptance criteria:** Define tested resolution rules for same-named module functions, methods, nested functions, duplicate imports, local rebinding, and supported `cls`, `super`, and receiver cases; unresolved or ambiguous calls must not create incorrect `CALLS` edges.
- **Test evidence:** One regression verifies that a top-level `reset()` does not resolve to the sole `Worker.reset` method. Existing same-class `self.method()` and basic import-call tests pass.
- **Remaining limitations:** Arbitrary object methods, class-qualified methods, `cls`, `super`, inheritance dispatch, dynamic calls, shadowing, and ambiguous-call diagnostics remain incomplete.

### P1-CLASS-01 — Class inheritance relationships

- **Status:** COMPLETE
- **Dependencies:** P1-SYMBOL-01, P1-IMPORT-01, P1-GRAPH-01
- **Acceptance criteria:** Extract parent expressions and create resolved `INHERITS` edges for tested same-file, multiple, cross-file, and imported-alias cases; do not create edges for unresolved parents.
- **Test evidence:** Full backend suite: 39 passed. `test_same_file_class_inheritance`, `test_multiple_class_inheritance`, `test_cross_file_class_inheritance`, and `test_cross_file_class_inheritance_with_import_alias` pass; indexer inheritance extraction tests pass.
- **Remaining limitations:** Complex expressions, dynamic bases, and complete Python MRO semantics are not modeled. Existing README/runbook claims that inheritance is unimplemented are stale.

### P1-CLASS-02 — Class instantiation relationships

- **Status:** COMPLETE
- **Dependencies:** P1-SYMBOL-01, P1-IMPORT-01, P1-GRAPH-01
- **Acceptance criteria:** Create `INSTANTIATES` edges for tested same-file, cross-file, imported-alias, and module-alias class construction; omit unresolved targets.
- **Test evidence:** Full backend suite: 39 passed. `test_same_file_class_instantiation`, `test_cross_file_class_instantiation`, `test_class_instantiation_with_import_alias`, `test_class_instantiation_with_module_alias`, and `test_unresolved_class_instantiation_does_not_create_relationship` pass.
- **Remaining limitations:** The indexer records every call as a potential instantiation; dynamic constructors and factories are not semantically distinguished. Existing README/runbook claims that instantiation is unimplemented are stale.

### P1-GRAPH-01 — Core graph construction and duplicate-edge prevention

- **Status:** COMPLETE
- **Dependencies:** P1-SYMBOL-01
- **Acceptance criteria:** Build file, class, and function nodes; create tested containment, definition, import, call, inheritance, and instantiation relationships; prevent duplicate relationship triples.
- **Test evidence:** Full backend suite: 39 passed. `test_empty_graph`, `test_graph_node_and_relationship_creation`, `test_duplicate_relationships_are_prevented`, `test_class_method_relationship`, `test_import_relationship`, call, inheritance, and instantiation tests pass.
- **Remaining limitations:** No independent graph validator exists; this task does not cover node-ID collisions, dangling edges from malformed input, or graph schema versioning.

### P1-GRAPH-02 — Graph integrity and ambiguity validation

- **Status:** NOT STARTED
- **Dependencies:** P1-GRAPH-01, P1-CALL-02, P1-IMPORT-02
- **Acceptance criteria:** Validate node identity uniqueness, relationship endpoint existence, allowed node/edge types, duplicate handling, and unresolved/ambiguous resolution behavior; add malformed-input and collision regression cases.
- **Test evidence:** Duplicate relationship prevention is tested. No explicit validator or endpoint/collision test exists.
- **Remaining limitations:** Graph integrity is currently inferred from normal builder paths rather than checked as an explicit invariant.

### P1-API-01 — Index and graph API contracts

- **Status:** IN PROGRESS
- **Dependencies:** P1-INDEX-01, P1-GRAPH-01
- **Acceptance criteria:** Specify and validate request/response schemas, errors, limits, and summary fields for `/workspace/index` and `/workspace/graph`; preserve stable contracts with API tests.
- **Test evidence:** `test_workspace_graph` verifies HTTP success and basic graph summary fields; current full suite has 39 passing tests.
- **Remaining limitations:** Graph/index responses are untyped dictionaries; error and boundary contracts have limited tests.

### P1-EXPORT-01 — JSON graph export

- **Status:** IN PROGRESS
- **Dependencies:** P1-API-01, P1-GRAPH-02, P1-SOURCE-01
- **Acceptance criteria:** Define a documented, stable JSON graph schema with identity, source traceability, relationship counts, and serialization guarantees; test representative and empty exports.
- **Test evidence:** `/workspace/graph` currently returns JSON containing summary, nodes, and relationships; `test_workspace_graph` checks a minimal response.
- **Remaining limitations:** No versioned schema, dedicated export contract, filtering, or comprehensive export tests.

### P1-TEST-01 — Regression and end-to-end repository coverage

- **Status:** IN PROGRESS
- **Dependencies:** P1-INDEX-03, P1-SYMBOL-01, P1-IMPORT-02, P1-CALL-02, P1-GRAPH-02, P1-API-01
- **Acceptance criteria:** Add focused tests for each supported behavior and edge case, plus end-to-end fixtures that verify index-to-API graph output and absence of false edges.
- **Test evidence:** The full backend suite currently reports 39 passed, 1 warning. It contains unit and basic API tests but no comprehensive repository fixture or graph-invariant suite.
- **Remaining limitations:** Significant edge-case, end-to-end, extension, and scale coverage is absent.

### P1-PERF-01 — Performance and large-repository behavior

- **Status:** NOT STARTED
- **Dependencies:** P1-INDEX-02, P1-GRAPH-02, P1-EXPORT-01
- **Acceptance criteria:** Define representative repository sizes and performance budgets; benchmark indexing, resolution, graph building, and serialization; verify memory and limit behavior under load.
- **Test evidence:** No benchmark or large-repository test is present.
- **Remaining limitations:** No measured throughput, memory profile, or scale target.

### P1-EXT-01 — VS Code indexing integration and error handling

- **Status:** IN PROGRESS
- **Dependencies:** P1-API-01
- **Acceptance criteria:** Reliably select workspace roots, call indexing APIs, surface progress/results/errors, handle cancellation and backend failures, and cover extension behavior with tests or documented manual acceptance evidence.
- **Test evidence:** `extension/src/extension.ts` implements repository-root detection, `/workspace/index` requests, summary display, and error messages. No extension automated test suite is present.
- **Remaining limitations:** Root detection is repository-specific; graph endpoint is not consumed; extension behavior lacks automated verification.

### P1-EXT-02 — VS Code graph visualization

- **Status:** NOT STARTED
- **Dependencies:** P1-EXPORT-01, P1-EXT-01
- **Acceptance criteria:** Provide a usable graph view for nodes and relationships, navigation/filtering appropriate to the Phase 1 graph, source-location navigation, and visible empty/error/loading states; verify with extension tests or recorded acceptance checks.
- **Test evidence:** No graph visualization implementation or test exists.
- **Remaining limitations:** Current webview is chat and indexing status only.

### P1-DOC-01 — Canonical Phase 1 roadmap and operating evidence

- **Status:** COMPLETE
- **Dependencies:** None
- **Acceptance criteria:** Create root-level operating instructions, task-level six-phase roadmap, and evidence-based work log; reconcile status claims with inspected code/tests; record documentation validation and exactly one next task.
- **Test evidence:** `git diff --check` exited 0 with no output. Because the new files are untracked, `git diff --no-index --check /dev/null <file>` was also run for each; each emitted no whitespace diagnostics and returned 1 because the file differs from `/dev/null`. No application tests were run for this documentation-only task.
- **Remaining limitations:** Existing `README.md` and `runbook.md` remain stale until a separately approved documentation task updates them.

### Phase 1 exit criteria

Phase 1 is not complete until every Phase 1 task is `COMPLETE`, the test and performance acceptance criteria are met, the API/export behavior is documented, the VS Code graph experience is verified, and remaining limitations are explicitly accepted by the user. Current phase status remains **IN PROGRESS**.

## Phase 2 — Polyglot Intermediate Representation and Graph Database

**Phase status: NOT STARTED.** This phase depends on completing Phase 1.

### P2-IR-01 — Language-neutral intermediate representation

- **Status:** NOT STARTED
- **Dependencies:** Phase 1 exit criteria
- **Acceptance criteria:** Specify stable language-neutral records for files, symbols, scopes, source locations, imports, calls, and relationships; validate the schema with fixtures from every supported language.
- **Test evidence:** None; no language-neutral IR is present.
- **Remaining limitations:** Current index records and graph construction are Python-specific.

### P2-PARSER-01 — Python IR adapter

- **Status:** NOT STARTED
- **Dependencies:** P2-IR-01
- **Acceptance criteria:** Adapt the verified Python parser/indexer into the IR without losing supported Phase 1 behavior or source locations; pass Python regression tests against equivalent graph output.
- **Test evidence:** None; current indexer returns its own Python-specific dictionary.
- **Remaining limitations:** No IR adapter or cross-language compatibility layer.

### P2-PARSER-02 — Java indexing

- **Status:** NOT STARTED
- **Dependencies:** P2-IR-01
- **Acceptance criteria:** Discover Java files and extract tested declarations, scopes, imports, calls, inheritance/implementation, and source locations into the IR.
- **Test evidence:** None; Java parsing is absent.
- **Remaining limitations:** Language semantics and parser choice remain undecided.

### P2-PARSER-03 — JavaScript and TypeScript indexing

- **Status:** NOT STARTED
- **Dependencies:** P2-IR-01
- **Acceptance criteria:** Discover JavaScript/TypeScript files and extract tested declarations, scopes, imports, calls, class relationships, and source locations into the IR.
- **Test evidence:** None; JavaScript and TypeScript parsing are absent.
- **Remaining limitations:** Language-specific module and type semantics remain unmodeled.

### P2-GRAPH-01 — Neo4j graph schema and persistence

- **Status:** NOT STARTED
- **Dependencies:** P2-IR-01, Phase 1 exit criteria
- **Acceptance criteria:** Define graph labels, relationship types, schema versioning, persistence lifecycle, and migration strategy; verify durable round trips.
- **Test evidence:** None; graph is currently in memory.
- **Remaining limitations:** No database configuration or persistence layer exists.

### P2-GRAPH-02 — Constraints, indexes, and idempotent upserts

- **Status:** NOT STARTED
- **Dependencies:** P2-GRAPH-01
- **Acceptance criteria:** Enforce unique identities and required properties; add justified indexes; verify repeat upserts are idempotent and updates do not leave stale graph data.
- **Test evidence:** None; no Neo4j schema or upsert tests exist.
- **Remaining limitations:** Identity strategy and update semantics remain undecided.

### P2-GRAPH-03 — Cross-language graph relationships

- **Status:** NOT STARTED
- **Dependencies:** P2-PARSER-02, P2-PARSER-03, P2-GRAPH-02
- **Acceptance criteria:** Represent and test cross-file and supported cross-language references consistently in the IR and persisted graph.
- **Test evidence:** None; only Python relationships are implemented.
- **Remaining limitations:** Cross-language resolution rules are not defined.

### P2-QUERY-01 — Graph queries and performance

- **Status:** NOT STARTED
- **Dependencies:** P2-GRAPH-02, P2-GRAPH-03
- **Acceptance criteria:** Provide documented graph queries for symbols and dependencies; benchmark representative repository workloads and meet agreed latency/resource budgets.
- **Test evidence:** None; no graph database or query benchmarks exist.
- **Remaining limitations:** Query API and performance targets remain undefined.

## Phase 3 — Graph RAG

**Phase status: NOT STARTED.** Depends on completing Phase 2.

### P3-RETRIEVE-01 — Graph-aware code retrieval and ranking

- **Status:** NOT STARTED
- **Dependencies:** Phase 2 exit criteria
- **Acceptance criteria:** Retrieve relevant code using graph structure and a documented ranking strategy; test precision/recall on a labeled repository query set.
- **Test evidence:** None; no retrieval or embedding implementation exists.
- **Remaining limitations:** Ranking metrics and evaluation corpus are not defined.

### P3-CONTEXT-01 — Dependency-aware context assembly

- **Status:** NOT STARTED
- **Dependencies:** P3-RETRIEVE-01
- **Acceptance criteria:** Assemble bounded context using relevant symbols and dependency relationships; test token/size budgets and source coverage.
- **Test evidence:** None; no context assembly exists.
- **Remaining limitations:** Context budget and supported relationship policies remain undecided.

### P3-EVAL-01 — Retrieval grounding and evaluation

- **Status:** NOT STARTED
- **Dependencies:** P3-RETRIEVE-01, P3-CONTEXT-01
- **Acceptance criteria:** Measure retrieval relevance and grounding; expose source references for retrieved facts; include regression fixtures for expected and misleading matches.
- **Test evidence:** None; no retrieval evaluation exists.
- **Remaining limitations:** No gold dataset or grounding policy exists.

### P3-API-01 — Graph RAG API and VS Code integration

- **Status:** NOT STARTED
- **Dependencies:** P3-EVAL-01
- **Acceptance criteria:** Publish a versioned retrieval API and present grounded results with source navigation in VS Code; test API contracts and extension error states.
- **Test evidence:** None; current `/chat` is a placeholder and the extension has no retrieval flow.
- **Remaining limitations:** No RAG API or UI exists.

## Phase 4 — LLM Gateway and Agent Orchestration

**Phase status: NOT STARTED.** Depends on completing Phase 3.

### P4-GATEWAY-01 — Model provider abstraction and gateway

- **Status:** NOT STARTED
- **Dependencies:** Phase 3 exit criteria
- **Acceptance criteria:** Define provider-neutral requests/responses and support approved self-hosted and external providers through explicit configuration and contract tests.
- **Test evidence:** None; no LLM provider is connected.
- **Remaining limitations:** Provider, data handling, and availability policies require design.

### P4-POLICY-01 — Routing, policy, logging, and cost controls

- **Status:** NOT STARTED
- **Dependencies:** P4-GATEWAY-01
- **Acceptance criteria:** Enforce model routing and data policies; record safe operational metadata, token usage, and cost without logging secrets or source content beyond policy.
- **Test evidence:** None; no gateway policies or usage tracking exist.
- **Remaining limitations:** Enterprise model policy and retention requirements are unspecified.

### P4-AGENT-01 — LangGraph orchestration and repository-aware agents

- **Status:** NOT STARTED
- **Dependencies:** P4-GATEWAY-01, P3-API-01
- **Acceptance criteria:** Implement traceable agent workflows that use repository retrieval and tools; test success, failure, and bounded-loop behavior.
- **Test evidence:** None; no LangGraph orchestration or agent exists.
- **Remaining limitations:** Agent capabilities and tool boundaries need approval.

### P4-AGENT-02 — Context, permissions, and evaluation

- **Status:** NOT STARTED
- **Dependencies:** P4-POLICY-01, P4-AGENT-01
- **Acceptance criteria:** Enforce per-tool permissions, context limits, and reproducible quality/safety evaluations for agent workflows.
- **Test evidence:** None; no agent permission or evaluation suite exists.
- **Remaining limitations:** Permission model and evaluation benchmarks are undefined.

## Phase 5 — Human Approval and Controlled Execution

**Phase status: NOT STARTED.** Depends on completing Phase 4.

### P5-CHANGE-01 — Proposed changes and reviewable diffs

- **Status:** NOT STARTED
- **Dependencies:** Phase 4 exit criteria
- **Acceptance criteria:** Agents produce structured proposed changes and exact reviewable diffs without applying them; verify proposal integrity and source references.
- **Test evidence:** None; autonomous change proposals are not implemented.
- **Remaining limitations:** Patch format and review UI are undecided.

### P5-APPROVAL-01 — Explicit human approval before applying changes

- **Status:** NOT STARTED
- **Dependencies:** P5-CHANGE-01
- **Acceptance criteria:** Require explicit user approval tied to a specific diff before any write; reject stale or modified proposals and test approval boundaries.
- **Test evidence:** None; no agent file modification flow exists.
- **Remaining limitations:** Approval identity and policy integration require design.

### P5-EXEC-01 — Permission-controlled sandboxed execution

- **Status:** NOT STARTED
- **Dependencies:** P5-APPROVAL-01
- **Acceptance criteria:** Execute only authorized commands in a bounded sandbox; control file access, time, network, and resources; test denied and allowed operations.
- **Test evidence:** None; no controlled execution system exists.
- **Remaining limitations:** Sandbox threat model and execution environment are not defined.

### P5-AUDIT-01 — Audit, rollback, and separate merge/deploy approval

- **Status:** NOT STARTED
- **Dependencies:** P5-EXEC-01
- **Acceptance criteria:** Record proposal, approval, execution, test, rollback, merge, and deployment events; require separate explicit permissions for merge and deployment; verify rollback and audit integrity.
- **Test evidence:** None; no audit or rollback flow exists.
- **Remaining limitations:** Audit retention and integration requirements are unspecified.

## Phase 6 — Enterprise Governance and Private Deployment

**Phase status: NOT STARTED.** Depends on completing Phase 5.

### P6-DEPLOY-01 — Private cloud and on-premises readiness

- **Status:** NOT STARTED
- **Dependencies:** Phase 5 exit criteria
- **Acceptance criteria:** Document and validate supported private deployment architectures, configuration, upgrades, network boundaries, and operational prerequisites.
- **Test evidence:** None; current product is a local development service.
- **Remaining limitations:** No deployment packaging or environment support matrix exists.

### P6-IDENTITY-01 — Tenant isolation, access control, and SSO

- **Status:** NOT STARTED
- **Dependencies:** P6-DEPLOY-01
- **Acceptance criteria:** Enforce tenant isolation and authorization across APIs, data, graph storage, and agent tools; integrate approved SSO/identity providers and test isolation boundaries.
- **Test evidence:** None; authentication and tenant isolation are absent.
- **Remaining limitations:** Identity provider and tenancy model are undecided.

### P6-SECURITY-01 — Secrets, encryption, privacy, and model governance

- **Status:** NOT STARTED
- **Dependencies:** P6-IDENTITY-01, P4-POLICY-01
- **Acceptance criteria:** Protect secrets and data in transit/at rest; enforce privacy and model-use policies; test secret handling, retention, and access controls.
- **Test evidence:** None; enterprise secret and model-governance controls are absent.
- **Remaining limitations:** Compliance targets and key-management model require approval.

### P6-AUDIT-01 — Enterprise audit and policy enforcement

- **Status:** NOT STARTED
- **Dependencies:** P6-IDENTITY-01, P5-AUDIT-01
- **Acceptance criteria:** Provide tamper-evident audit events and enforce administrative policies across users, repositories, models, and changes; verify policy-denial and audit coverage.
- **Test evidence:** None; enterprise audit and policy systems are absent.
- **Remaining limitations:** Audit destination, retention, and policy ownership are undefined.

### P6-OPS-01 — Monitoring, reliability, backup, and disaster recovery

- **Status:** NOT STARTED
- **Dependencies:** P6-DEPLOY-01, P6-IDENTITY-01
- **Acceptance criteria:** Define service-level targets, observability, alerting, backup/restore, and disaster recovery; test recovery procedures and operational failure modes.
- **Test evidence:** None; enterprise operational controls are absent.
- **Remaining limitations:** Availability and recovery targets are not agreed.

### P6-DOC-01 — Enterprise deployment and governance documentation

- **Status:** NOT STARTED
- **Dependencies:** P6-DEPLOY-01, P6-SECURITY-01, P6-AUDIT-01, P6-OPS-01
- **Acceptance criteria:** Publish reviewed deployment, security, identity, operations, backup, and governance procedures matching tested product behavior.
- **Test evidence:** None; enterprise deployment documentation does not exist.
- **Remaining limitations:** Documentation cannot be finalized until enterprise architecture decisions are made.

## Known bugs, technical debt, unsupported behavior, risks, and deferred work

### Known bugs and correctness gaps

- `P1-INDEX-02`: Resolved. Remaining non-symlink `.py` candidates after `MAX_FILES` are counted as unvisited and surfaced through truncation summary fields.
- `P1-IMPORT-02`: Duplicate module names overwrite prior mappings; re-export chains and binding shadowing are not modeled.
- `P1-CALL-02`: Call resolution remains name-based outside the narrow tested top-level false-positive fix; some ambiguous or dynamic calls remain unresolved or can be misattributed.
- `P1-CLASS-02`: Instantiation extraction records all call expressions as candidates; graph construction filters candidates to known classes.
- `P1-GRAPH-02`: Graph integrity is not validated by an explicit validator.
- `P1-API-01` / `P1-EXPORT-01`: API responses are mostly untyped dictionaries; graph export has no versioned schema.

### Technical debt and unsupported behavior

- Python is the only indexed language; graph storage is in memory.
- Dynamic dispatch, arbitrary receiver typing, full Python import semantics, and call-site edge traceability are unsupported or incomplete.
- Extension workspace discovery is repository-specific; extension graph visualization and automated extension tests are absent.
- `backend/test_graph_builder.py` is an ad hoc script that indexes and prints a repository graph at import time; it is outside configured `backend/tests` and should be assessed separately before use.
- Existing README/runbook status, test counts, and inheritance/instantiation claims are stale; synchronize them under an approved documentation task.

### Risks and deferred work

- Do not claim repository-level accuracy from the current synthetic/unit test set alone; add representative end-to-end and large-repository evidence.
- Neo4j, polyglot parsing, Graph RAG, LLM agents, controlled execution, and enterprise infrastructure are deferred until their phase dependencies are met.

### Decisions requiring user approval

- Any change to public API or graph schema, supported languages, persistence model, call-resolution policy, performance budgets, enterprise identity/deployment architecture, or roadmap phase order.
