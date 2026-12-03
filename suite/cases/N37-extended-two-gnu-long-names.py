"""Two GNU long names for one member: the first, the last, or the header's?

The archive has two GNU long name headers (`first` and `second`), followed by a file with GNU magic and `header-name` in its ustar name field.

GNU's format does not define what two consecutive long name headers mean.
In POSIX, typeflags `A` to `Z` are reserved for [custom implementations][custom-type], and members of an unrecognized typeflag are extracted [as regular files][unknown-type].
Readers that support GNU long names may extract the file as `first`, `second`, or `header-name` (discarding both).
A reader that applies the first long name to the second header instead extracts a file `first` containing `second`, followed by `header-name`.

Decision point: which of two GNU long names applies.
Seen in: none of the scanned tarballs.
See also: N09, two pax extended headers for one member.
"""

VERDICT = "reject"
ID = "N37"
FEATURES = ["extended.two-gnu-long-names"]
GNU = dict(magic=b"ustar ", version=b" \0")


def build(a):
    a.gnu_long(b"first")
    a.gnu_long(b"second")
    a.file(b"header-name", b"which name?\n", **GNU)
    a.end()
