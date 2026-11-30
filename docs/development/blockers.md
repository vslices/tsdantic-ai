# Blockers and risks

- B001: local GitHub DNS/network access unavailable (git ls-remote: Could not resolve host: github.com). GitHub connector can read/write. Missing exact fork dependencies; pip index versions pydantic-ai-slim returned no matching distribution, and integration pytest collection failed with ModuleNotFoundError. A container archive download was not performed (URL not previously opened by web). Mitigation: focused tests on PR CI or a network-enabled runner. Local TypeScript compiler and jsonschema available.
- B002: resolved focused test execution via Actions run 46323964805 (success). Full inherited CI remains distinct. Jobs reported doc navigation assertion, workflow policy and Pyright diagnostics in new tests; addressed in follow-up changes, rerun required. Package Label job failed because no pkg label; added pkg:core. Upstream PR review and bot jobs failed due to unavailable OpenCode API key / Claude Code environment; no credentials requested or settings altered. Do not bypass approval gates.
- B003: root object only, recursive refs unsupported by StructuredDict; provider schema support varies; string format not asserted. Reject unsupported semantics in lowering. Partial outputs are provisional; never transfer them as validated agent results.
- B004: offline npm registry metadata unavailable (ENOTCACHED). Exact dependency version 5.8.3 pinned and used locally, but portable npm lockfile still needed. No live Ollama/GPU test available.

- B005: inherited CI follow-up 46325109485 found formatting and a misplaced Pyright suppression in tests. Fixed in next commit, rerun required. CodSpeed run 46325110083 failed upload authentication (401), not evidence of a contract regression. External benchmark/review services are not required for the focused research suite.

Inherited quality job 141550129615 on 124937f: Pyright clean; one remaining formatter-only change identified and corrected exactly. Recheck new head.
