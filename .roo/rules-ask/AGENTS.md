# Project Documentation Rules (Non-Obvious Only)

- Documentation and user-facing strings are in Italian (comprehensive translation project)
- Locale files exist in BOTH `locale/` (source) and `src/project2screen/locale/` (wheel/packaging copy)
- `pyproject.toml` uses `hatchling` with `artifacts` to include `.mo` files in wheel builds
- RPM build uses `packaging/build-rpm.sh` → tarball → podman Fedora 45 → rpmbuild + extension packaging
- `tests/conftest.py` is required to force Italian locale; without it tests may fail on non-Italian hosts