#!/usr/bin/env python3
"""Build wrapper that includes locale files despite symlink issues."""

import os
import shutil
import subprocess
import sys

# Resolve the actual project root (following symlinks)
_script_dir = os.path.dirname(os.path.abspath(__file__))
_project_root = os.path.realpath(os.path.join(_script_dir, ".."))
_src_root = os.path.realpath(os.path.join(_project_root, "src", "project2screen"))

# Ensure target locale directory exists
_target_locale = os.path.join(_src_root, "locale")
if os.path.exists(_target_locale):
    shutil.rmtree(_target_locale)
shutil.copytree(
    os.path.join(_project_root, "locale"),
    _target_locale,
)

# Run hatchling build
subprocess.run([sys.executable, "-m", "hatchling", "build", *sys.argv[1:]], check=True)
