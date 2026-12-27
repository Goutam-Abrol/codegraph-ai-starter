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

## 2026-12-27 — Starlette TestClient deprecation fix

- **Summary:** Removed Starlette's TestClient deprecation by replacing the legacy `httpx` development dependency with `httpx2`. Starlette prefers `httpx2` and emits a deprecation warning when it falls back to legacy `httpx`.
- **Changed files:** `backend/pyproject.toml`; `backend/uv.lock`.
- **Verification:** Regenerated `backend/uv.lock` through the project's uv workflow. After synchronizing the backend environment, legacy `httpx` was no longer installed and Starlette selected `httpx2`. `.venv/bin/python -m pytest -q --tb=short` passed (**75 passed**). `.venv/bin/python -m pytest -q --tb=short -W error::starlette.exceptions.StarletteDeprecationWarning` passed (**75 passed**). `.venv/bin/uv pip check` passed; `.venv/bin/uv lock --check` passed; `git diff --check` passed.
- **Limitations:** No application source or test changes were needed. Phase 1 remains in progress.
- **Next task:** Select the next narrow, dependency-eligible P1-IMPORT-02 slice after review; Phase 1 remains in progress.

## 2026-12-27 — P1-IMPORT-02 (function-local call-site binding resolution)

- **Summary:** Function-local import and assignment events are now considered relative to each call's source byte. A call uses the latest matching binding event preceding that call; later events no longer erase an earlier valid import or resolve a call before its local import. A matching local event with unknown source position remains unresolved, and a matching local binding prevents fallback to module-level or same-file functions.
- **Changed files:** `backend/src/codegraph_ai/services/graph_builder.py`; `backend/tests/test_graph_builder.py`.
- **Tests and results:** The new `test_function_local_bindings_are_resolved_at_call_sites` failed before implementation (**1 failed, 37 deselected**) with both the missing imported edge and false edges at the wrong call sites. After implementation it passed (**1 passed, 37 deselected**). The graph-builder module passed (**38 passed**); the full backend suite `.venv/bin/python -m pytest -q --tb=short` passed (**76 passed**); the warning-as-error run `.venv/bin/python -m pytest -q --tb=short -W error::starlette.exceptions.StarletteDeprecationWarning` passed (**76 passed**). `.venv/bin/ruff check src/codegraph_ai/services/graph_builder.py` passed. Ruff on both changed Python files reports an existing `PLC0208` in an unchanged test section. `git diff --check` passed.
- **Limitations:** This is source-order handling for extracted function-local import and assignment events, not full control-flow analysis. Conditional paths and binding forms the indexer does not extract remain unsupported; P1-IMPORT-02 remains in progress.
- **Next task:** Continue P1-IMPORT-02 by investigating remaining flow-sensitive binding cases before starting the next foundation priority; Phase 1 remains in progress.

## 2026-12-27 — P1-IMPORT-02 (unresolved function-local plain imports)

- **Summary:** Extended unresolved import binding-event extraction in `graph_builder.py` to cover plain `import` statements as well as `from` imports. Plain-import local names follow Python alias binding rules: an explicit alias binds the alias, while an unaliased dotted import binds its top-level package name. An unresolved local import now blocks fallback to a module-level import alias.
- **Changed files:** `backend/src/codegraph_ai/services/graph_builder.py`; `backend/tests/test_graph_builder.py`.
- **Tests and results:** The new `test_unresolved_function_local_plain_import_blocks_module_import_alias` failed before implementation (**1 failed, 39 deselected**) because the graph emitted a false `CALLS` edge to the module-level alias. After implementation it passed (**1 passed, 39 deselected**). The graph-builder module passed (**40 passed**); the full backend suite `.venv/bin/python -m pytest -q --tb=short` passed (**78 passed**); the warning-as-error suite `.venv/bin/python -m pytest -q --tb=short -W error::starlette.exceptions.StarletteDeprecationWarning` passed (**78 passed**). `.venv/bin/ruff check src/codegraph_ai/services/graph_builder.py` passed; `git diff --check` passed.
- **Limitations:** This regression covers unresolved plain imports in function scope. Probes still show that unresolved module-level imports can leave a `CALLS` edge to an earlier same-alias import; conditional control flow also remains outside the current source-order model. P1-IMPORT-02 remains in progress.
- **Next task:** Add and review a test-first regression for unresolved module-level import rebinding; Phase 1 remains in progress.

