# dirsize guide

Everything `dirsize` promises, in detail. The examples run against the same
`my_project` folder as the README: `README.txt` (1,000 bytes), `logo.png` (20,000
bytes), `src/app.py` (3,000 bytes) and `src/lib/util.py` (150 bytes). Each example
starts from a fresh copy of it.

## What is counted

- **Apparent size** (`apparent_bytes`) is the sum of `st_size` over regular files and
  symlinks, as GNU `du --apparent-size` counts it. Directories, devices, pipes and
  sockets add 0.
- **Disk usage** (`disk_bytes`) is the space allocated. On Linux and macOS it is
  `st_blocks * 512`. On Windows it is the `AllocationSize` NTFS reports for the file
  (`GetFileInformationByHandleEx` with `FileStandardInfo`), which accounts for
  compression, sparse ranges and tiny files stored inside the file table; links and
  folders take 0 there, and a file that cannot be opened counts its plain size.
- **Files** (`files`) counts every non-directory entry once per name: regular files,
  links left unfollowed, devices, pipes and sockets.
- **Hard links.** A file with several names adds its bytes once, under the first name
  met, unless `count_links=True` (`du -l`). Every name still counts in `files`.
- **Links.** A symlink below the root, or on Windows a junction or any other reparse
  point that names another path (its tag has the name surrogate bit), counts as a file
  entry of its own size and is not entered; `links` counts these entries. With
  `follow_symlinks=True` its target is measured instead and a file reached through
  several links counts once, as with `du -L`. The root path is always resolved, like
  `du -D`.
- **Directories** (`dirs`) counts the directories entered below the root, and those
  that could not be read. A directory is entered at most once per device and file id:
  a second way into it is skipped silently and not counted.
- **Cycles.** A followed link back to a parent folder is skipped silently, as `du -L`
  does. A physical loop (a bind mount of a parent, a hard-linked directory) is a
  `cycle` error, as `du` warns about a circular directory structure.
- **`include_dirs=True`** adds the blocks each directory takes, as `du` does; with it,
  the same byte units as GNU `du -sb` (apparent) and `du -sB1` (disk) are used on Linux.
  The traversal and permission differences below can change reported totals or rows.
- **`one_filesystem=True`** skips entries on another device than the resolved root
  (`du -x`), even when a followed link reaches a file on that device.

```python
import os

from dirsize import scan

os.link("my_project/logo.png", "my_project/logo-copy.png")
usage = scan("my_project")
print(usage.apparent_bytes, usage.files)  # 24150 5
print(scan("my_project", count_links=True).apparent_bytes)  # 44150
```

## Results

All results are frozen dataclasses; `size(by)` returns `disk_bytes` for `"disk"` (the
default) and `apparent_bytes` for `"apparent"`, and raises `ValueError` for anything
else.

- `Usage` (from `scan`): `path`, `apparent_bytes`, `disk_bytes`, `files`, `dirs`,
  `links`, `errors` (a tuple of `ScanError`), `measured` (false when root metadata or
  its directory listing cannot be opened; the totals are then 0) and the property
  `ok` (measured with no error). Failures after opening the listing retain partial
  totals and `measured=True`.
- `DirUsage` (from `iter_dirs`, `largest(kind="dir")`): the same totals for one
  directory's subtree, plus `errors` as a count and `depth` (0 for the root).
  A regular-file root produces one synthetic `DirUsage` with its bytes, `files=1`,
  `dirs=0`, `links=0`, `errors=0` and `depth=0` in both operations.
- `FileUsage` (from `largest`): `path`, `apparent_bytes`, `disk_bytes`, `is_link`.
  A second name of a hard-linked file weighs 0 unless `count_links=True`.

Paths in results are the path you passed joined with the names found, as
`os.scandir` builds them. Results pickle by their public names (`dirsize.Usage`).

```python
from dirsize import largest

(top,) = largest("my_project", 1, by="apparent", kind="dir")
print(top.size("apparent"), top.files, top.dirs, top.depth)  # 24150 4 2 0
```

## Errors

Mistakes in the call are raised at once, before anything is read:

| Problem | Raised |
| --- | --- |
| `path` is not a `str` or `os.PathLike[str]` (bytes paths included) | `TypeError` |
| `on_error` is not `"raise"`, `"ignore"` or a callable | `ValueError` |
| `by` is not `"disk"` or `"apparent"`; `kind` is not `"file"` or `"dir"` | `ValueError` |
| `n` is not an `int` (`bool` included) | `TypeError` |
| `n` is negative | `ValueError` |
| A boolean walk switch is not `True` or `False` | `TypeError` |

