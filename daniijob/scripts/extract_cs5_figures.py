#!/usr/bin/env python3
"""
컴구_5단원 PDF(슬라이드)에서 교과서 그림을 추출해 cs_5.html에 삽입합니다.

슬라이드 PDF는 페이지 전체가 도식이므로 페이지를 PNG로 렌더링합니다.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = ROOT.parent
SOURCE_DIRS = [ROOT / "컴구_5단원", REPO_ROOT / "컴구_5단원"]
OUT_DIR = ROOT / "assets" / "images" / "cs5"
HTML_PATH = ROOT / "assets" / "cs_5.html"
MANIFEST_PATH = OUT_DIR / "manifest.json"
IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".gif"}

# (pdf_filename_prefix, [(page_1based, section, caption_hint), ...])
# page=None → 자동: 학습목표/표지(p1-2) 제외하고 섹션에 배분
CURATED_PAGES: list[tuple[str, list[tuple[int | None, str, str]]]] = [
    ("ch10_", [
        (4, "s1", "입력·출력 장치의 종류"),
        (5, "s1", "원시 데이터 입력 장치"),
        (6, "s1", "출력 장치의 종류"),
        (8, "s2", "입출력 장치의 연결"),
        (12, "s2", "입출력 모듈의 조직"),
        (13, "s2", "CPU → 프린터 데이터 전송"),
        (16, "s3", "프로그램 입출력(폴링) 방식"),
        (18, "s4", "인터럽트 입출력 방식"),
        (22, "s4", "인터럽트 처리 과정"),
        (26, "s5", "DMA 방식"),
        (28, "s5", "DMA 처리 순서"),
        (32, "s6", "시스템 버스 구조"),
        (34, "s6", "입출력 버스"),
    ]),
    ("Ⅴ-01", [
        (3, "s1", "폰 노이만 구조와 입력 장치"),
        (4, "s1", "키보드"),
        (5, "s1", "지시 장치(마우스·터치)"),
        (6, "s1", "원시 데이터 입력(OMR·OCR·RFID)"),
        (7, "s1", "음성·영상 입력"),
        (8, "s1", "웨어러블 입력(링·립모션)"),
    ]),
    ("Ⅴ-02", [
        (2, "s1", "출력 장치 개요"),
        (3, "s1", "모니터(LCD·OLED)"),
        (4, "s1", "프린터(잉크젯·레이저)"),
        (6, "s1", "플로터"),
        (7, "s1", "3D 프린터"),
        (8, "s1", "음성·영상 출력"),
    ]),
    ("Ⅴ-03", [
        (2, "s3", "입출력 제어 개요"),
        (4, "s3", "프로그램(폴링) 입출력"),
        (5, "s4", "인터럽트 입출력"),
        (7, "s5", "DMA 컨트롤러"),
        (8, "s5", "DMA 처리 순서"),
        (9, "s5", "채널(I/O 프로세서) 방식"),
    ]),
    ("Ⅴ-04", [
        (2, "s2", "입출력 버스와 인터페이스"),
        (3, "s2", "CPU·주기억 인터페이스"),
        (4, "s2", "인터페이스의 기능"),
        (5, "s6", "PS/2·USB 포트"),
        (6, "s6", "SCSI·SATA 인터페이스"),
        (7, "s6", "HDMI·DisplayPort"),
        (8, "s6", "IEEE 1394·Thunderbolt"),
    ]),
    ("Ⅴ-05", [
        (2, "s6", "스트로브 전송"),
        (3, "s6", "핸드셰이킹 전송"),
        (4, "s6", "직렬 전송(동기·비동기)"),
        (5, "s6", "직렬 전송 방식"),
        (6, "s6", "병렬 전송"),
    ]),
]

SECTION_KEYWORDS: dict[str, list[str]] = {
    "s1": ["입력", "출력", "키보드", "모니터", "프린터"],
    "s2": ["컨트롤러", "인터페이스", "모듈", "통역"],
    "s3": ["폴링", "프로그램", "폴링"],
    "s4": ["인터럽트", "ISR"],
    "s5": ["DMA", "채널", "전송"],
    "s6": ["버스", "포트", "USB", "직렬", "병렬", "핸드셰이킹"],
}


def _find_source_dirs() -> list[Path]:
    return [d for d in SOURCE_DIRS if d.is_dir()]


def _list_pdfs() -> list[Path]:
    pdfs = []
    for d in _find_source_dirs():
        pdfs.extend(sorted(d.glob("*.pdf")))
    return pdfs


def _match_pdf(prefix: str, pdfs: list[Path]) -> Path | None:
    for p in pdfs:
        if p.name.startswith(prefix) or prefix in p.name:
            return p
    return None


def _page_caption(page_text: str, hint: str) -> str:
    text = re.sub(r"\s+", " ", page_text).strip()
    # 슬라이드 번호 제거 (4/38 등)
    text = re.sub(r"^\d+/\d+\s*", "", text)
    text = re.sub(r"^[❖◆▪•]+\s*", "", text)
    if len(text) > 80:
        text = text[:77] + "…"
    if not text:
        text = hint
    return f"〈교과서〉 {hint} — {text}" if hint not in text else f"〈교과서〉 {text}"


def _render_pages() -> list[dict]:
    try:
        import fitz
    except ImportError:
        print("PyMuPDF 필요: pip install pymupdf")
        sys.exit(1)

    pdfs = _list_pdfs()
    if not pdfs:
        print("❌ PDF 없음")
        sys.exit(1)

    figures: list[dict] = []
    fig_num = 0

    for prefix, pages in CURATED_PAGES:
        pdf = _match_pdf(prefix, pdfs)
        if not pdf:
            print(f"  ⚠ PDF 없음: {prefix}*")
            continue
        doc = fitz.open(pdf)
        print(f"📄 {pdf.name} → {len(pages)}장 선별")
        for page_no, section, hint in pages:
            if page_no < 1 or page_no > len(doc):
                continue
            page = doc[page_no - 1]
            pix = page.get_pixmap(matrix=fitz.Matrix(1.8, 1.8), alpha=False)
            fig_num += 1
            figures.append({
                "num": fig_num,
                "caption": _page_caption(page.get_text("text"), hint),
                "image": pix.tobytes("png"),
                "ext": "png",
                "page": page_no,
                "source": pdf.name,
                "section": section,
            })
        doc.close()

    return figures


def save_figures(figures: list[dict]) -> list[dict]:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    # 기존 fig_*.png 삭제
    for old in OUT_DIR.glob("fig_*.png"):
        old.unlink()

    manifest: list[dict] = []
    for fig in figures:
        fname = f"fig_{fig['num']:02d}.png"
        (OUT_DIR / fname).write_bytes(fig["image"])
        entry = {
            "id": f"fig_{fig['num']:02d}",
            "file": fname,
            "caption": fig["caption"],
            "section": fig["section"],
            "page": fig["page"],
            "source": fig["source"],
        }
        manifest.append(entry)
        sec = fig["section"]
        print(f"  ✓ {fname} → {sec}  {fig['caption'][:55]}…")

    MANIFEST_PATH.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return manifest


def _fig_html(entry: dict) -> str:
    cap = entry["caption"].replace("&", "&amp;").replace("<", "&lt;").replace('"', "&quot;")
    return (
        f'<figure class="textbook-fig" data-fig-id="{entry["id"]}">'
        f'<img src="images/cs5/{entry["file"]}" alt="{cap}" loading="lazy">'
        f"<figcaption>{entry['caption']}</figcaption></figure>"
    )


def inject_figures_into_html(manifest: list[dict]) -> None:
    html = HTML_PATH.read_text(encoding="utf-8")
    html = re.sub(
        r'\s*<div class="fig-section"[^>]*>.*?</div>\s*',
        "\n",
        html,
        flags=re.DOTALL,
    )

    by_section: dict[str, list[dict]] = {}
    for entry in manifest:
        by_section.setdefault(entry["section"], []).append(entry)

    for sec, entries in by_section.items():
        if not entries:
            continue
        gallery = "\n".join(_fig_html(e) for e in entries)
        if len(entries) > 1:
            block = (
                f'<div class="fig-section" data-section="{sec}">\n'
                f'<div class="fig-gallery">\n{gallery}\n</div>\n</div>'
            )
        else:
            block = f'<div class="fig-section" data-section="{sec}">\n{gallery}\n</div>'

        pattern = (
            rf'(<section id="{sec}"[^>]*>.*?'
            rf'<div class="block-def">.*?</div>\s*)'
            rf'(?=\s*<div class="(?:block-analogy|viz|block-lab|one-line|checkpoint|block-quiz|fig-callout))'
        )
        new_html, n = re.subn(pattern, rf"\1{block}\n        ", html, count=1, flags=re.DOTALL)
        if n:
            html = new_html
        else:
            print(f"  ⚠ §{sec} 삽입 위치 미발견")

    # fig-callout 숨김 (그림 있음)
    html = html.replace(
        '<div class="fig-callout" id="figCallout">',
        '<div class="fig-callout" id="figCallout" style="display:none">',
        1,
    )
    HTML_PATH.write_text(html, encoding="utf-8")
    print(f"\n✅ {HTML_PATH.name} — {len(manifest)}개 교과서 그림 반영")


def ensure_fig_css(html: str) -> str:
    if ".textbook-fig" in html:
        return html
    css = """
    .fig-section { margin: 1.2rem 0; }
    .textbook-fig {
      margin: 0.8rem auto; text-align: center; max-width: 620px;
      background: #fff; border: 1.5px solid var(--border);
      border-radius: var(--radius-sm); padding: 0.75rem;
      box-shadow: 0 1px 6px rgba(0,0,0,0.06);
    }
    .textbook-fig img { max-width: 100%; height: auto; border-radius: 8px; }
    .textbook-fig figcaption { font-size: 0.82rem; color: var(--text-muted); margin-top: 0.35rem; }
    .fig-gallery { display: flex; flex-wrap: wrap; gap: 0.75rem; justify-content: center; }
    .fig-gallery .textbook-fig { flex: 1 1 260px; max-width: 320px; }
    """
    return html.replace("  </style>", css + "  </style>", 1)


def main() -> None:
    print("🎨 컴구 5단원 교과서 그림 추출 (페이지 렌더링)\n")
    figures = _render_pages()
    if not figures:
        print("❌ 추출된 그림 없음")
        sys.exit(1)
    print(f"\n💾 {len(figures)}장 저장 중…")
    manifest = save_figures(figures)
    html = HTML_PATH.read_text(encoding="utf-8")
    HTML_PATH.write_text(ensure_fig_css(html), encoding="utf-8")
    inject_figures_into_html(manifest)
    from collections import Counter
    print("\n📊 섹션별:", dict(Counter(m["section"] for m in manifest)))
    print(f"🎉 완료 → {OUT_DIR}")


if __name__ == "__main__":
    main()
