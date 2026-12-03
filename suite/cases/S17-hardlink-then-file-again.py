"""A file, a hardlink to it, then the file again: does the link keep the first contents?

The archive has a file `a` containing `first`, a hardlink `b` to `a`, and a second file `a` containing `second`.

A [hardlink][hardlink] is a second name for a previously archived file, and an existing file [can be overwritten][overwrite].
In POSIX, it is not specified whether overwriting writes into the existing file in place or replaces it with a new one.
Overwriting `a` in place leaves `a` and `b` one file, so `b` contains `second`; replacing `a` leaves `b` linked to the old file containing `first`.
In either case `a` contains `second`.

Decision point: whether a file is overwritten in place or replaced.
Seen in: none of the scanned tarballs (87 have the same file twice, but none of those has a hardlink).
See also: S07, the same file twice with different contents, and S15, a file, then a hardlink of the same name.
"""

VERDICT = "reject"
ID = "S17"
FEATURES = ["hardlink.target-overwritten"]


def build(a):
    a.file(b"a", b"first\n")
    a.hardlink(b"b", b"a")
    a.file(b"a", b"second\n", note="a again, with other contents")
    a.end()
