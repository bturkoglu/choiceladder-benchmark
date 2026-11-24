#!/bin/bash
cd "$(dirname "$0")"
while true; do
  python3 topages.py
  todo=$(for f in pages/*.txt; do k=$(basename $f .txt); [ -s extract/$k.json ] || echo $k; done)
  fetching=$(pgrep -f "python3 fetch.py" | head -1)
  if [ -z "$todo" ] && [ -z "$fetching" ]; then echo "$(date) all done: $(ls extract | wc -l) extracts"; break; fi
  [ -n "$todo" ] && echo "$todo" | head -60 | xargs -P 6 -n 1 ./extract.sh
  [ -z "$todo" ] && sleep 120
  echo "$(date) extracts $(ls extract | wc -l) / pages $(ls pages | wc -l)"
done
