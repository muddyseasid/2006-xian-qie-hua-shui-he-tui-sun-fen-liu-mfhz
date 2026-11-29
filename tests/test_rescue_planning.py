from dataclasses import replace

import pytest

from rose_route.settings import SPEC
from rose_route.flower_triage.allocation import choose, reserve_last_seat
from rose_route.flower_triage.service import Candidate, wanted
from rose_route.reject_tree.service import predict


def candidate(ticket, zone, score, units=1, route='水合观察', group='g'):
    return Candidate(ticket, group, zone, .5, (0, 0, 0, 0), score, units, route, None, None)


def test_last_seat_is_reserved_for_another_zone():
    # 最后一席时队头属于已入席产地，须换给尚未入席产地里得分最高者
    priority = [candidate('a2', '昆明批', 8), candidate('b1', '临沂批', 7),
                candidate('c1', '斗南批', 6)]
    swapped = reserve_last_seat(priority, 1, served={'昆明批'})
    assert [row.ticket for row in swapped][0] == 'b1'


def test_last_seat_keeps_order_when_no_other_zone_waits():
    only_zone = [candidate('a2', '昆明批', 8), candidate('a3', '昆明批', 7)]
    assert [row.ticket for row in reserve_last_seat(only_zone, 1, {'昆明批'})] == ['a2', 'a3']


def test_multi_unit_candidate_is_not_swapped_into_last_seat():
    priority = [candidate('a2', '昆明批', 8, units=2), candidate('b1', '临沂批', 7)]
    assert priority[0].ticket == 'a2'
    assert reserve_last_seat(priority, 1, {'昆明批'})[0].ticket == 'a2'


def test_reserve_rule_does_not_trigger_above_one_seat():
    priority = [candidate('a2', '昆明批', 8), candidate('b1', '临沂批', 7)]
    assert reserve_last_seat(priority, 2, {'昆明批'}) == priority


def test_choose_rotates_zones_and_never_overdraws():
    rows = [candidate('a1', '昆明批', 9), candidate('a2', '昆明批', 8),
            candidate('b1', '临沂批', 7), candidate('c1', '斗南批', 6)]
    assert choose(rows, 1) == {'a1': 1}
    assert choose(rows, 2) == {'a1': 1, 'b1': 1}
    assert choose(rows, 3) == {'a1': 1, 'b1': 1, 'c1': 1}
    assert sum(choose(rows, 3).values()) <= 3


def test_double_damage_box_uses_evidence_rescue_route(bench):
    # 高箱温、长离水且压伤超阈：双伤箱走“取证后限时水合”，而不是机械伤复验
    row = replace(bench.split.pending[0], ticket='SYN-DD',
                  readings=(20.0, 22.0, 5.0, 16.0), zone='昆明批')
    item = wanted(row, predict(bench.model, row), SPEC['limit'], 0)
    assert item.route == SPEC['rescue_route']
    assert item.requested == 2 and item.eligible and item.held is None


def test_mechanical_damage_alone_still_goes_to_recheck(bench):
    row = replace(bench.split.pending[0], ticket='SYN-MECH',
                  readings=(10.0, 8.0, 5.0, 16.0), zone='昆明批')
    item = wanted(row, predict(bench.model, row), SPEC['limit'], 0)
    assert item.route == '机械伤复验'


def test_plan_carries_measurement_tolerance(bench):
    plan, _ = bench.preview()
    labels = [entry['feature'] for entry in plan['tolerance']]
    assert labels == ['箱温', '离水小时']
    for entry in plan['tolerance']:
        low, high = entry['range']
        assert low <= entry['band'] <= high
