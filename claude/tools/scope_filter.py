#!/usr/bin/env python3
"""Narrow a set of Europe PMC records to this archive's subject scope.

Validated 2026-11-16. Key on TITLE **or** JOURNAL, never on full text and never
on title alone:

  - A title-only filter loses genuine in-scope guidance. Four of the five EACTS
    October consensus documents have titles containing no scope term at all
    ("EACTS Expert Consensus Document on aortic valve repair and valve-sparing
    aortic root replacement procedures"). They survive only because
    Eur J Cardiothorac Surg is on the journal list.
  - A full-text filter drowns them: it matches "analgesia" or "critical care"
    anywhere in a record. On the 16 October test set it kept 60 records where
    this filter keeps 16, with all five EACTS documents retained either way.

Cuts measured on validation: window 9-16 Nov 25 -> 11 (-56%); 16 October test
set 60 -> 16 (-73%); brief window 16-17 Nov 45 -> 25 (-44%), nothing of value
lost in any of the three.

Two journal lists. `guidance` is the list the guidelines watch uses; `brief`
adds the major general journals, because a trial that matters to this archive
can appear in JAMA or the Lancet without a scope term in its title.

ADD TERMS AS NEEDED AND RE-RUN THE 16 OCTOBER RECALL TEST AFTER EVERY CHANGE
(`--recall-test FILE`, which asserts that all five EACTS documents survive).
A recall test cannot be run on a resultType that does not carry the field being
tested: `lite` carries titles, `idlist` does not. That error was made on
16 November and reported "EACTS records retained: 0" for a filter that in fact
retained 5 of 5.

Usage:  scope_filter.py IN.json OUT.json [--list brief|guidance]
        scope_filter.py --recall-test IN.json [--list ...]
"""
import json, re, sys

# 26 November: "airway" and "obstetric" were absent, and so was any non-English
# stem for anaesthesia. The SCARTD guidelines on the difficult airway in
# obstetric patients -- a Practice Guideline in Revista Espanola de
# Anestesiologia y Reanimacion -- matched NOTHING here and nothing in the
# journal list either, so both routes dropped it. "intubation" and "extubation"
# were present while "airway" was not, which is the kind of gap a term list
# accumulates by being written one incident at a time.
#
# The SEDAR paediatric paper of 25 November survived the same filter ONLY
# because its title happened to carry the English word "anaesthesia". Same
# journal, same society family, one kept and one dropped by title luck.
TERMS = [
    "anaesthesia", "anesthesia", "anaesthetic", "anesthetic", "intensive care",
    "critical care", "critically ill", "resuscitation", "sepsis", "septic",
    "cardiac surgery", "thoracic surgery", "cardiothoracic", "perioperative",
    "postoperative", "icu", "ventilation", "ventilated", "intubation",
    "extubation", "analgesia", "sedation", "delirium", "cardiac arrest",
    "ecmo", "nerve block", "airway",
    "anestesiologia", "anestesiologa", "anestesia", "reanimacion",
    # 7 DECEMBER: THE INFECTIOUS-DISEASE TERMS, ADDED AFTER MEASUREMENT.
    # This list carried 31 terms and NOT ONE infectious-disease word, although
    # infectious disease is in this archive's remit and SPILF -- the French ID
    # society -- is third on the tracked-society list. ID guidance reached the
    # archive only when its journal happened to be on JOURNALS_GUIDANCE, which
    # is the ISHLT failure of 24 November in a different subject: a tracked
    # subject invisible to the title route.
    # MEASURED BEFORE ADDING, with the pubType route (a DIFFERENT route from
    # the journal list, per the 1 December rule). Over 17 Aug - 7 Dec 2026 the
    # seven terms below return 6 guidance records: 2 are in-scope documents the
    # archive did NOT hold (the AWMF/German guideline on antibiotic treatment of
    # severe multiresistant infections, 10.3238/arztebl.m2026.0154, unheld for
    # 99 days; and the Chinese Thoracic Society 2026 CAP guidelines,
    # 10.3760/cma.j.cn112147-20260930-00594), 2 were already held, 1 is
    # borderline-in-scope (paediatric empyema thoracis) and 1 is out of scope
    # (topical therapy for impetigo). Five of six plausibly relevant.
    # A WIDER SET WAS TESTED AND REJECTED: adding "infection", "infective",
    # "stewardship" raises the window's yield from 6 records to 18 and recovers
    # NOTHING FURTHER -- the extra 12 are urology, gastroenterology, transplant
    # CMV, STI, oncology, ENT and ME/CFS. The two recoveries come from
    # "antibiotic" and "pneumonia" alone; the rest are here on remit, because
    # endocarditis is a cardiac surgical indication and empyema a thoracic one.
    "pneumonia", "antibiotic", "antimicrobial", "bacteraemia", "bacteremia",
    "endocarditis", "empyema",
    # 9 DECEMBER: "ecmo" DID NOT MATCH ITS OWN EXPANDED FORM.
    # This is not a widening of scope -- "ecmo" has been a term from the start.
    # A title that spells the intervention out was invisible to it.
    # MEASURED, guidance route (behind the pubType gate), 17 Aug - 9 Dec 2026:
    # exactly ONE record carries the expanded form without the abbreviation --
    # the Chinese expert consensus on nutritional assessment and support for
    # paediatric ECMO patients (10.3760/cma.j.cn112140-20260601-00425, indexed
    # 16 September, unheld 84 days), recovered and published 9 December.
    # Found incidentally while measuring and REJECTING the nutrition terms.
    "extracorporeal membrane oxygenation",
]

