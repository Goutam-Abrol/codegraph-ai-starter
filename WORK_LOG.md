# CodeGraph AI Work Log

This log records verified repository work. Dates use UTC. Each entry records the roadmap task ID, changed files, tests actually run, results, limitations, and exactly one next task.

## 2026-12-10 — P1-CALL-01

- **Summary:** Added a regression case for an unqualified top-level call incorrectly resolving to a class method, then applied the narrow top-level candidate filter in the same-file call fallback.
- **Changed files:** `backend/src/codegraph_ai/services/graph_builder.py`; `backend/tests/test_graph_builder.py`.
- **Tests and results:** Targeted `test_top_level_call_does_not_resolve_to_class_method` passed. Full backend command `.venv/bin/python -m pytest -v -s`: **39 passed, 1 warning**. The warning is Starlette's deprecation notice for `httpx` with `starlette.testclient`.
- **Limitations:** This fixes only the verified top-level same-file false-positive case. Scope-aware nested resolution, import shadowing, re-exports, arbitrary receiver calls, graph validation, and other Phase 1 work remain open.
- **Next task:** `P1-DOC-01` — establish the evidence-based root instructions, roadmap, and work log.

## 2026-12-10 — P1-DOC-01

- **Summary:** Establish the permanent repository workflow instructions, six-phase task roadmap, and evidence-based work log from the inspected repository state.
- **Changed files:** `AGENTS.md`; `ROADMAP.md`; `WORK_LOG.md`.
- **Tests and results:** `git diff --check` — exit code 0, no output. Since the files are untracked, `git diff --no-index --check /dev/null <file>` was also run for each; all produced no whitespace diagnostics and returned 1 because the files differ from `/dev/null`. Application tests were not run for this documentation-only task. Latest verified application baseline remains 39 passed, 1 warning, as recorded above.
- **Limitations:** `README.md` and `runbook.md` retain outdated status statements and test totals; their synchronization is tracked as a future approved documentation task. Phase 1 remains in progress.
- **Next task:** `P1-INDEX-02` — deterministic file discovery, maximum-file behavior, and explicit truncation reporting.

## 2026-12-15 — P1-INDEX-02

- **Summary:** Made repository traversal deterministic and added explicit maximum-file truncation accounting. Once the successful indexing limit is reached, remaining non-symlink Python candidates are counted as unvisited without file-size checks, reads, or parsing; these candidates remain separate from `skipped_files`.
- **Changed files:** `backend/src/codegraph_ai/services/repository_indexer.py`; `backend/tests/test_repository_indexer.py`; `ROADMAP.md`; `WORK_LOG.md`.
- **Tests and results:** The four focused cap/order tests passed (`4 passed`). The complete indexer module passed (`13 passed`). Full backend `.venv/bin/python -m pytest -v -s` passed (`43 passed, 1 warning`). A sandbox run stalled at `tests/test_api.py::test_health`; the same suite completed outside the sandbox restriction. The warning is Starlette's deprecation notice for `httpx` with `starlette.testclient`.
- **Limitations:** Symlink classification requires a symlink-status check for encountered `.py` paths. Unvisited candidates receive no file-size `stat`, read, or parse. The summary counts remaining non-symlink `.py` candidates discovered during traversal.
- **Next task:** `P1-INDEX-03` — specify and test file-read failures, parser errors, and per-file accounting.

## 2026-12-15 — P1-INDEX-03

