#!/bin/bash
# Take a Europe PMC index reading: whole database, the eleven-source decomposition,
# the residual, and the recent FIRST_IDATE buckets — each with the second it was read.
#
# WHY THIS IS IN THE REPOSITORY (added 2026-11-24, and overdue).
# This reading has been taken every day since late October from a script in
# /tmp/claude-0/. On 18 November the Europe PMC helpers were moved into the repo
# precisely because they had "survived every container between 25 October and
# 17 November by luck". This script was not moved, kept running on that luck for
# six more days, and TODAY THE CONTAINER WAS REPLACED AND IT WAS GONE — along
# with the repo clone. It had to be rebuilt from the notes mid-run.
#
# RULES THIS SCRIPT ENCODES, each earned:
#  - Every number carries the SECOND it was read (20 Nov: a subtraction bound
#    that mixed instants had to be reported as instant-mixed).
#  - The date buckets are read in BOTH passes, not only at the end (20 Nov).
#  - SUM and RESIDUAL are printed so a decomposition can be checked to zero.
#
# AND THE RULE FOR READING THE OUTPUT (22-23 Nov): before calling two readings a
# stall, compute what the DAY'S OWN RATE predicts for the gap between them. The
# rate has varied forty-fold (0.065/min on 22 Nov, 0.397/min on 23 Nov, 2.6/min
# on 21 Nov). Under about three predicted records the comparison HAS NO POWER and
# must be reported as having none.
#
# Usage:  index_reading.sh LABEL [YYYY-MM-DD ...]
# With no dates it reads the five most recent days ending today (UTC).
set -u
cd "$(dirname "$0")/../.." || exit 1
source claude/tools/epmc.sh

# Give this run its own scratch file so a concurrent caller of epmc cannot race
# it, and make a failed read SAY SO. Added 2026-12-06 after the 5 December
# reading printed a date line with no total while its per-source lines printed
# normally: the blank was indistinguishable from a zero. ERROR is not a number,
# so nothing downstream can quietly average or subtract it.
export EPMC_OUT="/tmp/claude-0/epmc_idx_$$.json"
trap 'rm -f "$EPMC_OUT"' EXIT

tot() {
  if ! epmc "$1" idlist 1 >/dev/null 2>&1; then
    echo "ERROR(query failed: $1)" >&2; echo "ERROR"; return 0
  fi
  python3 -c "import json;print(json.load(open('$EPMC_OUT'))['hitCount'])" 2>/dev/null \
    || { echo "ERROR(unreadable body: $1)" >&2; echo "ERROR"; }
}

SUM_BROKEN=0
LABEL="${1:-READING}"; shift || true
if [ "$#" -gt 0 ]; then DATES=("$@"); else
  DATES=()
  for i in 4 3 2 1 0; do DATES+=("$(date -u -d "-$i day" +%Y-%m-%d)"); done
fi

echo "$LABEL START $(date -u +%H:%M:%S)"
W=$(tot '*:*'); echo "WHOLE=$W @ $(date -u +%H:%M:%S)"
S=0
for s in MED PMC PAT PPR AGR ETH CBA CTX HIR NBK CIT; do
  v=$(tot "SRC:$s"); echo "$s $v"
  if [ "$v" = "ERROR" ]; then SUM_BROKEN=1; else S=$((S+v)); fi
done
if [ "${SUM_BROKEN:-0}" = "1" ] || [ "$W" = "ERROR" ]; then
  echo "SUM=ERROR RESIDUAL=ERROR (at least one bucket or the whole count did not read)"
else
  echo "SUM=$S RESIDUAL=$((W-S))"
fi
# PER-SOURCE SPLIT FOR EACH DAY, added 2026-11-28. On that day the count for
# 26 November fell from 18,558 to 10,277 -- a loss of 8,281 records, 44.6%, from
# a day already settled, two orders of magnitude larger than the 1 to 245 losses
# recorded on the three previous days. The whole-database PMC bucket shed 7,445
# the same morning, the same order of magnitude. THE QUESTION COULD NOT BE
# ANSWERED, because only the DAY TOTAL had ever been recorded and not its split
# by source, so there was nothing to compare the surviving 692 PMC records
# against. Recording the split makes the next such loss attributable.
# PER-DATE RESIDUAL, added 2026-12-06. The split below prints three sources while
# a date's total counts all eleven, so the three need not sum to the total -- and
# nobody had ever checked. Computed by hand for the first time on 6 December it was
# 0 on three dates and 2 on a fourth, and 71 on that same date the day before. A
# per-date residual that MOVES means a source outside the three is contributing to
# a date, which nothing in the daily reading would otherwise show. It is printed
# rather than asserted to be zero.
for d in "${DATES[@]}"; do
  DT=$(tot "FIRST_IDATE:$d")
  echo "idx $d: $DT @ $(date -u +%H:%M:%S)"
  DS=0; DBROKEN=0
  for s in MED PMC PPR; do
    v=$(tot "FIRST_IDATE:$d AND SRC:$s")
    echo "  idx $d $s: $v"
    if [ "$v" = "ERROR" ]; then DBROKEN=1; else DS=$((DS+v)); fi
  done
  if [ "$DBROKEN" = "1" ] || [ "$DT" = "ERROR" ]; then
    echo "  idx $d RESIDUAL: ERROR (a component or the date total did not read)"
  else
    echo "  idx $d RESIDUAL: $((DT-DS))  (total minus MED+PMC+PPR)"
  fi
done
echo "$LABEL END $(date -u +%H:%M:%S)"
