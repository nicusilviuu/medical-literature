# EPMC_OUT lets a caller give this helper its OWN output file. Added 2026-12-06.
# Every caller shared /tmp/claude-0/epmc.json, so two concurrent callers raced for
# it: one wrote while the other read. On 5 December that produced an index-reading
# line with NO TOTAL at all -- "idx 2026-12-03:" followed by three healthy-looking
# per-source lines -- because the body check passed on one process's write and the
# read then hit another's partial file. A BLANK WHERE A TOTAL SHOULD BE READS AS
# ZERO to anyone skimming, which is the worst shape a silent failure can take.
# The default is unchanged, so every existing caller keeps working.
epmc() {
  local q="$1" rt="${2:-lite}" ps="${3:-25}" code
  local out="${EPMC_OUT:-/tmp/claude-0/epmc.json}"
  for i in 1 2 3 4 5 6; do
    code=$(curl -s -o "$out" -w "%{http_code}" -G \
      "https://www.ebi.ac.uk/europepmc/webservices/rest/search" \
      --data-urlencode "query=$q" --data-urlencode "resultType=$rt" \
      --data-urlencode 'format=json' --data-urlencode "pageSize=$ps")
    if [ "$code" = "200" ]; then
      if python3 -c "import json,sys; d=json.load(open('$out')); sys.exit(0 if 'hitCount' in d else 1)" 2>/dev/null; then
        return 0
      fi
      echo "epmc: HTTP 200 but body has no hitCount (attempt $i) — retrying" >&2
    else
      echo "epmc: HTTP $code (attempt $i) — retrying" >&2
    fi
    sleep 15
  done
  echo "epmc: FAILED after 6 attempts — query: $q" >&2; return 1
}
