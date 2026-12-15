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
