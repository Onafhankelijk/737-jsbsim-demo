# Boeing 737-800 Europa 3D simulator

## Start de simulator

Open de simulator via GitHub Pages:

https://onafhankelijk.github.io/737-jsbsim-demo/

Dit is de geïntegreerde Europa 3D-versie uit `737-europa-startknop-fix.zip`. De vliegcode, Boeing/cockpitlaag en JSBSim-koppeling blijven behouden.

## 3D-kaart activeren

1. Maak een gratis Cesium ion Community-account aan: https://ion.cesium.com/
2. Maak in Cesium ion een public access token met toegang tot de benodigde ion-content (inclusief Google Photorealistic 3D Tiles).
3. Open de simulator, vul je token in bij **EUROPA 3D-WERELD** en klik **ACTIVEER EUROPA 3D**.
4. De standaardlaag combineert Cesium World Terrain met Cesium OSM Buildings.
5. Klik **FOTOREALISTISCHE STEDEN AAN** om Google Photorealistic 3D Tiles te proberen in gebieden waar dekking beschikbaar is. Klik daarna **TERUG NAAR TERREIN + OSM** om weer de wereldwijde terreinkaart te zien.

**Gratis gebruik:** Cesium Community is bedoeld voor persoonlijk, niet-commercieel gebruik en heeft quota, waaronder 15 GB streaming per maand en 1.000 Google Photorealistic 3D Tiles root tiles per maand. Google-fotogrammetrie is niet overal beschikbaar; buiten ondersteunde steden kun je terugschakelen naar terrein + OSM-gebouwen. Controleer de actuele voorwaarden en quota op https://cesium.com/platform/cesium-ion/pricing.

Je token wordt alleen in de lokale browseropslag van je browser bewaard. Zet je persoonlijke token niet in GitHub of in broncode.

## Besturing

- C: cockpit / buitenaanzicht
- I: cockpitpaneel tonen/verbergen
- E: systeemvenster
- P: pauze
- W/S: gas; pijltjestoetsen: besturing
- G: landingsgestel; F/V: flaps

## Bronbestanden

- `737-europa-startknop-fix.zip`: de volledige simulatorbron.
- `.github/workflows/deploy-pages.yml`: bouwt de GitHub Pages-site uit de ZIP en voegt de optionele fotorealistische kaartlaag toe.

Let op: dit is een experimentele simulator. Cesium-terreinbotsing is nog niet aangesloten op JSBSim.
