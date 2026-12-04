import json
from io import BytesIO
from urllib.error import URLError

import pytest
from fastapi import HTTPException

from app.routes import discovery


class FakeResponse:
    def __init__(self, payload):
        self.payload = json.dumps(payload).encode()

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def read(self):
        return self.payload


def test_get_hackathons_passes_supported_filters(monkeypatch):
    captured = {}
    def fake_open(request, timeout):
        captured['url'] = request.full_url
        return FakeResponse({'status': 'success', 'count': 0, 'platform_counts': {}, 'generated_at': '2026-12-04T00:00:00Z', 'data': []})
    monkeypatch.setattr(discovery, 'urlopen', fake_open)
    response = discovery.get_hackathons(platform='DEVFOLIO', mode='online', refresh=False, _identity=(object(), object()))
    assert response['data'] == []
    assert captured['url'].endswith('/api/v1/hackathons?platform=devfolio&mode=online')


def test_get_hackathons_passes_explicit_refresh(monkeypatch):
    captured = {}
    def fake_open(request, timeout):
        captured['url'] = request.full_url
        return FakeResponse({'status': 'success', 'count': 0, 'platform_counts': {}, 'generated_at': '2026-12-04T00:00:00Z', 'data': []})
    monkeypatch.setattr(discovery, 'urlopen', fake_open)
    discovery.get_hackathons(platform=None, mode=None, refresh=True, _identity=(object(), object()))
    assert captured['url'].endswith('/api/v1/hackathons?refresh=true')


def test_get_hackathons_rejects_unknown_platform():
    with pytest.raises(HTTPException) as exc:
        discovery.get_hackathons(platform='unknown', mode=None, refresh=False, _identity=(object(), object()))
    assert exc.value.status_code == 422


def test_unavailable_upstream_returns_clear_503(monkeypatch):
    monkeypatch.setattr(discovery, 'urlopen', lambda *_args, **_kwargs: (_ for _ in ()).throw(URLError('offline')))
    with pytest.raises(HTTPException) as exc:
        discovery._get_upstream('/health')
    assert exc.value.status_code == 503
    assert 'unavailable' in exc.value.detail
