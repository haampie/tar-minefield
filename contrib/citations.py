"""The sentences of POSIX that the cases rely on, and links to them: to their section of the pax
utility in POSIX.1-2024, or of another page of it, with a text fragment that highlights the
sentence, so that a browser without text fragments still shows the section.

The explanation of a case links words to a sentence by its key, as a reference link of Markdown:
`[POSIX][size-override] says`, which the site makes a link and generate.py makes plain text.
Checked against the pages as they are published, that every sentence is in its section, once, and
so are the ones that METHOD.md links to:

    python -I contrib/citations.py
"""

import html
import os
import re
import sys
import urllib.parse
import urllib.request

BASE = "https://pubs.opengroup.org/onlinepubs/9799919799"
PAGE = f"{BASE}/utilities/pax.html"
PATHNAMES = f"{BASE}/basedefs/V1_chap04.html"  # General Concepts, with Pathname Resolution
DEFINITIONS = f"{BASE}/basedefs/V1_chap03.html"
LINK = f"{BASE}/functions/link.html"
SYMLINK = f"{BASE}/functions/symlink.html"
# The sections, by their ids on the page
DESCRIPTION = "tag_20_94_03"
OPTIONS = "tag_20_94_04"
STDERR = "tag_20_94_11"
OUTPUT_FILES = "tag_20_94_12"
ERRORS = "tag_20_94_15"  # CONSEQUENCES OF ERRORS
APPLICATION_USAGE = "tag_20_94_16"
END = "tag_20_94_13_01"  # pax Interchange Format
PAX_HEADER = "tag_20_94_13_02"  # pax Header Block
PAX_EXTENDED = "tag_20_94_13_03"  # pax Extended Header
PRECEDENCE = "tag_20_94_13_04"  # pax Extended Header Keyword Precedence
USTAR = "tag_20_94_13_06"  # ustar Interchange Format
FILE_TIMES = "tag_20_94_13_05"  # pax Extended Header File Times
RATIONALE = "tag_20_94_18"
RATIONALE_USTAR = "tag_20_94_18_03"  # RATIONALE: ustar Interchange Format
FUTURE_DIRECTIONS = "tag_20_94_19"
SENTENCES = {
    "end": (END, "there shall be two 512-byte blocks filled with binary zeros"),
    "version": (USTAR, 'The version field is two octets containing the characters "00"'),
    "checksum": (USTAR, "Each octet in the header shall be treated as an unsigned value"),
    "checksum-sum": (USTAR, "the simple sum of all octets in the header logical record"),
    "zero-filled": (USTAR, "All other fields are leading zero-filled octal numbers"),
    "numeric": (USTAR, "Each numeric field is terminated by one or more <space> or NUL characters"),
    "record-length": (PAX_EXTENDED, "The <length> field shall be the decimal length of the extended "
                                    "header record in octets"),
    "size-override": (PAX_EXTENDED, "This record shall override the size field in the following "
                                    "header block(s)"),
    "no-data": (USTAR, "No data logical records are stored for types 1, 2, or 5"),
    "unknown-type": (USTAR, "the file shall be extracted as if it were a regular file"),
    "custom-type": (USTAR, "are reserved for custom implementations"),
    "keyword-extension": (PAX_EXTENDED, "or a keyword provided as an implementation extension"),
    "detected": (DESCRIPTION, "The archive formats described in the EXTENDED DESCRIPTION section "
                              "shall be automatically detected on input"),
    "same-layout": (END, "The physical layout of the archive shall be identical to the ustar format"),
    "extended-optional": (END, "An optional header block with extended header records"),
    "pre-pax-reader": (PAX_HEADER, "the header block fields are used to create a regular file that "
                                   "contains the extended header records as data"),
    "link-size-zero": (USTAR, "the size field shall be specified as zero"),
    "prefix-nul": (USTAR, "If prefix begins with a NUL character, it shall be ignored"),
    "utf-8-keyword": (PAX_EXTENDED, "The value field for all other keywords specified by "
                                    "POSIX.1-2024 shall be encoded using UTF-8"),
    "extended": (PAX_HEADER, "Represents extended header records for the following file in the "
                             "archive"),
    "global": (PAX_HEADER, "Each value shall affect all subsequent files that do not override that "
                           "value"),
    "empty-value": (PAX_EXTENDED, "If the <value> field is zero length, it shall delete any header "
                                  "block field"),
    "size-decimal": (PAX_EXTENDED, "The size of the file in octets, expressed as a decimal number"),
    "comment": (PAX_EXTENDED, "All characters in the <value> field shall be ignored by pax"),
    "utf-8": (PAX_EXTENDED, "The extended header records shall be encoded according to the "
                            "ISO/IEC 10646-1:2020 standard UTF-8 encoding"),
    "hdrcharset": (PAX_EXTENDED, "values recorded in extended headers for affected files are "
                                 "unencoded binary data"),
    "linkname": (USTAR, "The linked-to name is specified in the linkname field"),
    "last-wins": (PRECEDENCE, "When extended header records conflict, the last one given in the "
                              "header shall take precedence"),
    "name-nul": (USTAR, "name is terminated at the first NUL character"),
    "invalid-name": (USTAR, "invalid filename, it is implementation-defined whether the data from "
                            "the file is stored on the file hierarchy"),
    # the same sentence follows in the cpio section, where files are stored on the local file system
    "ignore-invalid": (USTAR, "file hierarchy and under what name it is stored. The pax utility may "
                              "choose to ignore these files as long as it produces an error"),
    "name-full": (USTAR, "except when all characters in the array contain non-NUL characters "
                         "including the last character"),
    "prefix": (USTAR, "by concatenating prefix (up to the first NUL character), a <slash> character, "
                      "and name"),
    "name-encoding": (USTAR, "characters outside of <slash> and the portable filename character set"),
    "value-data": (PAX_EXTENDED, "all characters within the <value> field shall be considered data for "
                                 "the field"),
    "corresponding": (PAX_EXTENDED, "overrides or deletes a corresponding field in the ustar header "
                                    "block"),
    "same-entry": (USTAR, "attempting to extract both pathnames from the resulting archive always "
                          "causes an error"),
    "dir-exists": (DESCRIPTION, "If an attempt is made to extract a directory when the directory "
                                "already exists, this shall not be considered an error"),
    "file-type": (OUTPUT_FILES, "In read mode, the extracted output files shall be of the archived "
                                "file type"),
    "overwrite": (APPLICATION_USAGE, "In read mode, implementations are permitted to overwrite files "
                                     "when the archive has multiple members with the same name"),
    "link-data": (PAX_HEADER, "data blocks for files of typeflag 1 (the digit one) (hard link) may be "
                              "included"),
    "symlink": (USTAR, "The contents of the symbolic link shall be stored in the linkname field"),
    "hardlink": (USTAR, "Represents a file linked to another file, of any type, previously "
                        "archived"),
    "sequence": (END, "Each file archived shall be represented by the following sequence"),
    "global-files": (PAX_HEADER, "Represents global extended header records for the following "
                                 "files in the archive"),
    "linkpath": (PAX_EXTENDED, "This record shall override the linkname field"),
    "path": (PAX_EXTENDED, "This record shall override the name and prefix fields in the following "
                           "header block(s)"),
    "ascii-header": (USTAR, "All characters in the header logical record shall be represented in "
                            "the coded character set"),
    "embedded-nul": (OPTIONS, "the name may contain embedded NULs"),
    "bypass": (OPTIONS, "pax shall act as if -oinvalid=bypass were specified"),
    "untranslatable": (STDERR, "cannot be translated between the codeset in use for that extended "
                               "header record and the character set of the current locale"),
    "overwritten": (OUTPUT_FILES, "existing files in the destination hierarchy shall be "
                                  "overwritten only when all permission"),
    "intermediate": (DESCRIPTION, "if intermediate directories are necessary to extract an archive "
                                  "member"),
    "cannot-create": (ERRORS, "If pax cannot create a file or a link when reading an archive"),
    "x-assigned": (PRECEDENCE, "If there is a typeflag x extended header record, the affected "
                               "attribute shall be assigned the <value>"),
    "g-assigned": (PRECEDENCE, "If there is a typeflag g global extended header record, the "
                               "affected attribute shall be assigned the <value>"),
    "header-fallback": (PRECEDENCE, "Otherwise, the attribute shall be determined from the ustar "
                                    "header block"),
    "link-error": (DESCRIPTION, "it shall be an error if these files cannot be linked when the "
                                "archive is extracted"),
    "restore": (DESCRIPTION, "either the data shall be restored from the original file"),
    "resolution": (DESCRIPTION, "The extracted files shall be created performing pathname "
                                "resolution"),
    "newline-error": (FUTURE_DIRECTIONS, "directed to create a new directory entry that contains any "
                                         "bytes that have the encoded value of a <newline> character"),
    "pax-header-block": (PAX_HEADER, "The pax header block shall be identical to the ustar header "
                                     "block"),
    "records": (PAX_EXTENDED, "An extended header shall consist of one or more records"),
    "magic": (USTAR, "The magic field is the specification that this archive was output in this "
                     "archive format"),
    "records-follow": (USTAR, "the number of logical records written following the header shall be "
                              "(size+511)/512"),
    "contiguous": (USTAR, "Implementations without such extensions should treat this file as a "
                          "regular file (type 0)"),
    "high-performance": (USTAR, "Reserved to represent a file to which an implementation has "
                                "associated some high-performance attribute"),
    "contiguous-files": (RATIONALE_USTAR, "The value 7 in the typeflag field is intended to define "
                                          "how contiguous files can be stored in a ustar archive"),
    "slash-convention": (RATIONALE_USTAR, "the convention of using a filename ending with <slash> "
                                          "was adopted to specify a directory on the archive"),
    "block-512": (USTAR, "Each logical record shall be a fixed-size logical record of 512 octets"),
    "fifo": (USTAR, "the archiving of a FIFO file archives the existence of this file and not its "
                    "contents"),
    "mode": (USTAR, "The mode field provides 12 bits"),
    "uid-gid": (USTAR, "The uid and gid fields are the user and group ID of the owner and group of "
                       "the file"),
    "uid-large": (PAX_EXTENDED, "pax shall include a uid extended header record for each file whose "
                                "owner ID is greater than 2097151"),
    "keyword-reserved": (PAX_EXTENDED, "Keywords consisting entirely of lowercase letters, digits, "
                                       "and periods are reserved for future standardization"),
    "keyword-equals": (PAX_EXTENDED, "A keyword shall not include an <equals-sign>"),
    "time-decimal": (FILE_TIMES, "All of these time records shall be formatted as a decimal "
                                 "representation of the time in seconds since the Epoch"),
    "dir-permissions": (RATIONALE, "with sufficient permissions to allow file creation"),
    "special-no-data": (USTAR, "the meaning of the size field is unspecified by this volume of "
                               "POSIX.1-2024, and no data logical records shall be stored on the "
                               "medium"),
    "fifo-size": (USTAR, "for type 6, the size field shall be ignored when reading"),
    "globexthdr-name": (OPTIONS, "If no -o globexthdr.name=string is specified, pax shall use the "
                                 "following default value"),
    "update-append": (OPTIONS, "an archive file member with the same name as a file in the file "
                               "system shall be superseded if the file is newer than the archive "
                               "member. If -a is also specified, this is accomplished by appending "
                               "to the archive"),
    "no-overwrite": (OPTIONS, "Prevent the overwriting of existing files"),
    "first-match": (OPTIONS, "Select the first archive member that matches each pattern operand"),
    # Sentences of other pages, as (page, section or None, sentence)
    "slashes": (DEFINITIONS, "tag_03_254", "Multiple successive <slash> characters are considered "
                                           "to be the same as one <slash>"),
    "dot-dot": (PATHNAMES, "tag_04_16", "The special filename dot-dot shall refer to the parent "
                                        "directory of its predecessor directory"),
    "link-dir": (LINK, None, "If path1 names a directory, link() shall fail unless the process has "
                             "appropriate privileges"),
    "null-pathname": (PATHNAMES, "tag_04_16", "A null pathname shall not be successfully resolved"),
    "link-follows": (LINK, None, "If path1 names a symbolic link, it is implementation-defined"),
    "symlink-string": (SYMLINK, None, "shall be treated only as a string and shall not be "
                                      "validated as a pathname"),
    "trailing-slash": (PATHNAMES, "tag_04_16", "ends with one or more trailing <slash> characters "
                                               "shall not be resolved successfully unless"),
    "symlink-followed": (PATHNAMES, "tag_04_16", "In all other cases, the system shall prefix the "
                                                 "remaining pathname"),
    "absolute": (PATHNAMES, "tag_04_16", "If the pathname begins with a <slash>, the predecessor of "
                                         "the first filename in the pathname shall be taken to be "
                                         "the root directory of the process"),
    "dot": (PATHNAMES, "tag_04_16", "The special filename dot shall refer to the directory "
                                    "specified by its predecessor"),
    "symlink-exists": (SYMLINK, None, "The path2 argument names an existing file"),
    "link-exists": (LINK, None, "The path2 argument resolves to an existing directory entry"),
    "symlink-slash": (SYMLINK, None, "The path2 argument contains at least one non-<slash> "
                                     "character and ends with one or more trailing <slash> "
                                     "characters"),
}


