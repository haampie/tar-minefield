"""A symlink, then a file of the same name: replace the link, or write through it?

The archive has a symlink `a` to `target`, followed by a file `a`.

In [POSIX][resolution], files are created by pathname resolution, which follows a symlink, while each member is also extracted with its [archived file type][file-type].
Extracting the file either replaces the symlink `a` or writes through it to `target`.

Decision point: whether writing a member follows a symlink in its place.
Seen in: none of the scanned tarballs.
"""

VERDICT = "reject"
ID = "S10"
FEATURES = ['tree.duplicate.symlink-file']


def build(a):
    a.symlink(b"a", b"target")
    a.file(b"a", b"written to a, or to target?\n")
    a.end()