- **Summary:** Added per-file rollback checkpoints for the file list and five extraction collections, plus `total_size`. When the existing `(OSError, ValueError)` handler catches a per-file failure, it restores those checkpoints, increments `skipped_files` once, and proceeds to later files. Syntax-error and invalid-UTF-8 source remain indexed with `has_syntax_errors` set from the Tree-sitter result.
- **Changed files:** `backend/src/codegraph_ai/services/repository_indexer.py`; `backend/tests/test_repository_indexer.py`; `ROADMAP.md`; `WORK_LOG.md`.
- **Tests and results:** The extraction rollback regression passed individually (**1 passed**). The complete indexer module `.venv/bin/python -m pytest tests/test_repository_indexer.py -q --tb=short` passed (**17 passed**). The full backend suite `.venv/bin/python -m pytest -v` passed (**47 passed, 1 warning**). The warning was Starlette's deprecation warning about `httpx` with `starlette.testclient`. Final `git diff --check` exited 0 with no output.
- **Review:** Final code review approved the rollback checkpoints, exception boundary, preservation of `MAX_FILES`/truncation and parser behavior, and four focused regression tests. No unrelated changes or weakened existing tests were found.
- **Limitations:** The read-failure regression simulates an `OSError` from `Path.read_bytes`; a separate test for a file disappearing during traversal was not performed. Exceptions other than `OSError` and `ValueError` remain outside the per-file skip boundary.
- **Next task:** `P1-SYMBOL-01` — verify Python symbol and lexical-scope extraction.

## 2026-12-15 — P1-SYMBOL-01

- **Summary:** Verified Python symbol extraction for nested lexical scopes, async definitions, and repeated declarations in the same scope. Qualified-name prefixes identify tested lexical parents; repeated declarations remain separate records with identical qualified names and distinct source spans. No implementation change was needed for these cases.
- **Changed files:** `backend/tests/test_repository_indexer.py`; `ROADMAP.md`; `WORK_LOG.md`.
- **Tests and results:** The three focused symbol tests passed together (**3 passed**). The complete indexer module `.venv/bin/python -m pytest tests/test_repository_indexer.py -q --tb=short` passed (**20 passed**). The full backend `.venv/bin/python -m pytest -v` passed with elevated execution (**50 passed, 1 warning**); the warning is Starlette's `httpx` deprecation notice for `starlette.testclient`. The sandboxed attempt stalled at `tests/test_api.py::test_health`. `git diff --check` exited 0 with no output.
- **Limitations:** Parameters, signatures, decorators, variables, properties, and other constructs are not part of symbol extraction. Graph-builder identity collisions for repeated qualified names remain a separate graph-integrity follow-up and were not addressed.
- **Next task:** `P1-SOURCE-01` — source locations and traceability.

## 2026-12-15 — P1-SOURCE-01 (CALLS location slice)

- **Summary:** Preserved the resolved call record's repository-relative `file` and one-based `line` on its `CALLS` relationship. `add_relationship()` accepts optional properties; relationship identity and deduplication remain keyed by `(source, target, type)`. Other relationship types are unchanged.
- **Changed files:** `backend/src/codegraph_ai/services/graph_builder.py`; `backend/tests/test_graph_builder.py`; `ROADMAP.md`; `WORK_LOG.md`.
- **Tests and results:** `test_call_relationship_preserves_source_location` passed (**1 passed**); `tests/test_graph_builder.py` passed (**21 passed**); full backend `.venv/bin/python -m pytest -v` passed against the working tree (**51 passed, 1 warning**). The warning is Starlette's `httpx` deprecation notice for `starlette.testclient`. A prior sandboxed full-suite attempt stalled at `tests/test_api.py::test_health`; the full suite against this working tree completed with elevated execution. `git diff --check` exited 0.
- **Limitations:** Multiple call sites resolving to the same relationship retain only the first location due to existing deduplication. Columns, end positions, source locations on import/inheritance/instantiation relationships, and broader graph/export traceability remain outstanding. P1-SOURCE-01 remains in progress.
- **Next task:** `P1-SOURCE-01` — add source locations to another relationship or export surface, starting with a separately reviewed narrow slice.

## 2026-12-15 — P1-SOURCE-01 (IMPORTS location slice)

