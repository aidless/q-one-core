"""Repo-root pytest guard: keep ``import qone_core`` bound to ``src/qone_core``.

Why this exists (measured 2026-12-04): ``pytest`` prepends the package root of
every module it imports to ``sys.path`` (``_pytest/pathlib.py:563``,
``ImportMode.prepend``). A bare ``python -m pytest`` walks the whole repo, and
``artifacts/**`` contain frozen copies of this package
(``artifacts/recency-evaluation/v1/source/src/qone_core``,
``artifacts/two-scale-evaluation/v1/source/src/qone_core``,
``artifacts/evidence-gate/v1/source/baseline/qone_core`` …). Those roots end up
*ahead* of ``src``, so every later ``import qone_core`` in the same process binds
to a stale frozen copy — one whose ``AdaptiveKernel.replay`` predates the
``as_of`` keyword. That made ``tests/test_evidence_gate.py`` fail 18 tests when
the whole repo was collected, while ``pytest tests/`` passed.

Two independent guards, both cheap:

1. ``pyproject.toml`` sets ``testpaths = ["tests"]`` so a bare ``pytest`` no
   longer walks ``artifacts/`` (there are no test files there — verified
   ``find . -name 'test_*.py' | grep -v ^./tests/`` → 0).
2. This conftest puts ``src`` first and drops any ``artifacts/`` entry from
   ``sys.path`` before test modules are imported, so the binding is correct even
   when someone collects files from an artifact tree explicitly.
"""

from __future__ import annotations

import sys
from pathlib import Path

_SRC = str(Path(__file__).resolve().parent / "src")


def _pytest_import_guard() -> None:
    for entry in list(sys.path):
        if entry and ("/artifacts/" in entry.replace("\\", "/")):
            sys.path.remove(entry)
    while _SRC in sys.path:
        sys.path.remove(_SRC)
    sys.path.insert(0, _SRC)


_pytest_import_guard()
