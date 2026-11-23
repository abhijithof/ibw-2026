#!/bin/bash
cd /c/Users/USER/ibw-speaker-posts
while IFS='|' read -r name hint; do
  [ -z "$name" ] && continue
  PYTHONIOENCODING=utf-8 python scripts/find_photos.py "$name" "$hint" 14 > /dev/null 2>&1 && echo "ok $name" || echo "FAIL $name"
done < scripts/names.txt
echo DONE
