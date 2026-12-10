"""Rebind ordinary exception-state graphs without recursion or user copy hooks."""

from __future__ import annotations

from collections.abc import Callable, Iterable
from itertools import chain
from typing import TypeGuard, cast

ErrorState = tuple[tuple[object, ...], dict[str, object], dict[str, object]]
Frozen = tuple[object, ...] | frozenset[object]
Container = Frozen | list[object] | dict[object, object] | set[object]
_SCALAR_KEYS = (str, bytes, int, float, bool, complex, type(None))


def _ordinary_key(value: object, original: OSError, stable: bool, cache: dict[int, bool]) -> bool:
    pending = [(value, False)]
    while pending:
        item, ready = pending.pop()
        key, kind = id(item), type(item)
        if key in cache:
            continue
        if item is original:
            cache[key] = stable
        elif any(kind is atomic for atomic in _SCALAR_KEYS):
            cache[key] = True
        elif kind is tuple or kind is frozenset:
            pieces = cast(Frozen, item)
            if ready:
                cache[key] = all(cache[id(part)] for part in pieces)
            else:
                pending.append((item, True))
                pending.extend((part, False) for part in pieces)
        else:
            cache[key] = False
    return cache[id(value)]


def _supported(value: object, key_is_safe: Callable[[object], bool]) -> TypeGuard[Container]:
    kind = type(value)
    if kind is dict:
        return all(key_is_safe(key) for key in cast(dict[object, object], value))
    if kind is set or kind is frozenset:
        return all(key_is_safe(key) for key in cast(Iterable[object], value))
    return kind is tuple or kind is list


def _children(value: Container) -> Iterable[object]:
    return chain(value.keys(), value.values()) if isinstance(value, dict) else value


def _collect(original: OSError, state: ErrorState) -> tuple[dict[int, Container], bool]:
    args, attributes, metadata = state
    known: dict[int, Container] = {}
    seen: set[int] = set()
    keys: dict[int, bool] = {}
    family = type(original)
    stable = (
        type.__getattribute__(family, "__hash__") is BaseException.__hash__
        and type.__getattribute__(family, "__eq__") is BaseException.__eq__
    )

    def key_is_safe(value: object) -> bool:
        return _ordinary_key(value, original, stable, keys)

    found = False
    pending: list[object] = [args, metadata, attributes]
    while pending:
        item = pending.pop()
        key = id(item)
        if item is original or (item is attributes and key in seen):
            found = True
        if key in seen or item is original:
            continue
        seen.add(key)
        if _supported(item, key_is_safe):
            known[key] = item
            pending.extend(_children(item))
    return known, found


def _complete_frozen(frozen: dict[int, Frozen], copies: dict[int, object]) -> None:
    for root in frozen.values():
        pending = [(root, False)]
        while pending:
            item, ready = pending.pop()
            key = id(item)
            if key in copies:
                continue
            if ready:
                values = (copies.get(id(part), part) for part in item)
                copies[key] = tuple(values) if type(item) is tuple else frozenset(values)
            else:
                pending.append((item, True))
                pending.extend((frozen[id(part)], False) for part in item if id(part) in frozen)


def recast_state(
    original: OSError, replacement: OSError, metadata: dict[str, object]
) -> ErrorState:
    """Replace back-references through built-in containers with ordinary keys."""
    attributes = original.__dict__
    state: ErrorState = (original.args, attributes, metadata)
    known, needed = _collect(original, state)
    if not needed:
        return original.args, attributes.copy(), metadata

    copies: dict[int, object] = {id(original): replacement}
    frozen: dict[int, Frozen] = {}
    for key, node in known.items():
        if isinstance(node, dict):
            copies[key] = {}
        elif isinstance(node, list):
            copies[key] = []
        elif isinstance(node, set):
            copies[key] = set()
        else:
            frozen[key] = node
    # Mutability breaks any container cycle, so frozen values now form a dependency DAG.
    _complete_frozen(frozen, copies)

    def mapped(item: object) -> object:
        return copies.get(id(item), item)

    for key, node in known.items():
        if isinstance(node, list):
            cast(list[object], copies[key]).extend(mapped(item) for item in node)
        elif isinstance(node, dict):
            cast(dict[object, object], copies[key]).update(
                (mapped(name), mapped(value)) for name, value in node.items()
            )
        elif isinstance(node, set):
            cast(set[object], copies[key]).update(mapped(item) for item in node)
    return (
        cast(tuple[object, ...], mapped(original.args)),
        cast(dict[str, object], copies.get(id(attributes), attributes.copy())),
        cast(dict[str, object], mapped(metadata)),
    )
