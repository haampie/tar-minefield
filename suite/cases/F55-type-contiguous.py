r"""A contiguous file, typeflag `7`.

The archive has one member `a` (typeflag `7`) containing `a\n`.

In POSIX, typeflag `7` is reserved for files with a [high-performance attribute][high-performance], intended for [contiguous files][contiguous-files] stored in consecutive disk blocks.
[Implementations without such extensions][contiguous] should treat it as a regular file, and readers that do not recognize typeflag `7` extract it [as a regular file][unknown-type] as well.
Whether extracted as a contiguous file or a regular file, the result is `a` with its contents, so the default policy tolerates it.
A reader that skips the member extracts nothing.

Seen in: none of the scanned tarballs.
See also: F16, an unknown typeflag with a size.
"""
F = lambda path, contents: {"path": path, "kind": "file", "contents": contents, "executable": False}

VERDICT = "tolerate"
ID = "F55"
FEATURES = ["type.contiguous"]
TREE = [F("a", b"a\n")]


def build(a):
    a.header(b"a", b"7", 2, note="a contiguous file")
    a.data(b"a\n")
    a.end()
