#!/bin/bash
# THE SECOND GUIDANCE ROUTE: a TITLE route over the guidance journal list,
# independent of pubType. Added 1 December 2026.
#
# WHY IT EXISTS. Until today the guidelines watch had exactly ONE automated
# route: Europe PMC pubType (Practice Guideline, Guideline, Consensus
# Development Conference). That route cannot see a document the index does not
# type as guidance, and on 1 December that cost was measured rather than
# imagined. The 2026 ESC Guidelines on cardiac rehabilitation
# (10.1093/eurheartj/ehag099) and the 2026 ESC Guidelines for cardiovascular
# disease and chronic kidney disease (10.1093/eurheartj/ehag098) were both
# indexed on 30 August 2026, inside the coverage window, in European Heart
# Journal, which has been on the guidance journal list from the start. Both
# carry pubType ['Journal Article'] and a ZERO-CHARACTER abstract. The pubType
# route never saw them and the abstract route had nothing to read.
#
# THE ARCHIVE HELD THEIR CORRECTIONS AND NOT THEM. On 26 October it recorded
# three errata -- ehag887, zwag550 and ehag884 -- noted that all three were
# abstract-free, and never asked whether the guidelines they correct were held.
# The rule for exactly this ("for a secondary record, search for the underlying
# document by title") was written on 25 November and was not swept back over
# the leads already sitting in the archive. That is the third time a rule has
# been written and applied only to what was in view: the 17 November tools rule
# cost idx.sh on 24 November, and the 24 November journal-list fix left the
# query that feeds it unchanged until 25 November.
#
# MEASURED BEFORE IT WAS ADDED. Over 17 August to 1 December this route returns
# 114 records, 55 of them already in the archive. That is about one record a
# day, so the whole route can be read by hand, and its precision is poor on
# purpose: most of the rest are errata, replies, adherence studies and
# editorials, among which sit roughly fourteen primary guidance documents the
# pubType route never surfaced.
#
# Usage:  guidance_title.sh OUTFILE FROM_DATE TO_DATE
#   e.g.  guidance_title.sh /tmp/claude-0/gt.json 2026-11-22 2026-12-01
# Read every record it returns. Precision is not the point; the pubType route
# is the precise one and it is not sufficient.
set -u
cd /home/user/medical-literature
source claude/tools/epmc.sh
source claude/tools/epmc_all.sh

OUT="${1:?usage: guidance_title.sh OUTFILE FROM_DATE TO_DATE}"
FROM="${2:?from date}"
TO="${3:?to date}"

