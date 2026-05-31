# 컴구 5단원 PDF 자료

이 폴더에 **5단원 입출력 장치** 교과서 **PDF 파일**을 넣어 주세요.

> ⚠️ **폴더만 만들면 안 됩니다!** PDF 파일까지 Commit 되어야 합니다.  
> 현재 GitHub에 README만 있고 PDF가 없으면 그림 추출이 불가합니다.

## GitHub 업로드 방법 (권장)

1. 브라우저에서 열기:  
   https://github.com/richee-pc/26dbproject/tree/main/daniijob/컴구_5단원

2. **Add file → Upload files** 클릭

3. 5단원 PDF 파일을 드래그 (여러 개 가능)

4. 하단 **Commit changes** 클릭 (반드시!)

5. Cursor Agent 또는 로컬에서 추출 실행:

```bash
python3 daniijob/scripts/extract_cs5_figures.py
```

## 지원 형식

| 형식 | 설명 |
|------|------|
| `.pdf` | 교과서 PDF → 〈그림 Ⅴ-X〉 자동 추출 |
| `.png`, `.jpg` | 이미지 직접 업로드도 가능 (`fig_01.png` 등) |

## 결과

- `daniijob/assets/images/cs5/fig_XX.png`
- `daniijob/assets/cs_5.html` 각 섹션에 교과서 그림 삽입
