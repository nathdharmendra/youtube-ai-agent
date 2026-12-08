import importlib.util
import json
from pathlib import Path

import pytest


SCHEDULER_PATH = (
    Path(__file__).resolve().parents[1] /
    "scripts" / "scheduler.py"
)

spec = importlib.util.spec_from_file_location(
    "scheduler_module", SCHEDULER_PATH
)
scheduler = importlib.util.module_from_spec(spec)
spec.loader.exec_module(scheduler)


@pytest.fixture
def isolated_schedule(tmp_path, monkeypatch):
    schedule_file = tmp_path / "schedule.json"
    lock_file = tmp_path / "schedule.lock"

    monkeypatch.setattr(scheduler, "SCHEDULE_FILE", schedule_file)
    monkeypatch.setattr(scheduler, "LOCK_FILE", lock_file)

    return schedule_file


def test_load_schedule_when_file_does_not_exist(isolated_schedule):
    assert scheduler.load_schedule() == []


def test_save_and_load_schedule(isolated_schedule):
    jobs = [{"id": "job-1", "title": "Test upload"}]

    scheduler.save_schedule(jobs)

    assert scheduler.load_schedule() == jobs


def test_update_schedule_saves_changes(isolated_schedule):
    scheduler.update_schedule(
        lambda schedule: schedule.append({"id": "job-1"})
    )

    assert scheduler.load_schedule() == [{"id": "job-1"}]


def test_remove_job(isolated_schedule, capsys):
    scheduler.save_schedule([
        {"id": "job-1"},
        {"id": "job-2"},
    ])

    scheduler.remove_job("job-1")

    assert scheduler.load_schedule() == [{"id": "job-2"}]


def test_clear_all_jobs(isolated_schedule):
    scheduler.save_schedule([
        {"id": "job-1"},
        {"id": "job-2"},
    ])

    scheduler.clear_all_jobs()

    assert scheduler.load_schedule() == []


def test_schedule_file_lock_creates_lock_file(
    isolated_schedule, tmp_path
):
    with scheduler.schedule_file_lock():
        assert scheduler.LOCK_FILE.exists()