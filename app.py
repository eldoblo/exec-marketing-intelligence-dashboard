"""Streamlit entry point for the Marketing Intelligence Desk.

Run from the repository root:

    pip install -r requirements.txt
    streamlit run app.py
"""

from __future__ import annotations

import sys
from pathlib import Path

_SRC = Path(__file__).resolve().parent / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from emi.ui import main

main()
