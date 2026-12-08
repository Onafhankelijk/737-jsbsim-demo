#!/usr/bin/env python3
"""Inject a fully fictional, procedural 3D flight environment into the existing Three.js simulator scene.

The environment is local to the aircraft's existing Three.js coordinate system. It does not use
MapTiler, Cesium, map tiles, geocoding, or real-world geography. The existing JSBSim aircraft,
PLANE.glb loader, controls, and camera code remain owned by the simulator.
"""
from pathlib import Path
import re, sys

p = Path(sys.argv[1] if len(sys.argv) > 1 else "site/index.html")
s = p.read_text(encoding="utf-8")

# The fictional world replaces the online basemap; leave MapLibre loaded only as an unused dependency.
if s.count("initEuropeMap();") != 1:
    raise SystemExit("Expected one MapTiler map startup call; refusing to publish.")
s = s.replace("initEuropeMap();", "/* online map disabled: custom fictional 3D world is used instead */", 1)

if "__737_CUSTOM_WORLD__" in s:
    raise SystemExit("Custom 3D world marker already exists; refusing to inject twice.")

# Detect the exact scene/renderer variables from the existing Three.js render call.
matches = list(re.finditer(
    r"(?P<renderer>[A-Za-z_$][\w$]*)\.render\(\s*(?P<scene>[A-Za-z_$][\w$]*)\s*,\s*(?P<camera>[A-Za-z_$][\w$]*)\s*\)",
    s
))
print(f"Render-call diagnostics: {len(matches)} candidate(s)")
for i, candidate in enumerate(matches):
    a, b = max(0, candidate.start()-260), min(len(s), candidate.end()+260)
    print(f"RENDER_CANDIDATE_{i}: {re.sub(r'\\s+', ' ', s[a:b])}")

if not matches:
    raise SystemExit("Existing Three.js render(scene, camera) call not found; custom world not injected.")
m = matches[0]
scene = m.group("scene")

