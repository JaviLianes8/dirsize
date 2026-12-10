"""Regression contracts for CLI streams, option types and error identity."""

from __future__ import annotations

import errno
import io
import os
import pickle
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path
from types import SimpleNamespace

import pytest

import dirsize as d
from dirsize import _cli, _cli_io

PRIVATE = "private-input-marker"


@pytest.mark.parametrize("arguments", [["--help"], ["--version"], ["-s"]])
def test_stdout_with_no_reader_stops_every_cli_mode(arguments: list[str], tmp_path: Path) -> None:
    env = dict(os.environ, PYTHONPATH=str(Path(d.__file__).resolve().parent.parent))
    reader, writer = os.pipe()
    os.close(reader)
    try:
        proc = subprocess.run(
            [sys.executable, "-S", "-u", "-m", "dirsize", *arguments],
            stdout=writer,
            stderr=subprocess.PIPE,
            cwd=tmp_path,
            env=env,
            timeout=30,
        )
    finally:
        os.close(writer)
    assert (proc.returncode, proc.stderr) == (1, b"")


def test_an_explicit_falsey_stream_is_used(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    class EmptyOut(io.StringIO):
        def __bool__(self) -> bool:
            return False

    supplied, fallback = EmptyOut(), io.StringIO()
    path = tmp_path / "example"
    path.write_bytes(b"abc")
    with monkeypatch.context() as patch:
        patch.setattr(sys, "stdout", fallback)
        assert _cli.main(["-s", "-A", str(path)], out=supplied) == 0
    assert supplied.getvalue() == f"3\t{path}\n"
    assert fallback.getvalue() == ""


def test_silencing_releases_its_owned_descriptor_on_failed_redirect(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    closed: list[int] = []

    def lost(*unused: object) -> None:
        raise OSError(errno.EBADF, PRIVATE)

    with monkeypatch.context() as patch:
        patch.setattr(os, "open", lambda *args: 321)
        patch.setattr(os, "dup2", lost)
        patch.setattr(os, "close", closed.append)
        _cli_io.silence(SimpleNamespace(fileno=lambda: 123))
    assert closed == [321]


WALK_FLAGS = ("follow_symlinks", "one_filesystem", "count_links")
FLAG_CALLS: list[tuple[Callable[..., object], str]] = [
    *((call, flag) for call in (d.scan, d.iter_dirs, d.largest) for flag in WALK_FLAGS),
    *((call, "follow_symlinks") for call in (d.dir_size, d.file_count)),
    *((call, "include_dirs") for call in (d.scan, d.iter_dirs)),
]


@pytest.mark.parametrize(("call", "flag"), FLAG_CALLS)
@pytest.mark.parametrize("value", [PRIVATE, 1, None])
def test_public_options_reject_non_boolean_values_eagerly(
    call: Callable[..., object], flag: str, value: object, tmp_path: Path
) -> None:
    with pytest.raises(TypeError) as caught:
        call(tmp_path, **{flag: value})
    assert str(caught.value) == f"{flag} must be a bool"


@pytest.mark.parametrize("protocol", range(pickle.HIGHEST_PROTOCOL + 1))
def test_recursive_filesystem_metadata_refers_to_the_safe_error(
    monkeypatch: pytest.MonkeyPatch,
    protocol: int,
) -> None:
    original = OSError(errno.EIO, PRIVATE, "private-filename")
    items: list[object] = [original]
    original.__dict__.update(reference=original, items=items)
    original.args = (*original.args, items)

    def fail(*unused: object, **kwargs: object) -> None:
        raise original

    with monkeypatch.context() as patch:
        patch.setattr(os, "stat", fail)
        with pytest.raises(OSError) as caught:
            d.scan("given", on_error="raise")

    safe = caught.value
    again = pickle.loads(pickle.dumps(safe, protocol=protocol))
    for error in (safe, again):
        assert error is not original
        assert error.__dict__["reference"] is error
        assert error.__dict__["items"][0] is error
        assert error.__dict__["items"] is error.args[-1]
        assert error.errno == original.errno and error.filename == original.filename
        assert str(error) == repr(error) == "other filesystem error (path redacted)"
    assert original.__dict__["reference"] is items[0] is original
