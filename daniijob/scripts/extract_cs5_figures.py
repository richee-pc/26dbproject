#!/usr/bin/env python3
"""
컴구_5단원 PDF에서 교과 슬라이드·교재 도판을 추출해 cs_5.html에 삽입합니다.

사용법:
  python3 daniijob/scripts/extract_cs5_figures.py

입력: daniijob/컴구_5단원/*.pdf
출력: daniijob/assets/images/cs5/fig_XX.png
      daniijob/assets/images/cs5/manifest.json
      daniijob/assets/cs_5.html (fig-section 자동 삽입)
"""
from __future__ import annotations

import hashlib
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

# 슬라이드 배경(2201×1650 등) 제외
SLIDE_BG_MIN_W = 1900
SLIDE_BG_MIN_H = 1400
MIN_CONTENT_AREA = 28_000
MAX_FIGS_PER_SECTION = 5

SECTION_FROM_TEXT: list[tuple[str, list[str]]] = [
    ("s5", ["dma", "직접기억장치액세스", "멀티플렉서", "채널선택", "입출력채널", "채널명령"]),
    ("s4", ["인터럽트", "데이지체인", "소프트웨어폴", "다수인터럽트", "isr", "인터럽트구동"]),
    ("s3", ["프로그램입출", "프로그램에의", "폴링", "busy", "상태검사", "상태를검사", "cpu가직접", "직접제어하는"]),
    ("s2", ["입출력모듈", "i/o모듈", "컨트롤러", "제어기", "버퍼링", "레지스터"]),
    ("s6", ["인터페이스", "버스", "메모리맵", "분리형입출력", "핸드셰이킹", "스트로브", "usb", "데이터전송", "전송방식"]),
    ("s1", ["입력장치의", "출력장치의", "입력장치는", "출력장치는", "키보드", "마우스", "모니터", "프린터", "스캐너", "터치스크린", "바이오메트릭", "hci", "3d프린", "지시장치", "omr"]),
]

SKIP_PAGE_TEXT = ("학습목표", "목차", "thank you", "도서에대한의견")


def _find_source_dirs() -> list[Path]:
    return [d for d in SOURCE_DIRS if d.is_dir()]


def _list_pdfs() -> list[Path]:
    pdfs: list[Path] = []
    seen: set[str] = set()
    for d in _find_source_dirs():
        for p in sorted(d.iterdir()):
            if p.suffix.lower() != ".pdf" or p.name.startswith("."):
                continue
            key = p.name
            if key not in seen:
                seen.add(key)
                pdfs.append(p)
    return _sort_pdfs(pdfs)


def _sort_pdfs(pdfs: list[Path]) -> list[Path]:
    """교재(ch10) 우선, 이후 단원 슬라이드 Ⅴ-01~05."""

    def key(p: Path) -> tuple[int, str]:
        n = p.name.lower()
        if "ch10" in n or "입력과" in p.name:
            return (0, p.name)
        m = re.search(r"[Ⅴv]?\s*[-.]?\s*0?(\d+)", p.name)
        if m:
            return (1, m.group(1).zfill(2))
        return (2, p.name)

    return sorted(pdfs, key=key)


def _pdf_default_section(name: str) -> str:
    n = name.replace(" ", "")
    if "입력장치" in n or "Ⅴ-01" in name or "V-01" in name:
        return "s1"
    if "출력장치" in n or "Ⅴ-02" in name:
        return "s1"
    if "입출력방식" in n or "Ⅴ-03" in name:
        return "s3"
    if "인터페이스" in n or "Ⅴ-04" in name:
        return "s6"
    if "데이터전송" in n or "Ⅴ-05" in name:
        return "s6"
    return "s1"


def _norm_text(text: str) -> str:
    return re.sub(r"\s+", "", text)


def _section_text_for_scoring(text: str) -> str:
    """슬라이드 하단의 다른 단원(❖) 블록은 섹션 판별에서 제외."""
    head = re.split(r"❖", text, maxsplit=1)[0]
    return head[:500]


def _section_from_text(text: str, default: str) -> str:
    t = _norm_text(_section_text_for_scoring(text)).lower()
    for sec, keys in SECTION_FROM_TEXT:
        if any(k.replace(" ", "") in t for k in keys):
            return sec
    return default


def _is_slide_background(w: int, h: int) -> bool:
    return w >= SLIDE_BG_MIN_W and h >= SLIDE_BG_MIN_H


def _should_skip_page(text: str) -> bool:
    t = _norm_text(text).lower()
    if any(s.replace(" ", "") in t for s in SKIP_PAGE_TEXT):
        if len(t) < 220 or "학습목표" in t[:80]:
            return True
    if re.match(r"^[ⅣIV\d\.입출력장치\s]+$", _norm_text(text)[:40]):
        return True
    return False


