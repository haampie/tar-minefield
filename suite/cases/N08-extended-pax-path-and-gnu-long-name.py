"""A pax `path` and a GNU long name for one member, and a third name in its header.

The archive has a GNU long name header for `from-gnu`, a pax header with `path=from-pax`, and a file whose ustar header gives the name `from-header`.

Neither POSIX nor GNU's format specifies how the two extensions interact, so nothing determines which of the three names wins: `from-pax`, `from-gnu` or `from-header`.

Decision point: which of several sources gives a member its name.
Seen in: none of the scanned tarballs.
"""

VERDICT = "reject"
ID = "N08"
FEATURES = ['extended.pax-path-and-gnu-long-name']


def build(a):
    a.gnu_long(b"from-gnu")
    a.pax([(b"path", b"from-pax")])
    a.file(b"from-header", b"which name?\n")
    a.end()
