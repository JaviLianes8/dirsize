# dirsize 1.0.0 certification report

Reviewed revision: `0defe2f990bfefeeb635c01b2f1442c32916fe85`. This report is not shipped in either distribution file.

## Final scorecard

| Item | Result | Evidence |
| --- | --- | --- |
| 1 | PASS | 12 public names, call signatures, defaults and aliases match the installed PyPI 0.2.0 baseline. Four records serialized with 0.2.0 open in 1.0. |
| 2 | PASS | The exact export list resolves from `dirsize`. Its examples only use that public surface. |
| 3 | PASS | Eight README and GUIDE blocks and 55 public/source doctests in 23 cases; six CLI vectors on both launchers. |
| 4 | PASS | Strict mypy passed for the 14 source files and the 46-file full check; the wheel ships `py.typed`. |
| 5 | PASS | Bounded argument and scan errors, partial totals, correct exit codes, and private exception snapshots that preserve aliases without rewriting the original. |
| 6 | PASS | 1,120 contracts cover directory walking and pruning, disk and apparent sizes, links, device/permission rules, errors, CLI and the installed consumer. |
| 7 | PASS | Three pinned primary snapshots match exactly; real GNU du/numfmt and direct Win32 allocation checks are summarized below. |
| 8 | PASS | Fresh external wheel and sdist installs; actual update from PyPI 0.2.0, both CLI and historical records checked. |
| 9 | PASS | Nonrecursive graph and directory probes; deterministic visits, cleanup and four real closed pipes. |
| 10 | PASS | Seven native Windows builds plus Ubuntu 3.14.4 under WSL. All installed tests passed with platform or Python feature skips explicitly accounted for. |
| 11 | PASS | Strict Twine exit 0 for both exact archives. README examples and the measured-only summary rule verified. |
| 12 | PASS | Dated changelog records the compatibility checks, filesystem behavior and CLI fixes. |
| 13 | PASS | Version 1.0.0, Production/Stable, Python 3.10 to 3.14, MIT, project links and keywords, no runtime requirements. |
| 14 | PASS | All 20 wheel RECORD entries and 59 regular source files; MIT license and typing marker included, raw source snapshots and release report excluded. |
| 15 | PASS | Ruff format, Ruff lint, source mypy, full mypy and pytest passed separately. Largest source file: 155 lines. |
| 16 | PASS | The separate reviewer checked the exact revision, three sources, both archives, eight installed runs and both mutation replays. All five lenses passed and no product findings remain. |
| 17 | Ready | [PR #3](https://github.com/JaviLianes8/dirsize/pull/3) from `release/1.0.0`. Merge and distribution are recorded separately. |
| 18 | PASS | 25 deliberate changes each failed a named contract; restored sources verified. |
| 19 | PASS | Five separate lenses checked the same revision; see below. |

## Interpreter results

| Platform and CPython | Passed | Skipped | Time | Clean wheel, PyPI upgrade and archive |
| --- | ---: | ---: | ---: | --- |
| Windows 3.10.19 | 1,026 | 94 | 33.82 s | PASS |
| Windows 3.11.9 | 1,056 | 64 | 31.73 s | PASS |
| Windows 3.12.12 | 1,056 | 64 | 27.33 s | PASS |
| Windows 3.13.2 | 1,056 | 64 | 40.27 s | PASS |
| Windows 3.13.17 | 1,056 | 64 | 26.05 s | PASS |
| Windows 3.14.2 | 1,056 | 64 | 30.98 s | PASS |
| Windows 3.14.2t (GIL disabled) | 1,056 | 64 | 32.35 s | PASS |
| Ubuntu WSL 3.14.4 (unprivileged) | 1,085 | 35 | 13.81 s | PASS |

All runs collected 1,120 tests. Across eight runs, 8,447 passed and 513 were
skipped for the reasons below. There were no failures or deselections. Windows
does not run 60 POSIX GNU du comparisons, three POSIX filesystem controls and
one POSIX sparse case. Python 3.10 additionally lacks exception notes (30
checks). Ubuntu skips 35 Windows-specific checks; all three real POSIX controls
ran, including an actual unlistable root and a followed entry on another device.

## Independent checks

| Lens | Result | Evidence |
| --- | --- | --- |
| A | PASS | Public call behavior unchanged; real 0.2.0 wheel and four trusted records across protocols 0 to 5; examples and CLI summary, JSON and line behavior checked. |
| B | PASS | 53 of 62 mixed GNU du comparisons identical; nine deliberate repeat-directory differences. Six of eight permissions cases identical; two documented summary differences. Both real devices agree with GNU under `-xL`. 169 GNU numfmt and ten Win32 allocation checks pass. |
| C | PASS | 110-file known-answer tree, 35 invalid inputs, four closed pipes, early cleanup, actual partial permissions and a deterministic 1,400-level walk. Exception state up to 3,000 levels and a shared graph at depth 1,200 preserved aliases without user callbacks. |
| D | PASS | Exact archives and source inventory, three fresh installs including actual PyPI upgrade, four historical records, both CLI, 18 closed pipes, and the independent installed matrix audit. Linux contributors can skip an unavailable optional oracle, but explicit invalid commands fail. |
| E | PASS | 21 independently chosen mutations detected by the shipped contracts; 85 selected tests passed before and after without skips. The ordinary set and frozenset cases catch both prior gaps under all six serialization protocols. |

## Filesystem and upstream checks

The reference manifest pins GNU coreutils v9.5, Microsoft FileStandardInfo at
`0797841e74f7d55cba99a08948b601604799ef07`, and CPython `v3.14.4` os
documentation. The three reference lengths and SHA-256 digests were verified
on fresh downloads. Live GNU du 9.7 was run independently on Ubuntu. Between
two real devices, the unrestricted fixture measured 28 bytes in both
programs; with `-xL` it measured 5 bytes in both programs.

The known differences are deliberate: directory identities are still visited
once under `-l`, and an unreadable root has no row in summary output rather
than a zero-size row. On NTFS, direct Win32 allocation agreed for ten files
including a sparse file (8,388,633 logical bytes and 131,072 allocated bytes);
hard links and junctions were also exercised.

## Build and installation

- Wheel: `8dfc482236b764b819a1674b070d7180a87d55855ef229fe4011b86fd97e34f0`.
- Source archive: `5cfc17b5e50a818b58f39a4f5f821943fbbd53a0cf70cb7d2d0fb7ceb50eedc3`.
- Real PyPI 0.2.0 wheel: `b671662e2a515c823f2af86db074d38bdfe4ef260bf4a58cd07ddba186da50ae`.

The release archives reproduced byte for byte from the reviewed checkout on
the same Windows interpreter. A separate install from the source distribution
reproduced all 20 expanded wheel payloads. Version 0.2.0 was downloaded from
PyPI and verified by hash, then removed by the upgrade to the audited 1.0.0
wheel. Tests used records created locally with the old version.

The Ubuntu-built sdist is byte-identical to the Windows sdist. All 20 expanded
Ubuntu wheel members match the Windows wheel, including RECORD. Normalizing
the ZIP creator-platform field alone makes the raw wheel bytes identical.

## Deliberate mutations (item 18)

Each change was applied and restored separately. The test named in each row
failed with that change in place. The selected tests passed on the original
source and after restoration.

| ID | Deliberate bug | Contract that failed |
| --- | --- | --- |
| M01 | drop the direct child directory from totals | `tests/test_contract_accounting.py::test_directory_allocation_includes_root_and_child` |
| M02 | count linked storage twice | `tests/test_cli.py::test_hard_link_shared_by_two_paths_counts_once` |
| M03 | lose child error counts | `tests/test_errors.py::test_nested_errors_add_up_to_the_root` |
| M04 | lose unfollowed link counts | `tests/test_links.py::test_junction_is_not_entered_by_default` |
| M05 | fail to resolve the root symlink | `tests/test_contract_io.py::test_root_symlink_stat_is_resolved_before_selecting_file_or_directory` |
| M06 | double the POSIX allocation unit | `tests/test_disk.py::test_posix_disk_bytes_are_512_byte_blocks` |
| M07 | add a byte to allocated Windows storage | `tests/test_contract_native.py::test_allocation_queries_close_each_acquired_handle` |
| M08 | mark an unmeasured result as successful | `tests/test_contract_values.py::test_usage_defaults_and_ok_are_independent` |
| M09 | return the wrong error family for a negative limit | `tests/test_docs.py::test_every_doc_example_prints_what_its_comments_say[GUIDE-5]` |
| M10 | rank the smallest entries first | `tests/test_cli.py::test_top_lists_the_largest_files` |
| M11 | round in decimal units | `tests/test_human.py::test_human_format` |
| M12 | misclassify missing file errors | `tests/test_errors.py::test_error_kinds_are_classified` |
| M13 | lose the depth increment for child directories | `tests/test_contract_io.py::test_closing_a_partial_walk_releases_all_listings` |
| M14 | accept bool as a limit | `tests/test_contract_values.py::test_largest_rejects_non_integer_counts` |
| M15 | discard a falsey explicit output stream | `tests/test_release_regressions.py::test_an_explicit_falsey_stream_is_used` |
| M16 | return success when help or version has no output reader | `tests/test_release_regressions.py::test_stdout_with_no_reader_stops_every_cli_mode` |
| M17 | leave original exception identities in recursive state | `tests/test_release_regressions.py::test_recursive_filesystem_metadata_refers_to_the_safe_error` |
| M18 | discard exception args during pickle | `tests/test_contract_exception_transport.py::test_raised_errors_pickle_with_metadata_and_redaction` |
| M19 | coerce untyped directory-inclusion values silently | `tests/test_release_regressions.py::test_public_options_reject_non_boolean_values_eagerly` |
| M20 | leak a null descriptor after a failed redirect | `tests/test_release_regressions.py::test_silencing_releases_its_owned_descriptor_on_failed_redirect` |
| M21 | repeat explicit regular-file roots | `tests/test_contract_io.py::test_cli_repeated_file_root_is_counted_once` |
| M22 | enforce device boundaries only for directories | `tests/test_device_oracle.py::test_device_boundary_checks_resolved_files_before_accounting` |
| M23 | rebuild dictionaries that contain opaque keys | `tests/test_deep_error_state.py::test_an_opaque_key_does_not_run_during_error_rebinding` |
| M24 | leave original members in a frozen set | `tests/test_deep_error_state.py::test_set_and_frozenset_back_references_survive_pickle` |
| M25 | leave original members in a mutable set | `tests/test_deep_error_state.py::test_set_and_frozenset_back_references_survive_pickle` |
