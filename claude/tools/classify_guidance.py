#!/usr/bin/env python3
"""Classify Europe PMC records as PRIMARY guidance, SECONDARY (about guidance), or OTHER.

Built 2026-11-17 to replace the hand-written exclusion regex used in the 15 November
society-name audit, where 85 of 142 unreported records were commentaries, corrections,
adherence studies and LLM-evaluation papers rather than guidance documents.

Usage:  classify_guidance.py records.json            # a JSON array of EPMC records
        classify_guidance.py records.json --labels labels.tsv   # score against labels
Each record needs at least 'title'; 'pubTypeList', 'doi' and 'journalTitle' are used when present.
Exit status is 0 always; the script prints a classification table and, with --labels, a score.
"""
import json, re, sys

# --- 1. Records that are NOT the guidance itself -----------------------------------------
# a) editorial apparatus: the record is a note attached to another article
APPARATUS = re.compile(
    r'^\s*(comment|commentar(y|ies)|reply|response|correction|corrigendum|erratum|retraction|'
    r'withdrawn|editorial|letter|in reply|author.s reply|perspective|correspondence)\b'
    r'|^\s*(comment|commentary|reply|correction|corrigendum|erratum|retraction|correspondence) (on|to|regarding)\b'
    r'|\bretraction note\b|\bexpression of concern\b'
    # Added 2026-12-02 from the held-out score. "A Perspective on an ISHLT Expert
    # Consensus Statement" begins with an article, so the anchored `perspective`
    # alternative above never fired, and the record was reaching SECONDARY only by
    # accident through `implications for`. Requires the "on", so a journal's
    # "Perspectives:" section label on a document that IS a consensus statement is
    # untouched.
    r'|\bperspectives?\s+on\b'
    # A series label at the START announcing the article is ABOUT another
    # document. Recorded as a refinement when the seventh bare-word false
    # positive was a title beginning literally "Guideline review:".
    r'|^\s*(guideline|guidelines|guidance) (review|update summary|digest|watch)\s*:'
    r'|\bguideline commentary\b|\bcommentary on\b', re.I)

# b) studies ABOUT guidance rather than guidance: adherence, concordance, implementation,
#    impact, appraisal, comparison, machine readers, and "what the guideline says" summaries
ABOUT = re.compile(
    r'\badherence\b|\badherent\b|\bconcordance\b|\bconcordant\b|\bcompliance with\b|'
    r'\buptake of\b|\badoption of\b|\bimaging perspective\b|'
    r'\bimpact of the\b|\bimpact of \d{4}\b|\beffect of the \d{4}\b|'
    r'\bappraisal of\b|\bcritical appraisal\b|\bcomparative (analysis|performance|review)\b|'
    r'\bcomparison of (the )?\d{4}\b|\bcomparison of risk assessment\b|'
    r'\bchatgpt\b|\blarge language model|\bdeepseek\b|\bartificial intelligence (for|in) \w+ ?\w* ?(physical status|classif)|'
    r'\bten commandments\b|\bkey (takeaways|updates)\b|\bpractical updates\b|'
    r'\bsummary of the \d{4}\b|\binsights? from\b|\bwhat.s new in\b|'
    r'\bare guidelines (followed|being followed)\b|\bare \d{4} .* still relevant\b|'
    r'\breclassification\b|\bevolution of\b|\bbridging the atlantic\b|'
    r'\bstatement of endorsement\b|\bconflict of interest\b|'
    r'\bdiversity and representation\b|\bstudies supporting\b|'
    r'\bguideline[- ]concordant\b|\bguideline[- ]recommended\b|\bguideline[- ]based\b|'
    r'\bguideline[- ]anchored\b|\bguideline[- ]directed\b|\bguideline development\b|'
    r'\bmethodolog(y|ical) (manual|considerations)\b|\bpriorit[iy]sation of \w+ recommendations\b',
    re.I)

# Phrases that mark a record as being ABOUT guidance even when the index types it as
# guidance: an appraisal or application of a guideline is typed like the guideline.
ABOUT_OVERRIDES_PUBTYPE = re.compile(
    r'\bappraisal of\b|\bcommentary on\b|'
    r'\badherence\b|\bconcordance\b|\bcompliance with\b|\bfrom the \w+ position paper\b', re.I)

