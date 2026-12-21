#!/usr/bin/env python3
"""Is a document HELD by this archive? Built 21 December 2026.

WHY IT EXISTS. Three times now this archive has read one of its OWN records of a
document's ABSENCE as evidence that the document is present:

  - 10 November: "the check returned two hits and both were MY OWN ROUTING NOTES".
  - 13 December: a grep hit on `voies aériennes de l'adulte au bloc` was read as
    settling the SFAR airway document without opening the entry. (Checked on
    21 December: the airway document IS item 1 of 2026-09-30, so that shortcut
    was a method defect with no consequence -- which is luck, not method.)
  - 19 December: the SFAR/SFA perioperative hypersensitivity recommendations
    (10.1016/j.accpm.2026.101867) were called "confirmed already held" on the
    strength of a grep hit in _guidelines/2026-11-24.md. That hit was section 6
    of that entry, headed "Two more absences found while checking, both
    pre-coverage". The document is NOT held. Corrected on the 19 December page.

A grep over a whole file proves that a DOI is MENTIONED. Mentions include
routing notes, dedupe traces, backlog records, comparisons with held documents,
and prose in a neighbouring item. The only thing that means HELD is appearing in
an entry's `items:` block, because that block is what the archive publishes as
its own holdings and what every dedupe is supposed to test against.

So this reads ONLY the items: blocks, and nothing else in any file.

Usage:
    python3 -I claude/tools/held_check.py 10.1016/j.accpm.2026.101867 [DOI ...]
    python3 -I claude/tools/held_check.py --selftest

Exit status is 0 if every DOI given is held, 1 otherwise, so it can gate a
write. Matching is case-insensitive substring against each item's link.
"""
import glob
import os
import re
import sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def items_links():
    """Every (link, file) pair appearing inside an items: block. Nothing else."""
    out = []
    pattern = os.path.join(REPO, "medical-literature", "%s", "*.md")
    for d in ("_guidelines", "_briefs"):
        for f in sorted(glob.glob(pattern % d)) or sorted(glob.glob(os.path.join(d, "*.md"))):
            text = open(f, encoding="utf-8").read()
            m = re.search(r"\nitems:\s*\n(.*?)\n---", text, re.S)
            if not m:
                continue
            for line in m.group(1).split("\n"):
                lm = re.search(r'link:\s*"([^"]+)"', line)
                if lm:
                    out.append((lm.group(1).lower(), os.path.relpath(f, REPO)))
    return out


def holders(doi, links):
    d = doi.lower()
    return sorted({f for url, f in links if d in url})


# The self-test needs cases on BOTH sides, because a check that only ever
# confirms holdings cannot detect the failure it was built for. 101892 is held
# as an item of 19 October; 101867 is recorded as ABSENT in prose on 24 November
# and must NOT come back held.
SELFTEST = [
    ("10.1016/j.accpm.2026.101892", True),   # held, 19 October
    ("10.1016/j.accpm.2026.101879", True),   # held, 11 October
    ("10.1016/j.accpm.2026.101867", False),  # recorded absent, 24 November
    ("10.1007/s00134-025-08137-z", False),   # ESICM shock, pre-coverage backlog
]


def main():
    args = sys.argv[1:]
    links = items_links()
    if not links:
        sys.exit("held_check: found no items: blocks — wrong working directory?")
    if args and args[0] == "--selftest":
        bad = []
        for doi, expect in SELFTEST:
            got = bool(holders(doi, links))
            print("%-32s expect %-5s got %-5s %s"
                  % (doi, expect, got, "ok" if got == expect else "FAIL"))
            if got != expect:
                bad.append(doi)
        print("%d items: links across the archive" % len(links))
        sys.exit(1 if bad else 0)
    if not args:
        sys.exit(__doc__)
    missing = []
    for doi in args:
        hit = holders(doi, links)
        print("%-40s %s" % (doi, ("HELD in " + ", ".join(hit)) if hit
                            else "NOT IN ANY items: BLOCK"))
        if not hit:
            missing.append(doi)
    sys.exit(1 if missing else 0)


if __name__ == "__main__":
    main()
