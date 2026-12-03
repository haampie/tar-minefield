"""A hardlink to `./a`, where the member is named `a`.

The archive has a file `a`, followed by a hardlink `h` whose target is `./a`.

In POSIX, a hardlink links to a [previously archived][hardlink] file named in its [linkname][linkname] field.
POSIX does not specify whether the target must match an earlier member's literal name or can be an equivalent path.
A reader that resolves `./a` as a path links `h` to `a`, while one that matches member names literally finds no target and fails.

Decision point: whether the target of a hardlink is a path or the name of a member.
Seen in: none of the scanned tarballs.
See also: S03, a hardlink to a member that is not in the archive, and N06, the name `./a`.
"""

F = lambda path, contents: {"path": path, "kind": "file", "contents": contents, "executable": False}

VERDICT = "tolerate"
ID = "S16"
FEATURES = ["hardlink.target-spelled-differently"]
TREE = [F("a", b"a\n"), F("h", b"a\n")]


def build(a):
    a.file(b"a", b"a\n")
    a.hardlink(b"h", b"./a", note="the target spelled ./a")
    a.end()
