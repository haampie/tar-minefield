"""An empty line between two pax records.

The archive has a file whose pax header contains `comment=x`, an extra newline, and `path=renamed`.
The file's ustar header gives the name `header-name`.

A POSIX extended header [consists of records][records] that each start with a decimal [byte length][record-length], which leaves no room for blank lines between them.
A reader that skips the blank line applies `path=renamed`, while one that stops at it or discards the pax header extracts `header-name`.
A reader that takes the extra newline for the start of the next record reads its length one byte too early and truncates the name to `rename`.

Decision point: whether a pax header may have bytes between its records.
Seen in: none of the scanned tarballs.
See also: F36, a record length that is one short.
"""

VERDICT = "reject"
ID = "F49"
FEATURES = ["pax.invalid-length"]

RECORDS = b"13 comment=x\n\n16 path=renamed\n"


def build(a):
    a.header(b"PaxHeader", b"x", len(RECORDS), note="two records, with a newline between them")
    a.raw(RECORDS, "data: a comment, an empty line, and a path")
    a.file(b"header-name", b"which name?\n")
    a.end()