- **Summary:** Preserved the import record's repository-relative `file` and mapped its one-based `start_line` to `line` on resolved `IMPORTS` relationships. `add_relationship()` accepts optional relationship properties; identity and deduplication remain based on `(source, target, type)`. Other relationship types remain unchanged.
- **Changed files:** `backend/src/codegraph_ai/services/graph_builder.py`; `backend/tests/test_graph_builder.py`; `ROADMAP.md`; `WORK_LOG.md`.
- **Tests and results:** The `test_import_relationship_preserves_source_location` regression passed (**1 passed**); `tests/test_graph_builder.py` passed (**22 passed**); full backend `.venv/bin/python -m pytest -v` passed (**52 passed, 1 warning**). The warning is Starlette's deprecation warning about `httpx` with `starlette.testclient`. The sandboxed full-suite attempt stalled at `tests/test_api.py::test_health`; elevated execution passed. `git diff --check` exited 0.
- **Limitations:** Multiple call sites or imports resolving to the same relationship retain only the first location because relationship deduplication is unchanged. Columns, end positions, inheritance and instantiation locations, and broader graph/export traceability remain outstanding. P1-SOURCE-01 remains in progress.
- **Next task:** `P1-SOURCE-01` — investigate and propose the next narrow source-location slice, with inheritance relationship traceability as a candidate.

## 2026-12-16 — P1-SOURCE-01 (INHERITS and INSTANTIATES location slices)

- **Summary:** Forwarded `file` and `line` from inheritance and instantiation records to resolved `INHERITS` and `INSTANTIATES` relationships. Together with the earlier CALLS and IMPORTS slices, all four relationship types now carry one source location. Relationship identity and deduplication remain `(source, target, type)`.
- **Changed files:** `backend/src/codegraph_ai/services/graph_builder.py`; `backend/tests/test_graph_builder.py`; `ROADMAP.md`; `WORK_LOG.md`.
- **Tests and results:** `test_inheritance_relationship_preserves_source_location` passed (**1 passed**); the graph-builder module then passed (**23 passed**). `test_instantiation_relationship_preserves_source_location` passed (**1 passed**); the graph-builder module then passed (**24 passed**). Full backend `.venv/bin/python -m pytest -v` passed after all four source-location slices (**54 passed, 1 warning**). The warning is Starlette's `httpx` deprecation notice for `starlette.testclient`; the sandboxed run stalled at `tests/test_api.py::test_health` and the elevated run passed. `git diff --check` exited 0.
- **Limitations:** Multiple source records resolving to the same relationship still retain only the first location. No `locations` array or identity change was introduced. Columns, end positions, and broader graph/export traceability remain outstanding.
- **Next task:** `P1-SOURCE-01` — investigate multi-site location requirements and representation options before proposing any change to relationship deduplication or graph/export shape.

## 2026-12-16 — P1-SOURCE-01 (multi-site location aggregation)

- **Summary:** Aggregated source locations for `CALLS`, `IMPORTS`, `INHERITS`, and `INSTANTIATES` on one semantic relationship. Duplicate location objects are retained and sorted by repository-relative file then line, with missing values last. Top-level `file` and `line` mirror the first sorted location; relationship identity and counts remain based on `(source, target, type)`.
- **Changed files:** `backend/src/codegraph_ai/services/graph_builder.py`; `backend/tests/test_graph_builder.py`; `backend/tests/test_api.py`; `ROADMAP.md`; `WORK_LOG.md`.
- **Tests and results:** The graph-builder aggregation and `/workspace/graph` API serialization regressions passed (**2 passed, 1 warning**). The graph-builder module passed (**25 passed**). The full backend suite `.venv/bin/python -m pytest -v` passed (**56 passed, 1 warning**). Both warnings refer to the existing Starlette deprecation about `httpx` with `starlette.testclient`. `git diff --check` exited 0.
- **Limitations:** P1-SOURCE-01 remains in progress because locations lack columns and full source spans; two distinct occurrences on the same line are retained as repeated entries but cannot be distinguished. The documented/versioned graph export contract remains incomplete.
- **Next task:** `P1-SOURCE-01` — add precise source columns/spans and complete graph/export traceability while preserving the verified multi-location contract.

