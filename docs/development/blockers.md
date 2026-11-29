# Blockers and risks

- B001: local GitHub DNS/network access unavailable (git ls-remote: Could not resolve host: github.com). GitHub connector can read/write. Cannot clone or install missing pinned Python runtime dependencies here. Mitigation: focused tests on PR CI; preserve reproducible commands; if no Actions run, user/network-enabled runner must execute them. Local TypeScript compiler is available.
- B002: fork Actions run history empty initially. Existing upstream workflow is extensive and may depend on upstream-specific configuration. Inspect PR CI after publishing; do not claim CI is disabled merely from empty history.
- B003: root object only, recursive refs unsupported by StructuredDict; provider schema support varies; string format not asserted. Reject unsupported semantics in lowering. Partial outputs are provisional; never transfer them as validated agent results.
