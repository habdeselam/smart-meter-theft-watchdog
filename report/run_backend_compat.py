"""Run the FastAPI backend with the pandas StringDtype pickle shim.

The frozen v3 bundle was pickled with an older pandas; pandas 2.3 raises
NotImplementedError on one unused UI summary frame.  The shim is the same
report-only compatibility layer used by score_v3_test.py; it does not touch
the model, the features, the cutoffs or any score.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "report"))

from score_v3_test import _install_pandas_pickle_compat  # noqa: E402

_install_pandas_pickle_compat()

import uvicorn  # noqa: E402

if __name__ == "__main__":
    uvicorn.run("backend.main:app", host="127.0.0.1", port=8000, log_level="info")