## 2026-12-16 — P1-SOURCE-01 (source spans and versioned graph response)

- **Summary:** Added complete Tree-sitter source spans to symbol, import, call, instantiation, and individual inheritance-parent records; propagated spans to graph symbol nodes and aggregated relationship locations. `/workspace/graph` now includes `schema_version: 1`. Multi-site ordering, duplicate retention, top-level compatibility projections, and semantic relationship identity remain as approved.
- **Changed files:** `backend/src/codegraph_ai/services/repository_indexer.py`; `backend/src/codegraph_ai/services/graph_builder.py`; `backend/tests/test_repository_indexer.py`; `backend/tests/test_graph_builder.py`; `backend/tests/test_api.py`; `ROADMAP.md`; `WORK_LOG.md`.
- **Tests and results:** Focused regressions cover decorated symbol spans and UTF-8 byte columns, multiline import/call/instantiation spans, per-parent inheritance spans, graph-node and relationship propagation, ordering and duplicate locations, and API serialization/versioning. Full backend command `.venv/bin/python -m pytest -q --tb=short` passed (**63 passed, 1 warning**). The warning is the existing Starlette `httpx` deprecation. A sandboxed run stalled silently; the same command completed successfully in the established WSL execution context. `git diff --check` passed.
- **Limitations:** Byte offsets are revision-local and are not stable occurrence identifiers. Exact duplicate locations remain duplicated without separate occurrence IDs. Comprehensive standalone JSON export documentation and acceptance remain tracked under P1-EXPORT-01.
- **Next task:** `P1-IMPORT-02` — resolve duplicate module mappings, re-exports, and import shadowing. `P1-EXPORT-01` remains IN PROGRESS, but its full acceptance depends on `P1-GRAPH-02`; `P1-GRAPH-02` depends on `P1-IMPORT-02` and `P1-CALL-02`, and `P1-CALL-02` also depends on `P1-IMPORT-02`. Therefore `P1-IMPORT-02` is the next dependency-eligible task, while P1-EXPORT-01 remains a tracked in-progress workstream rather than the next action.

## 2026-12-16 — P1-IMPORT-02 (duplicate module mappings)

- **Summary:** Changed `ImportResolver` to collect candidate paths per derived module name, retain only unique mappings, and track names with multiple candidates as ambiguous. Both `resolve()` and `resolve_import_bindings()` leave ambiguous names unresolved; ambiguous submodules do not fall back to a base-module target. Candidate sets make the outcome independent of input path order.
- **Changed files:** `backend/src/codegraph_ai/services/import_resolver.py`; `backend/tests/test_import_resolver.py`.
- **Tests and results:** `test_duplicate_module_names_are_left_unresolved` passed (**1 passed**); the complete resolver module passed (**8 passed**); full backend `.venv/bin/python -m pytest -q --tb=short` passed (**64 passed, 1 warning**). The warning is the existing Starlette `httpx` deprecation. The sandboxed suite stalled silently; the same command passed in the established WSL execution context. `git diff --check` passed.
- **Limitations:** This completes only duplicate derived module-name handling. Conflicting import bindings, local shadowing/rebinding, and re-export chains remain unimplemented and untested; wildcard imports remain skipped. P1-IMPORT-02 remains in progress.
- **Next task:** Await user selection of the next narrow P1-IMPORT-02 functional slice after review of this documentation update.

## 2026-12-16 — P1-IMPORT-02 (function-local CALLS binding scope)

