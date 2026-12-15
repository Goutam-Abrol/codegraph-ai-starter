# Repository Development Instructions

These instructions apply to work in this repository.

## Before each task

- Read `AGENTS.md`, `ROADMAP.md`, and `WORK_LOG.md` in full before starting each task. Use their current contents as the source of truth; do not rely on memory or earlier conversation summaries.
- Select the next eligible task from `ROADMAP.md`. Follow its dependencies and phase order. Finish all Phase 1 exit criteria before starting Phase 2.
- Work on exactly one small, independently testable task at a time. Do not combine unrelated changes, refactors, cleanup, or optimizations.
- If requirements, acceptance criteria, or the next task are unclear or conflict, stop and ask one focused question.

## Before editing

Explain to the user:

- The problem and current behavior.
- The expected behavior.
- The exact files proposed for change.
- The smallest implementation approach.
- The targeted test and relevant regression suite to run.

Wait for the user's approval before implementation. Approval for one task does not authorize additional tasks, unrelated changes, commits, pushes, merges, or deployment.

## Implementation and verification

- Use TDD where practical: add a focused regression test, run it to demonstrate the expected failure, then implement the smallest fix.
- Never weaken, delete, or alter a regression test merely to make it pass.
- Preserve unrelated behavior. Do not silently change architecture, dependencies, APIs, schemas, or public interfaces.
- After every change, show the exact diff and explain it.
- Run the narrowest relevant test first, then the full relevant regression suite. Use the VS Code WSL terminal outside sandbox restrictions for tests that need it; if that environment is unavailable, explain the limitation and do not claim an unrun test passed.
- Never claim tests passed without actual command output. Record the command, result, warnings, and any tests not run.
- Do not silently skip tasks or mark partial work complete.
- Update `ROADMAP.md` and `WORK_LOG.md` only with verified evidence. A task is `COMPLETE` only when every acceptance criterion is satisfied and evidence is recorded. A workstream or phase is not complete while any task in it remains incomplete.

## Git and deployment

- Never commit, push, merge, deploy, or perform destructive Git operations without the user's explicit approval for that action.
- Before an approved commit, review the exact staged diff. Do not push unless separately approved.

## Phase boundaries

- Follow `ROADMAP.md` sequentially. Do not begin Phase 2 until Phase 1 exit criteria are satisfied and recorded.
- Do not introduce Neo4j persistence, Graph RAG, LLM agents, or other later-phase functionality while Phase 1 remains incomplete, unless the user explicitly changes the roadmap.
