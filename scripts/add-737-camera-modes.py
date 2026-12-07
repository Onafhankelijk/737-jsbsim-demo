#!/usr/bin/env python3
"""Add cockpit, chase and free-look camera modes to the existing Three.js aircraft view."""
from pathlib import Path
import re, sys

p = Path(sys.argv[1] if len(sys.argv) > 1 else "site/index.html")
s = p.read_text(encoding="utf-8")

renderer_match = re.search(r"(?P<renderer>[A-Za-z_$][\w$]*)\s*=\s*new\s+THREE\.WebGLRenderer\(", s)
if not renderer_match:
    raise SystemExit("Three.js renderer not found; camera feature not installed.")
renderer = renderer_match.group("renderer")
render_pat = re.compile(re.escape(renderer) + r"\.render\(\s*(?P<scene>[A-Za-z_$][\w$]*)\s*,\s*(?P<camera>[A-Za-z_$][\w$]*)\s*\)")
m = render_pat.search(s)
if not m:
    raise SystemExit("Three.js render(scene, camera) call not found; camera feature not installed.")
camera = m.group("camera")

if "id='737CameraPanel'" in s or 'id="737CameraPanel"' in s:
    raise SystemExit("Camera panel already exists; refusing to duplicate it.")

panel = r"""
<style>
[id="737CameraPanel"]{position:fixed;left:50%;top:12px;transform:translateX(-50%);z-index:10020;display:flex;gap:6px;align-items:center;padding:7px 9px;border:1px solid #55c9f2;border-radius:12px;background:rgba(5,20,34,.91);box-shadow:0 4px 18px #0007;font:600 12px system-ui;color:#eaf8ff}
[id="737CameraPanel"] span{color:#8edcf7;margin-right:3px}
[id="737CameraPanel"] button{border:1px solid #398fb3;border-radius:8px;background:#102e45;color:#eaf8ff;padding:7px 10px;font-weight:700;cursor:pointer}
[id="737CameraPanel"] button.active{background:#54cef3;color:#061a27}
[id="737CameraPanel"] small{color:#b4d2e2;font-weight:400}
@media(max-width:700px){[id="737CameraPanel"]{top:7px;gap:3px;padding:5px;font-size:10px}[id="737CameraPanel"] button{padding:6px 7px}}
</style>
<div id="737CameraPanel">
 <span>CAMERA</span>
 <button type="button" data-cam="cockpit">COCKPIT</button>
 <button type="button" data-cam="chase" class="active">ACHTER DE 737</button>
 <button type="button" data-cam="free">VRIJ</button>
 <button type="button" data-input="map">KAART BEDIENEN</button>
 <small id="737CameraHint">Sleep om rond te kijken · scroll om in/uit te zoomen</small>
</div>
"""
if "</body>" in s:
    s = s.replace("</body>", panel + "\n</body>", 1)
else:
    raise SystemExit("HTML body end not found.")

hook = r"""
/* 737 external camera modes */
if(!window.__737CameraApply){
 const cam=CAMERA_NAME, canvas=document.getElementById('c');
 let mode='chase',inputMode='flight',radius=19,theta=0,phi=1.38,drag=false,lastX=0,lastY=0;
 const setMode=m=>{
  mode=m;view=m==='cockpit'?1:0;
  if(canvas)canvas.style.pointerEvents=m==='free'?'auto':'none';
  document.querySelectorAll('[id="737CameraPanel"] button').forEach(b=>b.classList.toggle('active',b.dataset.cam===m));
  const hint=document.getElementById('737CameraHint');
  if(hint)hint.textContent=m==='free'?'Sleep om rond te kijken · scroll om in/uit te zoomen':m==='cockpit'?'Cockpitperspectief':'Externe volgcamera achter de 737';
 };
 document.querySelectorAll('[id="737CameraPanel"] button[data-cam]').forEach(b=>b.addEventListener('click',()=>setMode(b.dataset.cam)));
 const mapInput=document.querySelector('[id="737CameraPanel"] button[data-input="map"]');
 if(mapInput)mapInput.addEventListener('click',()=>{
  inputMode=inputMode==='flight'?'map':'flight';
  if(canvas)canvas.style.pointerEvents=inputMode==='flight'?'auto':'none';
  mapInput.textContent=inputMode==='map'?'VLIEGEN HERVATTEN':'KAART BEDIENEN';
  const hint=document.getElementById('737CameraHint');
  if(hint)hint.textContent=inputMode==='map'?'Kaart actief: scroll om te zoomen en sleep om te verschuiven':'Vliegbediening actief';
 });
 if(canvas){
  canvas.addEventListener('pointerdown',e=>{if(mode!=='free')return;drag=true;lastX=e.clientX;lastY=e.clientY;canvas.setPointerCapture&&canvas.setPointerCapture(e.pointerId);});
  canvas.addEventListener('pointermove',e=>{if(!drag||mode!=='free')return;theta-=(e.clientX-lastX)*.006;phi=Math.max(.12,Math.min(3.02,phi+(e.clientY-lastY)*.006));lastX=e.clientX;lastY=e.clientY;});
  canvas.addEventListener('pointerup',()=>drag=false);canvas.addEventListener('pointercancel',()=>drag=false);
  canvas.addEventListener('wheel',e=>{if(mode!=='free')return;e.preventDefault();radius=Math.max(4,Math.min(90,radius+e.deltaY*.025));},{passive:false});
 }
 window.__737CameraApply=()=>{
  if(!cam||!cam.position||!cam.lookAt||!pos||!q)return;
  // The simulator camera(dt) already follows the aircraft for cockpit and chase.
  // Keep those live coordinates instead of snapping the camera to world origin.
  if(mode==='cockpit'||mode==='chase')return;
  const x=radius*Math.sin(phi)*Math.sin(theta),y=radius*Math.cos(phi),z=radius*Math.sin(phi)*Math.cos(theta);
  cam.position.copy(pos).add(new THREE.Vector3(x,y,z));
  cam.up.set(0,1,0);cam.lookAt(pos.x,pos.y+1.5,pos.z);
  if(cam.updateMatrixWorld)cam.updateMatrixWorld();
 };
 setMode('chase');
}
window.__737CameraApply();
"""
hook = hook.replace("CAMERA_NAME", camera)
s = s[:m.start()] + hook + "\n" + s[m.start():]

p.write_text(s, encoding="utf-8")
print("Three.js camera modes added using camera variable:", camera)
