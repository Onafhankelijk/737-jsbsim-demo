#!/usr/bin/env python3
"""Make the Three.js aircraft scene transparent so the MapLibre world is visible beneath it."""
from pathlib import Path
import re
import sys

p = Path(sys.argv[1] if len(sys.argv) > 1 else "site/index.html")
s = p.read_text(encoding="utf-8")

# Find the Three.js WebGLRenderer declaration and ensure alpha is enabled at
# context creation (setting clear alpha afterwards alone is not sufficient).
pat = re.compile(r"(?P<prefix>(?:const|let|var)\\s+)?(?P<name>[A-Za-z_$][\\w$]*)\\s*=\\s*new\\s+THREE\\.WebGLRenderer\\((?P<args>[^;]*)\\)")
m = pat.search(s)
if not m:
    raise SystemExit("Three.js WebGLRenderer constructor not found; cannot safely expose the MapLibre background.")
args = m.group("args").strip()
if not args:
    args = "{alpha:true,antialias:true}"
elif args.startswith("{") and args.endswith("}"):
    if not re.search(r"\\balpha\\s*:", args):
        args = args[:-1] + ",alpha:true}"
else:
    # Preserve an existing options expression while forcing alpha on.
    args = "{...(" + args + "),alpha:true}"
replacement = (m.group("prefix") or "") + m.group("name") + "=new THREE.WebGLRenderer(" + args + ")"
s = s[:m.start()] + replacement + s[m.end():]
renderer = m.group("name")

# Make the WebGL canvas clear to transparent on every frame. This preserves
# the existing aircraft, runway and cockpit geometry while revealing MapLibre.
clear_call = renderer + ".setClearColor(0x000000,0);"
if clear_call not in s:
    render_pat = re.compile(re.escape(renderer) + r"\\.render\\((?P<scene>[A-Za-z_$][\\w$]*),(?P<camera>[A-Za-z_$][\\w$]*)\\)")
    rm = render_pat.search(s)
    if not rm:
        raise SystemExit("Three.js render call not found; refusing to publish an opaque canvas.")
    s = s[:rm.start()] + clear_call + s[rm.start():]

scene_pat = re.compile(r"(?P<scene>[A-Za-z_$][\\w$]*)\\s*=\\s*new\\s+THREE\\.Scene\\s*\\(")
sm = scene_pat.search(s)
if sm:
    scene = sm.group("scene")
    # Force a transparent scene background at each render, even if a later
    # initialization statement assigns a dark background.
    render_pat = re.compile(re.escape(renderer) + r"\\.render\\(" + re.escape(scene) + r",")
    rm = render_pat.search(s)
    if rm:
        s = s[:rm.start()] + scene + ".background=null;" + s[rm.start():]

# Keep the canvas itself transparent in CSS as well.
s = re.sub(r"(#c\\s*\\{[^}]*?)\\}", lambda m: m.group(1) + ";background:transparent!important}" if "background:" not in m.group(1) else re.sub(r"background\\s*:[^;}]*(;|$)", "background:transparent!important;", m.group(1)) + "}", s, count=1, flags=re.S)

p.write_text(s, encoding="utf-8")
print("Three.js canvas transparency enabled:", p)
