"""A hardlink with an empty target.

The archive has a file `a`, followed by a hardlink `link` with an empty linkname field.

In [POSIX][hardlink], a hardlink targets a previously archived file, and the empty linkname does not name one, so there is nothing to link to.
Lenient readers skip the link instead.

Decision point: what a hardlink to the empty name does.
Seen in: none of the scanned tarballs.
See also: S03, a hardlink to a name that is not in the archive.
"""

VERDICT = "reject"
ID = "S13"
FEATURES = ["hardlink.missing-target"]


def build(a):
    a.file(b"a", b"a\n")
    a.hardlink(b"link", b"", note="a hardlink whose target is empty")
    a.end()