## 2026-12-27 — P1-IMPORT-02 (unresolved module-level import rebinding)

- **Summary:** Module-level call resolution now considers unresolved import events alongside resolved imports and assignments, in source order. A matching unresolved `from` or plain import blocks fallback to an earlier resolved alias instead of producing a false `CALLS` edge.
- **Changed files:** `backend/src/codegraph_ai/services/graph_builder.py`; `backend/tests/test_graph_builder.py`.
- **Tests and results:** `test_unresolved_module_imports_block_earlier_import_aliases` failed before implementation (**1 failed, 40 deselected**) because a false `CALLS` edge remained to the earlier `alpha.target` binding. After implementation it passed (**1 passed, 40 deselected**). The graph-builder module passed (**41 passed**); the full backend suite `.venv/bin/python -m pytest -q --tb=short` passed (**79 passed**); the warning-as-error suite `.venv/bin/python -m pytest -q --tb=short -W error::starlette.exceptions.StarletteDeprecationWarning` passed (**79 passed**). `.venv/bin/ruff check src/codegraph_ai/services/graph_builder.py` passed; `git diff --check` passed.
- **Limitations:** This covers unresolved module-level `ImportFrom` and `Import` rebinding for tested aliases. Conditional control flow and other unsupported binding forms remain unresolved; P1-IMPORT-02 remains in progress.
- **Next task:** Investigate the conditional function-local assignment case for false-negative call edges; Phase 1 remains in progress.

## 2026-12-27 — P1-IMPORT-02 (conditional function-local binding flow)

- **Summary:** Added internal per-call local-binding states for intraprocedural `if`/`elif`/`else` flow. Branch joins retain all feasible imported-function targets; a branch-local assignment, augmented assignment, or deletion blocks only that branch's target; an `if` without `else` preserves the incoming path; and sequential imports remain latest-wins. Local names do not fall back to module bindings on unbound or non-import paths. `/workspace/index` keeps its existing response shape by excluding the internal flow metadata.
- **Changed files:** `backend/src/codegraph_ai/services/repository_indexer.py`; `backend/src/codegraph_ai/services/graph_builder.py`; `backend/src/codegraph_ai/main.py`; `backend/tests/test_graph_builder.py`; `backend/tests/test_api.py`.
- **Tests and results:** The five focused conditional-flow and response-shape tests passed (**5 passed**); the graph-builder and API modules passed (**51 passed**); the full backend suite `.venv/bin/python -m pytest -q` passed (**84 passed**); the full warning-as-error suite `.venv/bin/python -m pytest -q -W error::starlette.exceptions.StarletteDeprecationWarning` passed (**84 passed**). Four additional probes passed for `elif` target merging, branch-local augmented assignment, branch-local deletion, and preventing module-level fallback for a local name. Ruff passed with `I001`, `RUF012`, and `PLC0208` excluded; unfiltered Ruff reported those four diagnostics in import ordering, a pre-existing mutable class attribute, and an existing test set iteration. `git diff --check` passed.
- **Limitations:** Flow analysis is intraprocedural and models only `if`/`elif`/`else`; loops, exception flow, `match`, `global`/`nonlocal`, walrus assignments, yields, closures, and dynamic bindings remain unsupported. Unsupported functions use the existing source-ordered binding resolver. P1-IMPORT-02 remains in progress; Phase 1 remains in progress.
- **Next task:** Continue P1-IMPORT-02 by investigating one deferred control-flow form as a separate test-first slice; do not begin Phase 2.

## 2026-12-27 — P1-IMPORT-02 (literal boolean branch feasibility)

