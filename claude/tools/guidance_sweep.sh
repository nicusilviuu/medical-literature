#!/bin/bash
# THE GUIDANCE pubType ROUTE, with the pubType it was missing.
#
# Until 1 December 2026 this route was typed into the run by hand and asked for
# three pubTypes: Practice Guideline, Guideline, Consensus Development
# Conference. It never asked for "Consensus Statement".
#
# MEASURED, NOT GUESSED. Over 17 August to 1 December 2026, 352 records carry
# PUB_TYPE "Consensus Statement" and NONE of the three the route asked for. Put
# through scope_filter.py --list guidance, 23 are in this archive's subject
# scope. ELEVEN were caught by other routes. TWELVE ARE NOT IN THE ARCHIVE,
# among them an evidence-based GRADE guideline on perioperative mechanical
# ventilation from the Brazilian Society of Anesthesiology (indexed two days
# into coverage), a European Delphi consensus on landiolol for new-onset atrial
# fibrillation in septic shock, and a Delphi consensus on fungal pneumonia in
# non-neutropenic critically ill patients.
#
# The November month audit was queued to score two classifier fixes out of
# sample. It found instead that the COLLECTION QUERY upstream of the classifier
# was missing a pubType, and a classifier cannot classify what the query never
# collected. Audit the query before the thing that reads its output.
#
# THIS IS NOT THE ONLY ROUTE AND MUST NOT BE TREATED AS ONE. A document the
# index types as a plain Journal Article is invisible here whatever pubTypes are
# listed -- the 2026 ESC Guidelines on cardiac rehabilitation and on
# cardiovascular disease and chronic kidney disease are both typed
# ['Journal Article'] with no abstract. Run claude/tools/guidance_title.sh as
# well, every day, and read what it returns.
#
# Usage:  guidance_sweep.sh OUTFILE FROM_DATE TO_DATE
set -u
cd /home/user/medical-literature
source claude/tools/epmc.sh
source claude/tools/epmc_all.sh

OUT="${1:?usage: guidance_sweep.sh OUTFILE FROM_DATE TO_DATE}"
FROM="${2:?from date}"
TO="${3:?to date}"

P='(PUB_TYPE:"Practice Guideline" OR PUB_TYPE:"Guideline" OR PUB_TYPE:"Consensus Development Conference" OR PUB_TYPE:"Consensus Statement")'

echo "--- guidance pubType route $FROM .. $TO ---"
epmc_all "$P AND FIRST_IDATE:[$FROM TO $TO]" "$OUT" core 200
echo "=== DONE ==="
