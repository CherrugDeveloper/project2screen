# Project Architecture Rules (Non-Obvious Only)

- Translation lookup in `src/project2screen/__init__.py` tries multiple locale dirs: package locale, development root, then `/usr/share/locale` for RPM installs
- `pyproject.toml` includes `artifacts = ["src/project2screen/locale"]` for wheel builds; locale files must exist in both `locale/` (root) and `src/project2screen/locale/` for development and packaging
- RPM spec `%install` section manually copies `.mo` files to `%{_datadir}/locale/it/LC_MESSAGES/` - `%pyproject_install` does NOT include locale files
- RPM packaging requires `%{_datadir}/locale/it/LC_MESSAGES/` in `%files` section to include translations in the final RPM
- Tests use injected backends/runners (no host privilege escalation)
- GUI operations run in background threads via `idle_add`