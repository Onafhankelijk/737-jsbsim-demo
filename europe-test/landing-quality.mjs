/**
 * Landing-quality instrumentation for the JSBSim game prototype.
 *
 * This is a simulator screening aid, not an aircraft operating-limit model.
 * JSBSim h-dot is positive upward; convert it to sink rate positive downward.
 */
export const LANDING_SCREEN_LIMITS = Object.freeze({
  maxAbsVerticalSpeedFps: 10,
  maxAbsBankDeg: 5
});

const DEFAULT_PROPERTIES = Object.freeze({
  aglFt: "position/h-agl-ft",
  casKts: "velocities/vc-kts",
  verticalSpeedFps: "velocities/h-dot-fps",
  bankRad: "attitude/phi-rad",
  noseWow: "gear/unit[0]/WOW",
  leftMainWow: "gear/unit[1]/WOW",
  rightMainWow: "gear/unit[2]/WOW"
});

const RAD_TO_DEG = 180 / Math.PI;

function readFinite(raw, property) {
  const value = raw.getPropertyValue(property);
  if (!Number.isFinite(value)) throw new Error("Missing/non-finite landing property: " + property);
  return value;
}

/**
 * Capture a landing contact sample. A nose-only WOW event is explicitly not
 * classified as a main-gear touchdown or a successful landing.
 */
export function captureLandingContact(raw, properties = DEFAULT_PROPERTIES) {
  if (!raw || typeof raw.getPropertyValue !== "function") {
    throw new TypeError("JSBSim getPropertyValue is required");
  }
  const aglFt = readFinite(raw, properties.aglFt);
  const casKts = readFinite(raw, properties.casKts);
  const hDotFps = readFinite(raw, properties.verticalSpeedFps);
  const bankRad = readFinite(raw, properties.bankRad);
  const noseWow = readFinite(raw, properties.noseWow) > 0.5;
  const leftMainWow = readFinite(raw, properties.leftMainWow) > 0.5;
  const rightMainWow = readFinite(raw, properties.rightMainWow) > 0.5;
  const mainGearContact = leftMainWow || rightMainWow;
  const verticalSpeedDownFps = -hDotFps;
  const bankDeg = bankRad * RAD_TO_DEG;
  const sinkRatePass = Math.abs(verticalSpeedDownFps) <= LANDING_SCREEN_LIMITS.maxAbsVerticalSpeedFps;
  const bankPass = Math.abs(bankDeg) <= LANDING_SCREEN_LIMITS.maxAbsBankDeg;
  return {
    aglFt,
    casKts,
    verticalSpeedDownFps,
    bankDeg,
    noseWow,
    leftMainWow,
    rightMainWow,
    mainGearContact,
    contactDetected: noseWow || mainGearContact,
    sinkRatePass,
    bankPass,
    successfulScreening: mainGearContact && sinkRatePass && bankPass,
    failedChecks: [
      ...(!mainGearContact ? ["main-gear-contact"] : []),
      ...(!sinkRatePass ? ["sink-rate"] : []),
      ...(!bankPass ? ["bank-angle"] : [])
    ]
  };
}

export function createLandingContactMonitor() {
  let previousContact = false;
  return {
    sample(raw, properties) {
      const result = captureLandingContact(raw, properties);
      const newContact = result.contactDetected && !previousContact;
      previousContact = result.contactDetected;
      return { ...result, newContact };
    },
    reset() { previousContact = false; }
  };
}
