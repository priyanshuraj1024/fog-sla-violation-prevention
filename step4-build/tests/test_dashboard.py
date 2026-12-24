from pathlib import Path

import pytest

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest  # noqa: E402

APP = str(Path(__file__).resolve().parents[1] / "dashboard.py")


def test_simulator_page_runs_with_and_without_a_change():
    app = AppTest.from_file(APP, default_timeout=60).run()
    assert not app.exception and len(app.metric) >= 1
    app.sidebar.selectbox[1].set_value("F1").run()
    assert not app.exception
