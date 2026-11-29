from dataclasses import replace
from rose_route.settings import SPEC
from rose_route.flower_triage.allocation import choose
from rose_route.flower_triage.business import evaluate
from rose_route.flower_triage.service import Candidate


def candidate(ticket, group, score, units=1, route='普通', held=None, raw=(0,0,0,0), zone=None):
    return Candidate(ticket, group, zone or SPEC['zones'][0], .5, raw, score, units, route, held, None)


def test_field_rule_with_known_readings(bench):
    record = bench.split.pending[0]
    assert evaluate(record,(.81,.81,.6,.9),.8,.34,0)[2] == '机械伤复验'


def test_domain_allocation_with_exact_expected_tasks():
    rows = [candidate('a','g',4,route='水合'),candidate('b','g',3,route='水合'),candidate('c','h',2,route='机械')]
    assert choose(rows, 2) == {'a':1,'c':1}
    assert choose(list(reversed(rows)), 2) == {'a':1,'c':1}
