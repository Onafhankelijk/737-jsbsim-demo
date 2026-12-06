# Boeing 737-800 Europa 3D simulator

## Start de juiste versie

Open de nieuwste geüploade simulator via GitHub Pages:

https://onafhankelijk.github.io/737-jsbsim-demo/

Dit is de geïntegreerde Europa 3D-versie uit `737-europa-startknop-fix.zip` (met het hoofdmenu en de knop START VLUCHT). De site wordt rechtstreeks uit die ZIP gepubliceerd; de oude losse `europe-test/playable.html` is niet de startpagina van deze versie.

## Eerste keer starten

- Gebruik Chrome of een andere moderne browser; Linux installeren is niet nodig.
- Internet is nodig om CesiumJS, wereldwijd terrein en 3D-gebouwen te laden.
- Vul in de simulator je eigen Cesium ion access token in en klik op **ACTIVEER EUROPA 3D**.
- Kies daarna een luchthaven en klik op **START VLUCHT**.

## Besturing

- C: cockpit / buitenaanzicht
- I: cockpitpaneel tonen/verbergen
- E: systeemvenster
- P: pauze
- W/S: gas; pijltjestoetsen: besturing
- G: landingsgestel; F/V: flaps

## Bronbestanden

- `737-europa-startknop-fix.zip`: de volledige simulatorversie die wordt gepubliceerd.
- `.github/workflows/deploy-pages.yml`: publiceert de ZIP-inhoud naar GitHub Pages en maakt het hoofdscherm de startpagina.

Let op: dit is een experimentele simulator. Cesium-terreinbotsing is nog niet aangesloten op JSBSim.
