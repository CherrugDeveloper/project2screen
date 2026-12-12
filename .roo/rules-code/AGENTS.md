# Project Coding Rules (Non-Obvious Only)

- Translation lookup in `src/project2screen/__init__.py` tries multiple locale dirs: package locale, development root, then `/usr/share/locale` for RPM installs
- `tests/conftest.py` sets `LANG=it_IT.UTF-8` and `LANGUAGE=it` to force Italian during test assertions
- `pyproject.toml` includes `artifacts = ["src/project2screen/locale"]` for wheel builds; locale files must exist in both `locale/` (root) and `src/project2screen/locale/` for development and packaging
- RPM spec `%install` section manually copies `.mo` files to `%{_datadir}/locale/it/LC_MESSAGES/` - `%pyproject_install` does NOT include locale files