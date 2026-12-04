import importlib.util
import sys
from pathlib import Path

import pytest
from fastapi import HTTPException

TOOLS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS_DIR))
_spec = importlib.util.spec_from_file_location("kahe_scraper_service", TOOLS_DIR / "service.py")
assert _spec is not None and _spec.loader is not None
service = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = service
_spec.loader.exec_module(service)


def test_normalize_event_preserves_available_details_without_inventing_missing_fields():
    event = service._normalize_event({
        "source": "HackerEarth",
        "title": "KAHE coding challenge",
        "organizer": "KAHE",
        "location": "Coimbatore, Tamil Nadu",
        "mode": "Hybrid",
        "start_date": "2026-12-11",
        "registration_deadline": "11 Dec 2026",
        "prize": "₹125,000",
        "team_size": "2-4",
        "eligibility": "Students",
        "description": "Build a useful prototype",
        "event_url": "https://example.org/challenge",
        "external_id": "event-17",
    })

    assert event["platform"] == "hackerearth"
    assert event["external_id"] == "event-17"
    assert event["mode"] == "hybrid"
    assert event["location"] == "Coimbatore, Tamil Nadu"
    assert event["start_date"] == "2026-12-11"
    assert event["registration_deadline"] == "2026-12-11"
    assert event["prize_pool"] == {"total_prize_pool": 125000, "distribution": []}
    assert event["prize_pool_text"] == "₹125,000"
    assert event["team_size"] == "2-4"
    assert event["registration_start"] is None
    assert event["event_end_date"] is None
    assert event["venue"] is None
    assert event["latitude"] is None
    assert "registration_start" in event["fields_missing"]
    assert event["event_url"] == "https://example.org/challenge"
    assert event["id"].startswith("hackerearth-")


def test_relative_deadline_and_ambiguous_prize_are_not_reported_as_verified_facts():
    event = service._normalize_event({
        "source": "Devpost",
        "title": "Challenge",
        "registration_deadline": "3 days left",
        "prize": "Up to ₹50,000",
        "event_url": "javascript:alert(1)",
    })

    assert event["registration_deadline"] is None
    assert event["registration_deadline_text"] == "3 days left"
    assert event["prize_pool"]["total_prize_pool"] is None
    assert event["prize_pool_text"] == "Up to ₹50,000"
    assert event["event_url"] is None
    assert event["url"] == ""
    assert event["location"] is None
    assert event["mode"] == ""


def test_list_filters_supported_platform_and_mode(monkeypatch):
    event = service._normalize_event({
        "source": "Unstop", "title": "Online event", "mode": "online",
        "event_url": "https://example.org/online",
    })
    other = service._normalize_event({
        "source": "MLH", "title": "In person event", "mode": "offline",
        "event_url": "https://example.org/in-person",
    })
    snapshot = {
        "status": "success", "count": 2, "data": [event, other],
        "platform_counts": {"unstop": 1, "mlh": 1}, "generated_at": "2026-12-04T00:00:00Z",
        "sources": [],
    }
    monkeypatch.setattr(service, "_get_snapshot", lambda force=False: snapshot)

    response = service.list_hackathons(platform="UNSTOP", mode="online")

    assert response["count"] == 1
    assert [item["id"] for item in response["data"]] == [event["id"]]
    assert response["platform_counts"] == snapshot["platform_counts"]


def test_explicit_refresh_is_forwarded_to_snapshot(monkeypatch):
    calls = []
    snapshot = {"status": "success", "count": 0, "data": [], "platform_counts": {}, "generated_at": "now", "sources": []}
    monkeypatch.setattr(service, "_get_snapshot", lambda force=False: calls.append(force) or snapshot)

    service.list_hackathons(platform=None, mode=None, refresh=True)

    assert calls == [True]


def test_detail_lookup_returns_matching_event_and_404s_for_unknown_id(monkeypatch):
    event = service._normalize_event({"source": "MLH", "title": "MLH event", "event_url": "https://example.org/mlh"})
    monkeypatch.setattr(service, "_get_snapshot", lambda force=False: {"data": [event]})

    assert service.get_hackathon(event["id"])["data"]["title"] == "MLH event"
    with pytest.raises(HTTPException) as exc:
        service.get_hackathon("missing-event")
    assert exc.value.status_code == 404


def test_list_rejects_unknown_platform():
    with pytest.raises(HTTPException) as exc:
        service.list_hackathons(platform="reskill", mode=None)
    assert exc.value.status_code == 422