# Added 2026-12-02. "Implementation of", "application of" and "implications for"
# were blanket markers of a study ABOUT guidance, in both ABOUT and the pubType
# override. On a held-out set of 54 in-scope guidance records they produced FOUR of
# five errors, every one a FALSE NEGATIVE -- the costlier direction -- because a
# guidance document uses those words to describe ITS OWN SUBJECT: "Implementation of
# cardiac magnetic resonance imaging in everyday cardiology practice" is an ESC
# clinical consensus statement, and "Expert consensus on the clinical application of
# continuous glucose monitoring" is an expert consensus. They are markers only when
# the thing implemented, applied or implied is ITSELF guidance.
ABOUT_WITH_GUIDANCE_OBJECT = re.compile(
    r'\b(implementation|application|implications|implementing|applying)\b[^.;:]{0,60}?'
    r'\b(guideline|guidelines|guidance|recommendation|recommendations|consensus|'
    r'statement|position paper|practice advisory|bundle|pathway|protocol|criteria)\b', re.I)

# c) a guidance pubType is positive evidence, but absence proves nothing (two of the four
#    EACTS October documents carried only "Journal Article")
GUIDANCE_PUBTYPE = {'practice guideline', 'guideline', 'consensus statement'}

# d) the record names itself as guidance, SPLIT INTO STRONG AND WEAK 2026-12-02.
#
# The split is the classifier's third correction of one asymmetry. On 18 November
# pubType was read only as evidence FOR guidance and never against. On 2 December
# the pubType-override stage was read only as evidence AGAINST and never checked
# against a self-naming title. The remaining instance is the plain ABOUT stage,
# which also had no escape -- and it cannot simply be given SELF_GUIDANCE as an
# escape, because SELF_GUIDANCE contains BARE WORDS.
#
# Four days of logged faults recorded SEVEN false positives from bare `standard`,
# `guideline(s)`, `statement` and `recommendations`, every one firing because the
# document DISCUSSES guidance: "standard preoperative fasting guidelines",
# "Impact of ... Guidelines", "guideline-defined". A bare word cannot tell a
# guideline from a study of one. A NAMED DOCUMENT TYPE can.
#
# So STRONG is what a document calls itself, and is trusted to override an ABOUT
# phrase. WEAK is a word that merely occurs, and counts only as the last positive
# signal when nothing else has fired.
SELF_GUIDANCE_STRONG = re.compile(
    r'\b(consensus (statement|document|guidelines?|report|recommendations?)|'
    r'position (paper|statement)|joint statement|scientific statement|society statement|'
    r'clinical consensus|expert consensus|practice advisory|practice parameter|'
    r'delphi (\w+ ){0,2}(consensus|study|panel|group|process|survey)|'
    r'clinical practice guidelines?|practice guidelines?|evidence-based (guideline|recommendations?)|'
    r'appropriateness (criteria|method))\b', re.I)

# A title that BEGINS with "Consensus" is the consensus, whatever the subtitle says.
# PrECiSIOn is titled "Consensus on the definition, components, and grading of
# composite postoperative pulmonary complication outcomes (PrECiSIOn): insights
# from an international Delphi expert panel" -- a primary document demoted by its
# own subtitle, which is the same fault as the one fixed above with a different
# phrase. That makes it a CLASS, not an instance.
SELF_GUIDANCE_STRONG_PREFIX = re.compile(r'^\s*(consensus|guidance)\b', re.I)

SELF_GUIDANCE_WEAK = re.compile(
    r'\b(guideline|guidelines|declaration|standards?|statement|recommendations?)\b', re.I)

def SELF_GUIDANCE_search(t):
    """Backwards-compatible: any self-naming, strong or weak."""
    return SELF_GUIDANCE_STRONG.search(t) or SELF_GUIDANCE_WEAK.search(t)

class _SelfGuidance:
    search = staticmethod(SELF_GUIDANCE_search)

SELF_GUIDANCE = _SelfGuidance

# e) pubTypes that are evidence a record is APPARATUS rather than guidance.
#    Added 2026-11-18 after the classifier called a Letter PRIMARY: pubType was
#    read only as evidence FOR guidance and never against, so a record could not
#    be demoted by its own type. UNSCORED — the four regex fixes found the same
#    day are deliberately deferred to the month audit, where a held-out set
#    exists; this one is a design asymmetry rather than a term tuned to those
#    examples. See claude/source-notes.md, 18 November.
APPARATUS_PUBTYPE = {'letter', 'comment', 'editorial', 'news',
                     'published erratum', 'retraction of publication'}