A path holding a NUL character raises `ValueError` too. On Windows, paths exceeding
32,767 UTF-16 code units raise `ValueError` immediately, including at the `iter_dirs`
call. Shorter paths can still exceed filesystem limits; those failures follow
`on_error`. String subclasses are normalized to plain text before validation.
Argument error messages describe accepted arguments without quoting supplied values.
`TypeError` from `PathLike` conversion uses the same fixed path-type diagnostic,
with the original context suppressed in formatted tracebacks. Other exceptions
raised by a path conversion hook propagate unchanged.

Problems met while reading the tree are `OSError`s, handled by `on_error`:
`"ignore"` (the default of `scan`, `iter_dirs` and `largest`) goes on, `"raise"` (the
default of `dir_size` and `file_count`) raises the first one, and a callable receives
each one and the walk goes on unless it raises. `scan` also keeps every error in
`Usage.errors`, whatever `on_error` is, and each `DirUsage` counts the errors met in
its subtree. Each kept error is a `ScanError` whose `kind` is:

| Kind | When |
| --- | --- |
| `permission` | a folder or file the account may not read |
| `missing` | a path that vanished during the walk, or a dangling link met with `follow_symlinks=True` |
| `cycle` | a physical directory loop, or a chain of links the system refuses to resolve |
| `other` | anything else, a read error for example |

An unreadable directory in `iter_dirs` or a parent's subtree still counts with its
own size and one error, as `du` counts it. `scan` of a root whose listing cannot be
opened instead returns zero totals and `measured=False`, keeping the error record.

Raised filesystem errors retain their exception family (for example, they can be
caught as `FileNotFoundError`) and metadata such as `args`, `errno`, `strerror`,
`winerror`, `filename`, `filename2` and attached attributes. Built-in containers with
ordinary keys keep their aliases and back-references to the raised error, even in deeply
nested state. Objects with custom behavior remain attached as opaque values. Pickle round-trips and process-pool propagation preserve importable error
families and picklable explicit state. Their `str` and `repr` contain only the error
kind and a redaction notice, including after unpickling. Callback errors, `ScanError`
records and explicitly attached data can contain sensitive input; external formatters
may include attached notes or attributes.

```python
from dirsize import dir_size, scan

usage = scan("my_project/missing")
print(usage.measured, usage.ok, usage.errors[0].kind)  # False False missing
print(dir_size("my_project/missing", on_error="ignore"))  # 0
met = []
print(dir_size("my_project/missing", on_error=met.append), len(met))  # 0 1
try:
    dir_size("my_project/missing")
except FileNotFoundError:
    print("raised")  # raised
```

```python
from dirsize import largest

try:
    largest("my_project", -1)
except ValueError as error:
    print(error)  # n must be zero or more
try:
    largest("my_project", by="size")
except ValueError as error:
    print(error)  # by must be 'disk' or 'apparent'
```

## Streaming and memory

`iter_dirs` yields each directory as soon as its subtree is done: children before
their parent, the root last, siblings in the order the file system lists them. It
holds the stack of open directories and the identities of the directories and
hard-linked files seen; closing the iterator early closes every open directory
listing. `largest` holds at most `n` results; ties keep walk order. `scan`,
`dir_size` and `file_count` hold no per-file data.
The CLI retains all file identities when given several roots so overlapping paths
do not count the same file twice.
`largest(path, 0)` validates arguments without reading the filesystem. The CLI's
`--top 0` traverses all roots and reports errors, while printing no result lines.

```python
from pathlib import Path

from dirsize import iter_dirs

walk = iter_dirs("my_project")
first = next(walk)
print(Path(first.path).name, first.depth)  # lib 2
walk.close()
```

## Command line

```
dirsize [-s | --top N | --json] [-A] [-h] [-x] [-L] [-l] [PATH ...]
```

| Option | Meaning |
| --- | --- |
| (none) | one line per directory, children first, disk usage in bytes |
| `-s`, `--summarize` | one total per path |
| `--top N` | the N largest files of each path, biggest first |
| `--json` | one JSON document for all paths |
| `-A`, `--apparent-size` | apparent sizes instead of disk usage |
| `-h`, `--human-readable` | sizes such as `1.5K` or `20M` |
| `-x`, `--one-file-system` | skip entries on other devices |
| `-L`, `--dereference` | follow symlinks and junctions |
| `-l`, `--count-links` | count hard-linked files every time |
| `--version`, `--help` | print and exit |

