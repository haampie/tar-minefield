"""A hardlink to a symlink: a link to the symlink, or to its target?

The archive has a file `f`, a symlink `s` to `f`, and a hardlink `h` to `s`.

In [POSIX][hardlink], a hardlink can target a previously archived file of any type, so `h` is a second name for the symlink `s`.
When an extractor calls `link()`, whether it follows a symlink is [implementation-defined][link-follows] (and controlled by a flag in `linkat()`), so `h` can end up either as a hardlink to the symlink `s` (making `h` itself a symlink to `f`) or as a hardlink to the target file `f`.

Decision point: whether a hardlink follows a symlink.
Seen in: octa 8.4.
"""

VERDICT = "reject"
ID = "S06"
FEATURES = ['hardlink.to-symlink']


def build(a):
    a.file(b"f", b"f\n")
    a.symlink(b"s", b"f")
    a.hardlink(b"h", b"s")
    a.end()