- **Summary:** Import records now retain their enclosing function's qualified name, or `None` for module-level imports. The graph builder stores function-local bindings by `(source_file, scope)` and resolves calls using the caller's own bindings before module-level bindings. Missing scope metadata in older/manual records is treated as module-level. Inheritance and instantiation continue using the existing file-wide binding list. Updated the exact-dictionary import-span expectation to include `"scope": None`.
- **Changed files:** `backend/src/codegraph_ai/services/repository_indexer.py`; `backend/src/codegraph_ai/services/graph_builder.py`; `backend/tests/test_graph_builder.py`; `backend/tests/test_repository_indexer.py`.
- **Tests and results:** `test_function_local_import_bindings_resolve_within_their_scope` passed (**1 passed**); `tests/test_graph_builder.py` passed (**27 passed**); `test_multiline_import_statement_has_complete_source_span` passed (**1 passed**). Full backend `.venv/bin/python -m pytest -q --tb=short` passed with elevated execution (**65 passed, 1 warning**). The warning is the existing Starlette `httpx` deprecation. The sandboxed run stalled silently and was interrupted. `git diff --check` exited 0.
- **Limitations:** This slice covers function-local `CALLS` binding scope only. Nested closure semantics, conflicting module-level bindings, rebinding/shadowing, and re-export chains remain open; inheritance and instantiation binding resolution remain file-wide. P1-IMPORT-02 remains in progress.
- **Next task:** Investigate and propose one test-first slice for module-level import rebinding/shadowing, without combining it with re-exports.

## 2026-12-16 — P1-IMPORT-02 (module-level import rebinding)

- **Summary:** Module-level imports sharing a local alias are checked newest-first for call resolution. Function-local bindings retain precedence. When the latest matching module-level binding cannot resolve, resolution stops instead of falling back to an older binding with the same alias.
- **Changed files:** `backend/src/codegraph_ai/services/graph_builder.py`; `backend/tests/test_graph_builder.py`.
- **Tests and results:** `test_module_level_import_rebinding_uses_latest_binding` passed. The graph-builder module `.venv/bin/python -m pytest tests/test_graph_builder.py -q --tb=short` passed (**28 passed**); the import-resolver module `.venv/bin/python -m pytest tests/test_import_resolver.py -q --tb=short` passed (**8 passed**). The full backend suite `.venv/bin/python -m pytest -q --tb=short` passed (**66 passed, 1 warning**). The warning is the existing Starlette deprecation notice about `httpx` with `starlette.testclient`. The sandboxed full-suite run stalled without output and was interrupted; elevated execution completed successfully. `git diff --check` exited 0. No source or test files changed during final verification.
- **Limitations:** P1-IMPORT-02 remains in progress. Module-level assignment shadowing, conflicting module-level bindings beyond the repeated-alias rule, and re-export chains remain open. Nested-function closure semantics are also not implemented.
- **Next task:** Investigate and propose one test-first P1-IMPORT-02 slice for module-level assignment shadowing, keeping re-export chains separate.

## 2026-12-16 — P1-IMPORT-02 (module-level assignment shadowing)

- **Summary:** The indexer records ordinary module-level assignment events with single-identifier targets and source spans, excluding class and function bodies. The graph builder orders these events with module-level imports by source position for `CALLS` resolution. A later matching assignment shadows an earlier imported alias and stops resolution rather than creating a false call edge. Function-local import precedence remains unchanged; inheritance and instantiation resolution are unchanged.
- **Changed files:** `backend/src/codegraph_ai/services/repository_indexer.py`; `backend/src/codegraph_ai/services/graph_builder.py`; `backend/tests/test_repository_indexer.py`; `backend/tests/test_graph_builder.py`.
- **Tests and results:** `test_module_level_assignment_shadows_import_alias` passed (**1 passed**). The graph-builder module `.venv/bin/python -m pytest tests/test_graph_builder.py -q --tb=short` passed (**29 passed**); the repository-indexer module `.venv/bin/python -m pytest tests/test_repository_indexer.py -q --tb=short` passed (**25 passed**). The full backend suite `.venv/bin/python -m pytest -q --tb=short` passed (**67 passed, 1 existing Starlette `httpx` deprecation warning**). The sandboxed full-suite execution stalled and was interrupted; the same command passed in the elevated WSL execution. `git diff --check` passed.
- **Limitations:** This slice models only ordinary module-level assignment nodes with a single identifier target. Class and function body assignments, tuple unpacking, annotated and augmented assignments, function-local assignment shadowing, additional conflicting binding patterns, and re-export chains are not covered. P1-IMPORT-02 remains in progress.
- **Next task:** Investigate and propose one test-first P1-IMPORT-02 slice for annotated module-level assignment shadowing, keeping re-export chains separate.

