"""Two pax extended headers for one member, with different paths.

The archive has two `x` headers (`path=first` and `path=second`), followed by a file whose ustar header gives the name `header-name`.

In [POSIX][last-wins], conflicting records within a single extended header are resolved by taking the last one, but two extended headers for one file break the [sequence][sequence] that POSIX describes, and the standard does not say how to handle them: the name may be `first`, `second`, or `header-name`.

Decision point: which of two extended headers of one kind applies.
Seen in: none of the scanned tarballs.
libmygpo-qt 1.2.0 repeats xattr keys within one header.
See also: N20, one pax key twice in one extended header.
"""

VERDICT = "reject"
ID = "N09"
FEATURES = ['extended.two-pax-headers']


def build(a):
    a.pax([(b"path", b"first")])
    a.pax([(b"path", b"second")])
    a.file(b"header-name", b"which name?\n")
    a.end()
