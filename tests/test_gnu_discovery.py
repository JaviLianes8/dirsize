"""The optional POSIX test oracles locate GNU tools and safe fixture storage."""

from __future__ import annotations

import shutil
import subprocess
import tempfile
from pathlib import Path

import pytest
from test_device_oracle import _alternate_device, _gnu


@pytest.mark.parametrize("aliases", [False, True], ids=["only-du", "gnu-alias-after-uutils"])
def test_gnu_finder_accepts_the_real_banner_not_the_executable_name(
    monkeypatch: pytest.MonkeyPatch,
    aliases: bool,
) -> None:
    monkeypatch.delenv("DIRSIZE_DU", raising=False)
    names = {"du": "test-du"}
    if aliases:
        names["gnudu"] = "test-gnudu"
    monkeypatch.setattr(shutil, "which", names.get)
    calls: list[list[str]] = []

    def execute(args: list[str], **unused: object) -> subprocess.CompletedProcess[bytes]:
        calls.append(args)
        if args == ["test-du", "--version"]:
            output = b"du 0.6 uutils coreutils" if aliases else b"du (GNU coreutils) 9.7"
        elif args == ["test-gnudu", "--version"] and aliases:
            output = b"du (GNU coreutils) 9.7"
        elif args == [("test-gnudu" if aliases else "test-du"), "-sb", "tree"]:
            output = b"5\ttree\n"
        else:
            raise FileNotFoundError("test executable absent")
        return subprocess.CompletedProcess(args, 0, output, b"")

    monkeypatch.setattr(subprocess, "run", execute)
    assert _gnu("-sb", "tree").stdout == b"5\ttree\n"
    assert calls[-1] == [("test-gnudu" if aliases else "test-du"), "-sb", "tree"]


def test_a_misconfigured_explicit_gnu_path_is_not_ignored(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("DIRSIZE_DU", "missing-tool")
    monkeypatch.setattr(shutil, "which", {"du": "test-du"}.get)

    def missing(args: list[str], **unused: object) -> subprocess.CompletedProcess[bytes]:
        raise FileNotFoundError(args[0])

    monkeypatch.setattr(subprocess, "run", missing)
    with pytest.raises(pytest.fail.Exception, match="DIRSIZE_DU must name GNU du"):
        _gnu("-sb", "tree")


def test_a_missing_automatic_gnu_program_skips_the_optional_oracle(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("DIRSIZE_DU", raising=False)
    monkeypatch.setattr(shutil, "which", lambda name: None)
    with pytest.raises(pytest.skip.Exception, match="GNU du is not installed"):
        _gnu("-sb", "tree")


def test_no_alternate_temporary_device_skips_the_optional_fixture(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def unavailable(*args: object, **kwargs: object) -> None:
        raise PermissionError("test fixture cannot be created")

    monkeypatch.setattr(tempfile, "TemporaryDirectory", unavailable)
    with (
        pytest.raises(pytest.skip.Exception, match="no writable alternate temporary filesystem"),
        _alternate_device(tmp_path),
    ):
        pytest.fail("the fixture must not run without an alternate device")
