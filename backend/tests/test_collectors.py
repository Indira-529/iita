"""Tests for the evidence collectors. They need no database."""
import platform

import pytest

from app.services import collectors


def test_collect_system_reports_sensible_values():
    data = collectors.collect_system()
    assert 0 <= data["cpu_percent"] <= 100
    assert 0 <= data["ram_percent"] <= 100
    assert 0 <= data["disk_percent"] <= 100
    assert data["ram_total_mb"] > 0
    assert data["cpu_cores"] >= 1


def test_collect_processes_lists_are_sorted_and_limited():
    data = collectors.collect_processes(limit=5)
    assert data["process_count"] > 0
    assert len(data["top_by_cpu"]) <= 5
    cpu_values = [p["cpu_percent"] for p in data["top_by_cpu"]]
    assert cpu_values == sorted(cpu_values, reverse=True)
    memory_values = [p["memory_mb"] for p in data["top_by_memory"]]
    assert memory_values == sorted(memory_values, reverse=True)
    assert all("pid" in p and "name" in p for p in data["top_by_cpu"])


def test_app_health_reports_unreachable_app():
    # Nothing listens on port 1, so this must be reported as evidence, not crash.
    data = collectors.collect_app_health("http://127.0.0.1:1")
    assert data["reachable"] is False
    assert "error" in data


def test_app_log_returns_only_the_last_lines(tmp_path):
    log_file = tmp_path / "app.log"
    log_file.write_text("\n".join(f"line {n}" for n in range(30)), encoding="utf-8")
    data = collectors.collect_app_log(log_file, lines=5)
    assert data["lines"] == [f"line {n}" for n in range(25, 30)]


def test_missing_app_log_is_reported_as_unavailable(tmp_path):
    with pytest.raises(collectors.CollectorUnavailable):
        collectors.collect_app_log(tmp_path / "nope.log")


def test_parse_event_json_handles_empty_one_and_many():
    assert collectors.parse_event_json("") == []
    one = '{"time":"2026-01-01T10:00:00","log":"Application","source":"X","event_id":1,"level":"Error","message":"boom"}'
    assert len(collectors.parse_event_json(one)) == 1
    assert len(collectors.parse_event_json("[" + one + "," + one + "]")) == 2


def test_parse_event_json_shortens_long_messages():
    long_text = "a" * 1000
    one = '{"time":"t","log":"System","source":"S","event_id":2,"level":"Warning","message":"%s"}' % long_text
    events = collectors.parse_event_json(one)
    assert len(events[0]["message"]) == 300


@pytest.mark.skipif(platform.system() == "Windows", reason="only meaningful away from Windows")
def test_event_log_is_unavailable_off_windows():
    with pytest.raises(collectors.CollectorUnavailable):
        collectors.collect_event_log()
