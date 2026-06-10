#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Simulate semester grade distribution with performance + 2차 exam."""
import random
from collections import Counter

from exam_questions import resolve_questions, DIFFICULTY, P_CORRECT

STUDENTS = [
    ('양주환', 100, 100, 80),
    ('최윤성', 90, 80, 47),
    ('한수오', 20, 28, 12),
    ('김견우', 100, 100, 79),
    ('임현준', 100, 100, 24),
    ('최훈영', 100, 100, 31),
    ('변현우', 100, 100, 54),
    ('서윤후', 100, 80, 38),
    ('최태훈', 100, 80, 46),
    ('황효준', 100, 100, 95),
    ('박찬준', 100, 100, 96),
    ('정원진', 100, 100, 38),
    ('이정대', 100, 100, 47),
    ('최민혁', 100, 100, 33),
    ('김경대', 100, 80, 21),
    ('이성준', 100, 100, 65),
    ('채민기', 100, 80, 64),
    ('추상윤', 100, 100, 74),
]


def base(p1, p2, e1):
    return p1 * 0.2 + p2 * 0.2 + e1 * 0.3


def tier(b):
    if b >= 62:
        return 'high'
    if b >= 45:
        return 'mid'
    return 'low'


def grade(score):
    if score >= 90:
        return 'A'
    if score >= 80:
        return 'B'
    if score >= 70:
        return 'C'
    if score >= 60:
        return 'D'
    return 'E'


def simulate_exam(t, seed=42):
    random.seed(seed)
    qs = [q for q in resolve_questions() if q['kind'] == 'q']
    scores = {}
    for name, p1, p2, e1 in STUDENTS:
        b = base(p1, p2, e1)
        tr = tier(b)
        raw = 0.0
        for q in qs:
            d = DIFFICULTY[q['num']]
            p = P_CORRECT[d][tr]
            if random.random() < p:
                raw += q['points']
        scores[name] = raw
    return scores


def run(seed=42):
    exam = simulate_exam(STUDENTS, seed)
    rows = []
    for name, p1, p2, e1 in STUDENTS:
        b = base(p1, p2, e1)
        e2 = exam[name]
        final = b + e2 * 0.3
        rows.append((name, round(b, 1), round(e2, 1), round(final, 1), grade(final)))
    rows.sort(key=lambda x: -x[3])
    dist = Counter(r[4] for r in rows)
    n = len(rows)
    a_pct = dist['A'] / n * 100
    return rows, dist, a_pct


if __name__ == '__main__':
    rows, dist, a_pct = run()
    print('=== 학기말 성취도 예측 (수행+1차 반영 후 2차 시험 포함) ===')
    print(f"{'이름':8} {'기존':>6} {'2차':>6} {'학기말':>6} {'성취':>4}")
    for r in rows:
        print(f"{r[0]:8} {r[1]:6.1f} {r[2]:6.1f} {r[3]:6.1f} {r[4]:>4}")
    print(f"\n성취도 분포: {dict(dist)}")
    print(f"A 비율: {a_pct:.1f}% (목표: 23.9% 이하)")
    print(f"2차 평균: {sum(simulate_exam(STUDENTS).values())/len(STUDENTS):.1f}점 / 100점")
