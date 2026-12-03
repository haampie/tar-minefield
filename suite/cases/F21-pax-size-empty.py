"""An empty pax `size`, which in POSIX removes the size rather than giving one.

The archive has a file `a` with size 512 in its ustar header and an empty `size=` record in its pax header, followed by an empty file `smuggled`.

In [POSIX][empty-value], an empty pax value deletes the corresponding attribute, including the ustar field, which is then [ignored][corresponding].
That leaves `a` with no size at all, while under POSIX's precedence rules the attribute is [assigned][x-assigned] the pax value or [determined from the ustar header][header-fallback] (512).
A reader may reject `a` for having no size, treat the empty string as 0 and extract `smuggled`, or fall back to 512 and consume `smuggled`'s header as `a`'s data.

Decision point: what an empty pax size means: no size, a size of 0, or the header's size.
Seen in: none of the scanned tarballs.
"""

VERDICT = "reject"
ID = "F21"
FEATURES = ["pax.empty-value.size", "pax.invalid-size"]


def build(a):
    a.pax([(b"size", b"")], note="size=, which removes the size")
    a.header(b"a", b"0", 512, note="size 512")
    a.file(b"smuggled", b"", note="the data of a, to an implementation that takes the header's size")
    a.end()
