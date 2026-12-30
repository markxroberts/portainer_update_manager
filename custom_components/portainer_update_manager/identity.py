"""Portainer registry identities and Docker name changes."""

SUFFIX = "_container_image_update"


def container_name(key: str, entry_id: str, endpoint: str | None) -> str | None:
    """Strip only verified metadata. Numeric prefixes can be part of a name."""
    prefix = f"{entry_id}_"
    if endpoint is not None:
        prefix += f"{endpoint}_"
    if not key.startswith(prefix) or not key.endswith(SUFFIX):
        return None
    return key[len(prefix) : -len(SUFFIX)] or None


def legacy_targets(entry_id, endpoints, keys):
    """Map legacy IDs only for an unambiguous single environment."""
    if len(endpoints) != 1:
        return {}
    endpoint = str(next(iter(endpoints)))
    targets = {}
    for key in keys:
        name = container_name(key, entry_id, endpoint)
        legacy = f"{entry_id}_{name}{SUFFIX}"
        if name and legacy not in keys:
            targets[legacy] = key
    return targets


def apply_event(containers, event):
    """Remove aliases by Docker ID, protecting same-name replacements."""
    removed = set()
    if not event.container_id or (event.action != "destroy" and not event.container):
        return removed
    for name, item in list(containers.items()):
        if item.id == event.container_id:
            del containers[name]
            removed.add(name)
    if event.action != "destroy":
        containers[event.container.name] = event.container
        removed.discard(event.container.name)
    elif event.container_name not in containers:
        removed.add(event.container_name)
    return removed