- **Summary:** Binding-flow analysis now selects the reachable `if` branch when the test is an actual boolean `ast.Constant`. A false condition without `else` preserves the incoming state; non-constant tests retain the existing branch-merge behavior.
- **Changed files:** `backend/src/codegraph_ai/services/repository_indexer.py`; `backend/tests/test_graph_builder.py`; `ROADMAP.md`; `WORK_LOG.md`.
- **Tests and results:** `test_literal_boolean_conditions_exclude_infeasible_import_targets` failed before implementation (**1 failed, 47 deselected**) with infeasible targets for `if True`, `if False`, and a false branch without `else`; after implementation it passed (**1 passed, 47 deselected**). Graph-builder and repository-indexer suites passed (**73 passed**). Full backend `.venv/bin/python -m pytest -q --tb=short` passed (**87 passed**), and `.venv/bin/python -m pytest -q --tb=short -W error::starlette.exceptions.StarletteDeprecationWarning` passed (**87 passed**). `git diff --check` passed.
- **Lint result:** Unfiltered `.venv/bin/ruff check src/codegraph_ai/services/repository_indexer.py tests/test_graph_builder.py` reported `I001` for the existing import block, `RUF012` for the existing mutable `EXCLUDED_DIRS` class attribute, and `PLC0208` in an unchanged test section. These diagnostics were not suppressed or changed.
- **Limitations:** Only literal boolean conditions are pruned; arbitrary constant expressions are not evaluated. Loop flow remains unsupported. A read-only probe confirmed that a `while` loop which may execute zero times can currently omit a feasible pre-loop import target. P1-IMPORT-02 remains in progress.
- **Next task:** Investigate the while-loop zero-iteration binding false negative as a separate test-first slice; do not begin Phase 2.

## 2026-12-27 — P1-IMPORT-02 (bounded while-loop binding flow)

- **Summary:** Added conservative flow support for a narrow `while` form: a name-tested loop without `else`, with only imports, `pass`, or assignments from constants/names to one name in a straight-line body, ending with an assignment of `False` to the test name. The analysis merges the incoming state (zero iterations) with the body state (one iteration); other loop forms retain the existing fallback.
- **Changed files:** `backend/src/codegraph_ai/services/repository_indexer.py`; `backend/tests/test_graph_builder.py`; `ROADMAP.md`; `WORK_LOG.md`.
- **Tests and results:** `test_while_loop_preserves_zero_iteration_import_binding` failed before implementation (**1 failed, 48 deselected**) because the feasible pre-loop `alpha.target` edge was missing; it then passed (**1 passed, 48 deselected**). The graph-builder and repository-indexer suites `.venv/bin/python -m pytest tests/test_graph_builder.py tests/test_repository_indexer.py -q --tb=short` passed (**74 passed**). Full backend `.venv/bin/python -m pytest -q --tb=short` passed (**88 passed**), as did `.venv/bin/python -m pytest -q --tb=short -W error::starlette.exceptions.StarletteDeprecationWarning` (**88 passed**). `git diff --check` passed.
- **Lint result:** Unfiltered `.venv/bin/ruff check` reported six existing diagnostics: `I001` in `main.py`, `repository_indexer.py`, and `test_graph_builder.py`; `RUF012` for the existing mutable `RepositoryIndexer.EXCLUDED_DIRS`; `F811` for a duplicate `Counter` import in the unchanged ad hoc `backend/test_graph_builder.py`; and `PLC0208` for set iteration in an existing test section. These diagnostics were not suppressed or changed.
- **Limitations:** This does not model general loop semantics. The regression verifies one zero-or-one-iteration pattern; unsupported loops, exception flow, `match`, and other documented dynamic binding constructs remain on the source-ordered fallback. P1-IMPORT-02 and Phase 1 remain in progress.
- **Next task:** Investigate another unsupported P1-IMPORT-02 flow case as a separate test-first slice; do not begin Phase 2.

## 2026-12-27 — P1-IMPORT-02 (bounded try/except import flow)

