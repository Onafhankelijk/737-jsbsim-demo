# Boeing 737-800 — Skyhaven Island custom 3D simulator

## Start de simulator

https://onafhankelijk.github.io/737-jsbsim-demo/

## Eigen vliegwereld

De simulator gebruikt **Skyhaven Island**, een fictieve, lokaal gegenereerde 3D-wereld die speciaal voor het vliegspel wordt opgebouwd met Three.js.

- Geen wereldbol, geen Europa-kaart en geen echte geografische kaart.
- Geen MapTiler-, Cesium- of kaarttegel-API nodig voor de omgeving.
- Een groot eiland met kust, zee, heuvels, bergtoppen, bossen en een rivier.
- Een internationale luchthaven met lange startbaan, taxibanen, apron, terminal, verkeerstoren en hangars.
- Een fictieve stad met woonblokken en hoge gebouwen.
- De omgeving wordt in dezelfde bestaande Three.js-scène geplaatst als het vliegtuig.

De wereld is procedureel en lokaal gegenereerd. Het is dus een gamewereld, geen fotogrammetrische kopie van een echte plek.

## Vliegtuig en besturing

De wijziging is bedoeld om de bestaande simulator intact te laten:
- De bestaande JSBSim-vluchtfysica blijft behouden.
- Het bestaande PLANE.glb blijft het vliegtuigmodel; er wordt geen emoji of wit placeholder-vliegtuig toegevoegd.
- De bestaande cockpit-, achtervolgings- en vrije cameramodi blijven behouden.
- De bestaande vliegbediening en het vluchtspoor blijven eigendom van de simulator.

## Bronbestanden en publicatie

- 737-europa-startknop-fix.zip: bestaande simulatorbron.
- PLANE.glb: het echte aangeleverde 3D-vliegtuigmodel.
- scripts/add-custom-flight-world.py: voegt de fictieve Skyhaven Island-omgeving toe aan de bestaande Three.js-scène tijdens de Pages-build.
- .github/workflows/deploy-pages.yml: bouwt en publiceert de simulator naar GitHub Pages.

De omgeving gebruikt geen externe kaart-API of MapTiler-sleutel.

## Bekende beperkingen

Dit is een eerste procedurele gamewereld: gebouwen en terrein zijn geometrisch gegenereerd, niet gebaseerd op echte luchtfoto's. De bestaande JSBSim-terreinbotsing en landingsbaanhoogte moeten apart in een praktijktest worden gecontroleerd. De simulator is experimenteel en geen echte navigatie- of trainingssoftware.