Lines are `size<TAB>path`, as `du` prints them, with sizes in bytes. Paths default to
`.`. Directories always include their own blocks (as `du` does), so on Linux the output
uses the same byte units as `du -B1`, `du -sB1`, `du -b` and `du -sb` (with `-A`). The
traversal differences below can change reported totals or rows. A hard link or a directory
shared by several paths counts only under the first by default. Command
line paths are resolved when they are links, like `du -D`.
With `-l`, repeated file arguments are counted every time; directories are still
entered once. In JSON mode an already-counted root has `measured=false` and zero
totals, preserving one entry per argument.

`-h` follows GNU `du -h` exactly: powers of 1024, the letters `K M G T P E Z Y R Q`,
one decimal below 10, rounded up (`1025` bytes print as `1.1K`), plain bytes below
1024, and a point regardless of the locale.

`--json` prints `{"version": 1, "paths": [...]}`, one entry per path with `path`,
`apparent_bytes`, `disk_bytes`, `files`, `dirs`, `links`, `errors` (a list of
`{"path", "kind", "message"}`) and `measured`. The `-A` and `-h` options do not change
it.

Errors go to standard error as `dirsize: KIND filesystem error (path redacted)`
and are flushed immediately. Usage errors describe accepted options without echoing
supplied values. JSON records and normal result lines retain complete paths. The
exit status is 0 when everything was read, 1 when anything failed or the reader of
standard output went away (even from `--help` or `--version`), and 2 for a usage error. A
file name the output cannot encode is printed as its raw bytes on POSIX, as `du`
does, or with backslash escapes.

## Type aliases

`ErrorKind`, `Measure` and `OnError` remain ordinary typing aliases. Each has a
name-specific attribute docstring in the source with an executed example. This is
the documentation convention for these three names: their runtime `__doc__` is
owned by Python's shared typing objects and is not replaced.

- `ErrorKind` is `Literal["permission", "missing", "cycle", "other"]`, the type of
  `ScanError.kind`. Example: `kind: ErrorKind = "missing"`.
- `Measure` is `Literal["disk", "apparent"]`, the selector for `size` and `largest`.
  Example: `measure: Measure = "apparent"`.
- `OnError` is `Literal["raise", "ignore"] | Callable[[OSError], None]`.
  Example: with `errors: list[OSError] = []`, `policy: OnError = errors.append`.

## Differences from GNU du

- `dirsize` resolves a command line link (`du -D`); plain `du` measures the link.
- A directory is entered at most once, even with `-l`. GNU `du -l` can count a
  directory reached again through another name, such as a followed symlink or a repeated
  root argument, unless it would re-enter an ancestor.
- When the root directory cannot be listed, `dirsize -s` omits its row and exits 1.
  GNU `du -s` can print a row for the root's own size while also exiting 1.
- Windows junctions and other name surrogate reparse points are links.
- The MSYS port of GNU du estimates resident NTFS file allocation differently;
  dirsize uses Windows FILE_STANDARD_INFO directly (8 bytes for a one-byte resident
  file on the tested NTFS volume, compared with 1,024 from MSYS du 8.32).
- `--top` and `--json` have no `du` counterpart.

## Upgrading from 0.2.0

Upgrade from PyPI 0.2.0 with `python -m pip install --upgrade dirsize`. New
pickles use the public result class names; 0.2.0 result pickles still load.

- `largest` now raises `TypeError` for an `n` that is not an `int` (a `bool` included),
  and is typed per `kind` (`list[FileUsage]` or `list[DirUsage]`).
- `DirUsage.size` raises `ValueError` for an unknown `by` instead of returning the
  apparent size; `Usage` and `FileUsage` gained the same `size(by)`.
- `Usage.ok` is false for a path that was not measured.
- Bytes paths raise `TypeError` instead of producing bytes in the results.
- Walk switches now reject non-boolean inputs with `TypeError`.
- An unreadable subdirectory now yields its own `DirUsage` (one error, its own blocks
  with `include_dirs`) and counts in its parent's `dirs`, as `du` lists it.
- A symlink loop is a `cycle` error on Windows too.
- Repeated CLI file arguments are skipped unless `-l` is selected.
- The command line prints errors as they happen, shares hard links and folders across
  paths in `--top` as in the other modes, prints exact `-h` sizes beyond 2**53 bytes
  and the units after `E`, ends quietly with status 1 when its output pipe closes, and
  prints names its output cannot encode instead of failing.
