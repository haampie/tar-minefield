"""A symlink to a directory, then a directory of the same name.

The archive has a directory `target/`, a symlink `a` to `target`, and a directory `a/`.

Because `a/` ends in a slash, pathname resolution [follows][symlink-followed] the symlink `a` to the existing directory `target`, where extracting an [already existing directory][dir-exists] is a no-op and leaves `a` as a symlink.
At the same time, [POSIX][file-type] says each member is extracted with its archived file type, so a reader that checks `a` without following the symlink either replaces `a` with a directory or fails because the symlink already exists.

Decision point: whether a directory member follows a symlink in its place.
Seen in: none of the scanned tarballs.
See also: S10, a symlink, then a file of the same name.
"""

VERDICT = "reject"
ID = "S14"
FEATURES = ["tree.duplicate.symlink-dir"]


def build(a):
    a.directory(b"target/")
    a.symlink(b"a", b"target")
    a.directory(b"a/")
    a.end()
