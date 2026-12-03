"""A size with the digit 9, which is not octal.

The archive has a file `a` with `00000000090` in its size field, followed by an empty file `smuggled`.

In [POSIX][zero-filled], numeric fields are leading-zero-filled octal numbers, and 9 is not an octal digit.
If a lenient reader stops before the 9, the size is 0 and the next block is `smuggled`'s header; if it treats 9 as a digit, the size is 72 (9 × 8) and the next block is `a`'s data.

Decision point: how a numeric field with a digit that is not octal is read.
Seen in: none of the scanned tarballs.
"""

VERDICT = "reject"
ID = "F37"
FEATURES = ['number.size.invalid-character']


def build(a):
    a.header(b"a", b"0", b"00000000090\0", note="size 0 or 72")
    a.file(b"smuggled", b"", note="the data of a, to an implementation that takes 9 as a digit")
    a.end()
