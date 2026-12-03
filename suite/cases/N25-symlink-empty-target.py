"""A symlink with an empty target.

The archive has one symlink, `link`, whose linkname field is empty.

A symlink to the empty string cannot be created on most systems.
In [POSIX][symlink], it is allowed: the target is stored in the linkname field, and `symlink()` [takes it as a string][symlink-string], not a pathname; when the system refuses to create it, a ["diagnostic message"][cannot-create] is written.
The extracted tree depends on the system: either a symlink `link` with an empty target, or nothing.

Decision point: whether a link with an empty target is a link.
Seen in: none of the scanned tarballs.
"""

VERDICT = "reject"
ID = "N25"
FEATURES = ["symlink.empty-target"]


def build(a):
    a.symlink(b"link", b"", note="a symlink whose target is empty")
    a.end()
