"""Mount boundaries and intentional GNU differences on small, owned trees."""

from __future__ import annotations

import io
import os
import shutil
import stat
import subprocess
import sys
import tempfile
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

import pytest
from helpers import unreadable

import dirsize as d
from dirsize._cli import main

POSIX_GNU_COMPARISON = pytest.mark.skipif(
    sys.platform == "win32", reason="POSIX GNU filesystem comparison"
)


def test_device_boundary_checks_resolved_files_before_accounting(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    local = tmp_path / "here"
    remote = tmp_path / "elsewhere"
    local.write_bytes(b"hello")
    remote.write_bytes(b"x" * 23)
    stat_entry = os.stat
    local_device = stat_entry(tmp_path).st_dev

    def topology(path: str, *, follow_symlinks: bool = True) -> os.stat_result:
        original = stat_entry(path, follow_symlinks=follow_symlinks)
        if os.fspath(path) != str(remote):
            return original
        fields = list(original)
        if follow_symlinks:
            fields[stat.ST_DEV] = local_device + 1
        else:
            fields[stat.ST_MODE] = stat.S_IFLNK
        return os.stat_result(fields)

    with monkeypatch.context() as patch:
        patch.setattr(os, "stat", topology)
        assert d.scan(tmp_path, follow_symlinks=True).apparent_bytes == 28
        limited = d.scan(tmp_path, follow_symlinks=True, one_filesystem=True)
        assert (limited.apparent_bytes, limited.files) == (5, 1)
        assert d.scan(remote, one_filesystem=True).apparent_bytes == 23
        out = io.StringIO()
        assert main(["-s", "-A", "-x", "-L", str(tmp_path)], out=out) == 0
        assert out.getvalue() == f"5\t{tmp_path}\n"


def _gnu_path() -> str:
    explicit = os.environ.get("DIRSIZE_DU")
    candidates = ("du", "gnudu") if explicit is None else (explicit,)
    for name in candidates:
        tool = shutil.which(name)
        if tool is None:
            continue
        try:
            version = subprocess.run(
                [tool, "--version"],
                capture_output=True,
                timeout=10,
                check=False,
                env={**os.environ, "LC_ALL": "C"},
            )
        except (OSError, subprocess.TimeoutExpired):
            continue
        if version.returncode == 0 and b"GNU coreutils" in version.stdout:
            return tool
    if explicit is not None:
        pytest.fail("DIRSIZE_DU must name GNU du")
    pytest.skip("GNU du is not installed")


def _gnu(*arguments: str) -> subprocess.CompletedProcess[bytes]:
    return subprocess.run(
        [_gnu_path(), *arguments],
        capture_output=True,
        timeout=30,
        check=False,
        env={**os.environ, "LC_ALL": "C"},
    )


@contextmanager
def _alternate_device(local: Path) -> Iterator[Path]:
    device = local.stat().st_dev
    for folder in dict.fromkeys(("/dev/shm", "/run/shm", tempfile.gettempdir())):
        try:
            if Path(folder).stat().st_dev == device:
                continue
            scratch = tempfile.TemporaryDirectory(prefix="dirsize-other-device-", dir=folder)
        except OSError:
            continue
        with scratch as name:
            path = Path(name)
            if path.stat().st_dev != device:
                yield path
                return
    pytest.skip("no writable alternate temporary filesystem")


def _command(*arguments: str) -> subprocess.CompletedProcess[bytes]:
    env = dict(os.environ, PYTHONPATH=str(Path(d.__file__).resolve().parent.parent))
    return subprocess.run(
        [sys.executable, "-S", "-u", "-m", "dirsize", *arguments],
        env=env,
        capture_output=True,
        timeout=30,
        check=False,
    )


@POSIX_GNU_COMPARISON
def test_gnu_du_and_dirsize_exclude_a_link_to_another_real_device(tmp_path: Path) -> None:
    with _alternate_device(tmp_path) as foreign:
        target = foreign / "foreign-file"
        target.write_bytes(b"z" * 23)
        (tmp_path / "local-file").write_bytes(b"local")
        (tmp_path / "linked-file").symlink_to(target)
        command = _command("-s", "-A", "-x", "-L", str(tmp_path))
        oracle = _gnu("-sbxL", str(tmp_path))
        assert command.returncode == oracle.returncode == 0
        assert command.stdout == oracle.stdout == f"5\t{tmp_path}\n".encode()


@POSIX_GNU_COMPARISON
def test_dirsize_enters_an_aliased_directory_once_even_with_count_links(tmp_path: Path) -> None:
    folder = tmp_path / "data"
    folder.mkdir()
    (folder / "file").write_bytes(b"abc")
    (tmp_path / "first").symlink_to(folder, target_is_directory=True)
    (tmp_path / "second").symlink_to(folder, target_is_directory=True)
    mine = _command("-s", "-A", "-L", "-l", str(tmp_path))
    oracle = _gnu("-sbLl", str(tmp_path))
    assert mine.returncode == oracle.returncode == 0
    assert mine.stdout == f"3\t{tmp_path}\n".encode()
    assert oracle.stdout == f"9\t{tmp_path}\n".encode()


@POSIX_GNU_COMPARISON
def test_dirsize_omits_the_summary_for_a_root_no_user_can_list(tmp_path: Path) -> None:
    private_root = tmp_path / "private-root"
    private_root.mkdir()
    (private_root / "file").write_bytes(b"hidden")
    with unreadable(private_root):
        mine = _command("-s", "-A", str(private_root))
        oracle = _gnu("-sb", str(private_root))
    assert mine.returncode == oracle.returncode == 1
    assert mine.stdout == b"" and oracle.stdout == f"0\t{private_root}\n".encode()
    assert mine.stderr == b"dirsize: permission filesystem error (path redacted)\n"