def _caption_from_text(text: str, source: str, page: int) -> str:
    raw_lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    for line in raw_lines:
        line = re.sub(r"^\d+/\d+\s*", "", line)
        if len(line) < 4:
            continue
        if "학습목표" in line and len(line) < 30:
            continue
        m = re.search(r"\[(\d+)\]\s*(.+)", line)
        if m:
            return m.group(2).strip()[:90]
        if line.startswith("❖"):
            cap = line.lstrip("❖").strip()
            if len(cap) > 6:
                return cap[:90]
        if line.startswith("▪") and len(line) > 10:
            return line.lstrip("▪").strip()[:90]
    short = source.replace(".pdf", "")
    return f"{short} · p.{page}"


def _pick_best_image(doc, page) -> tuple[bytes, int, int] | None:
    candidates: list[tuple[int, bytes, int, int]] = []
    for img_info in page.get_images(full=True):
        xref = img_info[0]
        try:
            base = doc.extract_image(xref)
        except Exception:
            continue
        if not base or not base.get("image"):
            continue
        w, h = base.get("width", 0), base.get("height", 0)
        if _is_slide_background(w, h):
            continue
        area = w * h
        if area < MIN_CONTENT_AREA:
            continue
        candidates.append((area, base["image"], w, h))
    if not candidates:
        return None
    candidates.sort(key=lambda x: x[0], reverse=True)
    _, data, w, h = candidates[0]
    return data, w, h


def _extract_from_pdf(pdf_path: Path) -> list[dict]:
    try:
        import fitz  # PyMuPDF
    except ImportError:
        print("PyMuPDF 필요: pip install pymupdf")
        sys.exit(1)

    doc = fitz.open(pdf_path)
    default_sec = _pdf_default_section(pdf_path.name)
    is_ch10 = "ch10" in pdf_path.name.lower() or "입력과" in pdf_path.name
    figures: list[dict] = []

    for page_idx in range(len(doc)):
        page = doc[page_idx]
        page_no = page_idx + 1
        if is_ch10 and page_no <= 3:
            continue
        if is_ch10 and page_no >= 38:
            continue
        if not is_ch10 and page_no == 1:
            continue

        text = page.get_text("text")
        if _should_skip_page(text):
            continue

        picked = _pick_best_image(doc, page)
        if not picked:
            continue

        img_data, w, h = picked
        caption = _caption_from_text(text, pdf_path.stem, page_no)
        section = _section_from_text(text, default_sec)
        cap_sec = _section_from_text(caption, section)
        # 캡션·본문 중 더 구체적인(기본값이 아닌) 섹션 우선
        if cap_sec != default_sec:
            section = cap_sec
        elif _section_from_text(text, default_sec) != default_sec:
            section = _section_from_text(text, default_sec)
        digest = hashlib.md5(img_data).hexdigest()

        figures.append({
            "caption": caption,
            "image": img_data,
            "ext": "png",
            "page": page_no,
            "source": pdf_path.name,
            "section": section,
            "area": w * h,
            "hash": digest,
        })

    doc.close()
    return figures


def _import_from_images(image_paths: list[Path]) -> list[dict]:
    figures: list[dict] = []
    for i, path in enumerate(image_paths, start=1):
        num = i
        m = re.search(r"(?:fig[_-]?|그림[_-]?)?(\d+)", path.stem, re.I)
        if m:
            num = int(m.group(1))
        caption = path.stem.replace("_", " ")
        figures.append({
            "num": num,
            "caption": caption,
            "image": path.read_bytes(),
            "ext": "png",
            "page": 0,
            "source": path.name,
            "section": "s1",
            "area": 0,
            "hash": hashlib.md5(path.read_bytes()).hexdigest(),
        })
    return figures


def _dedupe_and_cap(all_figures: list[dict]) -> list[dict]:
    seen_hash: set[str] = set()
    by_section: dict[str, list[dict]] = {}

    for fig in all_figures:
        h = fig.get("hash") or hashlib.md5(fig["image"]).hexdigest()
        if h in seen_hash:
            continue
        seen_hash.add(h)
        sec = fig["section"]
        by_section.setdefault(sec, []).append(fig)

    result: list[dict] = []
    for sec in ("s1", "s2", "s3", "s4", "s5", "s6"):
        items = by_section.get(sec, [])
        items.sort(key=lambda x: x.get("area", 0), reverse=True)
        result.extend(items[:MAX_FIGS_PER_SECTION])

    # 섹션 순, 면적 순으로 번호 부여
    result.sort(key=lambda x: (x["section"], -x.get("area", 0)))
    for i, fig in enumerate(result, start=1):
        fig["num"] = i
    return result


