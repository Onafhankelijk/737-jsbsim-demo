/**
 * Landing flare guidance envelope for the generic JSBSim baseline.
 *
 * This module is deliberately advisory: it never writes flight controls.
 * The current aircraft model is an old generic 737 BETA, not a validated
 * 737-800 model. Control-sign and response validation must precede automation.
 */
export const FLARE_GUIDANCE_CONFIG = Object.freeze({
  armBelowAglFt: 50,
  flareBelowAglFt: 20,
  rolloutBelowAglFt: 2,
  nominalApproachSinkFps: 8,
  flareSinkTargetFps: 3,
  maxGuidanceSinkFps: 10
});

function finite(name, value) {
  if (!Number.isFinite(value)) throw new TypeError(name + " must be finite");
}

/**
 * Classify the approach/flare phase and provide a conservative sink-rate cue.
 * verticalSpeedDownFps is positive when descending, negative when climbing.
 */
export function getFlareGuidance({
  aglFt,
  verticalSpeedDownFps,
  mainGearContact = false
}, config = FLARE_GUIDANCE_CONFIG) {
  finite("aglFt", aglFt);
  finite("verticalSpeedDownFps", verticalSpeedDownFps);
  if (aglFt < 0) throw new RangeError("aglFt cannot be negative");
  if (mainGearContact) {
    return {
      phase: "touchdown",
      armed: false,
      targetSinkRateFps: 0,
      sinkRateErrorFps: 0,
      cue: "TOUCHDOWN",
      warning: null
    };
  }
  if (aglFt > config.armBelowAglFt) {
    return {
      phase: "approach",
      armed: false,
      targetSinkRateFps: config.nominalApproachSinkFps,
      sinkRateErrorFps: verticalSpeedDownFps - config.nominalApproachSinkFps,
      cue: "APPROACH",
      warning: Math.abs(verticalSpeedDownFps) > config.maxGuidanceSinkFps ? "SINK RATE" : null
    };
  }
  if (aglFt > config.flareBelowAglFt) {
    return {
      phase: "flare-entry",
      armed: true,
      targetSinkRateFps: config.nominalApproachSinkFps,
      sinkRateErrorFps: verticalSpeedDownFps - config.nominalApproachSinkFps,
      cue: "FLARE",
      warning: Math.abs(verticalSpeedDownFps) > config.maxGuidanceSinkFps ? "SINK RATE" : null
    };
  }
  if (aglFt > config.rolloutBelowAglFt) {
    return {
      phase: "flare",
      armed: true,
      targetSinkRateFps: config.flareSinkTargetFps,
      sinkRateErrorFps: verticalSpeedDownFps - config.flareSinkTargetFps,
      cue: "REDUCE DESCENT",
      warning: Math.abs(verticalSpeedDownFps) > config.maxGuidanceSinkFps ? "SINK RATE" : null
    };
  }
  return {
    phase: "landing-transition",
    armed: true,
    targetSinkRateFps: config.flareSinkTargetFps,
    sinkRateErrorFps: verticalSpeedDownFps - config.flareSinkTargetFps,
    cue: "LANDING",
    warning: Math.abs(verticalSpeedDownFps) > config.maxGuidanceSinkFps ? "SINK RATE" : null
  };
}
