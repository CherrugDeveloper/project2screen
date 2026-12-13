"""Italian localization support with gettext."""

import gettext
import os
from importlib.metadata import version

# Domain and locale directory for translations.
# Search order: installed package locale, development root locale, system data directory.
_LOCALE_DIRS_TO_TRY = [
    # Package locale (used when shipped with wheel or installed by RPM)
    os.path.join(os.path.dirname(__file__), "locale"),
    # Development root locale
    os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "locale"),
    # Standard system gettext path (RPM installs translations here)
    "/usr/share/locale",
]

_DOMAIN = "project2screen"


def setup_translations(domain: str = _DOMAIN) -> gettext.NullTranslations:
    """Configure gettext translations, returning the translation object."""
    # Try each locale directory in order until one works
    for localedir in _LOCALE_DIRS_TO_TRY:
        if os.path.isdir(localedir):
            try:
                return gettext.translation(
                    domain,
                    localedir=localedir,
                    fallback=False,
                )
            except FileNotFoundError:
                continue

    # Fallback to NullTranslations if no .mo file found
    return gettext.NullTranslations()


# Setup translations
_translations = setup_translations()
_ = _translations.gettext


def gettext_wrapper(message: str) -> str:
    """Get text translation with fallback."""
    return _(message)


def ngettext_wrapper(singular: str, plural: str, n: int) -> str:
    """Get plural text translation with fallback."""
    return _translations.ngettext(singular, plural, n)


def get_version() -> str:
    """Read installed metadata; fails if the package has not been installed."""
    return version("project2screen")
