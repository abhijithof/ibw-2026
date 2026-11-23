#!/bin/sh
# usage: tools/shot.sh out.png WxH [hash]
cd "$(dirname "$0")/.." && python -I tools/build.py >/dev/null && python -I -c "
import pathlib
p=pathlib.Path('dist/index.html').read_text(encoding='utf-8')
pathlib.Path('dist/preview.html').write_text('<!doctype html><html><head><meta charset=utf8><meta name=viewport content=\"width=device-width,initial-scale=1\"><style>body{margin:0}</style><script>'+__import__('os').environ.get('PRE','')+'</script></head><body>'+p+'</body></html>',encoding='utf-8')"
"/c/Program Files (x86)/Microsoft/Edge/Application/msedge.exe" --headless=new --disable-gpu --hide-scrollbars --window-size=$2 --virtual-time-budget=3000 --screenshot="$1" "file:///C:/Users/USER/ibw-floor-maps/dist/preview.html$3" >/dev/null 2>&1
echo done
