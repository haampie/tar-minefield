"""A hardlink to itself.

The archive has a file `a`, followed by a hardlink `a` to `a`.

In [POSIX][same-entry], extracting a hardlink to the same directory entry is an error.
A lenient reader either unlinks `a` before linking, which leaves nothing to link to, or skips the link and keeps `a`.

Decision point: what a link to itself does to the file.
Seen in: 27 tarballs, among them 18 of NVIDIA's cuDNN binaries in Spack, and xscreensaver 6.12 and atari++ 1.85.
"""

VERDICT = "reject"
ID = "S04"
FEATURES = ['hardlink.to-itself']


def build(a):
    a.file(b"a", b"a\n")
    a.hardlink(b"a", b"a")
    a.end()
