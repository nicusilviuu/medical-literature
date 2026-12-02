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

T='(TITLE:"guideline" OR TITLE:"guidelines" OR TITLE:"consensus" OR TITLE:"position statement" OR TITLE:"position paper" OR TITLE:"recommendations")'
J='(JOURNAL:"European heart journal" OR JOURNAL:"Circulation" OR JOURNAL:"Chest" OR JOURNAL:"Anaesthesia" OR JOURNAL:"Anesthesiology" OR JOURNAL:"Critical care medicine" OR JOURNAL:"Intensive care medicine" OR JOURNAL:"British journal of anaesthesia" OR JOURNAL:"Anaesthesia critical care and pain medicine" OR JOURNAL:"European journal of cardio-thoracic surgery" OR JOURNAL:"The Annals of thoracic surgery" OR JOURNAL:"The Journal of thoracic and cardiovascular surgery" OR JOURNAL:"Regional anesthesia and pain medicine" OR JOURNAL:"Resuscitation" OR JOURNAL:"Journal of critical care" OR JOURNAL:"Critical care" OR JOURNAL:"The Journal of heart and lung transplantation" OR JOURNAL:"Interactive cardiovascular and thoracic surgery" OR JOURNAL:"Annals of intensive care" OR JOURNAL:"Revista espanola de anestesiologia y reanimacion" OR JOURNAL:"Infectious diseases now" OR JOURNAL:"European journal of anaesthesiology" OR JOURNAL:"Medicina intensiva" OR JOURNAL:"JAMA" OR JOURNAL:"The New England journal of medicine" OR JOURNAL:"Lancet" OR JOURNAL:"American journal of respiratory and critical care medicine" OR JOURNAL:"Anesthesia and analgesia" OR JOURNAL:"Canadian journal of anaesthesia" OR JOURNAL:"Journal of cardiothoracic and vascular anesthesia")'

echo "--- guidance title route $FROM .. $TO ---"
epmc_all "$T AND $J AND FIRST_IDATE:[$FROM TO $TO]" "$OUT" core 200
echo "=== DONE ==="
