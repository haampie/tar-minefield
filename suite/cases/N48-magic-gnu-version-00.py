r"""A prefix in a header with the magic `"ustar "` and the version `"00"`: part of the name, or not?

The archive has one file whose header has the name `a`, the prefix `p`, magic `"ustar "` and version `"00"`.

In ustar, the pathname is the [prefix][prefix], `/`, and the name.
GNU's format uses a similar magic (`"ustar  \0"` across the 8 magic and version bytes), but has no prefix field.
Because `"ustar 00"` matches neither format, a reader that checks the magic before reading the prefix extracts `a` (as a GNU or v7 header), while one that reads the prefix regardless extracts `p/a`.

Decision point: which magic and version make the prefix part of the name.
Seen in: none of the scanned tarballs.
See also: N04, a name split by the ustar prefix, and N11, a GNU header with times where ustar has its prefix.
"""

VERDICT = "reject"
ID = "N48"
FEATURES = ["magic.other"]


def build(a):
    a.file(b"a", b"a\n", magic=b"ustar ", version=b"00", prefix=b"p",
           note="GNU's magic, the version of POSIX, and a prefix")
    a.end()
