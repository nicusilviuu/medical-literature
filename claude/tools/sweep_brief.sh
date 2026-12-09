#!/bin/bash
# The daily brief sweep: two Europe PMC collections per day, a TITLE route and a
# JOURNAL route, split per day because cursorMark paging silently dropped a
# record on 20 November and per-day queries recovered all 462.
#
# IT LIVES HERE, NOT IN A SCRATCH DIRECTORY. On 24 November the container was
# replaced and took /tmp/claude-0/idx.sh with it -- the index reading, the one
# daily instrument the 17 November rule had not been applied to. This script was
# in the same scratch directory and survived only because the container did.
#
# THE JOURNAL LIST HAD THE SAME HOLE FOUND IN scope_filter.py ON 24 NOVEMBER.
# That day's guidelines watch missed an ISHLT consensus statement because
# "j heart lung transplant" was absent from the filter's journal list. The
# filter was fixed and THIS QUERY WAS NOT, so the collection side still could
# not see the journal the filter had just learned to keep. Fixing the filter and
# leaving the query is the same partial-sweep mistake the 17 November rule was
# written about. The three journals added here are the three added there.
#
# Usage:  sweep_brief.sh PREFIX YYYY-MM-DD [YYYY-MM-DD ...]
#   writes <PREFIX>_t_<date>.json and <PREFIX>_j_<date>.json per day, and
#   prints hitCount / pages / unique / SHORTFALL for each. SHORTFALL must be 0.
set -u
cd /home/user/medical-literature
source claude/tools/epmc.sh
source claude/tools/epmc_all.sh

PREFIX="${1:?usage: sweep_brief.sh PREFIX DATE [DATE ...]}"; shift
DATES=("$@")
[ ${#DATES[@]} -gt 0 ] || { echo "sweep_brief: no dates given" >&2; exit 2; }

# 9 DECEMBER -- THE FIRST TERM THIS ROUTE'S OWN MEASUREMENT HAS JUSTIFIED.
# "extracorporeal membrane oxygenation" added. It is not a widening of scope:
# "ECMO" was already here and simply did not match its own expanded form.
# MEASURED on this route, 25 Nov - 9 Dec 2026 (15 days), MED+PMC: 34 records
# carry the expanded form, 32 of them WITHOUT the abbreviation, and 27 of those
# match NO term in this query at all. Reading the titles, they are
# overwhelmingly in subject -- VA/VV ECMO outcomes, propofol sedation during
# ECMO, next-day bleeding prediction on ECMO, CRRT during ECMO, hyperoxia and
# neurologic complications in paediatric VA-ECMO. About 2 records a day.
# CONTRAST WITH THE TERMS THIS ROUTE REFUSED on 8 December: of 145 "airway"
# records, 118 passed the filter and about six were in subject, because a body
# part catches everything. "extracorporeal membrane oxygenation" names a
# specific intervention, so its precision is high. THAT is the test a candidate
# term has to pass here -- yield AND subject precision, measured, not assumed.
# RECORDED BUT NOT ACTED ON: several of the 27 are in ASAIO Journal, the
# dedicated extracorporeal-support journal, which is on neither the term nor
# the journal list. A journal-list change needs its own measurement.
# DELIBERATE DIVERGENCE FROM scope_filter.TERMS -- DO NOT "RECONCILE" THESE.
# 8 December: this query carries 26 title terms; scope_filter.TERMS carries 38.
# The 12 it does not carry are "airway", the four Spanish terms, and the seven
# infectious-disease terms added on 7 December. THAT GAP IS LOAD-BEARING.
# THE TWO LISTS DO DIFFERENT JOBS. scope_filter.TERMS gates records that have
# ALREADY been collected -- in the guidance route, behind a pubType filter that
# has cut the day to a handful -- so widening it is nearly free. THIS query IS
# the collection gate for the brief, with no pubType ahead of it, so its width
# is the route's width.
# MEASURED, 24 Nov - 8 Dec 2026 (15 days), records per term in MED+PMC:
#   antimicrobial 519 · antibiotic 354 · pneumonia 212 · airway 145 ·
#   bacteremia 85 · endocarditis 82 · empyema 11 · bacteraemia 10
#   (1,352 in total across the eight). This route currently returns 19-51
#   records A DAY, so "antimicrobial" alone would roughly double it.
# AND THE RECORDS ARE NOT THIS ARCHIVE'S SUBJECT. Of the 145 "airway" records,
# 118 pass scope_filter with the brief journal list -- and reading them, they
# are asthma immunology, airway epithelial cell biology, sleep-apnoea
# orthodontics, mouse models and bronchoscopy. Perhaps six are in subject.
# scope_filter passes anything with a TERMS hit, so it has no subject
# discrimination beyond the term itself; behind a pubType gate that does not
# matter, and here it would.
# SO: add a term here only after measuring ITS OWN daily yield against this
# route, not because the filter already has it.
T='(TITLE:"anaesthesia" OR TITLE:"anesthesia" OR TITLE:"anaesthetic" OR TITLE:"anesthetic" OR TITLE:"intensive care" OR TITLE:"critical care" OR TITLE:"critically ill" OR TITLE:"resuscitation" OR TITLE:"sepsis" OR TITLE:"septic" OR TITLE:"cardiac surgery" OR TITLE:"thoracic surgery" OR TITLE:"cardiothoracic" OR TITLE:"perioperative" OR TITLE:"postoperative" OR TITLE:"ICU" OR TITLE:"ventilation" OR TITLE:"ventilated" OR TITLE:"intubation" OR TITLE:"extubation" OR TITLE:"analgesia" OR TITLE:"sedation" OR TITLE:"delirium" OR TITLE:"cardiac arrest" OR TITLE:"ECMO" OR TITLE:"extracorporeal membrane oxygenation" OR TITLE:"nerve block")'
J='(JOURNAL:"Anaesthesia" OR JOURNAL:"Anesthesiology" OR JOURNAL:"Critical care medicine" OR JOURNAL:"Intensive care medicine" OR JOURNAL:"British journal of anaesthesia" OR JOURNAL:"Anaesthesia critical care and pain medicine" OR JOURNAL:"European journal of cardio-thoracic surgery" OR JOURNAL:"The Annals of thoracic surgery" OR JOURNAL:"Regional anesthesia and pain medicine" OR JOURNAL:"Resuscitation" OR JOURNAL:"Journal of critical care" OR JOURNAL:"Critical care" OR JOURNAL:"Anesthesia and analgesia" OR JOURNAL:"European journal of anaesthesiology" OR JOURNAL:"Journal of cardiothoracic and vascular anesthesia" OR JOURNAL:"Circulation" OR JOURNAL:"JAMA" OR JOURNAL:"The New England journal of medicine" OR JOURNAL:"Lancet" OR JOURNAL:"Chest" OR JOURNAL:"The Journal of heart and lung transplantation" OR JOURNAL:"Interactive cardiovascular and thoracic surgery" OR JOURNAL:"Annals of intensive care")'

for d in "${DATES[@]}"; do
  echo "--- title $d ---"; epmc_all "$T AND FIRST_IDATE:$d" "${PREFIX}_t_$d.json" core 200
  echo "--- journal $d ---"; epmc_all "$J AND FIRST_IDATE:$d" "${PREFIX}_j_$d.json" core 200
done
echo "=== DONE ==="
