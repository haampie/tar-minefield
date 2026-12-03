"""A member written through a symlink that points inside the destination.

The archive has the directories `d` and `x`, a symlink `x/l` to `../d`, and a file `x/l/f`.

In [POSIX][resolution], files are created by pathname resolution, which [follows][symlink-followed] `x/l` and writes `d/f` inside the destination directory.
A reader that refuses to traverse symlinks fails or skips `f`, while one that defers symlink creation until after regular files first creates `x/l` as a real directory for `x/l/f` and then fails when creating the symlink.
The default policy rejects this case, as it rejects any archive that writes through a symlink: staying inside the destination requires resolving every link at every write.

Decision point: whether a member may be written through a symlink.
Seen in: none of the scanned tarballs.
See also: S10, a file at the path of a symlink, and S11, a member written through a symlink that points out of the destination.
"""

VERDICT = "reject"
ID = "S19"
FEATURES = ["tree.through-symlink"]


def build(a):
    a.directory(b"d")
    a.directory(b"x")
    a.symlink(b"x/l", b"../d")
    a.file(b"x/l/f", b"f\n", note="written through x/l, to d/f")
    a.end()
