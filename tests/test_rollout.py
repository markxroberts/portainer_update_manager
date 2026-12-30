"""Regression tests for stale persistence and staggered updates."""

from datetime import datetime, time
import importlib.util
from pathlib import Path
from types import SimpleNamespace

import pytest

path = Path(__file__).parents[1] / "custom_components/portainer_update_manager/rollout.py"
spec = importlib.util.spec_from_file_location("rollout", path)
policy = importlib.util.module_from_spec(spec)
spec.loader.exec_module(policy)


@pytest.mark.parametrize("native,live,present,hidden", [
    (False, True, False, True),
    (False, False, True, True),
    (False, True, True, False),
    (True, False, False, False),
])
def test_confirmed_removal(native, live, present, hidden):
    assert policy.still_retired(
        native_available=native, authoritative=live, present=present
    ) is hidden


def test_date_rollover():
    assert policy.window_date(datetime(2026, 1, 1, 1), time(23), time(3)) == "2025-12-31"
    assert policy.window_date(datetime(2026, 1, 1, 2), time(2), time(3)) == "2026-01-01"
    assert policy.window_date(datetime(2026, 1, 1, 1), time(2), time(2)) == "2026-01-01"


def test_names():
    assert policy.group_names(" a, b, a,,C ") == ["a", "b", "C"]
    assert policy.group_names("") == []


@pytest.mark.parametrize("live,checks,last,health,state,allowed", [
    (True, [True]*4, None, None, "running", True),
    (True, [True]*4, "2026-12-29", "healthy", "running", True),
    (True, [True]*4, "2026-12-30", "healthy", "running", False),
    (True, [True, False], None, None, "running", False),
    (False, [True], None, None, "running", False),
    (True, [], None, "starting", "running", False),
    (True, [], None, "unhealthy", "running", False),
    (True, [], None, None, "exited", False),
])
def test_group(live, checks, last, health, state, allowed):
    names = ["garage", "garden", "house", "lights"]
    containers = {n: SimpleNamespace(health=None, state="running") for n in names}
    containers["lights"] = SimpleNamespace(health=health, state=state)
    reason = policy.group_block(names, containers, live, checks, "2026-12-30", last)
    assert (reason is None) is allowed
    del containers["garage"]
    assert policy.group_block(names, containers, True, [], "2026-12-31", None)
