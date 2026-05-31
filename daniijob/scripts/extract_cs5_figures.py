#!/usr/bin/env python3
"""
컴구_5단원 PDF에서 교과서 그림을 추출해 cs_5.html에 삽입합니다.

사용법:
  python3 daniijob/scripts/extract_cs5_figures.py

입력: daniijob/컴구_5단원/*.pdf
출력: daniijob/assets/images/cs5/fig_XX.png
      daniijob/assets/images/cs5/manifest.json
      daniijob/assets/cs_5.html (fig-section 자동 삽입)
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = ROOT.parent
SOURCE_DIRS = [
    ROOT / "컴구_5단원",
    REPO_ROOT / "컴구_5단원",
]
OUT_DIR = ROOT / "assets" / "images" / "cs5"
IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".gif"}
HTML_PATH = ROOT / "assets" / "cs_5.html"
MANIFEST_PATH = OUT_DIR / "manifest.json"

FIG_CAP_RE = re.compile(
    r"〈?\s*그림\s*[ⅤVv5]\s*[-–—]\s*(\d+)\s*〉?\s*(.{0,120})?",
    re.UNICODE,
)
FIG_CAP_ALT = re.compile(
    r"그림\s*[ⅤVv5]\s*[-–—]\s*(\d+)",
    re.UNICODE,
)

SECTION_KEYWORDS: dict[str, list[str]] = {
    "s1": ["입력", "출력", "입출력", "주변", "키보드", "모니터", "I/O 장치"],
    "s2": ["컨트롤러", "제어기", "레지스터", "드라이버", "포트"],
    "s3": ["폴링", "프로그램 입출", "프로그램입출", "busy", "상태 확인"],
    "s4": ["인터럽트", "interrupt", "ISR", "서비스 루틴"],
    "s5": ["DMA", "직접 메모리", "조교", "전송"],
    "s6": ["버스", "주소 버스", "데이터 버스", "제어 버스", "메모리 맵", "고립", "포트"],
}




def _find_source_dirs() -> list[Path]:
    found = []
    for d in SOURCE_DIRS:
        if d.is_dir():
            found.append(d)
    return found


def _list_source_files() -> tuple[list[Path], list[Path]]:
    pdfs, images = [], []
    for d in _find_source_dirs():
        for p in sorted(d.iterdir()):
            if p.name.startswith(".") or p.name == "README.md":
                continue
            ext = p.suffix.lower()
            if ext == ".pdf":
                pdfs.append(p)
            elif ext in IMAGE_EXTS:
                images.append(p)
    return pdfs, images


def _import_from_images(image_paths: list[Path]) -> list[dict]:
    figures: list[dict] = []
    for i, path in enumerate(image_paths, start=1):
        num = i
        m = re.search(r"(?:fig[_-]?|그림[_-]?)?(\d+)", path.stem, re.I)
        if m:
            num = int(m.group(1))
        caption = path.stem.replace("_", " ")
        if not re.search(r"그림", caption):
            caption = f"〈그림 Ⅴ-{num}〉 {caption}"
        figures.append({
            "num": num,
            "caption": caption,
            "image": path.read_bytes(),
            "ext": "png" if path.suffix.lower() == ".png" else path.suffix.lower().lstrip("."),
            "page": 0,
            "source": path.name,
        })
    figures.sort(key=lambda x: x["num"])
    return figures


def _score_section(caption: str) -> str:
    text = caption.lower()
    best, best_score = "s1", 0
    for sec, keys in SECTION_KEYWORDS.items():
        score = sum(1 for k in keys if k.lower() in text)
        if score > best_score:
            best_score = score
            best = sec
    return best


def _extract_from_pdf(pdf_path: Path) -> list[dict]:
    try:
        import fitz  # PyMuPDF
    except ImportError:
        print("PyMuPDF 필요: pip install pymupdf")
        sys.exit(1)

    doc = fitz.open(pdf_path)
    figures: list[dict] = []
    seen_nums: set[int] = set()

    for page_idx in range(len(doc)):
        page = doc[page_idx]
        text = page.get_text("text")
        captions: list[tuple[int, str]] = []

        for m in FIG_CAP_RE.finditer(text):
            num = int(m.group(1))
            rest = (m.group(2) or "").strip()
            captions.append((num, rest))
        if not captions:
            for m in FIG_CAP_ALT.finditer(text):
                num = int(m.group(1))
                captions.append((num, ""))

        images = page.get_images(full=True)
        if not captions and not images:
            continue

        # 페이지 내 이미지 추출
        page_imgs: list[bytes] = []
        for img_idx, img_info in enumerate(images):
            xref = img_info[0]
            try:
                base = doc.extract_image(xref)
                if base and base.get("image"):
                    page_imgs.append(base["image"])
            except Exception:
                pass

        # 캡션이 있으면 번호별로 저장
        if captions:
            for i, (num, cap_rest) in enumerate(captions):
                if num in seen_nums:
                    continue
                seen_nums.add(num)
                img_data = page_imgs[i] if i < len(page_imgs) else None
                if img_data is None and page_imgs:
                    img_data = page_imgs[0]
                if img_data is None:
                    # 페이지 전체 렌더 (그림-only 페이지 대비)
                    pix = page.get_pixmap(matrix=fitz.Matrix(2, 2), alpha=False)
                    img_data = pix.tobytes("png")
                    ext = "png"
                else:
                    ext = "png"
                figures.append({
                    "num": num,
                    "caption": f"〈그림 Ⅴ-{num}〉 {cap_rest}".strip(),
                    "image": img_data,
                    "ext": ext,
                    "page": page_idx + 1,
                    "source": pdf_path.name,
                })
        elif page_imgs:
            # 캡션 없이 이미지만 — 순번 부여
            for img_data in page_imgs:
                num = max(seen_nums, default=0) + 1
                while num in seen_nums:
                    num += 1
                seen_nums.add(num)
                figures.append({
                    "num": num,
                    "caption": f"〈그림 Ⅴ-{num}〉 (p.{page_idx + 1})",
                    "image": img_data,
                    "ext": "png",
                    "page": page_idx + 1,
                    "source": pdf_path.name,
                })

    doc.close()
    figures.sort(key=lambda x: x["num"])
    return figures


def save_figures(figures: list[dict]) -> list[dict]:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    manifest: list[dict] = []

    for fig in figures:
        num = fig["num"]
        fname = f"fig_{num:02d}.png"
        out_path = OUT_DIR / fname
        out_path.write_bytes(fig["image"])
        section = _score_section(fig["caption"])
        entry = {
            "id": f"fig_{num:02d}",
            "file": fname,
            "caption": fig["caption"],
            "section": section,
            "page": fig["page"],
            "source": fig["source"],
        }
        manifest.append(entry)
        print(f"  ✓ {fname} → §{section[-1]}  {fig['caption'][:50]}")

    MANIFEST_PATH.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return manifest


def _fig_html(entry: dict) -> str:
    cap = entry["caption"].replace("&", "&amp;").replace("<", "&lt;")
    return (
        f'<figure class="textbook-fig" data-fig-id="{entry["id"]}">'
        f'<img src="images/cs5/{entry["file"]}" alt="{cap}" loading="lazy">'
        f"<figcaption>{cap}</figcaption></figure>"
    )


def inject_figures_into_html(manifest: list[dict]) -> None:
    if not HTML_PATH.is_file():
        print(f"경고: {HTML_PATH} 없음")
        return

    html = HTML_PATH.read_text(encoding="utf-8")

    # 기존 fig-section 제거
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
            block = f'<div class="fig-section" data-section="{sec}">\n<div class="fig-gallery">\n{gallery}\n</div>\n</div>'
        else:
            block = f'<div class="fig-section" data-section="{sec}">\n{gallery}\n</div>'

        # block-def 닫힌 직후, block-analogy 또는 viz 앞에 삽입
        pattern = (
            rf'(<section id="{sec}"[^>]*>.*?'
            rf'<div class="block-def">.*?</div>\s*)'
            rf'(?=\s*<div class="(?:block-analogy|viz|block-lab|one-line|checkpoint|block-quiz))'
        )
        new_html, n = re.subn(pattern, rf"\1{block}\n        ", html, count=1, flags=re.DOTALL)
        if n:
            html = new_html
        else:
            print(f"  ⚠ §{sec[-1]} 삽입 위치를 찾지 못함 — 수동 확인 필요")

    HTML_PATH.write_text(html, encoding="utf-8")
    print(f"\n✅ {HTML_PATH.name} 에 교과서 그림 {len(manifest)}개 반영")


def ensure_fig_css(html: str) -> str:
    if ".textbook-fig" in html:
        return html
    css = """
    .fig-section { margin: 1.2rem 0; }
    .textbook-fig {
      margin: 0.8rem auto;
      text-align: center;
      max-width: 620px;
      background: #fff;
      border: 1.5px solid var(--border);
      border-radius: var(--radius-sm);
      padding: 0.75rem 0.75rem 0.4rem;
      box-shadow: 0 1px 6px rgba(0,0,0,0.06);
    }
    .textbook-fig img {
      max-width: 100%;
      height: auto;
      border-radius: 8px;
    }
    .textbook-fig figcaption {
      font-size: 0.82rem;
      color: var(--text-muted);
      margin-top: 0.35rem;
      line-height: 1.4;
    }
    .fig-gallery {
      display: flex;
      flex-wrap: wrap;
      gap: 0.75rem;
      justify-content: center;
    }
    .fig-gallery .textbook-fig {
      flex: 1 1 260px;
      max-width: 320px;
    }
    @media (max-width: 600px) {
      .fig-gallery .textbook-fig { max-width: 100%; }
    }