# 8 DECEMBER: "scientific statement" AND ITS SIBLINGS ADDED.
# classify_guidance.py has matched "scientific statement", "society statement"
# and "joint statement" in SELF_GUIDANCE_STRONG since it was written. THIS
# QUERY DID NOT, so the classifier could recognise a document class the
# collection never handed it -- the 2 December lesson ("a classifier cannot
# classify what the query never collected") in the same file family.
# MEASURED, 17 Aug - 8 Dec 2026: TITLE:"scientific statement" returns 43
# records across all sources; 19 pass scope_filter with the guidance journal
# list and 6 of those 19 were already in the archive. Nearly every one is typed
# ['Review', 'Journal Article'], so THE pubType ROUTE CANNOT SEE ANY OF THEM.
# The clearest core-scope loss is the AHA scientific statement on
# multidisciplinary collaboration in the performance of aortic surgery
# (10.1161/cir.0000000000001490, Circulation, indexed 24 October, unheld 45
# days). The six that DID reach the archive arrived through sweep_brief.sh's
# JOURNAL:"Circulation" arm -- a route built for research papers -- which is to
# say they were caught by accident, not by this route.
# Cost of the addition is small because this route crosses the guidance words
# with the journal list, so it cannot flood: ~19 records in 113 days.
# 11 DECEMBER: THE VOCABULARY DIFF THE 8 DECEMBER NOTE CALLED FOR, FINALLY RUN.
# On 8 December "scientific statement" was found to be in classify_guidance.py
# and absent here, and the note written that day says: "AUDIT THE COLLECTION
# QUERY AGAINST THE CLASSIFIER'S OWN VOCABULARY. If the classifier names a
# document class, something upstream must be able to fetch it. That diff would
# have found this in one command." THE DIFF WAS NOT RUN, AND IT COST ANOTHER
# DOCUMENT CLASS THREE DAYS LATER.
# WHAT IT COST, PRECISELY: `declaration` has been in SELF_GUIDANCE_WEAK from the
# start and was never here, so THE LONDON DECLARATION -- published
# simultaneously in Anesthesiology, BJA and EJA, all three on this journal list
# -- was invisible to both guidance routes. It entered the index on 5 DECEMBER
# (BJA) and 6 December (EJA) and was missed by the watches of 6, 8, 9 and 10
# December. It reached the archive on 11 December only because the BRIEF's
# journal arm caught the Anesthesiology version: the THIRD time in four days
# that a research-paper route covered for this one.
# MEASURED BEFORE ADDING, 17 Aug - 11 Dec 2026, each phrase crossed with the
# guidance scope filter:
#   declaration              49 records, 10 in scope  -> ADDED (3 are the
#                            London Declaration in three journals)
#   practice advisory         5 records,  2 in scope  -> ADDED, and both are
#                            ASA PRACTICE ADVISORIES dated 2027 in
#                            Anesthesiology (10.1097/aln.0000000000006371 and
#                            ...6370), neither held. ASA IS A TRACKED SOCIETY
#                            AND ITS OWN DOCUMENT CLASS COULD NOT BE FETCHED.
#   practice parameter        4 records,  0 in scope  -> ADDED on remit: ASA
#                            uses the phrase; zero cost so far.
#   appropriateness criteria 16 records,  0 in scope  -> ADDED on remit; zero
#                            cost so far (ACR criteria are out of subject).
# REJECTED BY MEASUREMENT:
#   standards               596 records,  8 in scope, and reading those eight
#                            they are commentary -- "Commentary: Rethinking
#                            Standards in Mitral Valve Surgery", "In Defense of
#                            Essential...", "Quality standards for preclinical
#                            research". `standards` is a common noun, not a
#                            document-class phrase. This is the `airway` result
#                            again: yield high, subject precision poor.
T='(TITLE:"guideline" OR TITLE:"guidelines" OR TITLE:"consensus" OR TITLE:"position statement" OR TITLE:"position paper" OR TITLE:"recommendations" OR TITLE:"scientific statement" OR TITLE:"society statement" OR TITLE:"joint statement" OR TITLE:"scientific advisory" OR TITLE:"declaration" OR TITLE:"practice advisory" OR TITLE:"practice parameter" OR TITLE:"appropriateness criteria")'
J='(JOURNAL:"European heart journal" OR JOURNAL:"Circulation" OR JOURNAL:"Chest" OR JOURNAL:"Anaesthesia" OR JOURNAL:"Anesthesiology" OR JOURNAL:"Critical care medicine" OR JOURNAL:"Intensive care medicine" OR JOURNAL:"British journal of anaesthesia" OR JOURNAL:"Anaesthesia critical care and pain medicine" OR JOURNAL:"European journal of cardio-thoracic surgery" OR JOURNAL:"The Annals of thoracic surgery" OR JOURNAL:"The Journal of thoracic and cardiovascular surgery" OR JOURNAL:"Regional anesthesia and pain medicine" OR JOURNAL:"Resuscitation" OR JOURNAL:"Journal of critical care" OR JOURNAL:"Critical care" OR JOURNAL:"The Journal of heart and lung transplantation" OR JOURNAL:"Interactive cardiovascular and thoracic surgery" OR JOURNAL:"Annals of intensive care" OR JOURNAL:"Revista espanola de anestesiologia y reanimacion" OR JOURNAL:"Infectious diseases now" OR JOURNAL:"European journal of anaesthesiology" OR JOURNAL:"Medicina intensiva" OR JOURNAL:"JAMA" OR JOURNAL:"The New England journal of medicine" OR JOURNAL:"Lancet" OR JOURNAL:"American journal of respiratory and critical care medicine" OR JOURNAL:"Anesthesia and analgesia" OR JOURNAL:"Canadian journal of anaesthesia" OR JOURNAL:"Journal of cardiothoracic and vascular anesthesia")'

echo "--- guidance title route $FROM .. $TO ---"
epmc_all "$T AND $J AND FIRST_IDATE:[$FROM TO $TO]" "$OUT" core 200
echo "=== DONE ==="