world = r"""
/* __737_CUSTOM_WORLD__ — fictional island world, generated locally in Three.js */
if(!window.__737CustomWorldReady){
 window.__737CustomWorldReady=true;
 try{
  const worldScene=SCENE_NAME;
  worldScene.background=new THREE.Color(0x91c5e5);
  worldScene.fog=new THREE.Fog(0x91c5e5,18000,65000);
  // Extend the legacy camera clipping range so the island cannot disappear beyond its far plane.
  const activeCamera=C;
  if(activeCamera && activeCamera.isCamera){activeCamera.near=Math.min(activeCamera.near||0.1,0.1);activeCamera.far=Math.max(activeCamera.far||0,100000);activeCamera.updateProjectionMatrix();}
  // Independent world lighting: do not rely on lights from the old map layer.
  const skyFill=new THREE.HemisphereLight(0xe4f4ff,0x59634a,1.35);worldScene.add(skyFill);
  const sunLight=new THREE.DirectionalLight(0xffffff,1.45);sunLight.position.set(-12000,18000,9000);worldScene.add(sunLight);
  const worldRoot=new THREE.Group();
  worldRoot.name='FLIGHT WORLD — fictional island';
  // The simulator starts at z=1600. Move the island so the runway center (local z=-1750)
  // sits directly under the aircraft; this also keeps the camera above the terrain.
  worldRoot.position.set(0,0,3350);
  worldScene.add(worldRoot);
  // Load the user's real PLANE.glb into the simulator's own Three.js scene,
  // not into the MapLibre layer that this fictional world replaces.
  const aircraftGroup=new THREE.Group();
  aircraftGroup.name='User supplied Boeing 737 — PLANE.glb';
  worldScene.add(aircraftGroup);
  window.__737AircraftModel=aircraftGroup;
  try{
   if(!THREE.GLTFLoader)throw new Error('THREE.GLTFLoader is unavailable');
   new THREE.GLTFLoader().load(new URL('PLANE.glb',document.baseURI).href,gltf=>{
    const model=gltf.scene;
    const bounds=new THREE.Box3().setFromObject(model);
    const dimensions=bounds.getSize(new THREE.Vector3());
    const center=bounds.getCenter(new THREE.Vector3());
    model.position.sub(center);
    const span=Math.max(dimensions.x,dimensions.z);
    if(span>0)model.scale.setScalar(35.8/span);
    model.traverse(o=>{if(o.isMesh){o.castShadow=true;o.receiveShadow=true;}});
    aircraftGroup.add(model);
    window.__737AircraftModelLoaded=true;
    console.info('The original PLANE.glb aircraft model is loaded in the Three.js flight scene.');
   },undefined,error=>console.error('PLANE.glb loading failed:',error));
  }catch(modelError){console.error('Could not initialize the PLANE.glb loader:',modelError);}
  const mat=(color,roughness=0.92,metalness=0)=>new THREE.MeshStandardMaterial({color,roughness,metalness});
  const grass=mat(0x557b4c),forest=mat(0x244d38),forest2=mat(0x356348),rock=mat(0x777d78),snow=mat(0xe4edf0),water=mat(0x176c91,.55,.08);
  const concrete=mat(0x343b43),asphalt=mat(0x202830),marking=mat(0xf2eee0),taxi=mat(0x444b50),glass=mat(0x79aebe,.25,.18),terminalMat=mat(0xc9c9bd),roof=mat(0x59636a),white=mat(0xe7e8e4),cityMats=[mat(0x8c999d),mat(0xb8b3a5),mat(0x697b87),mat(0xc1c5c2),mat(0x9a806d)];
  const box=(w,h,d,x,y,z,material,parent=worldRoot)=>{const o=new THREE.Mesh(new THREE.BoxGeometry(w,h,d),material);o.position.set(x,y+h/2,z);o.castShadow=false;o.receiveShadow=true;parent.add(o);return o;};
  const cylinder=(r1,r2,h,x,y,z,material,parent=worldRoot)=>{const o=new THREE.Mesh(new THREE.CylinderGeometry(r1,r2,h,7),material);o.position.set(x,y+h/2,z);parent.add(o);return o;};
  const seeded=(n)=>{let x=(n|0)+0x6d2b79f5;return()=>{x=Math.imul(x^x>>>15,x|1);x^=x+Math.imul(x^x>>>7,x|61);return((x^x>>>14)>>>0)/4294967296;};};
  const rand=seeded(737800);
  const heightAt=(x,z)=>{
   const nx=x/15500,nz=z/15500,r=Math.sqrt(nx*nx+nz*nz);
   const edge=1.0-r+0.07*Math.sin(x/1700)*Math.cos(z/2100)+0.045*Math.sin((x+z)/900);
   if(edge<0)return -35;
   // Keep the airport apron and runway at local elevation zero, clear and level.
   if(x>-5200&&x<1000&&z>-4400&&z<1700)return 0;
   const hills=Math.max(0,Math.sin(x/1850+1.1)*Math.cos(z/2300-0.7)+.42*Math.sin((x-z)/1250));
   const ridge=Math.max(0,1-Math.abs((x+z*.55)/6200));
   const peak=Math.max(0,1-Math.sqrt(((x-4800)/4300)**2+((z+5200)/5000)**2));
   return 18+Math.max(0,edge)*95+hills*230+ridge*peak*1150;
  };
  // Ocean surrounding a large, irregular fictional island.
  const ocean=new THREE.Mesh(new THREE.PlaneGeometry(52000,52000),water);ocean.rotation.x=-Math.PI/2;ocean.position.y=-27;worldRoot.add(ocean);
  // Height-coloured procedural island mesh, including coastal lowlands and mountain ridges.
  const seg=180,size=32000,verts=[],colors=[],indices=[];
  const low=new THREE.Color(0x8b9b61),mid=new THREE.Color(0x527b4b),high=new THREE.Color(0x777c75),peak=new THREE.Color(0xe0e7e5);
  for(let iz=0;iz<=seg;iz++)for(let ix=0;ix<=seg;ix++){
   const x=(ix/seg-.5)*size,z=(iz/seg-.5)*size,y=heightAt(x,z);
   verts.push(x,y,z);
   const c=new THREE.Color();
   if(y<55)c.copy(low).lerp(mid,Math.max(0,y/55));
   else if(y<360)c.copy(mid).lerp(high,(y-55)/305);
   else c.copy(high).lerp(peak,Math.min(1,(y-360)/850));
   colors.push(c.r,c.g,c.b);
   if(ix<seg&&iz<seg){const a=iz*(seg+1)+ix,b=a+1,c0=a+seg+1,d=c0+1;indices.push(a,c0,b,b,c0,d);}
  }
  const terrainGeo=new THREE.BufferGeometry();terrainGeo.setAttribute('position',new THREE.Float32BufferAttribute(verts,3));terrainGeo.setAttribute('color',new THREE.Float32BufferAttribute(colors,3));terrainGeo.setIndex(indices);terrainGeo.computeVertexNormals();
  const terrain=new THREE.Mesh(terrainGeo,new THREE.MeshStandardMaterial({vertexColors:true,roughness:1,flatShading:false,side:THREE.DoubleSide}));terrain.name='Procedural island terrain';worldRoot.add(terrain);
  // Forest patches on the lower slopes; thousands of low-poly trees keep the world lightweight.
  const treeGeo=new THREE.ConeGeometry(12,48,5),treeGeo2=new THREE.ConeGeometry(8,34,5);
  const treeMat=forest,treeMat2=forest2;
  const treeA=new THREE.InstancedMesh(treeGeo,treeMat,1800),treeB=new THREE.InstancedMesh(treeGeo2,treeMat2,1300);
  const dummy=new THREE.Object3D();let ca=0,cb=0;
  for(let i=0;i<4700;i++){
   const x=(rand()-.5)*25000,z=(rand()-.5)*25000,y=heightAt(x,z);
   if(y<22||y>420||Math.abs(x)<2400&&Math.abs(z)<2600)continue;
   dummy.position.set(x,y+20,z);const sc=.55+rand()*1.25;dummy.scale.set(sc,sc,sc);dummy.rotation.y=rand()*Math.PI*2;dummy.updateMatrix();
   if(i%2&&ca<1800)treeA.setMatrixAt(ca++,dummy.matrix);else if(cb<1300)treeB.setMatrixAt(cb++,dummy.matrix);
  }
  treeA.count=ca;treeB.count=cb;worldRoot.add(treeA,treeB);
  // Airport apron and a long 3,200 m runway centred at the initial local aircraft origin.
  box(5200,2,1700,-2600,-2,0,concrete);
  box(58,1.2,3500,0,.2,-1750,asphalt);
  for(let i=0;i<28;i++)box(3,.12,55,0,1,-3350+i*118,marking);
  box(40,.12,4,0,1,-3420,marking);box(40,.12,4,0,1,-80,marking);
  for(let i=0;i<12;i++)box(18,.15,2,0,1.05,-3300+i*270,marking);
  // Parallel taxiways, holding points and apron markings.
  box(24,1,3500,-130,.15,-1750,taxi);box(22,1,3500,-260,.15,-1750,taxi);box(2800,1,22,-1400,.15,350,taxi);
  for(let i=0;i<20;i++)box(2,.12,120,-130,1,-3300+i*145,marking);
  for(let i=0;i<12;i++)box(2,.12,70,-260,1,-3100+i*210,marking);
  // Terminal building with glass facade, concourses, jet bridges and gate stands.
  box(980,24,150,-1500,0,470,terminalMat);
  box(1000,3,160,-1500,24,470,roof);
  box(970,17,5,-1500,3,393,glass);
  box(650,18,65,-1450,0,585,terminalMat);
  box(650,3,70,-1450,18,585,roof);
  for(let i=0;i<9;i++){
   const x=-1930+i*105;
   box(7,13,16,x,1,365,glass);
   box(8,4,50,x,1,310,white);
   box(3,3,24,x,1,282,marking);
  }
  // Control tower.
  box(30,75,30,-2200,0,500,terminalMat);box(55,10,55,-2200,75,500,glass);box(60,4,60,-2200,85,500,roof);
  // Airport hangars and cargo apron.
  for(let i=0;i<7;i++){const x=-900+i*210;box(150,28,90,x,0,780,terminalMat);box(155,5,95,x,28,780,roof);box(110,20,3,x,0,733,glass);}
  // Service roads and a bridge crossing the river on the east side.
  box(8500,1,22,3600,-.5,1200,asphalt);box(22,1,6500,3600,-.5,1200,asphalt);
  // A winding blue river through the eastern valley.
  for(let i=0;i<32;i++){const z=-7000+i*440,x=6500+Math.sin(i*.22)*900;const r=box(95,1,540,x,-8,z,water);r.rotation.y=Math.sin(i*.22)*.45;}
  // Fictional city district: varied towers, blocks, roofs, roads and a central landmark.
  for(let gx=0;gx<13;gx++)for(let gz=0;gz<12;gz++){
   const x=4300+gx*310+(rand()-.5)*75,z=-4200+gz*300+(rand()-.5)*65;
   if(Math.abs(x-6500)<800&&Math.abs(z-1800)<1000)continue;
   const h=18+rand()*150,w=70+rand()*105,d=70+rand()*100;
   const b=box(w,h,d,x,heightAt(x,z),z,cityMats[Math.floor(rand()*cityMats.length)]);
   if(h>95){const top=box(w*.72,5,d*.72,x,heightAt(x,z)+h,z,roof);top.userData.cityRoof=true;}
  }
  // A distinctive downtown cluster and observation tower.
  for(let i=0;i<10;i++){const a=i*Math.PI*2/10,x=8200+Math.cos(a)*420,z=-800+Math.sin(a)*420,h=160+rand()*190;box(95,h,95,x,heightAt(x,z),z,cityMats[i%cityMats.length]);}
  cylinder(18,30,260,8200,heightAt(8200,-800),-800,glass);
  // Mountain peaks and rocky outcrops around the island.
  for(let i=0;i<38;i++){
   const a=i/38*Math.PI*2,r=8500+rand()*5000,x=Math.cos(a)*r,z=Math.sin(a)*r,y=heightAt(x,z);
   const m=new THREE.Mesh(new THREE.ConeGeometry(260+rand()*520,Math.max(250,y*.75),6),i%4===0?snow:rock);
   m.position.set(x,y*.48,z);m.rotation.y=rand()*Math.PI;worldRoot.add(m);
  }
  // Distant runway edge lights and airport beacons.
  const lightMat=new THREE.MeshBasicMaterial({color:0xffe6a1});
  for(let i=0;i<68;i++)for(const side of [-1,1]){const l=new THREE.Mesh(new THREE.SphereGeometry(3,6,6),lightMat);l.position.set(side*42,2,-3350+i*100);worldRoot.add(l);}
  const beacon=new THREE.PointLight(0xffe3a0,1.4,900);beacon.position.set(-2200,110,500);worldRoot.add(beacon);
  // Add a small, readable world title to the existing simulator HUD if available.
  const label=document.createElement('div');label.id='customFlightWorldLabel';label.textContent='SKYHAVEN ISLAND  ·  CUSTOM 3D WORLD';
  label.style.cssText='position:fixed;left:50%;top:58px;transform:translateX(-50%);z-index:10005;padding:7px 12px;border:1px solid #ffffff44;border-radius:9px;background:#071321c9;color:#eaf7ff;font:700 11px system-ui;letter-spacing:1.2px;pointer-events:none';
  document.body.appendChild(label);
  const oldMap=document.getElementById('mapWorld');if(oldMap)oldMap.style.display='none';
  const controls=document.getElementById('worldControls');if(controls)controls.style.display='none';
  const mapStatus=document.getElementById('worldStatus');if(mapStatus)mapStatus.textContent='Skyhaven Island — eigen 3D-wereld actief';
  console.info('Skyhaven Island custom 3D world created. No map tiles or map API are used.');
 }catch(worldError){console.error('Custom flight world initialization failed:',worldError);window.__737CustomWorldReady=false;}
}
""".replace("SCENE_NAME", scene)

# Keep the real GLB model attached to the live JSBSim aircraft transform on every frame.
world += r"""
// Keep the full custom island inside the active camera frustum on every frame.
if(C && C.isCamera && C.far<100000){C.far=100000;C.updateProjectionMatrix();}
// The legacy render loop clears S.background on every frame for the old map overlay.
// Restore Skyhaven's sky after that clear so the custom scene remains visible.
SCENE_NAME.background=new THREE.Color(0x91c5e5);

if(window.__737AircraftModel && typeof pos!=='undefined' && pos && typeof q!=='undefined' && q){
 window.__737AircraftModel.position.set(pos.x,pos.y,pos.z);
 window.__737AircraftModel.quaternion.set(q.x,q.y,q.z,q.w);
}
""".replace("SCENE_NAME", scene)
s = s[:m.start()] + world + "\n" + s[m.start():]
p.write_text(s, encoding="utf-8")
print(f"Injected fictional Skyhaven Island into Three.js scene '{scene}' with runway aligned to spawn z=1600: {p}")
