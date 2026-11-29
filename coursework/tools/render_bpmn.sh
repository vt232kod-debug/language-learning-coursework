#!/bin/bash
# Рендер BPMN-моделі в PNG через bpmn-js у Chrome без вікна: ./render_bpmn.sh <file.bpmn> <out.png>
set -e
BPMN="$(cd "$(dirname "$1")" && pwd)/$(basename "$1")"; OUT="$2"
LIB="$HOME/.local/share/mapz-tools/bpmn/node_modules/bpmn-js/dist"
TMP="$(mktemp -d)"
python3 - "$BPMN" "$LIB" "$TMP/index.html" <<'PY'
import sys, json
bpmn, lib, out = sys.argv[1:]
xml = open(bpmn, encoding='utf8').read()
js = open(lib + '/bpmn-viewer.production.min.js', encoding='utf8').read()
css = ''.join(open(lib + '/assets/' + f, encoding='utf8').read() for f in ['diagram-js.css', 'bpmn-js.css'])
open(out, 'w', encoding='utf8').write(f"""<!doctype html><html><head><meta charset="utf-8"><style>{css}
html,body{{margin:0;background:#fff}} #c{{width:2400px;height:1400px}} .djs-label{{font-family:Helvetica}}</style></head>
<body><div id="c"></div><script>{js}</script><script>
const v=new BpmnJS({{container:'#c'}});
v.importXML({json.dumps(xml)}).then(()=>{{const c=v.get('canvas');c.zoom('fit-viewport');document.title='done';}});
</script></body></html>""")
PY
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new --disable-gpu --hide-scrollbars \
  --user-data-dir="$TMP/profile" --window-size=2400,1400 --force-device-scale-factor=2 --virtual-time-budget=5000 \
  --screenshot="$OUT" "file://$TMP/index.html" >/dev/null 2>&1
rm -rf "$TMP"
