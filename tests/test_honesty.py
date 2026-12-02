from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

BANNED_CLAIMS = (
    "increased by",
    "grew revenue",
    "improved conversion by",
    "% lift",
    "award-winning",
)


def test_readme_frames_the_work_honestly():
    text = (ROOT / "README.md").read_text()
    lowered = text.lower()
    assert "inspired by" in lowered
    assert "not" in lowered and "actual" in lowered
    assert "synthetic" in lowered
    assert "mit" in lowered
    assert "```mermaid" in text
    assert "streamlit run app.py" in text
    assert "OPENAI_API_KEY" in text
    assert "docs/screenshots/overview.png" in text
    assert "docs/screenshots/friendi-pay-ksa.png" in text
    assert "docs/screenshots/weekly-brief.png" in text
    for phrase in BANNED_CLAIMS:
        assert phrase not in lowered


def test_readme_screenshots_are_pngs():
    for name in ("overview.png", "friendi-pay-ksa.png", "weekly-brief.png"):
        data = (ROOT / "docs/screenshots" / name).read_bytes()
        assert data.startswith(b"\x89PNG")
        assert len(data) > 50_000


def test_interface_copy_keeps_the_disclaimer():
    ui = (ROOT / "src/emi/ui.py").read_text()
    assert "Synthetic demo data" in ui
    assert "not that company's system" in ui
    for phrase in BANNED_CLAIMS:
        assert phrase not in ui.lower()
        assert phrase not in (ROOT / "src/emi/agent/render.py").read_text().lower()
