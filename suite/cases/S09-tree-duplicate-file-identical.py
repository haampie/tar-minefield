"""The same file twice, with the same contents.

The archive has two files named `a`, with the same contents.

Whether an extractor keeps the first copy or overwrites it with the second, the extracted tree is the same.
This is the common form of duplicate files in release tarballs, where a file is accidentally archived twice.
A strict extractor may reject any repeated path even if the contents are identical.

Decision point: whether a repeated regular file is accepted or rejected.
Seen in: tarballs of `cabal sdist`, such as string-conversions 0.4.0.1 and multipart 0.2.1.
See also: S07, the same file twice, with different contents.
"""

F = lambda path, contents: {"path": path, "kind": "file", "contents": contents, "executable": False}

VERDICT = "tolerate"
ID = "S09"
FEATURES = ["tree.duplicate.file-file"]
TREE = [F("a", b"same\n")]


def build(a):
    a.file(b"a", b"same\n")
    a.file(b"a", b"same\n")
    a.end()