"""
    return html.replace("  </style>", css + "  </style>", 1)


def main() -> None:
    dirs = _find_source_dirs()
    if not dirs:
        print("❌ 컴구_5단원 폴더를 찾을 수 없습니다.")
        print("   다음 중 한 곳에 폴더를 만들어 주세요:")
        for d in SOURCE_DIRS:
            print(f"   - {d}")
        sys.exit(1)

    pdfs, images = _list_source_files()
    print("📂 소스 폴더:", ", ".join(str(d.relative_to(REPO_ROOT)) for d in dirs))
    print(f"   PDF {len(pdfs)}개, 이미지 {len(images)}개")

    if not pdfs and not images:
        print("\n❌ PDF/이미지 파일이 없습니다. (README.md만 있음)")
        print("   GitHub에서 daniijob/컴구_5단원/ 폴더를 연 뒤")
        print("   「Add file → Upload files」로 PDF를 업로드하고 Commit 해 주세요.")
        for d in dirs:
            print(f"\n   현재 {d} 내용:")
            for p in sorted(d.iterdir()):
                print(f"     - {p.name}")
        sys.exit(1)

    all_figures: list[dict] = []
    if pdfs:
        print(f"\n📄 PDF {len(pdfs)}개 처리")
        for pdf in pdfs:
            print(f"  · {pdf.name}")
            figs = _extract_from_pdf(pdf)
            print(f"    → 그림 {len(figs)}개 추출")
            all_figures.extend(figs)
    if images:
        print(f"\n🖼️ 이미지 {len(images)}개 직접 사용")
        all_figures.extend(_import_from_images(images))

    if not all_figures:
        print("\n❌ 추출된 그림이 없습니다. PDF 품질·스캔 여부를 확인하세요.")
        sys.exit(1)

    # 번호 중복 제거 (여러 PDF)
    by_num: dict[int, dict] = {}
    for f in all_figures:
        by_num[f["num"]] = f
    all_figures = sorted(by_num.values(), key=lambda x: x["num"])

    print(f"\n💾 저장 중 ({len(all_figures)}개)...")
    manifest = save_figures(all_figures)

    html = HTML_PATH.read_text(encoding="utf-8")
    html = ensure_fig_css(html)
    HTML_PATH.write_text(html, encoding="utf-8")

    inject_figures_into_html(manifest)
    print(f"\n🎉 완료! manifest: {MANIFEST_PATH}")


if __name__ == "__main__":
    main()
