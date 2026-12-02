"""Presentation CSS for the Streamlit shell."""

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,520;9..144,640&family=Outfit:wght@380;480;580;650&display=swap');

html, body, [class*="css"], .stApp, .stMarkdown, button, input, textarea {
  font-family: Outfit, Inter, "Segoe UI", sans-serif;
}
.stApp { background: #f4f0e8; color: #1c1915; }
.block-container { padding-top: 1.1rem; padding-bottom: 3rem; max-width: 1220px; }
header[data-testid="stHeader"] { background: transparent; }
[data-testid="stToolbar"], [data-testid="stDecoration"], #MainMenu { display: none; }
footer { visibility: hidden; height: 0; }
section[data-testid="stSidebar"] {
  background: #ebe4d6;
  border-right: 1px solid #e3dacb;
}
section[data-testid="stSidebar"] .block-container { padding-top: 1.2rem; }

.top {
  display: flex;
  justify-content: space-between;
  gap: 1.25rem;
  align-items: flex-end;
  margin-bottom: 0.35rem;
}
.lockup { display: flex; gap: 0.8rem; align-items: center; }
.mark {
  width: 46px; height: 46px; border-radius: 14px;
  background: #1c1915; color: #f4f0e8;
  display: grid; place-items: center;
  font-family: Fraunces, "Noto Serif", Georgia, serif;
  font-weight: 640; letter-spacing: 0.02em;
}
.eyebrow {
  letter-spacing: 0.14em; text-transform: uppercase;
  font-size: 0.68rem; color: #8f4d32; font-weight: 650; margin: 0;
}
.title {
  font-family: Fraunces, "Noto Serif", Georgia, serif;
  font-size: 2.05rem; line-height: 1.05; font-weight: 520;
  color: #1c1915; margin: 0.1rem 0 0;
}
.who { color: #5c564c; font-size: 0.92rem; margin: 0.15rem 0 0; }
.top-meta { display: flex; flex-direction: column; align-items: flex-end; gap: 0.45rem; }
.badge, .side-badge {
  background: #8f4d32; color: #fffaf6; font-weight: 650;
  letter-spacing: 0.11em; text-transform: uppercase;
  font-size: 0.68rem; padding: 0.38rem 0.7rem; border-radius: 999px;
  display: inline-block;
}
.side-badge { margin-bottom: 0.8rem; }
.scope-line { color: #5c564c; font-size: 0.95rem; margin: 0.15rem 0 0.7rem; }
.scope-line strong { color: #1c1915; font-weight: 580; }

div[data-testid="stRadio"] label {
  background: #fbf8f3;
  border: 1px solid #e3dacb;
  border-radius: 999px;
  padding: 0.28rem 0.75rem;
}
div[data-testid="stRadio"] label:has(input:checked) {
  background: #1c1915;
  color: #f4f0e8;
  border-color: #1c1915;
}
div[data-testid="stRadio"] label:has(input:checked) p { color: #f4f0e8; }
div[data-testid="stRadio"] [data-testid="stMarkdownContainer"] p { margin: 0; font-size: 0.9rem; }

.kpi {
  background: #fbf8f3;
  border: 1px solid #e3dacb;
  border-radius: 16px;
  padding: 0.8rem 0.9rem 0.75rem;
  min-height: 124px;
  margin-bottom: 0.35rem;
}
.kpi.on_track { box-shadow: inset 0 3px 0 #1f6b45; }
.kpi.watch { box-shadow: inset 0 3px 0 #a15c07; }
.kpi.off_track { box-shadow: inset 0 3px 0 #8e2f2f; }
.kpi .label {
  color: #5c564c; font-size: 0.72rem; letter-spacing: 0.06em;
  text-transform: uppercase; font-weight: 580;
}
.kpi .value {
  font-family: Fraunces, "Noto Serif", Georgia, serif;
  font-size: 1.7rem; line-height: 1.15; margin: 0.28rem 0 0.2rem; color: #1c1915;
}
.kpi .foot { color: #5c564c; font-size: 0.82rem; }
.pill {
  display: inline-block; border-radius: 999px; padding: 0.05rem 0.45rem;
  font-size: 0.72rem; font-weight: 650; margin-right: 0.3rem;
}
.pill.on_track { background: #e5f2ea; color: #1f6b45; }
.pill.watch { background: #f8efd8; color: #8a5a12; }
.pill.off_track { background: #f8e6e4; color: #8e2f2f; }

.callout, .empty, .note, .source-card {
  background: #fbf8f3;
  border: 1px solid #e3dacb;
  border-radius: 16px;
  padding: 0.9rem 1rem;
}
.callout { border-left: 4px solid #8f4d32; margin: 0.3rem 0 0.8rem; }
.callout p, .empty p, .note p { margin: 0.25rem 0 0; color: #1c1915; }
.empty { border-left: 4px solid #1f4b6e; }
.note { background: #f7f1e6; margin-top: 0.6rem; }
.source-card { min-height: 150px; margin-bottom: 0.6rem; }
.source-card h3 { margin: 0.35rem 0; font-family: Fraunces, Georgia, serif; font-size: 1.25rem; font-weight: 520; }
.mode {
  display: inline-block; border: 1px solid #8f4d32; color: #8f4d32;
  border-radius: 999px; padding: 0.05rem 0.45rem; font-size: 0.68rem;
  letter-spacing: 0.08em; font-weight: 650;
}
.section-title {
  font-family: Fraunces, "Noto Serif", Georgia, serif;
  font-size: 1.35rem; font-weight: 520; margin: 0.8rem 0 0.15rem; color: #1c1915;
}
.section-help { color: #5c564c; font-size: 0.9rem; margin: 0 0 0.45rem; }
.src-row { display: flex; flex-wrap: wrap; gap: 0.4rem; margin-top: 0.4rem; }
.src {
  background: #f4f0e8; border: 1px solid #e3dacb; border-radius: 999px;
  padding: 0.2rem 0.55rem; font-size: 0.78rem; color: #5c564c;
}
.risk-line { margin: 0.35rem 0; padding-bottom: 0.35rem; border-bottom: 1px solid #efe8dc; }
.risk-line strong { font-weight: 580; }
.foot-note { color: #5c564c; font-size: 0.82rem; margin-top: 1.2rem; }
div[data-testid="stChatMessage"] { background: transparent; }
</style>
"""
