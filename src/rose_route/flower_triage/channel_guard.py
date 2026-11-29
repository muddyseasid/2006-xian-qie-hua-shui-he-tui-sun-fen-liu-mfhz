"""渠道翻转联动守护。

单项扰动只能一次改动一个测点；箱温与离水时长共同决定派生量“箱温离水积”，
联合扰动才可能跨越渠道阈值。这里按测量误差带枚举两个测点的角点组合，
对比单项试算与联合试算的处置决策，标出只有联合试算才能看到的渠道翻转。
训练与推理共用同一套 ``project`` 派生投影，保证联动特征一致。
"""
from dataclasses import replace
from itertools import product

from ..settings import SPEC
from ..hydration_signals.service import project
from ..flower_triage.business import evaluate


def tolerance_bands():
    """返回 (特征下标, 标签, 误差带)，只覆盖声明了测量误差的测点。"""
    return tuple((SPEC['features'].index(label), label, band)
                 for label, band in SPEC['tolerance'].items())


def _clamp(index, value):
    low, high = SPEC['ranges'][index]
    return min(high, max(low, value))


def _signals(row):
    # 与 flower_triage.service.wanted 使用同一归一化口径。
    return tuple((value - low) / (high - low)
                 for value, (low, high) in zip(row.readings, SPEC['ranges']))


def decision(model, row, limit, slack=0.0):
    """完整重算单项处置：模型预测与业务渠道都基于当前读数重新投影。"""
    prediction = model.raw(row)
    _, requested, route, held = evaluate(row, _signals(row), prediction, limit, slack or 0)
    return {'route': route, 'requested': int(requested),
            'prediction': round(prediction, 6),
            'vector': tuple(round(v, 5) for v in project(row))}


def perturb(row, moves):
    """按 {特征下标: 偏移量} 生成夹到量程内的新记录，其余测点保持不变。"""
    readings = list(row.readings)
    for index, delta in moves.items():
        readings[index] = _clamp(index, readings[index] + delta)
    return replace(row, readings=tuple(readings))


def channel_guard(model, row, limit, slack=0.0):
    """枚举误差带角点并对比单项/联合试算的渠道翻转。

    返回基准决策、单项试算结果、联合角点结果，以及单项试算漏掉的翻转。
    """
    bands = tolerance_bands()
    base = decision(model, row, limit, slack)
    single = []
    single_keys = {(base['route'], base['requested'])}
    for index, label, band in bands:
        for direction, delta in (('下限', -band), ('上限', band)):
            trial = perturb(row, {index: delta})
            outcome = decision(model, trial, limit, slack)
            single.append({'feature': label, 'corner': direction, **outcome})
            single_keys.add((outcome['route'], outcome['requested']))

    joint = []
    missed = []
    corners = product((-1, 1), repeat=len(bands))
    for signs in corners:
        moves = {index: sign * band for sign, (index, _label, band) in zip(signs, bands)}
        trial = perturb(row, moves)
        outcome = decision(model, trial, limit, slack)
        corner = ''.join('低' if sign < 0 else '高' for sign in signs)
        entry = {'corner': corner, 'moves': {label: round(sign * band, 5)
                                              for sign, (_i, label, _b) in zip(signs, bands)},
                 **outcome}
        joint.append(entry)
        key = (outcome['route'], outcome['requested'])
        if key != (base['route'], base['requested']) and key not in single_keys:
            missed.append(entry)
    return {'tolerance': {label: band for _i, label, band in bands},
            'baseline': base, 'single_probe': single, 'joint_corners': joint,
            'missed_flips': missed}
