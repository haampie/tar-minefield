"""A regular file with a link target.

The archive has one regular file `a` (typeflag `0`) with `target` in its linkname field.

In [POSIX][linkname], linkname has meaning only for links, and a member is extracted with its [archived file type][file-type], so `a` is a regular file.
A reader that infers the kind from the presence of a linkname would create a link to `target` instead.
The default policy tolerates it, as readers that accept it ignore the linkname and extract the same regular file.

Decision point: whether a linkname makes a member a link.
Seen in: bgen 1.1.7.
"""

F = lambda path, contents: {"path": path, "kind": "file", "contents": contents, "executable": False}

VERDICT = "tolerate"
ID = "K02"
FEATURES = ['linkname.on-file']
TREE = [F("a", b"a file, or a link?\n")]


def build(a):
    a.file(b"a", b"a file, or a link?\n", linkname=b"target")
    a.end()
