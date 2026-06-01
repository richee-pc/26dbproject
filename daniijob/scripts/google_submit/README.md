# Google 제출 · 팀 공유 Apps Script

`dbproject.html` / `cs_4.html` / `cs_5.html` 의 **선생님께 제출** 과 **팀 공유 보드(팀명 조회)** 에 사용합니다.

## 선생님 설정 (1회)

1. Google 스프레드시트를 연 프로젝트에서 **확장 프로그램 → Apps Script** 를 엽니다.
2. `Code.gs` 내용을 이 폴더의 [`Code.gs`](./Code.gs) 로 **교체·병합**합니다. (기존 `doPost` 가 있다면 `saveSubmission_` 호출 부분만 맞춰 주세요.)
3. **배포 → 새 배포 → 웹 앱**
   - 실행: **나**
   - 액세스: **모든 사용자**(익명 포함)
4. 나온 `/exec` URL 을 HTML 의 `GOOGLE_SUBMIT_URL` 및 Streamlit `google_submit_url` 에 넣습니다.

## 팀 공유 API

웹앱 URL 예시:

```text
GET .../exec?action=listTeam&teamName=3-1%20A팀&pageType=dbproject_helpdesk
```

- `teamName`: 시뮬레이션 랩과 **완전히 동일**한 팀 이름
- `pageType`: `dbproject_helpdesk` (자료구조 프로젝트)

응답은 숨은 iframe 이 `postMessage` 로 `{ type: 'googleTeamList', ok: true, entries: [...] }` 를 부모 페이지에 전달합니다.

## Drive 저장

- 폴더: `학생제출_JSON`
- 파일: JSON 전체 (제출·팀 공유 payload)
- 시트 `제출_통합`: 요약 행 + 파일 링크

학생이 **팀에 올리기** 또는 **선생님께 제출하기** 를 하면 같은 팀 이름으로 Drive 에 쌓이고, 다른 노트북에서 **팀 목록 새로고침** 으로 볼 수 있습니다.