- **Summary:** Added conservative flow support for a single non-wildcard `from` import in a `try` body and a single `from` import in one `except ImportError` handler, with no `else` or `finally`. The post-try state merges successful-import and handler states; other try forms retain the existing fallback.
- **Changed files:** `backend/src/codegraph_ai/services/repository_indexer.py`; `backend/tests/test_graph_builder.py`; `ROADMAP.md`; `WORK_LOG.md`.
- **Tests and results:** `test_try_except_function_local_imports_keep_all_feasible_targets` failed before implementation (**1 failed, 49 deselected**) because the feasible `beta.target` edge was missing; it passed afterward (**1 passed, 49 deselected**). Graph-builder and repository-indexer suites passed (**75 passed**). Full backend `.venv/bin/python -m pytest -q --tb=short` passed (**89 passed**), as did the Starlette-deprecation-warning-as-error run (**89 passed**). `git diff --check` passed.
- **Lint result:** Unfiltered `.venv/bin/ruff check` reported the same six existing diagnostics: `I001` in `main.py`, `repository_indexer.py`, and `test_graph_builder.py`; `RUF012` for the existing mutable `RepositoryIndexer.EXCLUDED_DIRS`; `F811` for a duplicate `Counter` import in unchanged `backend/test_graph_builder.py`; and `PLC0208` for set iteration in an existing test section. No diagnostics were suppressed or changed.
- **Limitations:** This does not model general exception semantics. Multiple imports, multiple handlers, other exception types, `else`/`finally`, and `except*` remain unsupported and use the existing fallback. P1-IMPORT-02 and Phase 1 remain in progress.
- **Next task:** Investigate another unsupported P1-IMPORT-02 binding/flow case as a separate test-first slice; do not begin Phase 2.

## 2026-12-27 — P1-IMPORT-02 (boolean-literal match flow)

- **Summary:** Added conservative intraprocedural flow for `match` statements with a name subject and unique, unguarded `True`/`False` cases. Each case starts from the incoming state and contributes to the merged state; the incoming state is also retained for a possible unmatched subject. Other match patterns and guards remain unsupported and use the existing fallback.
- **Changed files:** `backend/src/codegraph_ai/services/repository_indexer.py`; `backend/tests/test_graph_builder.py`; `ROADMAP.md`; `WORK_LOG.md`.
- **Tests and results:** The new `test_boolean_match_function_local_imports_keep_all_feasible_targets` failed before implementation (**1 failed, 50 deselected**) because the feasible alpha import and pre-match gamma binding were missing; after implementation it passed (**1 passed, 50 deselected**). Graph-builder and repository-indexer suites passed (**76 passed**). Full backend `.venv/bin/python -m pytest -q --tb=short` passed (**90 passed**). `git diff --check` exited 0.
- **Lint result:** `.venv/bin/ruff check src/codegraph_ai/services/repository_indexer.py tests/test_graph_builder.py` exited 1 with three existing diagnostics: `I001` for the existing indexer import ordering, `RUF012` for the existing mutable `EXCLUDED_DIRS` class attribute, and `PLC0208` in an unchanged test section. These were not changed or suppressed.
- **Limitations:** This is not general pattern-matching analysis. Non-name subjects, guards, non-boolean patterns, duplicate patterns, and all other unsupported match forms retain fallback behavior. P1-IMPORT-02 and Phase 1 remain in progress.
- **Next task:** Investigate a guarded or otherwise unsupported `match` binding case as a separate test-first P1-IMPORT-02 slice; do not begin Phase 2.

## 2026-12-27 — P1-IMPORT-02 (constant-guarded boolean match flow)

