#!/usr/bin/env python3
"""Build-time replacement of the Cesium world view with MapLibre GL JS."""
from pathlib import Path
import re, sys

p = Path(sys.argv[1] if len(sys.argv) > 1 else "site/index.html")
s = p.read_text(encoding="utf-8")

def once(old, new, label):
    global s
    if s.count(old) != 1:
        raise SystemExit(f"{label}: expected one source anchor, found {s.count(old)}")
    s = s.replace(old, new, 1)

once(
 '<link rel="stylesheet" href="https://cesium.com/downloads/cesiumjs/releases/1.147/Build/Cesium/Widgets/widgets.css"><script>window.CESIUM_BASE_URL="https://cesium.com/downloads/cesiumjs/releases/1.147/Build/Cesium/";</script><script src="https://cesium.com/downloads/cesiumjs/releases/1.147/Build/Cesium/Cesium.js"></script><script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script>',
 '<link rel="stylesheet" href="https://unpkg.com/maplibre-gl@6.21.0/dist/maplibre-gl.css"><script src="https://unpkg.com/maplibre-gl@6.21.0/dist/maplibre-gl.js"></script><script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script>',
 "MapLibre imports")
once(
 '#cesiumWorld{position:fixed;inset:0;z-index:0;background:#071321;visibility:hidden}',
 '#mapWorld{position:fixed;inset:0;z-index:0;background:#071321;visibility:visible;pointer-events:auto}#c{pointer-events:none!important}',
 "map container CSS")
once(
 '<div id="cesiumWorld"></div><canvas id="c"></canvas><div id="cp"></div><section id="worldControls"><b>🌍 EUROPA 3D-WERELD</b><div id="worldStatus">Cesium-wereld wordt voorbereid…</div><input id="cesiumToken" type="password" autocomplete="off" placeholder="Cesium-ion token (eenmalig invullen)"><button id="activateEurope" type="button">ACTIVEER EUROPA 3D</button><button id="followEurope" type="button">VOLG VLIEGTUIG: AAN</button><button id="hideWorldControls" type="button">VERBERG</button></section>',
 '<div id="mapWorld"></div><canvas id="c"></canvas><div id="cp"></div><section id="worldControls"><b>🌍 EUROPA 3D · MAPLIBRE</b><div id="worldStatus">Kaart wordt geladen…</div><div style="display:flex;gap:8px;align-items:center;margin:8px 0"><button id="mapZoomIn" type="button">＋ INZOOMEN</button><button id="mapZoomOut" type="button">－ UITZOOMEN</button><button id="mapResetView" type="button">NEDERLAND</button><button id="focus737" type="button">NAAR VLIEGTUIG</button></div><button id="followEurope" type="button">VOLG VLIEGTUIG: AAN</button><button id="hideWorldControls" type="button">VERBERG</button><small style="display:block;color:#a9c5d8;margin-top:5px">Scroll om te zoomen · sleep om de kaart te verschuiven</small></section>',
 "world controls")
once(
 "const EUROPE_GLOBAL_WORLD=true; let cesiumViewer=null,cesiumPlane=null,cesiumChannel=null,followEurope=true,cesiumPath=[],cesiumPathEntity=null;",
 "const EUROPE_GLOBAL_WORLD=true; let flightMap=null,flightMapChannel=null,followEurope=true,flightMapPath=[],lastFlightMapPoint=null,flightMapReady=false;",
 "world state")

start = s.find("async function activateEuropeWorld(")
marker = "$('worldControls').hidden=true;try{const savedCesiumToken"
end = s.find(marker, start)
tail = "catch(e){$('worldStatus').textContent='Vul je Cesium-token in en activeer Europa 3D.';}"
tail_end = s.find(tail, end)
if start < 0 or end < 0 or tail_end < 0:
    raise SystemExit("Could not locate the complete Cesium startup block")
