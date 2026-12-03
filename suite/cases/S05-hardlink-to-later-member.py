"""A hardlink to a member that comes later.

The archive has a hardlink `h` to `f`, followed by the file `f`.

In [POSIX][hardlink], a hardlink targets a previously archived file.
A streaming reader has nothing to link `h` to yet, whereas one that defers hardlinks until the end of the archive links `h` to `f`.

Decision point: whether the target of a hardlink can be a later member.
Seen in: none of the scanned tarballs.
"""

VERDICT = "reject"
ID = "S05"
FEATURES = ['hardlink.to-later-member']


def build(a):
    a.hardlink(b"h", b"f")
    a.file(b"f", b"f\n")
    a.end()