def save_figures(figures: list[dict]) -> list[dict]:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    # 이전 추출물 정리
    for old in OUT_DIR.glob("fig_*.png"):
        old.unlink(missing_ok=True)

    manifest: list[dict] = []
    for fig in figures:
        num = fig["num"]
        fname = f"fig_{num:02d}.png"
        out_path = OUT_DIR / fname
        out_path.write_bytes(fig["image"])
        entry = {
            "id": f"fig_{num:02d}",
            "file": fname,
            "caption": fig["caption"],
            "section": fig["section"],
            "page": fig["page"],
            "source": fig["source"],
        }
        manifest.append(entry)
        print(f"  ✓ {fname} → §{fig['section'][-1]}  {fig['caption'][:55]}")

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

    html = re.sub(
        r'\s*<div class="fig-section"[^>]*>.*?</div>\s*',
        "\n",
        html,
        flags=re.DOTALL,
    )
    # 이전 추출이 남긴 고아 </div> 제거 (block-def 직후)
    html = re.sub(
        r'(</div>\s*)\n(?:</div>\s*\n){1,5}(?=\s*<div class="(?:block-analogy|viz|block-lab|fig-section))',
        r"\1\n        ",
        html,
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
                f'        <div class="fig-section" data-section="{sec}">\n'
                f'          <p class="fig-section-label">📚 교과서·수업 자료 그림</p>\n'
                f'          <div class="fig-gallery">\n{gallery}\n          </div>\n'
                f"        </div>"
            )
        else:
            block = (
                f'        <div class="fig-section" data-section="{sec}">\n'
                f'          <p class="fig-section-label">📚 교과서·수업 자료 그림</p>\n'
                f"          {gallery}\n        </div>"
            )

        pattern = (
            rf'(<section id="{sec}"[^>]*>.*?'
            rf'<div class="block-def">.*?</div>\s*)'
            rf'(?=\s*<div class="(?:block-analogy|viz|block-lab|one-line|checkpoint|block-quiz|fig-section))'
        )
        new_html, n = re.subn(pattern, rf"\1{block}\n        ", html, count=1, flags=re.DOTALL)
        if n:
            html = new_html
        else:
            print(f"  ⚠ §{sec[-1]} 삽입 위치를 찾지 못함")

    # fig-callout 업데이트
    total = len(manifest)
    if total and 'id="figCallout"' in html:
        html = re.sub(
            r'<div class="fig-callout" id="figCallout">.*?</div>',
            (
                f'<div class="fig-callout" id="figCallout">'
                f"📚 <strong>교과서·수업 PDF</strong>에서 핵심 도판 "
                f"<strong>{total}장</strong>을 뽑아 각 섹션에 넣었어요. "
                f"그림을 눌러 크게 보며 교과서와 함께 보세요."
                f"</div>"
            ),
            html,
            count=1,
            flags=re.DOTALL,
        )

    HTML_PATH.write_text(html, encoding="utf-8")
    print(f"\n✅ {HTML_PATH.name} 에 교과 그림 {total}개 반영 (섹션별 최대 {MAX_FIGS_PER_SECTION}장)")


def _list_images() -> list[Path]:
    images: list[Path] = []
    for d in _find_source_dirs():
        for p in sorted(d.iterdir()):
            if p.suffix.lower() in IMAGE_EXTS:
                images.append(p)
    return images


def main() -> None:
    dirs = _find_source_dirs()
    if not dirs:
        print("❌ 컴구_5단원 폴더를 찾을 수 없습니다.")
        sys.exit(1)

    pdfs = _list_pdfs()
    images = _list_images()
    print("📂 소스:", ", ".join(str(d.relative_to(REPO_ROOT)) for d in dirs))
    print(f"   PDF {len(pdfs)}개, 이미지 {len(images)}개")

    if not pdfs and not images:
        print("\n❌ PDF/이미지 파일이 없습니다.")
        sys.exit(1)

    all_figures: list[dict] = []
    if pdfs:
        print("\n📄 PDF 처리")
        for pdf in pdfs:
            print(f"  · {pdf.name}")
            figs = _extract_from_pdf(pdf)
            print(f"    → 후보 {len(figs)}개")
            all_figures.extend(figs)
    if images:
        all_figures.extend(_import_from_images(images))

    if not all_figures:
        print("\n❌ 추출된 그림이 없습니다.")
        sys.exit(1)

    print(f"\n🔍 중복 제거·섹션별 상위 {MAX_FIGS_PER_SECTION}장 선별...")
    all_figures = _dedupe_and_cap(all_figures)
    print(f"   최종 {len(all_figures)}장")

    print("\n💾 저장 중...")
    manifest = save_figures(all_figures)
    inject_figures_into_html(manifest)
    print(f"\n🎉 완료! manifest: {MANIFEST_PATH}")


if __name__ == "__main__":
    main()
