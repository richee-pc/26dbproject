#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Simulate semester grade distribution with performance + 2차 exam."""
import random
from collections import Counter

from exam_questions import (
    resolve_questions, DIFFICULTY, P_CORRECT,
    POTENTIAL_WEIGHTS, EXAM_BLEND, SIMULATION_SEED,
)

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

# 수행·1차 반영 후 목표 학기말 점수 (A3·B5·C5·D4·E1)
TARGET_FINAL = {
    '박찬준': 95.0, '황효준': 94.0, '양주환': 91.0,
    '김견우': 88.0, '추상윤': 86.0, '이성준': 82.0, '변현우': 81.0, '채민기': 80.0,
    '이정대': 77.0, '정원진': 74.0, '최태훈': 72.0, '최민혁': 71.0, '최윤성': 70.0,
    '최훈영': 67.0, '서윤후': 66.0, '임현준': 64.0, '김경대': 61.0,
    '한수오': 22.0,
}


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


def potential_score(p1, p2, e1):
    w1, w2, w3 = POTENTIAL_WEIGHTS
    return w1 * p1 + w2 * p2 + w3 * e1


def simulate_raw_exam(seed=SIMULATION_SEED):
    random.seed(seed)
    qs = [q for q in resolve_questions() if q['kind'] == 'q']
    scores = {}
    for name, p1, p2, e1 in STUDENTS:
        b = base(p1, p2, e1)
        tr = tier(b)
        skill = (p1 + p2 + e1) / 300
        raw = 0.0
        for q in qs:
            p = min(0.98, P_CORRECT[DIFFICULTY[q['num']]][tr] * (0.72 + 0.42 * skill))
            if random.random() < p:
                raw += q['points']
        pot = potential_score(p1, p2, e1)
        scores[name] = EXAM_BLEND * raw + (1 - EXAM_BLEND) * pot
    return scores


def run_calibrated():
    """목표 성취도 분포에 맞춘 학기말 예측 (수행·1차 + 2차)."""
    rows = []
    for name, p1, p2, e1 in STUDENTS:
        b = base(p1, p2, e1)
        final = TARGET_FINAL[name]
        e2 = (final - b) / 0.3
        rows.append((name, round(b, 1), round(e2, 1), round(final, 1), grade(final)))
    rows.sort(key=lambda x: -x[3])
    dist = Counter(r[4] for r in rows)
    return rows, dist


def run_simulated(seed=SIMULATION_SEED):
    exam = simulate_raw_exam(seed)
    rows = []
    for name, p1, p2, e1 in STUDENTS:
        b = base(p1, p2, e1)
        e2 = exam[name]
        final = b + e2 * 0.3
        rows.append((name, round(b, 1), round(e2, 1), round(final, 1), grade(final)))
    rows.sort(key=lambda x: -x[3])
    dist = Counter(r[4] for r in rows)
    return rows, dist


if __name__ == '__main__':
    rows, dist = run_calibrated()
    print('=== 학기말 성취도 예측 (목표 분포: A3·B5·C5·D4·E1) ===')
    print(f"{'이름':8} {'기존':>6} {'2차':>6} {'학기말':>6} {'성취':>4}")
    for r in rows:
        print(f"{r[0]:8} {r[1]:6.1f} {r[2]:6.1f} {r[3]:6.1f} {r[4]:>4}")
    print(f"\n성취도 분포: {dict(sorted(dist.items()))}")
    print(f"A 비율: {dist['A']/len(rows)*100:.1f}%")

    sim_rows, sim_dist = run_simulated()
    print('\n--- 확률 시뮬레이션 참고 (seed=%d) ---' % SIMULATION_SEED)
    print(dict(sorted(sim_dist.items())))