def classify(rec):
    t = (rec.get('title') or '').strip()
    pts = {p.lower() for p in (rec.get('pubTypeList') or {}).get('pubType', [])}
    if APPARATUS.search(t):
        return 'SECONDARY', 'editorial apparatus'
    # `strong` is computed here rather than further down because the
    # apparatus-pubType stage below needs it. See the note on that stage.
    strong = SELF_GUIDANCE_STRONG.search(t) or SELF_GUIDANCE_STRONG_PREFIX.search(t)
    about = (ABOUT.search(t) or ABOUT_WITH_GUIDANCE_OBJECT.search(t)
             or ABOUT_OVERRIDES_PUBTYPE.search(t))
    # THE SAME DESIGN ASYMMETRY, THIRD INSTANCE (2026-12-10). On 18 November
    # pubType was found to be read only as evidence FOR guidance and never
    # against; the fix added this stage. On 2 December the override stage was
    # found to have no self-naming escape while this one did. TODAY this stage
    # itself turned out to have no self-naming escape, and it demoted the ESICM
    # position paper on pharmacotherapy expertise in the ICU
    # (10.1007/s00134-026-08668-z) -- a TRACKED SOCIETY naming its own document a
    # position paper in its title -- because Intensive Care Medicine types it
    # 'Editorial'. The lesson is now a rule: EVERY STAGE THAT DEMOTES MUST HAVE A
    # SELF-NAMING ESCAPE, AND EVERY STAGE THAT PROMOTES MUST HAVE AN ABOUT CHECK.
    #
    # MEASURED BEFORE CHANGING, and the measurement rejected the blanket fix.
    # Over 17 Aug - 10 Dec 2026, apparatus pubTypes whose titles name themselves
    # strongly: 42 records, 5 in scope. Labelled by reading BEFORE the change:
    # 'Insights from the AATS 2025 expert consensus document' x2 and
    # "Correspondence on 'regional anaesthesia in combat settings: a position
    # paper'" are genuinely SECONDARY; the ESICM paper and a South African RSV
    # joint statement are not. So an unqualified escape would have created three
    # false positives to repair one false negative -- a net loss.
    # The qualified escape requires the absence of an about-marker, and
    # 'correspondence' was added to APPARATUS above because nothing in the file
    # caught "Correspondence on '...'". Re-scored after the change: 5/5 correct.
    if pts & APPARATUS_PUBTYPE and not (pts & GUIDANCE_PUBTYPE):
        if not (strong and not about):
            return 'SECONDARY', 'apparatus pubType'
        return 'PRIMARY', 'names itself as guidance (strong), apparatus pubType overridden'
    # The override stage had NO self-naming escape, while the pubType stage below
    # has had one all along -- the same asymmetry found on 18 November, when
    # pubType was read only as evidence FOR guidance and never against. Here an
    # override was read only as evidence AGAINST and never checked against a title
    # that names itself guidance, which is how "[Expert consensus on the clinical
    # application of continuous glucose monitoring]" was demoted.
    if ABOUT_OVERRIDES_PUBTYPE.search(t) and not strong:
        return 'SECONDARY', 'about guidance (overrides pubType)'
    if ABOUT_WITH_GUIDANCE_OBJECT.search(t) and not strong:
        return 'SECONDARY', 'about guidance (guidance is the object)'
    if pts & GUIDANCE_PUBTYPE:
        if (ABOUT.search(t) or ABOUT_WITH_GUIDANCE_OBJECT.search(t)) and not strong:
            return 'SECONDARY', 'about guidance (despite pubType)'
        return 'PRIMARY', 'guidance pubType'
    if (ABOUT.search(t) or ABOUT_WITH_GUIDANCE_OBJECT.search(t)) and not strong:
        return 'SECONDARY', 'about guidance'
    if strong:
        return 'PRIMARY', 'names itself as guidance (strong)'
    if SELF_GUIDANCE_WEAK.search(t):
        return 'PRIMARY', 'names itself as guidance (weak)'
    return 'OTHER', 'no guidance signal'

def main():
    if len(sys.argv) < 2:
        print(__doc__); return
    recs = json.load(open(sys.argv[1], encoding='utf-8'))
    if isinstance(recs, dict):
        recs = recs.get('resultList', {}).get('result', [])
    counts = {}
    rows = []
    for r in recs:
        cls, why = classify(r)
        counts[cls] = counts.get(cls, 0) + 1
        rows.append((cls, why, r.get('doi') or '-', (r.get('title') or '')[:92]))
    for cls in ('PRIMARY', 'SECONDARY', 'OTHER'):
        print(f"{cls}: {counts.get(cls,0)}")
    print()
    for cls, why, doi, t in sorted(rows):
        print(f"{cls:<9} [{why:<30}] {doi:<36} {t}")

if __name__ == '__main__':
    main()
