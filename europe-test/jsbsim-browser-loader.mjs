/** Browser-side loader for the verified JSBSim WASM build and aircraft data. */
export async function loadJsbsimModel({
  baseUrl = new URL("../", location.href),
  aircraft = "737",
  dt = 1 / 120,
  initialConditions = {},
  onProgress = () => {}
} = {}) {
  if (!(dt > 0)) throw new TypeError("JSBSim timestep must be positive");
  const base = new URL("./jsbsim/", baseUrl);
  onProgress("JSBSim SDK laden…");
  const sdk = await import(new URL("index.js", base));
  const create = sdk.JSBSimSdk?.create?.bind(sdk.JSBSimSdk);
  if (!create) throw new Error("JSBSimSdk.create ontbreekt");
  const raw = await create({
    moduleUrl: new URL("wasm/jsbsim_wasm.mjs", base),
    wasmUrl: new URL("wasm/jsbsim_wasm.wasm", base)
  });

  onProgress("Modelbestanden downloaden…");
  const manifestResponse = await fetch(new URL("data/manifest.json", base));
  if (!manifestResponse.ok) throw new Error("Modelmanifest HTTP " + manifestResponse.status);
  const manifest = await manifestResponse.json();
  const assets = await Promise.all(manifest.files.map(async file => {
    const response = await fetch(new URL("data/" + file, base));
    if (!response.ok) throw new Error("Modelbestand HTTP " + response.status + ": " + file);
    return [file, new Uint8Array(await response.arrayBuffer())];
  }));
  for (const [file, bytes] of assets) raw.writeDataFile(file, bytes);

  onProgress("737-model initialiseren…");
  if (raw.loadModelWithOptions(aircraft, {
    aircraftPath: "aircraft",
    enginePath: "engine",
    systemsPath: "systems"
  }) === false) throw new Error("JSBSim model load failed: " + aircraft);
  raw.setDt(dt);
  for (const [property, value] of Object.entries(initialConditions)) {
    if (!Number.isFinite(value)) throw new TypeError("Invalid initial condition: " + property);
    raw.setPropertyValue(property, value);
  }
  raw.runIc();
  onProgress("JSBSim model klaar");
  return { raw, manifest, base, dt, aircraft };
}
