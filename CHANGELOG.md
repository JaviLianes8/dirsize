# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [1.0.0] - 2026-12-10

First stable release, upgrading PyPI 0.2.0. The public API is the twelve
names of 0.2.0, now promised to stay compatible for the whole 1.x series: `scan`,
`iter_dirs`, `largest`, `dir_size`, `file_count`, `Usage`, `DirUsage`, `FileUsage`,
`ScanError`, `ErrorKind`, `Measure` and `OnError`, with the `dirsize` command and
`python -m dirsize`. The counting rules, errors, command line and JSON document are
described in GUIDE.md.

### Added

- Result records pickled by 0.2.0 can be read after upgrading. New pickles refer to
  the public class names.
- `Usage.size(by)` and `FileUsage.size(by)`, as `DirUsage` already had.
- `largest` is typed per `kind`: `list[FileUsage]` for files, `list[DirUsage]` for
  directories.
- Public functions, result classes and methods have runnable example docstrings.
  The three typing aliases have individual source attribute docstrings with tested
  examples, preserving Python's shared runtime typing objects. The GUIDE describes
  exact counting rules, platform details, errors and the command line.
- Contracts cover hard links in `iter_dirs`, nonzero directory allocation, device
  boundaries in `largest`, callback typing, Windows error classification and native
  handle cleanup, bare error messages, escaped CLI output and immediate error flushing.
- Exception pickle contracts cover false-valued and underscore-prefixed attributes,
  notes, list/set/tuple/bytes/bytearray/frozenset/float values and exact types, and
  shared dictionary/list/set identity across all five public path-taking calls and
  every supported pickle protocol.
- Regular-file roots in `iter_dirs` and `largest(kind="dir")` are documented and
  tested as synthetic `DirUsage` totals with one file and depth zero.
- Results pickle under their public names (`dirsize.Usage`).
- The package exports only its documented public names.

### Changed

- Walk switches accept `True` or `False`, not other values interpreted by truthiness.
- `one_filesystem=True` and `-x` skip all other-device entries, including files
  reached through followed links. The resolved root sets the device.
- All CLI output modes, including help and version, return status 1 if their
  reader closes. A failed descriptor redirect does not expose a second error.
- Pickling a raised filesystem error preserves its importable family, explicit
  metadata and ordinary container back-references without revealing its path in
  `str` or `repr`.
- Arguments are checked at the call, before anything is read: a path that is not a
  `str` or `os.PathLike[str]` (bytes included) raises `TypeError`, a path with a NUL
  character `ValueError`; `largest` raises `TypeError` for an `n` that is not an `int`
  (a `bool` included). On Windows, paths exceeding 32,767 UTF-16 code units raise
  `ValueError` at the call, including `iter_dirs`, before filesystem access.
- Argument and CLI usage errors no longer echo supplied values. Raised filesystem
  errors preserve their exception family and explicit metadata but redact input
  from `str` and `repr`; CLI filesystem diagnostics show only the error kind.
  Callback errors, structured records and normal output retain their full data.
- `DirUsage.size` raises `ValueError` for an unknown `by` instead of returning the
  apparent size.
- `Usage.ok` is false when the path itself was not measured.
- An unreadable subdirectory yields its own `DirUsage` with one error and its own
  blocks (with `include_dirs`), and counts in its parent's `dirs`, as `du` lists it.
- A symlink loop that Windows refuses to resolve is a `cycle` error, as ELOOP is on
  POSIX.
- `iter_dirs` returns a generator; closing it closes every open directory listing.
- The command line prints each error as it happens, and `--top` shares hard links and
  folders across its paths as the other modes do.

### Fixed

- Pickle preserves attached filesystem exception attributes that refer back to
  the exception, including recursive identity and unrelated attached values.
- Raised filesystem errors retain their original `args` and support pickle
  round-trips and process-pool propagation with the exception family, metadata and
  redacted diagnostics preserved.
- Malformed `PathLike` conversions now produce a fixed `TypeError` diagnostic
  without exposing caller-controlled type names or the original exception context.
- Regression contracts cover complete CLI `--top 0` traversal, invalid CLI paths,
  inclusive Windows UTF-16 boundaries and unpaired surrogates, private argument
  diagnostics, redacted repr and tracebacks, and explicit exception metadata.
- `scan` and CLI JSON report `measured=False` with zero totals when a root's
  directory listing cannot be opened, preserving its error record. CLI summaries
  omit these unmeasured roots, as they already do for missing roots.
- CLI `--top 0` now traverses roots and reports filesystem errors even though it
  prints no result lines. `largest(path, 0)` keeps its validation-only behavior.
- String path subclasses, including those returned by `os.PathLike`, are normalized
  before validation and traversal so overridden string hooks cannot interfere.
- Repeated file arguments to the CLI are skipped after their first measurement,
  including files already reached through another root, matching repeated directory
  arguments; `-l` counts file arguments every time.
- `-h` rounded some sizes above 2**53 bytes down, because it used floating point; it
  now follows `du -h` in exact integers (`1152921504606846977` bytes print as `1.1E`),
  and sizes from 1024 EiB up use `Z`, `Y`, `R` and `Q` as `du` does.
- The command line no longer fails with a traceback when its output pipe closes
  (`dirsize | head`): it stops quietly with status 1. It prints file names the output
  cannot encode as raw bytes on POSIX, as `du` does, or with backslash escapes, instead
  of failing.
- Usage error messages are bounded and do not quote invalid arguments.

## [0.2.0]

### Added

- `scan` returns a typed `Usage`: disk and apparent bytes, files, directories,
  links and every error met, as `ScanError` values.
- Disk usage: `st_blocks` on POSIX, the NTFS allocation size on Windows
  (compression, sparse files and tiny files included).
- `iter_dirs` streams per-directory totals, children before parents.
- `largest` returns the biggest files or directories with bounded memory.
- Options `one_filesystem`, `count_links` and `include_dirs`, matching
  `du -x`, `du -l` and the way `du` counts directories.
- The `dirsize` command and `python -m dirsize`, with `-s`, `-A`, `-h`, `-x`,
  `-L`, `-l`, `--top` and `--json`.

### Fixed

- Windows junctions and other reparse points naming another path are no longer
  entered unless `follow_symlinks=True`. A junction pointing at a parent used to
  recurse until the path grew too long.
- A physical directory loop is reported as a `cycle` error by `scan`; a
  followed link back to a parent is skipped silently, as `du -L` does.

### Changed

- `dir_size` and `file_count` on a file path now measure that file instead of
  raising `NotADirectoryError`.
- With `follow_symlinks=True`, a file reached through two links counts once.
- A symlink below the root counts with its own size (`lstat`), as `du` does.

## [0.1.0]

- First release.
- `dir_size`: total size in bytes of a directory tree, with hardlink dedupe.
- `file_count`: number of files in a directory tree.
- `follow_symlinks` option with loop detection, and `on_error` raise, ignore or callback.
