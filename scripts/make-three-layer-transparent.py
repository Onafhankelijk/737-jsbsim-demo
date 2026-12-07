#!/usr/bin/env python3
"""Make the Three.js aircraft scene transparent so the MapLibre world is visible beneath it."""
from pathlib import Path
import re
import sys

p = Path(sys.argv[1] if len(sys.argv) > 1 else "site/index.html")
s = p.read_text(encoding="utf-8")

# Enable alpha at WebGL context creation, not merely in CSS.
pat = re.compile(r"(?P<prefix>(?:const|let|var)\s+)?(?P<name>[A-Za-z_$][\w$]*)\s*=\s*new\s+THREE\.WebGLRenderer\((?P<args>[^;]*)\)")
m = pat.search(s)
if not m:
    raise SystemExit("Three.js WebGLRenderer constructor not found; refusing to publish an opaque canvas.")
args = m.group("args").strip()
if not args:
    args = "{alpha:true,antialias:true}"
elif args.startswith("{") and args.endswith("}"):
    if not re.search(r"\balpha\s*:", args):
        args = args[:-1] + ",alpha:true}"
else:
    args = "{...(" + args + "),alpha:true}"
replacement = (m.group("prefix") or "") + m.group("name") + "=new THREE.WebGLRenderer(" + args + ")"
s = s[:m.start()] + replacement + s[m.end():]
renderer = m.group("name")

# Clear to transparent and remove any opaque scene background immediately before render.
render_pat = re.compile(re.escape(renderer) + r"\.render\(\s*(?P<scene>[A-Za-z_$][\w$]*)\s*,")
rm = render_pat.search(s)
if not rm:
    raise SystemExit("Three.js render call not found; refusing to publish an opaque canvas.")
scene = rm.group("scene")
prefix = scene + ".background=null;" + renderer + ".setClearColor(0x000000,0);"
s = s[:rm.start()] + prefix + s[rm.start():]

# Keep the canvas itself transparent too.
s = re.sub(r"(#c\s*\{[^}]*?)\}", lambda m: (m.group(1) + (";" if not m.group(1).rstrip().endswith(";") else "") + "background:transparent!important;pointer-events:none!important}"), s, count=1, flags=re.S)

p.write_text(s, encoding="utf-8")
print("Three.js canvas transparency enabled:", p)