end = tail_end + len(tail)
new = r"""function initEuropeMap(){
 if(!window.maplibregl){$('worldStatus').textContent='MapLibre kon niet laden. Controleer je internetverbinding.';return;}
 flightMap=new maplibregl.Map({container:'mapWorld',style:'https://api.maptiler.com/maps/streets-v2/style.json?key=__MAPTILER_KEY__',center:[5.3,52.1],zoom:7,pitch:48,bearing:0,maxPitch:85,scrollZoom:true,dragPan:true,doubleClickZoom:true,keyboard:true,attributionControl:{compact:false},canvasContextAttributes:{antialias:true}});
 flightMap.addControl(new maplibregl.NavigationControl({showCompass:true,showZoom:true,visualizePitch:true}),'bottom-right');
 let aircraftLngLat=[selectedAirport.lon,selectedAirport.lat],aircraftAltitudeM=20,aircraftHeadingDeg=0,aircraft3DLayer=null;
  $('mapZoomIn').onclick=()=>flightMap.zoomIn({duration:250});
  $('mapZoomOut').onclick=()=>flightMap.zoomOut({duration:250});
  $('mapResetView').onclick=()=>{followEurope=false;$('followEurope').textContent='VOLG VLIEGTUIG: UIT';flightMap.easeTo({center:[5.3,52.1],zoom:8,pitch:48,bearing:0,duration:500});};
 flightMap.on('load',()=>{
  flightMapReady=true;
  flightMap.addSource('maptiler-dem',{type:'raster-dem',url:'https://api.maptiler.com/tiles/terrain-rgb-v2/tiles.json?key=__MAPTILER_KEY__',tileSize:256,encoding:'mapbox'});
  flightMap.setTerrain({source:'maptiler-dem',exaggeration:1.35});
  flightMap.addSource('737-flight-path',{type:'geojson',data:{type:'Feature',properties:{},geometry:{type:'LineString',coordinates:[]}}});
  flightMap.addLayer({id:'737-flight-path-line',type:'line',source:'737-flight-path',layout:{'line-cap':'round','line-join':'round'},paint:{'line-color':'#ff9b35','line-width':3,'line-opacity':.95}});
  flightMap.addSource('737-flight-position',{type:'geojson',data:{type:'Feature',properties:{},geometry:{type:'Point',coordinates:aircraftLngLat}}});
  // Always show a clear aircraft glyph as a fallback, even if the WebGL 3D layer cannot render.
  flightMap.addLayer({id:'737-aircraft-visible-symbol',type:'symbol',source:'737-flight-position',layout:{'text-field':'✈','text-font':['Open Sans Bold','Arial Unicode MS Bold'],'text-size':38,'text-rotate':aircraftHeadingDeg,'text-rotation-alignment':'map','text-allow-overlap':true,'text-ignore-placement':true},paint:{'text-color':'#ffb52e','text-halo-color':'#101820','text-halo-width':2.5}});
  // Render an actual Three.js aircraft in MapLibre's 3D world (not a flat map symbol).
  aircraft3DLayer={
   id:'737-three-dimensional-aircraft',type:'custom',renderingMode:'3d',
   onAdd(map,gl){
    this.scene=new THREE.Scene();
    this.camera=new THREE.Camera();
    this.renderer=new THREE.WebGLRenderer({canvas:map.getCanvas(),context:gl,antialias:true});
    this.renderer.autoClear=false;
    function makeOriginal737(){
     const g=new THREE.Group(),white=new THREE.MeshStandardMaterial({color:0xf0f3f6,metalness:.18,roughness:.48}),navy=new THREE.MeshStandardMaterial({color:0x183e68,metalness:.15,roughness:.42}),blue=new THREE.MeshStandardMaterial({color:0x1767a8,metalness:.15,roughness:.42}),glass=new THREE.MeshStandardMaterial({color:0x163248,metalness:.35,roughness:.2}),rubber=new THREE.MeshStandardMaterial({color:0x171a1d,roughness:.9}),metal=new THREE.MeshStandardMaterial({color:0x697783,metalness:.7,roughness:.35});
     function add(geo,mat,x,y,z,rx=0,ry=0,rz=0,parent=g){const m=new THREE.Mesh(geo,mat);m.position.set(x,y,z);m.rotation.set(rx,ry,rz);m.castShadow=false;m.receiveShadow=false;parent.add(m);return m;}
     // Fuselage, nose and tail cone; aircraft forward is local -Z.
     add(new THREE.CylinderGeometry(.88,1.08,27,24),white,0,0,0,Math.PI/2);
     add(new THREE.ConeGeometry(1.08,5.5,24),white,0,0,-16.2,-Math.PI/2);
     add(new THREE.ConeGeometry(.88,3.8,20),white,0,0,15.2,Math.PI/2);
     // Blue lower fuselage stripe.
     add(new THREE.BoxGeometry(1.82,.12,18),blue,0,-.48,1);
     // Swept wings.
     function wing(side,rootX,tipX,rootFront,rootBack,tipFront,tipBack,y,mat){
      const v=side>0?[rootX,y,rootFront,rootX,y,rootBack,tipX,y,tipBack,rootX,y,rootFront,tipX,y,tipBack,tipX,y,tipFront]:[-rootX,y,rootFront,-tipX,y,tipBack,-rootX,y,rootBack,-rootX,y,rootFront,-tipX,y,tipFront,-tipX,y,tipBack];
      const geo=new THREE.BufferGeometry();geo.setAttribute("position",new THREE.Float32BufferAttribute(v,3));geo.computeVertexNormals();add(geo,mat,0,0,0,0,0,0,g).material.side=THREE.DoubleSide;
     }
     wing(1,1,16,-3.6,5.2,1.1,3.5,-.22,white);wing(-1,1,16,-3.6,5.2,1.1,3.5,-.22,white);
     // Wing flap surfaces and winglets.
     for(const side of [-1,1]){
      add(new THREE.BoxGeometry(5.5,.12,1.1),navy,side*8.6,-.12,3.9);
      add(new THREE.BoxGeometry(.22,2.1,2.0),white,side*15.8,.78,2.1);
      // Twin-engine nacelles under each wing.
      add(new THREE.CylinderGeometry(.82,.92,5.2,24),white,side*6.8,-1.05,1.5,Math.PI/2);
      add(new THREE.CylinderGeometry(.69,.69,.18,24),metal,side*6.8,-1.05,-1.15,Math.PI/2);
      add(new THREE.CylinderGeometry(.54,.54,.2,24),glass,side*6.8,-1.05,-1.28,Math.PI/2);
      add(new THREE.CylinderGeometry(.24,.24,.35,16),metal,side*6.8,-1.05,-1.42,Math.PI/2);
     }
     // Tailplane and vertical fin.
     wing(1,.7,5.5,7.3,10.3,8.2,10.0,1.05,white);wing(-1,.7,5.5,7.3,10.3,8.2,10.0,1.05,white);
     const fin=new THREE.BufferGeometry();fin.setAttribute("position",new THREE.Float32BufferAttribute([0,.6,10.8,0,1.0,14.7,0,7.8,12.7,0,.6,10.8,0,7.8,12.7,0,2.2,8.8],3));fin.computeVertexNormals();add(fin,blue,0,0,0,0,0,0,g).material.side=THREE.DoubleSide;
     // Cockpit glazing and passenger windows.
     for(const side of [-1,1]){
      for(let i=0;i<4;i++)add(new THREE.BoxGeometry(.07,.22,.46),glass,side*.82,.42,-14.5+i*.48,0,side*.18,0);
      for(let i=0;i<22;i++)add(new THREE.BoxGeometry(.055,.13,.22),glass,side*.88,.18,-10.5+i*.92,0,side*.12,0);
     }
     // Landing gear and wheels are grouped so gear command can hide/show them.
     const gear=new THREE.Group();g.add(gear);
     function wheel(x,y,z,r=.48){add(new THREE.CylinderGeometry(r,r,.28,16),rubber,x,y,z,0,0,Math.PI/2,gear);add(new THREE.CylinderGeometry(r*.45,r*.45,.3,12),metal,x,y,z,0,0,Math.PI/2,gear);}
     for(const side of [-1,1]){add(new THREE.CylinderGeometry(.12,.12,2.0,10),metal,side*3.1,-1.05,5.2,0,0,0,gear);wheel(side*3.1,-2.05,5.2,.52);}
     add(new THREE.CylinderGeometry(.1,.1,1.5,10),metal,0,-.95,-8.4,0,0,0,gear);wheel(0,-1.75,-8.4,.38);
     g.userData.gearGroup=gear;return g;
    }
    this.plane=makeOriginal737();
    this.scene.add(this.plane);
    this.plane.matrixAutoUpdate=false;
   },
   render(gl,matrix){
    const merc=maplibregl.MercatorCoordinate.fromLngLat({lng:aircraftLngLat[0],lat:aircraftLngLat[1]},aircraftAltitudeM);
    const scale=merc.meterInMercatorCoordinateUnits()*1.5;
    const pos=new THREE.Vector3(merc.x,merc.y,merc.z);
    const rot=new THREE.Quaternion().setFromEuler(new THREE.Euler(Math.PI/2,0,aircraftHeadingDeg*Math.PI/180,'XYZ'));
    const scl=new THREE.Vector3(scale,scale,scale);
    this.plane.matrix.compose(pos,rot,scl);
    this.camera.projectionMatrix.fromArray(matrix);
    this.camera.projectionMatrixInverse.copy(this.camera.projectionMatrix).invert();
    this.renderer.resetState();
    this.renderer.render(this.scene,this.camera);
   }
  };
  // A DOM overlay guarantees that the aircraft remains visible even if the
  // shared WebGL canvas/custom Three.js layer is hidden or fails to render.
  const aircraftOverlay=document.createElement('div');
  aircraftOverlay.id='737-visible-aircraft-overlay';
  aircraftOverlay.innerHTML='<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" width="72" height="72" aria-label="Boeing 737"><path d="M50 3 C54 10 56 24 57 36 L96 49 L96 57 L58 53 L56 81 L70 91 L70 96 L50 91 L30 96 L30 91 L44 81 L42 53 L4 57 L4 49 L43 36 C44 24 46 10 50 3Z" fill="#f3f7fb" stroke="#102b43" stroke-width="3" stroke-linejoin="round"/><path d="M44 70 L56 70 L56 78 L44 78Z" fill="#1767a5"/></svg>';
  Object.assign(aircraftOverlay.style,{position:'fixed',left:'0',top:'0',zIndex:'10010',width:'72px',height:'72px',pointerEvents:'none',transform:'translate(-50%,-50%)',display:'none',filter:'drop-shadow(0 2px 4px #00111f)'});
  document.body.appendChild(aircraftOverlay);
  const positionAircraftOverlay=()=>{
   if(!flightMap||!flightMapReady)return;
   const p=flightMap.project(aircraftLngLat);
   aircraftOverlay.style.left=p.x+'px';aircraftOverlay.style.top=p.y+'px';
   aircraftOverlay.style.transform='translate(-50%,-50%) rotate('+aircraftHeadingDeg+'deg)';
   aircraftOverlay.style.display=(p.x>-80&&p.x<innerWidth+80&&p.y>-80&&p.y<innerHeight+80)?'block':'none';
  };
  flightMap.on('render',positionAircraftOverlay);
  positionAircraftOverlay();
  // The fallback overlay is installed first. A Three.js/WebGL context conflict
  // must never abort map initialization or hide the moving aircraft marker.
  try { flightMap.addLayer(aircraft3DLayer); }
  catch(err) { console.warn('3D aircraft layer unavailable; visible overlay remains active',err); }
  window.__737FocusAircraft=()=>{followEurope=true;$('followEurope').textContent='VOLG VLIEGTUIG: AAN';flightMap.easeTo({center:aircraftLngLat,zoom:16.5,pitch:65,bearing:aircraftHeadingDeg,duration:900,essential:true});flightMap.triggerRepaint();};
  $('focus737').onclick=()=>{if(window.__737FocusAircraft)window.__737FocusAircraft();};
  flightMap.addLayer({id:'737-flight-position-label',type:'symbol',source:'737-flight-position',layout:{'text-field':'737-800','text-size':12,'text-offset':[0,1.8],'text-anchor':'top'},paint:{'text-color':'#fff','text-halo-color':'#101820','text-halo-width':2}});
  $('worldStatus').textContent='MapTiler actief · 3D-terrein · vliegspoor klaar';
  flightMap.resize();
 });
 flightMap.on('error',e=>{console.warn('MapLibre kaartfout:',e.error||e);$('worldStatus').textContent='Kaart deels niet beschikbaar. Controleer de internetverbinding.';});
 flightMapChannel=new BroadcastChannel('737-europa-flight');
 flightMapChannel.onmessage=ev=>{
  const d=ev.data;
  if(!flightMapReady||!d||d.type!=='position'||!Number.isFinite(d.lat)||!Number.isFinite(d.lon))return;
  const c=[d.lon,d.lat],alt=Math.max(0,Number(d.altitudeM)||0),hdg=Number(d.headingDeg)||0;
  aircraftLngLat=c;aircraftAltitudeM=alt;aircraftHeadingDeg=hdg;if(aircraft3DLayer)flightMap.triggerRepaint();
  flightMap.getSource('737-flight-position').setData({type:'Feature',properties:{altitudeM:alt,headingDeg:hdg},geometry:{type:'Point',coordinates:c}});
  const moved=!lastFlightMapPoint||distanceMeters(lastFlightMapPoint,c)>100;
  if(moved){flightMapPath.push(c);if(flightMapPath.length>4000)flightMapPath.shift();lastFlightMapPoint=c;flightMap.getSource('737-flight-path').setData({type:'Feature',properties:{},geometry:{type:'LineString',coordinates:flightMapPath}});}
  if(followEurope&&running){const zoom=16.5;flightMap.easeTo({center:c,bearing:hdg,pitch:65,zoom,duration:280,essential:true});}
 };
}
function distanceMeters(a,b){const r=x=>x*Math.PI/180,R=6371000,dy=r(b[1]-a[1]),dx=r(b[0]-a[0]),h=Math.sin(dy/2)**2+Math.cos(r(a[1]))*Math.cos(r(b[1]))*Math.sin(dx/2)**2;return 2*R*Math.asin(Math.min(1,Math.sqrt(h)));}
$('followEurope').onclick=()=>{followEurope=!followEurope;$('followEurope').textContent='VOLG VLIEGTUIG: '+(followEurope?'AAN':'UIT');};
$('hideWorldControls').onclick=()=>{$('worldControls').hidden=true;};
addEventListener('resize',()=>{if(flightMap)flightMap.resize();});
$('worldControls').hidden=false;
initEuropeMap();"""
s = s[:start] + new + s[end:]
s = s.replace("// Cesium rendert de echte doorlopende wereldkaart achter de cockpit/het vliegtuig.", "// MapLibre rendert de wereldkaart achter de cockpit/het vliegtuig.")
s = s.replace("De oude lokale wereld wordt niet meer gerenderd: Cesium is nu de enige buitenwereld.", "De oude lokale wereld wordt niet meer gerenderd: de kaartengine tekent de buitenwereld.")
s = s.replace("if(!cesiumViewer)$('worldControls').hidden=false;", "if(!flightMapReady)$('worldControls').hidden=false;")
s = s.replace("$('cesiumWorld').style.visibility=active?'hidden':'visible';", "$('mapWorld').style.visibility=active?'hidden':'visible';")
if re.search(r"Cesium|cesium|cesiumWorld|cesiumToken|activateEurope", s, re.I):
    raise SystemExit("Migration incomplete: residual Cesium reference found")
legacy_broadcast = """
 if(europaFlightChannel&&performance.now()-europaBroadcastAt>180){
  europaBroadcastAt=performance.now();
  const lat=selectedAirport.lat-(pos.z-1600)/111320;
  const lon=selectedAirport.lon+pos.x/(111320*Math.max(.1,Math.cos(selectedAirport.lat*Math.PI/180)));
  const fw=new V3(0,0,-1).applyQuaternion(q);
  const headingDeg=(Math.atan2(fw.x,-fw.z)*180/Math.PI+360)%360;
  europaFlightChannel.postMessage({type:'position',lat,lon,altitudeM:Math.max(0,pos.y),headingDeg});
 }
"""
step_start=s.find("function step(dt){")
step_end=s.find("/* instrumenten */",step_start)
if step_start < 0 or step_end < 0:
    raise SystemExit("Legacy flight function not found")
step_source=s[step_start:step_end]
closing=step_source.rfind("}")
if closing < 0:
    raise SystemExit("Legacy flight function end not found")
step_source=step_source[:closing]+legacy_broadcast+step_source[closing:]
s=s[:step_start]+step_source+s[step_end:]

p.write_text(s, encoding="utf-8")
print("MapLibre migration applied:", p)
