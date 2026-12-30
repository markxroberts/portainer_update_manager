"""Environment migration and Docker event regression tests."""

import importlib.util
from pathlib import Path
from types import SimpleNamespace as NS

path = Path(__file__).parents[1] / "custom_components/portainer_update_manager/identity.py"
spec = importlib.util.spec_from_file_location("identity", path)
identity = importlib.util.module_from_spec(spec)
spec.loader.exec_module(identity)


def test_scope_and_server():
    key = "entry_2_2_my_app_container_image_update"
    assert identity.container_name(key, "entry", "2") == "2_my_app"
    assert identity.container_name(key, "entry", None) == "2_2_my_app"
    assert identity.container_name(key, "entry", "3") is None
    assert identity.container_name("entry_server_update", "entry", None) is None


def test_legacy_registry_mapping():
    key = "entry_2_music_container_image_update"
    old = "entry_music_container_image_update"
    assert identity.legacy_targets("entry", ["2"], {key}) == {old: key}
    assert not identity.legacy_targets("entry", ["2", "3"], {key})
    assert not identity.legacy_targets("entry", [], {key})
    assert old not in identity.legacy_targets("entry", ["2"], {old, key})


def test_recreation():
    current = NS(name="app", id="new")
    inventory = {"app": current, "temp": NS(id="old")}
    event = NS(action="destroy", container_id="old", container_name="app")
    assert identity.apply_event(inventory, event) == {"temp"}
    assert inventory == {"app": current}
    event = NS(action="rename", container_id="new", container=NS(id="new", name="app2"))
    assert identity.apply_event(inventory, event) == {"app"}
    assert list(inventory) == ["app2"]
