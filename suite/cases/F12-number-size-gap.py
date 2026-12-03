"""A size with a space among its digits, which reads as two sizes.

The archive has a file `a` whose size field is `000000 1000` (with a space among its digits), followed by an empty file `smuggled`.

In [POSIX][numeric], a numeric field is octal digits terminated by spaces or NULs; it does not say what may follow the terminator.
If a lenient reader stops at the space, the size is 0 and the next block is `smuggled`'s header; if it skips the space, the size is octal 1000 (512) and the next block is `a`'s data.

Decision point: how a numeric field with a space among its digits is read.
Seen in: none of the scanned tarballs.
"""

VERDICT = "reject"
ID = "F12"
FEATURES = ['number.size.gap-in-digits']


def build(a):
    a.header(b"a", b"0", b"000000 1000\0", note="size 0 or 512")
    a.file(b"smuggled", b"", note="the data of a, to an implementation that skips spaces")
    a.end()
