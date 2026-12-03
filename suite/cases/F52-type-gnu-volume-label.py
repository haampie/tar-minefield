"""A GNU volume label, typeflag `V`: a file, or skipped?

The archive has a GNU-format volume label header (typeflag `V`) named `label` with size 0, followed by a file `a`.

In GNU's format, typeflag `V` stores an archive label rather than a file.
In POSIX, typeflags `A` to `Z` are reserved for [custom implementations][custom-type], and members of an unrecognized typeflag are extracted [as regular files][unknown-type].
A reader that skips the label extracts only `a`, while one that extracts it as a regular file creates an empty file `label` alongside `a`.

Decision point: whether a volume label is extracted.
Seen in: none of the scanned tarballs.
See also: F16, an unknown typeflag with a size.
"""

VERDICT = "reject"
ID = "F52"
FEATURES = ["type.unknown-V"]
GNU = dict(magic=b"ustar ", version=b" \0")


def build(a):
    a.header(b"label", b"V", 0, note="a volume label", **GNU)
    a.file(b"a", b"a\n", **GNU)
    a.end()
