r"""A pax extended header without magic: a header, or a file?

The archive has a header of typeflag `x`, with no magic or version, whose payload is the record `path=renamed`, followed by a file with POSIX magic and the ustar name `header-name`.

In POSIX, ustar and pax headers carry the [magic][magic] `"ustar\0"`.
Without magic on the `x` header, a reader that parses it as an extended header extracts `renamed`, while one that does not extracts `header-name`.

Decision point: whether a header without magic may be an extended header.
Seen in: none of the scanned tarballs.
See also: F39, a pax header after a v7 header.
"""

VERDICT = "reject"
ID = "F54"
FEATURES = ["format.pax-after-v7"]

RECORD = b"16 path=renamed\n"


def build(a):
    a.header(b"PaxHeader", b"x", len(RECORD), magic=b"", version=b"",
             note="no magic and no version")
    a.raw(RECORD, "data: pax records")
    a.file(b"header-name", b"which name?\n")
    a.end()
