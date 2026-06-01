/**
 * 학생 제출 · 팀 공유 조회 웹앱 (Google Apps Script)
 *
 * 배포: 웹 앱 → 실행: 나 → 액세스: 모든 사용자(익명 포함)
 * HTML의 GOOGLE_SUBMIT_URL 과 동일한 /exec URL 을 사용하세요.
 *
 * 기능
 * - POST payload: 시트 「제출_통합」 + Drive JSON 저장
 * - GET ?action=listTeam&teamName=...&pageType=dbproject_helpdesk
 *   → 팀명이 같은 제출·팀공유 기록을 iframe postMessage 로 반환
 */

var SHEET_NAME = '제출_통합';
var DRIVE_FOLDER_NAME = '학생제출_JSON';

function doGet(e) {
  e = e || { parameter: {} };
  var action = String(e.parameter.action || '').trim();

  if (action === 'listTeam') {
    var entries = listTeamSubmissions_(e.parameter);
    return htmlPostMessage_({
      type: 'googleTeamList',
      ok: true,
      entries: entries,
      teamName: e.parameter.teamName || '',
      pageType: e.parameter.pageType || 'dbproject_helpdesk'
    });
  }

  return jsonOutput_({
    ok: true,
    message: '제출 API 정상. POST 시 「제출_통합」 시트 + Drive JSON 저장. GET ?action=listTeam&teamName=팀이름'
  });
}

function doPost(e) {
  try {
    var payload = parsePayload_(e);
    var result = saveSubmission_(payload);
    return htmlPostMessage_({
      type: 'googleSubmit',
      submitOk: true,
      id: result.id,
      fileUrl: result.fileUrl
    });
  } catch (err) {
    return htmlPostMessage_({
      type: 'googleSubmit',
      submitOk: false,
      error: String(err.message || err)
    });
  }
}

/** @param {Object} params */
function listTeamSubmissions_(params) {
  var teamName = String(params.teamName || '').trim();
  var pageType = String(params.pageType || 'dbproject_helpdesk').trim();
  if (!teamName) return [];

  var teamKey = normalizeTeamKey_(teamName);
  var entries = [];
  var seen = {};

  var folder = getOrCreateDriveFolder_();
  var files = folder.getFiles();
  while (files.hasNext()) {
    var file = files.next();
    if (file.getMimeType() !== 'application/json') continue;
    try {
      var data = JSON.parse(file.getBlob().getDataAsString('utf-8'));
      if (String(data.pageType || '') !== pageType) continue;
      if (normalizeTeamKey_(data.teamName) !== teamKey) continue;
      var entry = payloadToTeamEntry_(data, file.getId());
      var dedupeKey = entry.id;
      if (seen[dedupeKey]) continue;
      seen[dedupeKey] = true;
      entries.push(entry);
    } catch (ignore) {}
  }

  entries.sort(function (a, b) {
    return String(b.createdAt).localeCompare(String(a.createdAt));
  });
  return entries;
}

/** @param {Object} data @param {string} fileId */
function payloadToTeamEntry_(data, fileId) {
  var session = String(data.shareSession || data.session || '').trim();
  var category = String(data.shareCategory || data.category || '').trim();
  var member = String(data.memberName || data.studentName || '').trim();
  var title = String(data.shareTitle || data.topicTitle || '팀 작업').trim();
  var body = String(data.shareBody || data.shareSummary || '').trim();
  var submitMode = String(data.submitMode || '').trim();

  if (!body) {
    body = buildShareBodyFromPayload_(data);
  }
  if (!session) {
    session = submitMode === 'team_share' ? '1' : '0';
  }
  if (!category) {
    category = submitMode === 'team_share' ? '팀 공유' : '선생님 제출';
  }
  if (!member) {
    member = submitMode === 'team_share' ? '팀원' : '제출';
  }
  if (session === '0') {
    session = '·';
  }

  return {
    id: 'cloud_' + (fileId || data.submittedAt || Date.now()),
    teamKey: normalizeTeamKey_(data.teamName),
    teamName: data.teamName || '',
    memberName: member,
    session: session,
    category: category,
    title: title,
    body: body,
    snapshot: {
      topicTitle: data.topicTitle || '',
      problemDesc: data.problemDesc || '',
      dataDesc: data.dataDesc || '',
      dsList: data.dsList || [],
      aiResponse: trunc_(data.aiResponse, 8000),
      scenarioSummary: (data.scenarioData && data.scenarioData.summary) || '',
      simStepCount: (data.simStepsData && data.simStepsData.length) || 0,
      slideCount: (data.presentationSlides && data.presentationSlides.length) || 0
    },
    createdAt: data.submittedAt || new Date().toISOString(),
    source: 'cloud',
    driveFileId: fileId || ''
  };
}

