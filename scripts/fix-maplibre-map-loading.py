#!/usr/bin/env python3
"""Harden MapLibre startup and fall back when the 3D basemap cannot load."""
from pathlib import Path
import re
import sys

p = Path(sys.argv[1] if len(sys.argv) > 1 else "site/index.html")
s = p.read_text(encoding="utf-8")
s = s.replace("maplibre-gl@6.21.0", "maplibre-gl@6.16.0")

old = "flightMap=new maplibregl.Map({"
new = """let fallbackLevel=0,mapLayersReady=false;
 const osmFallbackStyle={
  version:8,
  sources:{'osm-raster':{type:'raster',tiles:['https://tile.openstreetmap.org/{z}/{x}/{y}.png'],tileSize:256,attribution:'© OpenStreetMap contributors'}},
  layers:[{id:'osm-raster-layer',type:'raster',source:'osm-raster',minzoom:0,maxzoom:19}]
 };
 flightMap=new maplibregl.Map({"""
if s.count(old) != 1:
    raise SystemExit("MapLibre map constructor anchor not found exactly once.")
s = s.replace(old, new, 1)

pattern = r"flightMap\\.on\\('load',\\(\\)=>\\{\\s*flightMapReady=true;"
replacement = "flightMap.on('load',()=>{\\n  mapLayersReady=true;flightMapReady=true;"
s, count = re.subn(pattern, replacement, s, count=1)
if count != 1:
    raise SystemExit("MapLibre load handler anchor not found.")

old = "flightMap.on('error',e=>{console.warn('MapLibre kaartfout:',e.error||e);$('worldStatus').textContent='Kaart deels niet beschikbaar. Controleer de internetverbinding.';});"
new = """flightMap.on('error',e=>{
  const err=e&&e.error?e.error:e;
  console.warn('MapLibre kaartfout:',err||e);
  if(!mapLayersReady&&fallbackLevel===0){
   fallbackLevel=1;$('worldStatus').textContent='3D-kaart niet beschikbaar; gewone kaart wordt geladen…';
   try{flightMap.setStyle('https://styles.maptoolkit.org/street.json');}catch(x){console.warn(x);}
   return;
  }
  if(!mapLayersReady&&fallbackLevel===1){
   fallbackLevel=2;$('worldStatus').textContent='Kaartprovider niet bereikbaar; OpenStreetMap-reservekaart wordt geladen…';
   try{flightMap.setStyle(osmFallbackStyle);}catch(x){console.warn(x);}
   return;
  }
  $('worldStatus').textContent='Kaart niet bereikbaar. Controleer internetverbinding en laad de pagina opnieuw.';
 });"""
if s.count(old) != 1:
    raise SystemExit("MapLibre error handler anchor not found exactly once.")
s = s.replace(old, new, 1)
p.write_text(s, encoding="utf-8")
print("MapLibre startup fallback applied:", p)
