# 컴구 5단원 PDF 자료

이 폴더에 **5단원 입출력 장치** 교과서 PDF 파일을 넣어 주세요.

## 사용 방법

1. PDF 파일을 이 폴더에 업로드 (예: `5단원_입출력장치.pdf`)
2. 아래 명령 실행:

```bash
python3 daniijob/scripts/extract_cs5_figures.py
```

3. `daniijob/assets/images/cs5/` 에 그림이 저장되고, `cs_5.html` 웹페이지에 자동 반영됩니다.

## GitHub에 올리는 방법

```bash
git add daniijob/컴구_5단원/
git commit -m "Add unit 5 textbook PDFs"
git push origin main
```

Cloud Agent에게 "PDF 올렸어, 그림 추출해줘"라고 요청하셔도 됩니다.