/** @param {Object} data */
function buildShareBodyFromPayload_(data) {
  var lines = [];
  if (data.topicTitle) lines.push('【주제】 ' + data.topicTitle);
  if (data.problemDesc) lines.push('【문제】 ' + data.problemDesc);
  if (data.dataDesc) lines.push('【데이터】 ' + data.dataDesc);
  if (data.dsList && data.dsList.length) lines.push('【자료구조】 ' + data.dsList.join(', '));
  if (data.scenarioData && data.scenarioData.summary) {
    lines.push('【가상 상황】 ' + data.scenarioData.summary);
  }
  if (data.simStepsData && data.simStepsData.length) {
    lines.push('【시뮬레이션】 ' + data.simStepsData.length + '단계');
  }
  if (data.presentationSlides && data.presentationSlides.length) {
    lines.push('【발표 초안】 ' + data.presentationSlides.length + '장');
  }
  if (data.aiResponse) {
    lines.push('');
    lines.push('--- AI / 제출 내용 요약 ---');
    lines.push(trunc_(data.aiResponse, 6000));
  }
  return lines.join('\n');
}

/** @param {Object} payload */
function saveSubmission_(payload) {
  payload = payload || {};
  var submittedAt = payload.submittedAt || new Date().toISOString();
  payload.submittedAt = submittedAt;

  var folder = getOrCreateDriveFolder_();
  var safeTeam = String(payload.teamName || '팀').replace(/[\\/:*?"<>|]/g, '_').slice(0, 40);
  var safeMember = String(payload.memberName || '제출').replace(/[\\/:*?"<>|]/g, '_').slice(0, 20);
  var fname = submittedAt.replace(/[:.]/g, '-') + '_' + safeTeam + '_' + safeMember + '.json';
  var file = folder.createFile(fname, JSON.stringify(payload), 'application/json');

  var sheet = getOrCreateSheet_();
  var summary = trunc_(payload.shareBody || buildShareBodyFromPayload_(payload), 500);
  sheet.appendRow([
    submittedAt,
    payload.pageType || '',
    payload.teamName || '',
    payload.topicTitle || '',
    payload.memberName || '',
    payload.shareSession || payload.session || '',
    payload.shareCategory || '',
    payload.shareTitle || payload.topicTitle || '',
    summary,
    file.getId(),
    file.getUrl()
  ]);

  return { id: file.getId(), fileUrl: file.getUrl() };
}

function getOrCreateSheet_() {
  var ss = SpreadsheetApp.getActiveSpreadsheet();
  if (!ss) {
    throw new Error('스프레드시트에 바인딩된 Apps Script 가 아닙니다. 시트를 연결해 주세요.');
  }
  var sheet = ss.getSheetByName(SHEET_NAME);
  if (!sheet) {
    sheet = ss.insertSheet(SHEET_NAME);
    sheet.appendRow([
      '제출시각', 'pageType', '팀이름', '주제', '이름', '차시', '유형', '제목', '요약', 'json파일ID', 'jsonURL'
    ]);
  }
  return sheet;
}

function getOrCreateDriveFolder_() {
  var folders = DriveApp.getFoldersByName(DRIVE_FOLDER_NAME);
  if (folders.hasNext()) return folders.next();
  return DriveApp.createFolder(DRIVE_FOLDER_NAME);
}

/** @param {Object} e */
function parsePayload_(e) {
  var raw = '';
  if (e.parameter && e.parameter.payload) raw = e.parameter.payload;
  else if (e.postData && e.postData.contents) raw = e.postData.contents;
  if (!raw) throw new Error('payload 가 비어 있습니다.');
  return JSON.parse(raw);
}

/** @param {string} name */
function normalizeTeamKey_(name) {
  return String(name || '').trim().toLowerCase().replace(/\s+/g, ' ');
}

/** @param {string} s @param {number} n */
function trunc_(s, n) {
  s = String(s || '');
  if (s.length <= n) return s;
  return s.slice(0, n) + '\n…(생략)';
}

/** @param {Object} obj */
function jsonOutput_(obj) {
  return ContentService.createTextOutput(JSON.stringify(obj))
    .setMimeType(ContentService.MimeType.JSON);
}

/** iframe → parent postMessage */
/** @param {Object} msg */
function htmlPostMessage_(msg) {
  var json = JSON.stringify(msg);
  var html = '<!DOCTYPE html><html><head><meta charset="UTF-8"></head><body><script>'
    + 'try{parent.postMessage(' + json + ',"*");}catch(e){}'
    + 'try{top.postMessage(' + json + ',"*");}catch(e){}'
    + '<\/script></body></html>';
  return HtmlService.createHtmlOutput(html).setXFrameOptionsMode(HtmlService.XFrameOptionsMode.ALLOWALL);
}
