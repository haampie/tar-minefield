"""A GNU long name, then a pax header, then the member: which of them does the long name apply to?

The archive has a GNU long name header for `from-gnu`, a pax header with only an `mtime`, and a file whose ustar header gives the name `from-header`.

GNU long names and pax headers are two ways of extending the next header, and neither format specifies how they interact.
If the long name applies to the following pax header, it is lost and the file is `from-header`; if it carries through to the file member, the file is `from-gnu`.

Decision point: whether a GNU long name applies to the next header or to the next member.
Seen in: none of the scanned tarballs.
"""

VERDICT = "reject"
ID = "N23"
FEATURES = ["extended.gnu-long-and-pax"]


def build(a):
    a.gnu_long(b"from-gnu", note="the name of the next header, or of the next member?")
    a.pax([(b"mtime", b"1")], note="only an mtime")
    a.file(b"from-header", b"which name?\n")
    a.end()
