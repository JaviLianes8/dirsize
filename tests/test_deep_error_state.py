"""Whole exception graphs retain ordinary links to the raised exception."""

from __future__ import annotations

import errno
import os

import pytest

from dirsize import scan


def raised(original: OSError, monkeypatch: pytest.MonkeyPatch) -> OSError:
    def fail(*unused: object, **kwargs: object) -> None:
        raise original

    with monkeypatch.context() as patch:
        patch.setattr(os, "stat", fail)
        with pytest.raises(type(original)) as caught:
            scan("synthetic", on_error="raise")

    return caught.value


@pytest.mark.parametrize("depth", [600, 2048])
def test_deep_built_in_containers_still_point_to_the_raised_error(
    monkeypatch: pytest.MonkeyPatch,
    depth: int,
) -> None:
    original = PermissionError(errno.EACCES, "private text", "private path")
    node: object = original
    for _ in range(depth):
        node = [(node,)]
    original.__dict__.update(chain=node, again=node)
    safe = raised(original, monkeypatch)
    assert safe.__dict__["chain"] is safe.__dict__["again"]
    tip = safe.__dict__["chain"]
    for _ in range(depth):
        assert type(tip) is list and type(tip[0]) is tuple
        tip = tip[0][0]
    assert tip is safe and tip is not original
    assert "private" not in repr(tip)


def test_an_opaque_key_does_not_run_during_error_rebinding(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class Key:
        calls = 0

        def __hash__(self) -> int:
            self.calls += 1
            if self.calls != 1:
                raise RuntimeError("opaque hash")
            return 7

    key = Key()
    original = PermissionError(errno.EACCES, "private text", "private path")
    opaque = {key: original}
    original.__dict__.update(opaque=opaque, reference=original)
    safe = raised(original, monkeypatch)
    assert key.calls == 1
    assert safe.__dict__["opaque"] is opaque
    assert safe.__dict__["reference"] is safe


def test_rebinding_preserves_container_keys_and_the_attribute_dictionary(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    original = PermissionError(errno.EACCES, "private text", "private path")
    original.__dict__["attributes"] = original.__dict__
    key = (original, frozenset({1, 2}))
    original.__dict__["indexed"] = {key: [original]}
    safe = raised(original, monkeypatch)
    assert safe.__dict__["attributes"] is safe.__dict__
    indexed = safe.__dict__["indexed"]
    assert indexed[(safe, frozenset({1, 2}))][0] is safe
    assert original.__dict__["indexed"][key][0] is original
