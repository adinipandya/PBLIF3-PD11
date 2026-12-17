"""Regression coverage for importing the CBF API without research scripts."""

import subprocess
import sys
from pathlib import Path


BACKEND_ROOT = Path(__file__).resolve().parents[1]


def test_fastapi_import_does_not_load_research_pipeline():
    code = """
import builtins

blocked = {
    "scripts.demo_ml_exploratory",
    "scripts.prepare_ml_features",
    "scripts.prepare_survey",
    "scripts.build_survey_candidate",
}
original_import = builtins.__import__

def guarded_import(name, *args, **kwargs):
    if name in blocked:
        raise AssertionError(f\"Research-only import during API startup: {name}\")
    return original_import(name, *args, **kwargs)

builtins.__import__ = guarded_import
from app.main import app
assert app.title.startswith(\"NutriRec AI\")
"""
    result = subprocess.run(
        [sys.executable, "-c", code],
        cwd=BACKEND_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stderr
