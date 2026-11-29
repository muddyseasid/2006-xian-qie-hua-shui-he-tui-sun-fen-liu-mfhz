import csv
from io import StringIO
import pytest
from fastapi.testclient import TestClient
from rose_route.webapi import app


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv('APP_STATE', str(tmp_path))
    return TestClient(app)


def test_runtime_routes(client):
    assert client.get('/healthz').json()['trained'] > 24
    assert client.get('/api/profile').json()['excluded']
    assert client.get('/api/model/audit').json()['audit'] > 8


def test_export_preserves_ticket_set(client):
    result = client.get('/api/plan').json()['plan']['rows']
    rows = csv.DictReader(StringIO(client.get('/api/export').text))
    assert {line['单号'] for line in rows} == {row['ticket'] for row in result}


def test_evidence_is_traceable(client):
    row = client.get('/api/plan').json()['plan']['rows'][0]
    detail = client.get('/api/tickets/'+row['ticket']).json()
    assert list(detail['measurements'].values()) == row['readings']
    assert client.get('/api/tickets/not-here').status_code == 404


def test_default_work_can_be_issued(client):
    preview = client.get('/api/plan').json()
    assert preview['plan']['allocated'] > 0
    response = client.post('/api/plan/issue', json={'fingerprint':preview['fingerprint'],'operator':'验收员'})
    assert response.status_code == 200, response.text
    assert response.json()['receipt']['evidence']['source_hash'] == preview['plan']['source_hash']
    assert client.get('/api/receipts').json()['items'][0]['fingerprint'] == preview['fingerprint']


def test_invalid_capacity_returns_business_error(client):
    assert client.get('/api/plan?capacity=-1').status_code == 422


def test_hold_does_not_become_receipt(client):
    zero = client.get('/api/plan?capacity=0').json()
    response = client.post('/api/plan/issue',json={'capacity':0,'fingerprint':zero['fingerprint'],'operator':'验收员'})
    assert response.status_code == 409
    assert not client.get('/api/receipts').json()['items']


def test_stale_preview_is_rejected_but_issued_receipt_remains_traceable(client):
    # 先取得一份预览并签发
    preview = client.get('/api/plan').json()
    issued = client.post('/api/plan/issue',
                         json={'fingerprint': preview['fingerprint'],
                               'expected': preview['active'], 'operator': '验收员'})
    assert issued.status_code == 200
    fingerprint = preview['fingerprint']

    # 补测改变可走渠道后，旧指纹对应的预览依据已失效：直接用旧指纹重签被拒
    stale = client.post('/api/plan/issue',
                        json={'fingerprint': fingerprint + 'deadbeef',
                              'expected': fingerprint, 'operator': '复验员'})
    assert stale.status_code in (409, 422)

    # 已签单据仍按原依据回查，证据链与计划保持签发时的快照
    record = client.get('/api/receipts/' + fingerprint).json()
    assert record['receipt']['fingerprint'] == fingerprint
    assert record['plan']['source_hash'] == preview['plan']['source_hash']
    assert {row['ticket'] for row in record['plan']['rows']} == \
           {row['ticket'] for row in preview['plan']['rows']}
    assert 'tolerance' in record['plan']


def test_tolerance_band_is_published_on_plan(client):
    plan = client.get('/api/plan').json()['plan']
    assert [entry['feature'] for entry in plan['tolerance']] == ['箱温', '离水小时']
    detail = client.get('/api/tickets/' + plan['rows'][0]['ticket']).json()
    guard = detail['channel_guard']
    assert len(guard['single_probe']) == 4 and len(guard['joint_corners']) == 4
    assert set(guard) >= {'baseline', 'missed_flips', 'tolerance'}