# "obstetric" and "obstetrics" were added with "airway" and then REMOVED after
# measuring the change: on the 35 guidance records of 26 November the wider list
# recovered the SCARTD difficult-airway guideline and ALSO admitted an AOFOG
# statement on optimising caesarean delivery rates, which is obstetric practice
# and not anaesthesia or critical care. "airway" and the journal addition
# recover SCARTD on their own, so the broader terms bought a false positive and
# nothing else. Obstetric ANAESTHESIA reaches this archive through "anaesthesia",
# "analgesia", "airway" and the anaesthesiology journals, which is the right
# width.

# THE COLLECTION QUERIES ARE NARROWER THAN THIS LIST, ON PURPOSE (8 December).
# sweep_brief.sh carries 26 of these 38 terms. It omits "airway", the four
# Spanish terms and the seven infectious-disease terms of 7 December, because
# this list gates records already collected behind a pubType filter while that
# query IS the brief's collection gate. Measured over 24 Nov - 8 Dec:
# "antimicrobial" alone returns 519 records in 15 days against a route that
# returns 19-51 a day, and 118 of the 145 "airway" records pass in_scope()
# while almost none are in subject. in_scope() has no subject discrimination
# beyond a TERMS hit; behind a pubType gate that is harmless, in an ungated
# collection query it would not be. See the note above T= in sweep_brief.sh
# before changing either list.

