# Project Debug Rules (Non-Obvious Only)

- Tests use injected backends/runners (no host privilege escalation)
- GUI operations run in background threads via `idle_add` to avoid blocking the UI thread
- RPM build runs in isolated Podman container; host environment differences can cause smoke test failures
- Translation files must be compiled with `msgfmt` before running tests; uncommitted `.mo` files may cause translation tests to fail