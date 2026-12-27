#!/usr/bin/env python3
"""Reflow a page's prose and blockquote lines to a safe width. Built 27 December 2026.

WHY IT EXISTS. verify_page.py enforces 111 visible characters per body line, and for ten
days the response to a failure was to patch the named line. That repeatedly made things
worse, in two distinct ways, both recorded in claude/outstanding.md:

  - REWRAP-ACROSS-BOUNDARY (14 and 18 December, four times in one day): patching the named
    line pushes the overflow onto the next one, so each fix produces a new failure.
  - JOINING (22 and 25 December): an edit that replaces a span without preserving the line
    breaks silently concatenates two lines, and the over-long count GROWS. On 25 December a
    flattening edit took a line from 89 to 130 characters and re-broke a page that had just
    passed.

The rule adopted on 26 December is: WHEN A PAGE REPORTS MORE THAN TWO OVER-LONG LINES,
REFLOW THE FILE -- DO NOT PATCH LINE BY LINE. This does that deterministically.

WHAT IT TOUCHES. Only two kinds of line: ordinary prose paragraphs, and runs of blockquote
lines beginning "> ". Each run is joined, whitespace-collapsed, and re-wrapped.

WHAT IT LEAVES ALONE, because reflowing them changes meaning or breaks rendering:
  - the YAML front matter, in full (its long `summary:` line is a single value);
  - headings, which verify_page.py exempts anyway;
  - table rows, which verify_page.py exempts and which must stay one row per line;
  - list items, whose markers must start a line;
  - lines starting with "[", which are the link lines whose visible text is short;
  - the <em> method note, which is one long HTML block.

It never introduces a line beginning with a Markdown list marker or "#", so it cannot
create the blockquote-list-marker fault that verify_page.py also checks for.

Usage:
    python3 -I claude/tools/reflow_page.py _briefs/YYYY-MM-DD.md [width]

Default width 95, which leaves headroom under the 111-visible-character limit for the
markup that verify_page.py strips. Prints what it changed. Re-run verify_page.py after.
"""
import re
import sys
import textwrap

SKIP_PREFIXES = ('#', '|', '- ', '* ', '+ ', '<em>', '[', '>')


def _is_prose(stripped):
    if not stripped:
        return False
    if stripped.startswith(SKIP_PREFIXES):
        return False
    if re.match(r'^\d+[.)]\s', stripped):
        return False
    return True


def reflow(text, width=95):
    """Return (new_text, lines_changed). Front matter is never touched."""
    parts = text.split('---\n')
    if len(parts) < 3:
        raise SystemExit('reflow_page: no YAML front matter found; refusing to touch it')
    front = '---\n' + parts[1] + '---\n'
    body = '---\n'.join(parts[2:])

    lines = body.split('\n')
    out, i = [], 0
    while i < len(lines):
        stripped = lines[i].strip()
        if stripped.startswith('> '):
            block = []
            while i < len(lines) and lines[i].strip().startswith('> '):
                block.append(lines[i].strip()[2:])
                i += 1
            joined = re.sub(r'\s+', ' ', ' '.join(block)).strip()
            out += ['> ' + ln for ln in textwrap.wrap(
                joined, width=width - 2, break_long_words=False, break_on_hyphens=False)]
            continue
        if _is_prose(stripped):
            block = []
            while i < len(lines) and _is_prose(lines[i].strip()):
                block.append(lines[i].strip())
                i += 1
            joined = re.sub(r'\s+', ' ', ' '.join(block)).strip()
            out += textwrap.wrap(joined, width=width, break_long_words=False,
                                 break_on_hyphens=False)
            continue
        out.append(lines[i])
        i += 1

    new_body = '\n'.join(out)
    changed = sum(1 for a, b in zip(body.split('\n'), out) if a != b)
    return front + new_body, changed


def main():
    args = sys.argv[1:]
    if not args:
        sys.exit(__doc__)
    path = args[0]
    width = int(args[1]) if len(args) > 1 else 95
    text = open(path, encoding='utf-8').read()
    new, changed = reflow(text, width)
    if new == text:
        print('%s: already within %d; nothing changed' % (path, width))
        return
    open(path, 'w', encoding='utf-8').write(new)
    before = text.split('---\n', 2)[-1].split('\n')
    after = new.split('---\n', 2)[-1].split('\n')
    over_before = sum(1 for l in before if len(l) > 111)
    over_after = sum(1 for l in after if len(l) > 111)
    print('%s: reflowed to %d chars; raw lines over 111: %d -> %d (%d lines differ)'
          % (path, width, over_before, over_after, changed))


if __name__ == '__main__':
    main()
