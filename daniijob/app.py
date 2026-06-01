"""
학습 헬프데스크 Streamlit 배포

- 자료구조 수행평가: assets/dbproject.html
- 컴퓨터 구조 4단원: assets/cs_4.html

HTML은 iframe(components.html)으로 띄워 JS·CSS가 정상 동작합니다.
"""
from __future__ import annotations

import os
import re
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / "assets"

DEFAULT_GOOGLE_SUBMIT_URL = (
    "https://script.google.com/macros/s/"
    "AKfycbzCgD1tEXUKGgELgIs_88FCY4JR6GixyC2URkn_5W0WwOvmhl9E3wTk6FuOjxkMrbqj3g/exec"
)

PAGES = {
    "📦 자료구조 프로젝트": "dbproject.html",
    "🧠 컴퓨터 구조 4단원": "cs_4.html",
    "🔌 컴퓨터 구조 5단원": "cs_5.html",
}

RESIZE_JS = """
<script>
(function(){
  function h(){
    var d=Math.max(
      document.body?document.body.scrollHeight:0,
      document.documentElement?document.documentElement.scrollHeight:0,
      document.body?document.body.offsetHeight:0,
      document.documentElement?document.documentElement.offsetHeight:0);
    window.parent.postMessage({type:"streamlit:setFrameHeight",height:d+32},"*");
  }
  function s(){requestAnimationFrame(h)}
  window.addEventListener("load",s);
  window.addEventListener("resize",s);
  if(typeof MutationObserver!=="undefined")
    new MutationObserver(s).observe(document.documentElement,
      {childList:true,subtree:true,attributes:true,characterData:true});
  setInterval(s,800);
})();
</script>
"""

_SUBMIT_RE = re.compile(
    r"var GOOGLE_SUBMIT_URL\s*=\s*'(https://script\.google\.com/macros/s/[^']+)'"
)
_CS5_IMG_SRC = re.compile(r'src="images/cs5/([^"]+)"')
_CS5_CDN = (
    "https://cdn.jsdelivr.net/gh/richee-pc/26dbproject@main/"
    "daniijob/assets/images/cs5/"
)


def _get_submit_url() -> str:
    try:
        url = st.secrets.get("google_submit_url", "").strip()
        if url:
            return url
    except Exception:
        pass
    return os.environ.get("GOOGLE_SUBMIT_URL", "").strip() or DEFAULT_GOOGLE_SUBMIT_URL


def _embed_cs5_images(html: str) -> str:
    """Streamlit iframe에서는 상대 경로 이미지가 깨지므로 data URL 또는 CDN으로 치환."""
    import base64

    cs5_dir = ASSETS / "images" / "cs5"
    if not cs5_dir.is_dir():
        return html

    def repl(match: re.Match[str]) -> str:
        name = Path(match.group(1)).name
        path = cs5_dir / name
        if path.is_file():
            b64 = base64.b64encode(path.read_bytes()).decode("ascii")
            return f'src="data:image/png;base64,{b64}"'
        return f'src="{_CS5_CDN}{name}"'

    return _CS5_IMG_SRC.sub(repl, html)


def _prepare_html(filename: str) -> str:
    html_path = ASSETS / filename
    if not html_path.is_file():
        raise FileNotFoundError(f"{filename}을 찾을 수 없습니다.")

    html = html_path.read_text(encoding="utf-8")

    if filename == "cs_5.html":
        html = _embed_cs5_images(html)

    url = _get_submit_url()
    if "PASTE_WEB_APP_URL_HERE" in html:
        html = html.replace("'PASTE_WEB_APP_URL_HERE'", f"'{url}'", 1)
    html = _SUBMIT_RE.sub(f"var GOOGLE_SUBMIT_URL = '{url}'", html, count=1)

    if "streamlit:setFrameHeight" not in html:
        if "</body>" in html:
            html = html.replace("</body>", RESIZE_JS + "</body>", 1)
        else:
            html += RESIZE_JS
    return html


def main() -> None:
    st.set_page_config(
        page_title="학습 헬프데스크",
        page_icon="📚",
        layout="wide",
        initial_sidebar_state="collapsed",
    )

    st.markdown(
        "<style>"
        "footer,header{visibility:hidden;height:0}"
        ".block-container{padding-top:.5rem!important;max-width:100%!important}"
        "iframe{border:none!important}"
        "[data-testid='stTabs']{margin-bottom:0}"
        "button[data-baseweb='tab']{font-size:1.1rem;padding:.6rem 1.2rem}"
        "</style>",
        unsafe_allow_html=True,
    )

    tabs = st.tabs(list(PAGES.keys()))

    for tab, (label, filename) in zip(tabs, PAGES.items()):
        with tab:
            try:
                html = _prepare_html(filename)
                components.html(html, height=1600, scrolling=True)
            except FileNotFoundError as e:
                st.error(str(e))


if __name__ == "__main__":
    main()
