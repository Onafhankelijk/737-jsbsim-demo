# Boeing 737-800 Europa 3D-simulator

## Start de simulator

Open de simulator via GitHub Pages:

https://onafhankelijk.github.io/737-jsbsim-demo/

Dit is de geïntegreerde Europa-versie uit `737-europa-startknop-fix.zip`. De bestaande Boeing/cockpitlaag in Three.js, de JSBSim-vluchtfysica en de positie-uitwisseling blijven behouden. **Cesium is vervangen door MapLibre GL JS** als zelfstandige kaartengine.

## Kaart en 3D-wereld

- MapLibre GL JS tekent de kaart; er is geen Cesium-account of toegangstoken meer nodig.
- De standaardstijl is Maptoolkit Street 3D: wereldwijd reliëf/3D-terrein en OpenStreetMap-gebouwen.
- De simulator ontvangt de geografische positie, hoogte en heading via de bestaande `737-europa-flight` BroadcastChannel.
- De vliegtuigpositie en het vliegspoor worden op de kaart getoond. Met **VOLG VLIEGTUIG** schakel je het automatisch volgen aan of uit.
- Maptoolkit Community-tegels vereisen internet en tonen hun eigen verplichte attributie. De communitydienst heeft geen SLA; dit is geschikt voor een experimentele simulator, niet voor kritische navigatie.
- Dit is geen fotorealistische luchtfotogrammetrie. Gebouwen zijn OSM-gebaseerde 3D-modellen en het terrein is hoogte-/reliëfdata.

## Besturing

- C: cockpit / buitenaanzicht
- I: cockpitpaneel tonen/verbergen
- E: systeemvenster
- P: pauze
- W/S: gas; pijltjestoetsen: besturing
- G: landingsgestel; F/V: flaps

## Bronbestanden en publicatie

- `737-europa-startknop-fix.zip`: de volledige simulatorbron.
- `scripts/replace-cesium-with-maplibre.py`: vervangt tijdens de Pages-build de oude Cesium-wereldlaag door MapLibre.
- `.github/workflows/deploy-pages.yml`: bouwt en publiceert de simulator naar GitHub Pages.

## Bekende beperking

De bestaande documentatie vermeldt dat terreinbotsing met de wereldwijde terreinhoogtedata nog niet op JSBSim is aangesloten. De kaart toont dus terrein, maar voorkomt niet dat het vliegtuig door bergen of de grond vliegt. De simulator blijft experimenteel en is geen echte navigatie- of trainingssoftware.