## 2026-12-16 — P1-IMPORT-02 (annotation-only assignment shadowing)

- **Summary:** Fixed false shadowing from annotation-only module-level declarations. The only production file changed in this slice was `repository_indexer.py`: it records ordinary assignments and annotated assignments with values as shadowing events, but omits annotation-only declarations such as `run: object`; these declarations therefore do not block resolution of an earlier imported alias.
- **Changed files:** `backend/src/codegraph_ai/services/repository_indexer.py`; `backend/tests/test_graph_builder.py`; `ROADMAP.md`; `WORK_LOG.md`.
- **Tests and results:** `test_module_level_annotation_without_value_does_not_shadow_import_alias` passed (**1 passed**); the repository-indexer module passed (**25 passed**); the graph-builder module passed (**30 passed**); the full backend suite `.venv/bin/python -m pytest -q --tb=short` passed (**68 passed, 1 existing Starlette `httpx` deprecation warning**). `git diff --check` exited 0. The sandboxed full-suite attempt stalled and was interrupted; elevated WSL execution passed. No tests were run during this documentation-only update.
- **Limitations:** Augmented assignments, tuple unpacking, function-local assignment shadowing, nested closure semantics, other conflicting binding patterns, and re-export chains remain unresolved. Wildcard imports remain skipped. P1-IMPORT-02 remains in progress.
- **Next task:** Investigate one test-first P1-IMPORT-02 slice for Python re-export chain resolution, keeping the remaining unsupported rebinding forms separate.

## 2026-12-16 — P1-IMPORT-02 (one-hop module-level re-export)

- **Summary:** Added one-hop re-export handling for call resolution. If the immediate imported module has a matching module-level binding event, the newest matching event is authoritative: assignments and unresolved imports stop resolution, while a resolvable import is followed once to its immediate target symbol. If no matching module-level event exists, direct symbol lookup in the imported module remains available. Caller function-local binding precedence and module-level event ordering remain unchanged. `IMPORTS` relationships and relationship identity/deduplication are unchanged.
- **Changed files:** `backend/src/codegraph_ai/services/graph_builder.py`; `backend/tests/test_graph_builder.py`; `ROADMAP.md`; `WORK_LOG.md`.
- **Tests and results:** `test_calls_resolve_through_one_module_level_reexport` passed (**1 passed**); the graph-builder module passed (**31 passed**); full backend `.venv/bin/python -m pytest -q --tb=short` passed (**69 passed, 1 existing Starlette `httpx` deprecation warning**). The sandboxed full-suite attempt stalled and was interrupted; the same command passed in elevated WSL execution. `git diff --check` exited 0. No tests were run during this documentation-only update.
- **Limitations:** Only one direct module-level re-export hop is supported. Multi-hop chains, aliases in re-export chains, wildcard imports, and cycle handling remain unsupported. Augmented assignments, tuple unpacking, function-local assignment shadowing, nested closure semantics, and other conflicting binding patterns also remain unresolved. P1-IMPORT-02 remains in progress.
- **Next task:** Await review and selection of the next dependency-eligible P1-IMPORT-02 slice.

## 2026-12-16 — P1-IMPORT-02 (function-local assignment shadowing)

