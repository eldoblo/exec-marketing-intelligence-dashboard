from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = Path(__file__).resolve().parents[1] / "app.py"


def test_dashboard_renders_the_synthetic_badge():
    app = AppTest.from_file(APP, default_timeout=40)
    app.run()
    assert not app.exception, app.exception
    rendered = " ".join(block.value for block in app.markdown)
    assert "Synthetic demo data" in rendered
    assert "Marketing Intelligence Desk" in rendered
    assert "Virgin Mobile" in rendered
