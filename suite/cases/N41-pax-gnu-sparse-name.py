"""A pax `GNU.sparse.name` on a file that is not sparse, after a `path`.

The archive has a file whose pax header contains `path=path-name` followed by `GNU.sparse.name=sparse-name` (with no other GNU sparse records), and whose ustar header gives the name `header-name`.

In GNU's pax sparse format, `GNU.sparse.name` holds the real filename of a sparse member.
In POSIX, vendor keywords are [implementation extensions][keyword-extension] whose behavior is not defined by the standard.
Applying `GNU.sparse.name` unconditionally (by priority or by position in the header) extracts `sparse-name`, applying it only to sparse files extracts `path-name`, and ignoring both records extracts `header-name`.

Decision point: whether `GNU.sparse.name` applies to a file that is not sparse.
Seen in: none of the scanned tarballs.
See also: N36, a sparse file in GNU's pax format.
"""

VERDICT = "reject"
ID = "N41"
FEATURES = ["pax.gnu-sparse"]


def build(a):
    a.pax([(b"path", b"path-name"), (b"GNU.sparse.name", b"sparse-name")])
    a.file(b"header-name", b"which name?\n")
    a.end()
