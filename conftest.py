"""
conftest.py — Shared pytest fixtures available across all test files.
Place this at the project root so pytest discovers it automatically.
"""

import pytest
import sys
from pathlib import Path

# Ensure project root is importable in all test runs
sys.path.insert(0, str(Path(__file__).resolve().parent))