def link(section, sentence, page=PAGE):
    # a dash, comma or ampersand is syntax in a text directive, so they are escaped too
    text = urllib.parse.quote(sentence, safe="").replace("-", "%2D")
    return f"{page}#{section or ''}:~:text={text}"


def where(key):
    """(page, section or None, sentence) of a key."""
    cited = SENTENCES[key]
    return cited if len(cited) == 3 else (PAGE, *cited)


def url(key):
    page, section, sentence = where(key)
    return link(section, sentence, page)


# The tags after which a browser starts a new line: a text fragment matches across the others
BLOCK = r"</?(p|h\d|td|th|tr|li|dt|dd|dl|ul|ol|br|pre|div|blockquote|table|center|hr)\b[^>]*>"


def text(page):
    """The text of the page, near enough as a browser lays it out."""
    page = re.sub(BLOCK, " ", page, flags=re.I)
    return " ".join(html.unescape(re.sub(r"<[^>]+>", "", page)).split())


def check(pages):
    """The problems with the cited sentences, given {URL: the HTML of that page}."""
    with open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                           "METHOD.md")) as f:
        method = f.read()
    cited = [(key, where(key)) for key in SENTENCES]
    for section, fragment in re.findall(re.escape(PAGE) + r"#(\w+):~:text=([^)\s]+)", method):
        cited.append(("METHOD.md", (PAGE, section, urllib.parse.unquote(fragment))))
    problems = []
    for key, (url_, section, sentence) in cited:
        page = pages[url_]
        starts = [(len(text(page[:m.start()])), m.group(1))
                  for m in re.finditer(r'<a\b[^>]*\bid="(tag_[0-9_]+)"', page)]
        at = [m.start() for m in re.finditer(re.escape(sentence), text(page), re.I)]
        if len(at) != 1:
            problems.append(f"{key}: {len(at)} times on the page: {sentence}")
        elif section and max(s for s in starts if s[0] <= at[0])[1] != section:
            problems.append(f"{key}: not in {section}: {sentence}")
    return problems


def main():
    pages = {}
    for url_ in sorted({where(key)[0] for key in SENTENCES} | {PAGE}):
        with urllib.request.urlopen(url_) as f:
            pages[url_] = f.read().decode("latin-1")
    problems = check(pages)
    if problems:
        sys.exit("\n".join(problems))


if __name__ == "__main__":
    main()
