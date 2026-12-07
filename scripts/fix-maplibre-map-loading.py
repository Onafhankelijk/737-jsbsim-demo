#!/usr/bin/env python3
"""Use MapLibre's global UMD build and keep MapTiler as the only basemap."""
from pathlib import Path
import sys

p = Path(sys.argv[1] if len(sys.argv) > 1 else "site/index.html")
s = p.read_text(encoding="utf-8")

# The legacy simulator uses the global window.maplibregl API.
s = s.replace("https://unpkg.com/maplibre-gl@6.21.0/dist/maplibre-gl.css", "https://cdn.jsdelivr.net/npm/maplibre-gl@5.24.1/dist/maplibre-gl.css")
s = s.replace("https://unpkg.com/maplibre-gl@6.21.0/dist/maplibre-gl.js", "https://cdn.jsdelivr.net/npm/maplibre-gl@5.24.1/dist/maplibre-gl.js")
s = s.replace("https://unpkg.com/maplibre-gl@6.16.0/dist/maplibre-gl.css", "https://cdn.jsdelivr.net/npm/maplibre-gl@5.24.1/dist/maplibre-gl.css")
s = s.replace("https://unpkg.com/maplibre-gl@6.16.0/dist/maplibre-gl.js", "https://cdn.jsdelivr.net/npm/maplibre-gl@5.24.1/dist/maplibre-gl.js")

# Do not silently switch to a different basemap when MapTiler is unavailable.
old = "flightMap.on('error',e=>{console.warn('MapLibre kaartfout:',e.error||e);$('worldStatus').textContent='Kaart deels niet beschikbaar. Controleer de internetverbinding.';});"
new = """flightMap.on('error',e=>{
  console.warn('MapTiler kaartfout:',e&&e.error?e.error:e);
  $('worldStatus').textContent='MapTiler kan de kaart niet laden. Controleer de MapTiler-sleutel en domeininstelling.';
 });"""
if old in s:
    s = s.replace(old, new, 1)
else:
    # Also handle a previously patched fallback block without leaving an OSM switch behind.
    start = s.find("let fallbackLevel=0,mapLayersReady=false;")
    if start >= 0:
        raise SystemExit("Unexpected fallback patch layout; refusing to publish.")
p.write_text(s, encoding="utf-8")
print("MapLibre loading updated; MapTiler remains the sole basemap:", p)