# Matched against the record's journal abbreviation, so these are written as
# abbreviations. 24 November: "j heart lung transplant" was missing, and the
# ISHLT transplant-nursing consensus statement of 5 November was dropped
# because of it — ISHLT has been a tracked society since 13 September, and
# nothing in that document's title carries a TERMS word ("thoracic
# transplantation" is not "thoracic surgery"). A tracked society whose journal
# is absent from this list is invisible to the journal route entirely.
JOURNALS_GUIDANCE = [
    "anaesthesia", "anesthesiology", "crit care med", "intensive care med",
    "br j anaesth", "anaesth crit care pain med", "eur j cardiothorac surg",
    "ann thorac surg", "j thorac cardiovasc surg", "reg anesth pain med",
    "resuscitation", "j crit care", "crit care", "j heart lung transplant",
    "interact cardiovasc thorac surg", "eur heart j", "ann intensive care",
    "rev esp anestesiol reanim",
    # Added 27 November by auditing EVERY tracked society against the journal it
    # publishes guidance in, rather than waiting for the next miss. Three were
    # absent: Infect Dis Now (SPILF), Eur J Anaesthesiol (ESAIC) and
    # Med Intensiva (SEMICYUC). Eur J Anaesthesiol was the worst of the three,
    # because it was already in JOURNALS_BRIEF and not here -- so an ESAIC
    # guideline would have been swept for the brief and dropped by the guidance
    # filter, an asymmetry nothing would have surfaced except this audit.
    #
    # EXPOSURE MEASURED, AND IT IS ZERO. None of the three has had a guidance
    # record indexed since coverage began on 17 August 2026 (Infect Dis Now 0,
    # Eur J Anaesthesiol 0, Med Intensiva 0), though all three carry guidance
    # records in the years before. The holes were real and latent; no document
    # was lost to them.
    "infect dis now", "eur j anaesthesiol", "med intensiva",
    # Added 1 December after the journal-to-journal audit the 27 November one
    # did not do. That audit went SOCIETY -> JOURNAL and closed. Nothing had
    # asked the converse question: is every journal the BRIEF trusts also
    # trusted by the GUIDANCE filter? Eight journals were in JOURNALS_BRIEF and
    # not here, which is the exact asymmetry the Eur J Anaesthesiol finding was
    # about -- a guidance document swept for the brief and dropped by the
    # guidance filter.
    #
    # EXPOSURE MEASURED FOR ALL EIGHT, and unlike 27 November it is NOT zero.
    # Six have no guidance-typed record since coverage began on 17 August 2026
    # (Anesth Analg, Can J Anaesth, J Cardiothorac Vasc Anesth, JAMA, N Engl J
    # Med, Lancet, Am J Respir Crit Care Med all 0). Chest has 2. Circulation
    # has 1 guidance-typed record AND 15 AHA scientific statements that the
    # index does not type as guidance at all -- and four of those are not in
    # this archive, among them the 24 October multidisciplinary aortic surgery
    # statement, which is cardiothoracic surgery and squarely in scope.
    # THE FIRST JOURNAL-LIST HOLE WITH A DOCUMENT ACTUALLY IN IT.
    "circulation", "chest",
    # 2 DECEMBER: THE REST OF THEM, AND A CORRECTION TO HOW YESTERDAY MEASURED.
    # Yesterday I measured the exposure of each brief-only journal by querying
    # guidance pubTypes, found six at zero, called their holes latent and added
    # only Circulation and Chest. THE MEASUREMENT USED THE VERY ROUTE WHOSE
    # BLINDNESS THE SAME DAY'S FINDING WAS ABOUT. One day later JAMA published
    # two IAS-USA 2026 recommendations -- HIV treatment and HIV/STI prevention
    # -- both typed ['Journal Article'], invisible to pubType and therefore
    # invisible to the measurement that said JAMA was safe to leave out.
    #
    # RE-MEASURED WITH THE TITLE ROUTE, which is the instrument that can see an
    # untyped document: over 17 August to 2 December these seven journals carry
    # 23 in-scope records, 18 of them not in the archive. Chased one by one,
    # most are secondaries whose primary documents the archive does hold -- the
    # 2026 Surviving Sepsis Campaign guidelines and the 2026 ATS preoxygenation
    # guideline among them. The genuinely unrecorded primaries are the two
    # IAS-USA recommendations and an Official ATS clinical practice guideline on
    # as-needed inhaled corticosteroids in asthma (10.1093/ajrccm/aamag577).
    #
    # MEASURE A ROUTE'S BLIND SPOT WITH A DIFFERENT ROUTE. A hole measured with
    # the instrument that has the hole measures zero.
    #
    # The guidance list is now the brief list. There is no longer a journal this
    # archive will read for research and refuse to read for guidance.
    "anesth analg", "can j anaesth", "j cardiothorac vasc anesth", "jama",
    "n engl j med", "lancet", "am j respir crit care med",
]

JOURNALS_BRIEF = JOURNALS_GUIDANCE

# The one EXCLUSION in this filter, added 2026-12-01. Everything else here
# decides what to KEEP; this decides what to drop before any keep rule runs.
#
# WHY A JOURNAL RULE AND NOT A SPECIES TERM. Measured on 3,068 sweep records
# (24 November - 1 December) before it was written. A journal rule removes 26
# distinct works across eleven journal strings, every one of them veterinary or
# animal-science, and touches nothing this archive has ever reported. A rule on
# SPECIES WORDS IN THE TITLE would have removed 50 distinct works, among them
# ventilation-induced cognitive dysfunction in J Neuroinflammation, graft
# preservation in J Heart Lung Transplant, dapagliflozin in Intensive Care Med
# Exp -- preclinical papers this archive publishes on purpose, one of them the
# same shape as the 30 November meningeal-lymphatics item -- and two HUMAN
# Pasteurella multocida case reports that name the animal they came from.
# Animal MODELS of human disease are in scope; animal PATIENTS are not, and only
# the journal separates them.
#
# IT MUST BE TESTED AGAINST BOTH JOURNAL STRINGS. record_fields prefers the
# MEDLINE abbreviation, and the abbreviation of "Veterinary sciences" is
# "Vet Sci", which no "veterinar" stem matches. A stem measured against the full
# title and then applied to the abbreviation would have removed nothing at all
# while reporting 22 works removed -- the same class of mistake as computing a
# shortfall from one number and printing another.
JOURNALS_EXCLUDE = re.compile(r"(?i)(veterinar|\bvet\b|^animals\b)")