- **Summary:** Extended assignment extraction to simple single-identifier assignments inside functions, retaining the enclosing function's qualified scope and source span. The graph builder orders function-local assignment events with function-local imports by source position. A matching assignment blocks resolution through an earlier local import. When no matching local assignment blocks resolution, function-local import precedence over module-level bindings is preserved.
- **Changed files:** `backend/src/codegraph_ai/services/repository_indexer.py`; `backend/src/codegraph_ai/services/graph_builder.py`; `backend/tests/test_graph_builder.py`.
- **Tests and results:** `test_function_local_assignment_shadows_import_alias` passed (**1 passed**); the graph-builder module passed (**32 passed**); the repository-indexer module passed (**25 passed**); the full backend suite `.venv/bin/python -m pytest -q --tb=short` passed (**70 passed, 1 existing Starlette `httpx` deprecation warning**). The sandboxed full-suite attempt stalled without output and was interrupted; the same command passed in elevated WSL execution. `git diff --check` exited 0.
- **Limitations:** This slice covers simple single-identifier assignments in function scopes. Augmented assignments, tuple unpacking, nested closure semantics, and other conflicting binding patterns remain unsupported. Manually constructed function-local import records without spans cannot be reliably ordered against other span-less events; current indexer-generated function-local import records include `span.start_byte`. Other previously documented P1-IMPORT-02 limitations remain, including multi-hop re-exports, re-export aliases, wildcard imports, and cycle handling. P1-IMPORT-02 remains in progress.
- **Next task:** Select the next narrow P1-IMPORT-02 limitation for investigation and test-first work.

## 2026-12-16 — P1-IMPORT-02 (function-local augmented-assignment shadowing)

- **Summary:** The indexer now records function-local `augmented_assignment` nodes when the left-hand side is a single identifier. Records preserve `file`, `name`, `scope`, and `span`. Existing graph-builder binding-event logic orders the assignment with function-local imports and lets the matching assignment block resolution through an earlier import; no graph-builder production change was needed.
- **Changed files:** `backend/src/codegraph_ai/services/repository_indexer.py`; `backend/tests/test_graph_builder.py`.
- **Tests and results:** `test_function_local_augmented_assignment_shadows_import_alias` passed (**1 passed**); the repository-indexer module passed (**25 passed**); the graph-builder module passed (**33 passed**); the full backend suite `.venv/bin/python -m pytest -q --tb=short` passed (**71 passed, 1 existing Starlette `httpx` deprecation warning**). `git diff --check` exited 0. The sandboxed full-suite attempt stalled without output and was interrupted; the same command passed via elevated WSL execution. No tests were run during this documentation-only update.
- **Limitations:** Only function-local augmented assignments with a single identifier target are covered. Module-level augmented assignments, tuple unpacking, nested closure semantics, and other conflicting binding patterns remain unresolved. Previously documented limitations—including multi-hop re-exports, re-export aliases, wildcard imports, and cycle handling—remain. P1-IMPORT-02 remains in progress.
- **Next task:** Select the next narrow P1-IMPORT-02 limitation for investigation and test-first work.

## 2026-12-16 — P1-IMPORT-02 (function-local deletion shadowing)

- **Summary:** The indexer now extracts function-local `delete_statement` nodes when they have exactly one direct identifier target. Deletion records reuse the existing assignment-event structure and preserve `file`, `name`, `scope`, and `span`. The graph builder's existing blocking-event logic prevents a deleted imported alias from resolving to its earlier target; no graph-builder production change was required. A later import or assignment can establish a newer binding under the existing event-ordering model.
- **Changed files:** `backend/src/codegraph_ai/services/repository_indexer.py`; `backend/tests/test_graph_builder.py`.
- **Tests and results:** `test_function_local_del_shadows_import_alias` passed (**1 passed**); the repository-indexer module passed (**25 passed**); the graph-builder module passed (**34 passed**); the full backend suite `.venv/bin/python -m pytest -q --tb=short` passed with elevated execution (**72 passed, 1 existing Starlette `httpx` deprecation warning**). `git diff --check` exited 0. The sandboxed full-suite attempt stalled without output and was interrupted; elevated WSL execution passed. No tests were run during this documentation-only update.
- **Limitations:** This slice covers only function-local deletion with one direct identifier target. Resolution is not flow-sensitive: it selects the newest matching scope event without comparing the event's position with each call, so a deletion can affect calls that appear before it. Other documented P1-IMPORT-02 limitations remain, including unsupported multi-hop re-exports, re-export aliases, wildcard imports, cycle handling, module-level augmented assignment, tuple unpacking, and nested closure semantics. P1-IMPORT-02 remains in progress.
- **Next task:** Select the next narrow P1-IMPORT-02 limitation for investigation and test-first work.

