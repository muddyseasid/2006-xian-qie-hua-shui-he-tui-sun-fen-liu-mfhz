from collections import defaultdict
from itertools import chain
from math import ceil

from ..settings import SPEC


def order(rows):
    return sorted((row for row in rows if row.eligible), key=lambda row: (-row.score, row.ticket))


def group(rows, attr):
    grouped = defaultdict(list)
    for row in rows:
        grouped[getattr(row, attr)].append(row)
    return grouped


def allocate(rows, cap, partial=False):
    selected = {}
    for row in rows:
        units = min(row.requested, cap) if partial else row.requested
        if 0 < units <= cap:
            selected[row.ticket] = units
            cap -= units
    return selected


def atomic_sets(sets, cap, overhead=0):
    selected = {}
    for members in sets:
        cost = sum(row.requested for row in members) + overhead
        if members and cost <= cap and all(row.eligible for row in members):
            selected.update((row.ticket, row.requested) for row in members)
            cap -= cost
    return selected


def distinct_first(rows, key):
    groups = group(rows, key)
    return list(chain.from_iterable(sorted((members[i] for members in groups.values() if len(members) > i),
                                           key=lambda row: (-row.score, row.ticket))
                                    for i in range(max(map(len, groups.values()), default=0))))


def reserve_last_seat(priority, cap, served=frozenset()):
    """满额时把最后一席留给尚未入席的产地，避免同一产地占满全部水合位。

    ``served`` 是在进入本函数前已经拿到席位的产地。仅当剩余额度恰好为 1、
    队头候选来自已入席产地、且仍有其他产地的候选在排队时，用排队里得分最高
    的其他产地候选换席；找不到则保持原顺序。
    """
    if not SPEC.get('reserve_last_seat') or cap != 1 or not priority:
        return list(priority)
    served = set(served)
    ordered = list(priority)
    for index, row in enumerate(ordered):
        if row.zone in served and row.requested == 1:
            backup = next((other for other in ordered[index + 1:]
                           if other.zone not in served and other.requested == 1), None)
            if backup is not None:
                ordered.remove(backup)
                ordered.insert(index, backup)
                return ordered
        served.add(row.zone)
    return ordered


def greedy_with_reserve(priority, cap):
    """逐席分配，最后一席优先保留给尚未入席的产地。"""
    selected = {}
    served = set()
    remaining = list(priority)
    while remaining and cap:
        if cap == 1 and SPEC.get('reserve_last_seat'):
            remaining = reserve_last_seat(remaining, 1, served)
        row = remaining.pop(0)
        if row.requested > cap:
            continue
        selected[row.ticket] = row.requested
        cap -= row.requested
        served.add(row.zone)
    return selected


def choose(rows, cap):
    ranked = order(rows)
    channels = group(ranked, 'route')
    priority = distinct_first(ranked, 'zone')
    if len(channels) > 1:
        first = [items[0] for items in channels.values()]
        priority = first + [row for row in priority if row not in first]
    return greedy_with_reserve(priority, cap)
