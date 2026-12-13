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
- Translations require Italian messages in `locale/it/LC_MESSAGES/project2screen.mo`

## Critical Patterns
- Tests use injected backends/runners (no host privilege escalation)
- GUI operations run in background threads via `idle_add`
- RPM packaging requires `%{_datadir}/locale/it/LC_MESSAGES/` in `%files` section

## Non-Obvious Details
- **Extension UUID**: After fork, use `project2screen@CherrugDeveloper.github.io`
- **Extension install**: Must use `cd extension && make install` - single command `gnome-extensions pack` won't work correctly
- **Desktop file location**: `data/io.github.CherrugDeveloper.Project2Screen.desktop` must be copied to `~/.local/share/applications/` manually
- **Icon path**: After renaming fork, SVG icon must also be renamed to match `io.github.CherrugDeveloper.Project2Screen.svg`