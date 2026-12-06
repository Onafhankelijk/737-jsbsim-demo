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
 '#mapWorld{position:fixed;inset:0;z-index:0;background:#071321;visibility:visible}',
 "map container CSS")
once(
 '<div id="cesiumWorld"></div><canvas id="c"></canvas><div id="cp"></div><section id="worldControls"><b>🌍 EUROPA 3D-WERELD</b><div id="worldStatus">Cesium-wereld wordt voorbereid…</div><input id="cesiumToken" type="password" autocomplete="off" placeholder="Cesium-ion token (eenmalig invullen)"><button id="activateEurope" type="button">ACTIVEER EUROPA 3D</button><button id="followEurope" type="button">VOLG VLIEGTUIG: AAN</button><button id="hideWorldControls" type="button">VERBERG</button></section>',
 '<div id="mapWorld"></div><canvas id="c"></canvas><div id="cp"></div><section id="worldControls"><b>🌍 EUROPA 3D · MAPLIBRE</b><div id="worldStatus">Kaart wordt geladen…</div><button id="followEurope" type="button">VOLG VLIEGTUIG: AAN</button><button id="hideWorldControls" type="button">VERBERG</button><small style="display:block;color:#a9c5d8;margin-top:5px">Kaart, reliëf en OSM-gebouwen · geen API-token nodig</small></section>',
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
 flightMap=new maplibregl.Map({container:'mapWorld',style:'https://api.maptiler.com/maps/streets-v2/style.json?key=__MAPTILER_KEY__',center:[12,51],zoom:5,pitch:58,bearing:0,maxPitch:85,attributionControl:{compact:false},canvasContextAttributes:{antialias:true}});
 flightMap.addControl(new maplibregl.NavigationControl({visualizePitch:true}),'bottom-right');
 flightMap.on('load',()=>{
  flightMapReady=true;
  flightMap.addSource('maptiler-dem',{type:'raster-dem',url:'https://api.maptiler.com/tiles/terrain-rgb-v2/tiles.json?key=__MAPTILER_KEY__',tileSize:256,encoding:'mapbox'});
  flightMap.setTerrain({source:'maptiler-dem',exaggeration:1.35});
  flightMap.addSource('737-flight-path',{type:'geojson',data:{type:'Feature',properties:{},geometry:{type:'LineString',coordinates:[]}}});
  flightMap.addLayer({id:'737-flight-path-line',type:'line',source:'737-flight-path',layout:{'line-cap':'round','line-join':'round'},paint:{'line-color':'#ff9b35','line-width':3,'line-opacity':.95}});
  flightMap.addSource('737-flight-position',{type:'geojson',data:{type:'Feature',properties:{},geometry:{type:'Point',coordinates:[12,51]}}});
  flightMap.addLayer({id:'737-flight-position-halo',type:'circle',source:'737-flight-position',paint:{'circle-radius':10,'circle-color':'#fff'}});
  flightMap.addLayer({id:'737-flight-position-dot',type:'circle',source:'737-flight-position',paint:{'circle-radius':6,'circle-color':'#ff8b24','circle-stroke-color':'#17212b','circle-stroke-width':2}});
  flightMap.addLayer({id:'737-flight-position-label',type:'symbol',source:'737-flight-position',layout:{'text-field':'737-800','text-size':12,'text-offset':[0,1.4],'text-anchor':'top'},paint:{'text-color':'#fff','text-halo-color':'#101820','text-halo-width':2}});
  $('worldStatus').textContent='MapLibre actief · 3D-terrein + OSM-gebouwen · vliegspoor klaar';
  flightMap.resize();
 });
 flightMap.on('error',e=>{console.warn('MapLibre kaartfout:',e.error||e);$('worldStatus').textContent='Kaart deels niet beschikbaar. Controleer de internetverbinding.';});
 flightMapChannel=new BroadcastChannel('737-europa-flight');
 flightMapChannel.onmessage=ev=>{
  const d=ev.data;
  if(!flightMapReady||!d||d.type!=='position'||!Number.isFinite(d.lat)||!Number.isFinite(d.lon))return;
  const c=[d.lon,d.lat],alt=Math.max(0,Number(d.altitudeM)||0),hdg=Number(d.headingDeg)||0;
  flightMap.getSource('737-flight-position').setData({type:'Feature',properties:{altitudeM:alt,headingDeg:hdg},geometry:{type:'Point',coordinates:c}});
  const moved=!lastFlightMapPoint||distanceMeters(lastFlightMapPoint,c)>100;
  if(moved){flightMapPath.push(c);if(flightMapPath.length>4000)flightMapPath.shift();lastFlightMapPoint=c;flightMap.getSource('737-flight-path').setData({type:'Feature',properties:{},geometry:{type:'LineString',coordinates:flightMapPath}});}
  if(followEurope&&running){const zoom=alt>9000?7.5:alt>4500?8.5:alt>1500?9.5:11;flightMap.easeTo({center:c,bearing:hdg,pitch:58,zoom,duration:280,essential:true});}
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
p.write_text(s, encoding="utf-8")
print("MapLibre migration applied:", p)
