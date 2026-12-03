"""The same file twice, with different contents: the last copy overwrites the first.

The archive has two files named `a`: the first contains `first`, the last `last`.

In POSIX, the read-mode rules never state explicitly that a later member replaces an earlier one.
The normative output rule says only that existing files [shall be overwritten only when][overwritten] permission, modification-time and invalid-value tests allow it, and the informative application usage says implementations [are permitted to overwrite][overwrite] duplicate members.
Write mode with `-a` and `-u` [supersedes][update-append] an earlier member by appending to the archive, `-n` selects only the [first matching member][first-match], and `-k` exists to [prevent overwriting][no-overwrite]; together these presuppose that extraction overwrites by default and keeps the last copy (`last`).
Traditional tar extractors follow that convention, while strict extractors may reject duplicate paths altogether.

Decision point: whether a duplicate regular file overwrites the earlier copy or is rejected.
Seen in: fish 4.7.1, where `Cargo.toml` and `Cargo.lock` are appended again without their last newline, and logstash 8.15.2, where `build.rb` is first a license header and last the build's date and commit.
See also: S09, the same file twice, with the same contents.
"""

F = lambda path, contents: {"path": path, "kind": "file", "contents": contents, "executable": False}

VERDICT = "tolerate"
ID = "S07"
FEATURES = ["tree.duplicate.file-file"]
TREE = [F("a", b"last\n")]


def build(a):
    a.file(b"a", b"first\n", note="the first copy")
    a.file(b"a", b"last\n", note="the last copy")
    a.end()
