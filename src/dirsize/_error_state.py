"""Preserve aliases when an exception's explicit state points back to it."""

from __future__ import annotations

from collections.abc import Iterable
from copy import deepcopy
from typing import cast

ErrorState = tuple[tuple[object, ...], dict[str, object], dict[str, object]]


def recast_state(
    original: OSError, replacement: OSError, metadata: dict[str, object]
) -> ErrorState:
    """Replace references through built-in containers without copying opaque objects."""
    attributes = original.__dict__
    state: ErrorState = (original.args, attributes, metadata)
    shallow: ErrorState = (original.args, attributes.copy(), metadata)
    memo: dict[int, object] = {id(original): replacement}
    pending: list[object] = [original.args, metadata, *attributes.keys(), *attributes.values()]
    seen: set[int] = set()
    needs_rebinding = False
    while pending:
        item = pending.pop()
        if item is original or item is attributes:
            needs_rebinding = True
        key = id(item)
        if key in seen or item is original:
            continue
        seen.add(key)
        kind = type(item)
        if kind is dict:
            mapping = cast(dict[object, object], item)
            pending.extend(mapping.keys())
            pending.extend(mapping.values())
        elif kind is list or kind is tuple or kind is set or kind is frozenset:
            pending.extend(cast(Iterable[object], item))
        else:
            memo[key] = item
    if not needs_rebinding:
        return shallow
    try:
        return deepcopy(state, memo)
    except Exception:
        # Keep the original data if an exotic key or a deeply nested graph cannot be copied.
        return shallow
