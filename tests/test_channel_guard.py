from dataclasses import replace

import pytest

from rose_route.settings import SPEC
from rose_route.hydration_signals.service import project
from rose_route.flower_triage.channel_guard import (
    channel_guard, decision, perturb, tolerance_bands,
)
from rose_route.flower_triage.business import evaluate


def test_tolerance_covers_temperature_and_water_hours():
    bands = tolerance_bands()
    assert [label for _i, label, _band in bands] == ['箱温', '离水小时']
    assert all(band > 0 for _i, _label, band in bands)


def test_guard_reuses_the_training_projection(bench):
    # 训练与推理的联动特征必须一致：守护角点与训练共用 project 派生投影
    row = bench.split.pending[0]
    guard = channel_guard(bench.model, row, SPEC['limit'])
    assert tuple(round(v, 5) for v in project(row)) == guard['baseline']['vector']
    for entry in guard['joint_corners']:
        moved = perturb(row, {SPEC['features'].index(name): delta
                              for name, delta in entry['moves'].items()})
        assert tuple(round(v, 5) for v in project(moved)) == entry['vector']


def test_guard_enumerates_single_and_joint_corners(bench):
    row = bench.split.pending[0]
    guard = channel_guard(bench.model, row, SPEC['limit'])
    assert len(guard['single_probe']) == 4  # 两个测点 × 上下限
    assert len(guard['joint_corners']) == 4  # 2×2 联合角点
    corners = {entry['corner'] for entry in guard['joint_corners']}
    assert corners == {'低低', '低高', '高低', '高高'}
    assert guard['missed_flips'] == []  # 演练样本里没有漏掉的翻转


def test_joint_flip_missed_by_single_probe_is_flagged(bench):
    # 构造压在“拆箱预冷并水合”阈值上的记录：单项扰动都不过阈，联合高高角点过阈
    row = replace(bench.split.pending[0], ticket='SYN-GUARD',
                  readings=(18.88, 21.3, 5.0, 14.0), zone='昆明批')
    guard = channel_guard(bench.model, row, SPEC['limit'])
    single_routes = {(entry['route'], entry['requested']) for entry in guard['single_probe']}
    assert all(route == '水合观察' for route, _ in single_routes)
    missed = guard['missed_flips']
    assert len(missed) == 1 and missed[0]['corner'] == '高高'
    assert missed[0]['route'] == '拆箱预冷并水合' and missed[0]['requested'] == 2
    # 漏掉的翻转确实不出现在单项试算里
    assert ('拆箱预冷并水合', 2) not in single_routes


def test_decision_recomputes_prediction_and_route_together(bench):
    row = bench.split.pending[0]
    baseline = decision(bench.model, row, SPEC['limit'])
    moved = perturb(row, {0: 0.5})
    outcome = decision(bench.model, moved, SPEC['limit'])
    # 预测与渠道都随新读数重算，不读取旧特征快照
    assert outcome['vector'] != baseline['vector'] or outcome['prediction'] != baseline['prediction']
    signals = tuple((v - lo) / (hi - lo) for v, (lo, hi) in zip(moved.readings, SPEC['ranges']))
    _, requested, route, _ = evaluate(moved, signals, outcome['prediction'], SPEC['limit'], 0)
    assert (route, requested) == (outcome['route'], outcome['requested'])


def test_tolerance_clamps_to_instrument_range(bench):
    row = replace(bench.split.pending[0], readings=(0.2, 0.2, 5.0, 10.0))
    moved = perturb(row, {0: -0.5, 1: -0.5})
    assert moved.readings[0] >= SPEC['ranges'][0][0]
    assert moved.readings[1] >= SPEC['ranges'][1][0]
