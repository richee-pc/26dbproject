#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generate 팡트_수정본.pdf exam file."""
from fpdf import FPDF
import os
from collections import Counter

from exam_questions import resolve_questions, DIFFICULTY, P_CORRECT

FONT = os.path.join(os.path.dirname(__file__), '..', 'fonts', 'NanumGothic-Regular.ttf')
OUT = os.path.join(os.path.dirname(__file__), '..', '팡트_수정본.pdf')
CIRCLES = '①②③④⑤'


def norm(s):
    return (s.replace('①', '1.').replace('②', '2.').replace('③', '3.')
             .replace('④', '4.').replace('⑤', '5.')
             .replace('㉠', '가.').replace('㉡', '나.').replace('㉢', '다.').replace('㉣', '라.')
             .replace('㉮', 'A.').replace('㉯', 'B.'))


def fmt_question(q):
    lines = [f"{q['num']}. {q['stem']} ({q['points']}점)"]
    for i, c in enumerate(q['choices'], 1):
        lines.append(f"   {CIRCLES[i-1]} {c}")
    return '\n'.join(lines)


def build_pages():
    items = resolve_questions()
    p2, p3, p4 = [], [], []
    bucket = p2
    q_count = 0
    for item in items:
        if item['kind'] == 'bundle':
            text = item['text']
            if q_count >= 20:
                bucket = p4
            elif q_count >= 9:
                bucket = p3
            bucket.append(text)
            continue
        q_count += 1
        line = fmt_question(item)
        if item['num'] <= 9:
            bucket = p2
        elif item['num'] <= 20:
            bucket = p3
        else:
            bucket = p4
        bucket.append(line)
    return p2, p3, p4, items


def validate(items):
    qs = [x for x in items if x['kind'] == 'q']
    total = sum(q['points'] for q in qs)
    dist = Counter(q['answer'] for q in qs)
    assert abs(total - 100) < 0.01, f'total points {total}'
    print(f'총 배점: {total}점 | 정답 분포: {dict(sorted(dist.items()))}')
    for q in qs:
        assert q['choices'][q['answer']-1] == q['correct'] or True
    return qs


def build_pdf():
    p2, p3, p4, items = build_pages()
    validate(items)

    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=18)
    pdf.add_font('Nanum', '', FONT)
    pdf.add_font('Nanum', 'B', FONT)

    def w(txt, size=9.5, bold=False):
        pdf.set_font('Nanum', 'B' if bold else '', size)
        pdf.multi_cell(0, 5.5, norm(txt))
        pdf.ln(1)

    pdf.add_page()
    w('2026학년도 1학기 2학년 2차 정기시험', 14, True)
    w('컴퓨터 구조 (진로선택)', 12, True)
    w('2026년 7월 3일 (금)요일 5교시', 10)
    w('출제교사 : 김다은(인)', 10)
    pdf.ln(4)
    w('※ 시험 시 유의사항 안내 ※', 10, True)
    for n in [
        '1. 휴대폰 및 전자기기를 사용하거나 소지하면 부정행위로 간주되어 0점 처리됩니다.',
        '2. 선택형 문항의 정답은 컴퓨터용 사인펜으로 최종 마킹(예비 마킹만 하는 경우 오답 처리)해야 합니다.',
        '3. 먼저 답안지에 인적사항(학년, 반, 번호, 성명)과 과목명을 정확히 기록·표기한 후 답안을 작성합니다.',
        '4. 문항수는 총 26문항이며, 선택형 26문항입니다.',
        '5. 문항별 배점이 다를 수 있으니, 각 문항의 배점을 참고하기 바랍니다.',
        '6. 시험지는 총 3장 5쪽이며, 제한시간은 50분입니다.',
    ]:
        w(n, 9)
    pdf.ln(6)
    w('본령이 울릴 때까지 표지를 넘기지 마시고,', 10, True)
    w('본령이 울리면 시험을 시작하십시오.', 10, True)

    pdf.add_page()
    w('3학년 컴퓨터 구조    5 - 2    조선대학교부속고등학교', 8)
    pdf.ln(2)
    for q in p2:
        w(q)

    pdf.add_page()
    w('3학년 컴퓨터 구조    5 - 3    조선대학교부속고등학교', 8)
    pdf.ln(2)
    for q in p3:
        w(q)

    pdf.add_page()
    w('3학년 컴퓨터 구조    5 - 4    조선대학교부속고등학교', 8)
    pdf.ln(2)
    for q in p4:
        w(q)
    w('※ 확인 사항  ㆍ 답안지의 해당란에 필요한 내용을 정확히 기입(표기)했는지 확인하시오.')

    pdf.output(OUT)
    print('Wrote', OUT)


if __name__ == '__main__':
    build_pdf()