## 2026-12-16 — P1-IMPORT-02 (function-local tuple/list unpacking shadowing)

- **Summary:** Extended function-local assignment extraction to recursively visit `pattern_list`, `tuple_pattern`, and `list_pattern` targets. Each identifier leaf creates one assignment event with `file`, `name`, `scope`, and the complete assignment `span`. Attribute, subscript, and starred targets are excluded. Module-level destructuring behavior is unchanged; existing graph-builder binding-event handling required no changes.
- **Changed files:** `backend/src/codegraph_ai/services/repository_indexer.py`; `backend/tests/test_graph_builder.py`.
- **Tests and results:** `test_function_local_unpacking_assignment_shadows_import_alias` passed (**1 passed**); the repository-indexer module passed (**25 passed**); the graph-builder module passed (**35 passed**); the full backend suite `.venv/bin/python -m pytest -q --tb=short` passed with elevated execution (**73 passed, 1 existing Starlette `httpx` deprecation warning**). `git diff --check` exited 0. The sandboxed full-suite attempt stalled without output and was interrupted; elevated WSL execution passed. No tests were run during this documentation-only update.
- **Limitations:** Module-level destructuring, starred targets, attribute/subscript binding targets, nested closure semantics, and other conflicting binding forms remain outside this slice. Resolution remains non-flow-sensitive: the newest matching scope event is used without comparing its position to each call, so a later event can affect an earlier call. Other P1-IMPORT-02 limitations remain, including multi-hop re-exports, re-export aliases, wildcard imports, and cycle handling. P1-IMPORT-02 remains in progress.
- **Next task:** Select the next narrow P1-IMPORT-02 limitation for investigation and test-first work.

## 2026-12-16 — P1-IMPORT-02 (source-ordered module export resolution)

- **Summary:** Added top-level function-definition events to module export resolution. Module-level import, assignment, unresolved-import, and top-level function-definition events are ordered by source byte, with sequence as a tie-breaker. The newest matching event determines module export resolution, so a later unresolved import blocks an earlier local function, while a later local function definition supersedes an earlier unresolved import.
- **Changed files:** `backend/src/codegraph_ai/services/graph_builder.py`; `backend/tests/test_graph_builder.py`.
- **Tests and results:** `test_unresolved_ambiguous_facade_import_does_not_fall_back_to_local_function` and `test_facade_function_definition_after_unresolved_import_resolves_call` passed. The graph-builder module `.venv/bin/python -m pytest tests/test_graph_builder.py -q` passed (**37 passed**); the import-resolver module `.venv/bin/python -m pytest tests/test_import_resolver.py -q` passed (**8 passed**). The full backend suite `.venv/bin/python -m pytest -v` passed (**75 passed, 0 failed, 1 existing Starlette deprecation warning**).
- **Limitations:** Source ordering cannot be reliably inferred for manually constructed binding records without source offsets. P1-IMPORT-02 remains in progress; other documented import, rebinding, flow-sensitivity, and re-export limitations remain unresolved.
- **Next task:** Select the next narrow, dependency-eligible P1-IMPORT-02 slice after review; Phase 1 remains in progress.