def journal_strings(r):
    """Every spelling of the journal this record carries, abbreviation included."""
    info = (r.get("journalInfo") or {}).get("journal") or {}
    out = [r.get("journalTitle") or "", info.get("medlineAbbreviation") or "",
           info.get("title") or ""]
    return [x.strip() for x in out if x and x.strip()]

def out_of_scope_journal(r):
    return any(JOURNALS_EXCLUDE.search(s) for s in journal_strings(r))

def record_fields(r):
    title = r.get("title") or ""
    j = r.get("journalTitle") or ""
    if not j:
        info = (r.get("journalInfo") or {}).get("journal") or {}
        j = info.get("medlineAbbreviation") or info.get("title") or ""
    return title, j

def in_scope(r, journals):
    if out_of_scope_journal(r):
        return False
    title, journal = record_fields(r)
    t = title.lower()
    for term in TERMS:
        if re.search(r"\b" + re.escape(term) + r"\b", t):
            return True
    j = journal.lower()
    return any(x in j for x in journals)

def load(path):
    d = json.load(open(path, encoding="utf-8"))
    return d if isinstance(d, list) else d.get("resultList", {}).get("result", [])

# Known true positives the filter must keep. The five EACTS October consensus
# documents were the original set; the ISHLT transplant-nursing statement was
# added on 25 November because the 24 November miss proved the EACTS five
# cannot detect a journal-list hole -- they are all in journals that were
# already on the list, so the test passed while a tracked society was invisible.
# A recall test only guards the journals its own fixtures name.
EACTS_FIVE = ["ezag182", "ezag187", "ezag221", "ezag226", "ivag217"]
MUST_KEEP = EACTS_FIVE + ["healun.2026.09.024"]

# The recall test needs an input file, and until 24 November that file lived in
# a scratch directory and was lost when the container was replaced -- so the
# test was in the repository and its fixture was not. claude/fixtures is the
# committed default: the five EACTS documents plus decoys. It is a
# RECONSTRUCTION. The original input held 304 records and this holds far fewer,
# so the pass/fail on the five is meaningful and the ratio is not comparable to
# the 304 -> 16/19 figure of 20 November.
DEFAULT_FIXTURE = "claude/fixtures/recall-eacts.json"

def main():
    args = sys.argv[1:]
    journals = JOURNALS_BRIEF
    if "--list" in args:
        i = args.index("--list")
        journals = JOURNALS_GUIDANCE if args[i + 1] == "guidance" else JOURNALS_BRIEF
        del args[i:i + 2]
    if args and args[0] == "--recall-test":
        recs = load(args[1] if len(args) > 1 else DEFAULT_FIXTURE)
        if recs and not (recs[0].get("title") or ""):
            sys.exit("recall test aborted: records carry no title — wrong resultType "
                     "(use lite or core, never idlist)")
        kept = [r for r in recs if in_scope(r, journals)]
        found = {k for k in MUST_KEEP
                 if any(k in (r.get("doi") or "") for r in kept)}
        missing = sorted(set(MUST_KEEP) - found)
        print(f"{len(recs)} -> {len(kept)}; known true positives retained "
              f"{len(found)}/{len(MUST_KEEP)}")
        if missing:
            print("MISSING:", missing)
        sys.exit(0 if not missing else 1)
    recs = load(args[0])
    kept = [r for r in recs if in_scope(r, journals)]
    json.dump(kept, open(args[1], "w", encoding="utf-8"))
    print(f"{args[0]}: {len(recs)} -> {len(kept)}")

if __name__ == "__main__":
    main()
