"""A size of 512 in base-256.

The archive has a 512-byte file `a` whose size field uses GNU base-256 encoding: a leading `0x80` byte followed by 512 as an 11-byte big-endian integer.

File sizes of 8 GiB or more overflow the 11-digit octal size field.
In pax, they go in a `size` record; in GNU's format, they are encoded in base-256, marked by `0x80` in the first byte.
Base-256 is an extension: [POSIX][zero-filled] numeric fields are octal, and a reader without base-256 support cannot mistake `0x80` for octal.
The default policy tolerates this case because it has only one reading (512).
It stands in for 8 GiB+ files that would be too large for a test archive.

Seen in: none of the scanned tarballs.
See also: F29 and F30, a negative size and a size past 64 bits, in base-256.
"""
F = lambda path, contents: {"path": path, "kind": "file", "contents": contents, "executable": False}

VERDICT = "tolerate"
ID = "F56"
FEATURES = ["number.size.base256"]
TREE = [F("a", b"a\n" * 256)]


def build(a):
    a.header(b"a", b"0", b"\x80" + (512).to_bytes(11, "big"), note="size 512, in base-256")
    a.data(b"a\n" * 256)
    a.end()
