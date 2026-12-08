const { chromium } = require('playwright');

(async () => {
  const browser = await chromium.launch({
    headless: true,
    args: ['--enable-webgl', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader']
  });
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
  const errors = [];
  page.on('pageerror', error => errors.push(error.message));
  page.on('console', message => {
    if (message.type() === 'error') errors.push(message.text());
  });

  try {
    await page.goto('http://127.0.0.1:8000/', { waitUntil: 'domcontentloaded', timeout: 60000 });
    await page.waitForFunction(() =>
      window.__737CustomWorldReady === true &&
      document.getElementById('customFlightWorldLabel') !== null,
      { timeout: 45000 }
    );

    const world = await page.evaluate(() => {
      const canvas = document.querySelector('#c');
      const buttons = [...document.querySelectorAll('[id="737CameraPanel"] [data-cam]')];
      return {
        canvasFound: !!canvas,
        canvasWidth: canvas?.width || 0,
        canvasHeight: canvas?.height || 0,
        worldLabel: document.getElementById('customFlightWorldLabel')?.textContent || '',
        cameraModes: buttons.map(button => button.dataset.cam),
        aircraftGroupCreated: !!window.__737AircraftModel
      };
    });

    if (!world.canvasFound || world.canvasWidth < 300 || world.canvasHeight < 200)
      throw new Error('Three.js canvas is missing or has invalid dimensions');
    if (!world.cameraModes.includes('chase') || !world.cameraModes.includes('cockpit') || !world.cameraModes.includes('free'))
      throw new Error('One or more camera mode buttons are missing');
    if (!world.aircraftGroupCreated)
      throw new Error('The aircraft model group was not created');
    if (!world.worldLabel.includes('SKYHAVEN ISLAND'))
      throw new Error('The custom world label is missing');

    await page.locator('#737CameraPanel [data-cam="chase"]').click();
    await page.locator('#737CameraPanel [data-cam="free"]').click();
    await page.locator('#737CameraPanel [data-cam="cockpit"]').click();

    await page.screenshot({ path: '/tmp/skyhaven-browser.png', fullPage: true });
    if (errors.length) throw new Error('Browser errors: ' + errors.join('\n'));
    console.log('SKYHAVEN_BROWSER_SMOKE_OK', JSON.stringify(world));
  } finally {
    await browser.close();
  }
})().catch(error => {
  console.error(error);
  process.exit(1);
});
