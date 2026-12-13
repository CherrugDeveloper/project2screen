"""Force Italian locale during tests so translated strings are asserted deterministically."""

import locale
import os

# Ensure the gettext module resolves Italian translations regardless of host locale.
os.environ["LANG"] = "it_IT.UTF-8"
os.environ["LANGUAGE"] = "it"
os.environ["LC_ALL"] = "it_IT.UTF-8"

try:
    locale.setlocale(locale.LC_ALL, "it_IT.UTF-8")
except locale.Error:
    # The locale may be missing on minimal installs; gettext still reads LANG/LANGUAGE.
    pass
