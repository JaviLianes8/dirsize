"""Upgrade a real PyPI installation and keep its existing consumers working."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

_BASELINE = "b671662e2a515c823f2af86db074d38bdfe4ef260bf4a58cd07ddba186da50ae"

PROBE = r"""
import json
import pickle
from pathlib import Path
import dirsize as d

root = Path("tree")
usage = d.scan(root)
directory = next(item for item in d.iter_dirs(root) if item.depth == 0)
item = d.largest(root, 1, by="apparent")[0]
sample = d.ScanError("sample", "missing", "no file")
records = (usage, directory, item, sample)
storage = Path("legacy-records.pickle")
if storage.exists():
    restored = pickle.loads(storage.read_bytes())
    assert tuple(map(type, restored)) == (d.Usage, d.DirUsage, d.FileUsage, d.ScanError)
    assert restored == records
else:
    assert all(type(value).__module__ == "dirsize._types" for value in records)
    storage.write_bytes(pickle.dumps(records, protocol=4))

out = (
    sorted(d.__all__),
    (usage.apparent_bytes, usage.files, usage.dirs, usage.links, usage.ok),
    [(d.depth, d.apparent_bytes, d.files) for d in d.iter_dirs(root)],
    [(Path(f.path).name, f.apparent_bytes) for f in d.largest(root, 2, by="apparent")],
    d.dir_size(root),
    d.file_count(root),
)
print(json.dumps(out))
"""


def run(command: list[str], cwd: Path, status: int = 0) -> subprocess.CompletedProcess[bytes]:
    env = {
        key: value for key, value in os.environ.items() if key not in {"PYTHONPATH", "PYTHONHOME"}
    }
    process = subprocess.run(command, cwd=cwd, env=env, capture_output=True, timeout=180)
    assert process.returncode == status, (process.returncode, process.stdout, process.stderr)
    return process


def test_upgrade_from_pypi_preserves_stable_consumers(tmp_path: Path) -> None:
    if os.environ.get("DIRSIZE_PYPI") != "1":
        pytest.skip("set DIRSIZE_PYPI=1 to fetch and upgrade PyPI 0.2.0")
    import venv

    raw = os.environ.get("DIRSIZE_WHEEL")
    assert raw and Path(raw).is_file()
    wheel = Path(raw).resolve()
    env = tmp_path / "consumer"
    venv.create(env, with_pip=True)
    scripts = env / ("Scripts" if sys.platform == "win32" else "bin")
    python = str(scripts / ("python.exe" if sys.platform == "win32" else "python"))
    launcher = str(scripts / ("dirsize.exe" if sys.platform == "win32" else "dirsize"))
    (tmp_path / "tree" / "sub").mkdir(parents=True)
    (tmp_path / "tree" / "a").write_bytes(b"abc")
    (tmp_path / "tree" / "sub" / "b").write_bytes(b"abcdefg")
    requirements = tmp_path / "baseline.txt"
    requirements.write_text(f"dirsize==0.2.0 --hash=sha256:{_BASELINE}\n", encoding="ascii")
    run(
        [
            python,
            "-m",
            "pip",
            "install",
            "--no-cache-dir",
            "--only-binary=:all:",
            "--require-hashes",
            "-r",
            str(requirements),
        ],
        tmp_path,
    )
    assert run([launcher, "--version"], tmp_path).stdout.strip() == b"dirsize 0.2.0"
    before = run([python, "-I", "-c", PROBE], tmp_path).stdout
    before_cli = run([launcher, "-A", "-s", "tree"], tmp_path).stdout
    assert before_cli.splitlines() == [b"10\ttree"]

    run([python, "-m", "pip", "install", "--no-index", "--no-deps", str(wheel)], tmp_path)
    run([python, "-m", "pip", "check"], tmp_path)
    assert run([python, "-I", "-c", PROBE], tmp_path).stdout == before
    statement = "import dirsize; assert dirsize.__version__ == '1.0.0'; print(dirsize.__file__)"
    installed = Path(run([python, "-I", "-c", statement], tmp_path).stdout.decode().strip())
    assert installed.is_relative_to(env) and "site-packages" in installed.parts
    assert installed.with_name("py.typed").is_file()
    for command in ([launcher], [python, "-I", "-u", "-m", "dirsize"]):
        assert run([*command, "--version"], tmp_path).stdout.strip() == b"dirsize 1.0.0"
        assert b"--top" in run([*command, "--help"], tmp_path).stdout
        assert run([*command, "-A", "-s", "tree"], tmp_path).stdout == before_cli
        for args in (["--help"], ["--version"], ["-s", "tree"]):
            reader, writer = os.pipe()
            os.close(reader)
            try:
                result = subprocess.run(
                    [*command, *args],
                    cwd=tmp_path,
                    stdout=writer,
                    stderr=subprocess.PIPE,
                    timeout=30,
                    check=False,
                )
            finally:
                os.close(writer)
            assert (result.returncode, result.stderr) == (1, b""), args
