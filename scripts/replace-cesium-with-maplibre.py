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
 '<link rel="stylesheet" href="https://cesium.com/downloads/cesiumjs/releases/1.147/Build/Cesium/Widgets/widgets.css"><script>window.CESIUM_BASE_URL="https://cesium.com/downloads/cesiumjs/releases/1.147/Build/Cesium/";</script><script src="https://cesium.com/downloads/cesiumjs/releases/1.147/Build/Cesium/Cesium.js"></script><script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script><script src="https://cdn.jsdelivr.net/npm/three@0.128.0/examples/js/loaders/GLTFLoader.js"></script>',
 '<link rel="stylesheet" href="https://unpkg.com/maplibre-gl@6.21.0/dist/maplibre-gl.css"><script src="https://unpkg.com/maplibre-gl@6.21.0/dist/maplibre-gl.js"></script><script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script><script src="https://cdn.jsdelivr.net/npm/three@0.128.0/examples/js/loaders/GLTFLoader.js"></script>',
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
  // The Three.js 737 model is the only aircraft representation.
  // Render an actual Three.js aircraft in MapLibre's 3D world (not a flat map symbol).
  aircraft3DLayer={
   id:'737-three-dimensional-aircraft',type:'custom',renderingMode:'3d',
   onAdd(map,gl){
    this.scene=new THREE.Scene();
    this.camera=new THREE.Camera();
    this.renderer=new THREE.WebGLRenderer({canvas:map.getCanvas(),context:gl,antialias:true});
    this.renderer.autoClear=false;
    this.scene.add(new THREE.AmbientLight(0xffffff,1.15));
    const sun=new THREE.DirectionalLight(0xffffff,1.35);sun.position.set(-30,60,40);this.scene.add(sun);
    this.plane=new THREE.Group();
    this.plane.matrixAutoUpdate=false;
    this.scene.add(this.plane);
    const modelLoader=new THREE.GLTFLoader();
    modelLoader.load(new URL('PLANE.glb',document.baseURI).href,gltf=>{
     const model=gltf.scene;
     const bounds=new THREE.Box3().setFromObject(model);
     const size=bounds.getSize(new THREE.Vector3());
     const center=bounds.getCenter(new THREE.Vector3());
     model.position.sub(center);
     const horizontalSpan=Math.max(size.x,size.z);
     if(horizontalSpan>0)model.scale.setScalar(35.8/horizontalSpan);
     model.traverse(o=>{if(o.isMesh){o.castShadow=false;o.receiveShadow=false;if(o.material){const mats=Array.isArray(o.material)?o.material:[o.material];mats.forEach(m=>{if(m.map)m.map.encoding=THREE.sRGBEncoding;m.needsUpdate=true;});}}});
     this.plane.add(model);
     this.modelLoaded=true;
     map.triggerRepaint();
     $('worldStatus').textContent='Jouw PLANE.glb-model geladen in de 3D-wereld';
    },undefined,error=>{
     console.error('PLANE.glb kon niet worden geladen:',error);
     $('worldStatus').textContent='Fout bij laden PLANE.glb. Controleer of het model online staat.';
    });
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
  // The detailed Three.js 737 is the sole aircraft representation; no flat SVG or map-symbol fallback.
  window.__737FocusAircraft=()=>{followEurope=true;$('followEurope').textContent='VOLG VLIEGTUIG: AAN';flightMap.easeTo({center:aircraftLngLat,zoom:16.5,pitch:65,bearing:aircraftHeadingDeg,duration:900,essential:true});flightMap.triggerRepaint();};
  $('focus737').onclick=()=>{if(window.__737FocusAircraft)window.__737FocusAircraft();};
  flightMap.addLayer(aircraft3DLayer);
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

# Publish the uploaded PLANE.glb asset with the custom MapLibre aircraft layer.
