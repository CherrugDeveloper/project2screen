# AGENTS.md

This file provides guidance to agents when working with code in this repository.

## Build/Lint/Test
- Tests: `python3 -m pytest -q` (requires `it_IT.UTF-8` locale)
- Tests force Italian locale via `tests/conftest.py` - translated strings are asserted
- Lint: `ruff check .` and `ruff format --check .`
- Build RPM: `packaging/build-rpm.sh` (requires podman + Fedora 45)

## Key Architecture
- **CLI entry**: `p2s = "project2screen.cli:main"`
- **GUI entry**: `p2s-gui = "project2screen.gui:main"`
- **i18n**: Uses gettext; translations in `locale/it/LC_MESSAGES/` and `src/project2screen/locale/`
- **Locale search order**: package locale → root locale → `/usr/share/locale`

## i18n Pattern
- `_` is bound to `project2screen._` at module import
- All translatable strings use `_()` function call
- Translations require 58 Italian messages in `locale/it/LC_MESSAGES/project2stream.mo`

## Critical Patterns
- Tests use injected backends/runners (no host privilege escalation)
- GUI operations run in background threads via `idle_add`
- RPM packaging requires `%{_datadir}/locale/it/LC_MESSAGES/` in `%files` section