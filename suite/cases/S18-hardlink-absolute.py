"""A hardlink to `/etc/passwd`, in an archive with a member `etc/passwd`.

The archive has a directory `etc`, a file `etc/passwd`, and a hardlink `l` to `/etc/passwd`.

A [hardlink][hardlink] links to a previously archived file, but here its target is an [absolute pathname][absolute], which is not the name of any member.
Normalizing the target by stripping its leading slash links `l` to the extracted `etc/passwd`, whereas following it literally links `l` to `/etc/passwd` outside the destination.

Decision point: whether a hardlink may have an absolute target.
Seen in: not measured, as earlier versions of the scanner dropped the leading slash of the targets of hardlinks: 28 of the scanned tarballs have a hardlink whose target may be absolute.
See also: N12, an absolute name, and S16, a hardlink to `./a`.
"""

VERDICT = "reject"
ID = "S18"
FEATURES = ["hardlink.absolute"]


def build(a):
    a.directory(b"etc")
    a.file(b"etc/passwd", b"the member etc/passwd\n")
    a.hardlink(b"l", b"/etc/passwd", note="a hardlink to an absolute path")
    a.end()