- **Summary:** Extended the restricted boolean-literal `match` flow to accept guards only when absent or literal `True`/`False`. Literal-false case bodies are excluded; literal-true cases contribute their body state. The unmatched incoming state remains part of the merge. Dynamic guards, other patterns, and duplicate boolean cases remain unsupported.
- **Changed files:** `backend/src/codegraph_ai/services/repository_indexer.py`; `backend/tests/test_graph_builder.py`; `ROADMAP.md`; `WORK_LOG.md`.
- **Tests and results:** `test_boolean_match_constant_guards_keep_only_feasible_targets` failed before implementation (**1 failed, 51 deselected**) with an extra beta edge and missing alpha/gamma edges; it passed afterward (**1 passed, 51 deselected**). The graph-builder and repository-indexer suites passed (**77 passed**). Full backend `.venv/bin/python -m pytest -q --tb=short` passed (**91 passed**). `git diff --check` exited 0.
- **Lint result:** `.venv/bin/ruff check src/codegraph_ai/services/repository_indexer.py tests/test_graph_builder.py` exited 1 with three existing diagnostics: `I001` for the existing indexer import ordering, `RUF012` for the existing mutable `EXCLUDED_DIRS` class attribute, and `PLC0208` in an unchanged test section. These were not changed or suppressed.
- **Limitations:** This remains a narrow analysis, not general pattern-matching semantics. Dynamic guards, repeated patterns, non-boolean patterns, and non-name subjects retain fallback behavior. P1-IMPORT-02 and Phase 1 remain in progress.
- **Next task:** Investigate repeated boolean match cases with guards as a separate test-first P1-IMPORT-02 slice; do not begin Phase 2.

## 2026-12-27 — P1-IMPORT-02 (same-statement unresolved alias ordering)

- **Summary:** Import binding events for one statement now preserve alias identity and order. Resolved aliases are matched by `(local_name, alias_ordinal)`, and unresolved events receive the corresponding alias ordinal and sequence, so a later unresolved alias sharing a local name blocks an earlier resolved module alias.
- **Changed files:** `backend/src/codegraph_ai/services/graph_builder.py`; `backend/tests/test_graph_builder.py`; `ROADMAP.md`; `WORK_LOG.md`.
- **Tests and results:** `test_unresolved_later_plain_import_alias_blocks_earlier_resolved_alias` uses `import alpha as run, missing as run` and includes `run()` plus `run.target()`. The `run()`-only case did not fail before the fix; `run.target()` reproduced the false edge to `alpha.target`. The regression failed before implementation (**1 failed, 52 deselected**) and passed after (**1 passed, 52 deselected**). `.venv/bin/python -m pytest tests/test_graph_builder.py tests/test_import_resolver.py -q --tb=short` passed (**61 passed**). `.venv/bin/python -m pytest -q --tb=short` passed (**92 passed**). `git diff --check` passed.
- **Limitations:** This addresses same-statement resolved/unresolved alias ordering for graph call resolution; it does not add general Python import or control-flow semantics.
- **Next task:** Investigate repeated boolean match cases with guards as a separate test-first P1-IMPORT-02 slice; do not begin Phase 2.

## 2026-12-27 — Synchronizing project documentation

- **Summary:** Reconciled current implementation claims, Phase 1 status, remaining limitations, and latest verified suite evidence across the product strategy, engineering roadmap, README, and development runbook. Historical dated test results remain as historical evidence.
- **Changed files:** `PRODUCT_STRATEGY.md`; `ROADMAP.md`; `README.md`; `runbook.md`; `WORK_LOG.md`.
- **Verification:** `git diff --check` passed for tracked changes. `git diff --no-index --check /dev/null PRODUCT_STRATEGY.md` emitted no whitespace diagnostics and returned 1 because the untracked document differs from `/dev/null`. No application tests were run because this change is documentation-only. The latest test count copied into current-status sections is the **92 passed** full backend result recorded above. All Markdown files were audited; `AGENTS.md` and `backend/README.md` were left unchanged because their current content did not contain stale implementation or test-status claims.
- **Limitations:** Documentation reflects recorded evidence and does not establish repository-scale accuracy. Phase 1 remains in progress.
- **Next task:** Investigate repeated boolean match cases with guards as a separate test-first P1-IMPORT-02 slice; do not begin Phase 2.
