/**
 * Three.js/JSBSim boundary. F1.4 delivers normalized game controls at 120 Hz.
 * This module never mutates Three.js objects or game state.
 */
export const DT=1/120;
export const INPUT_PROPERTIES=Object.freeze({elevator:"fcs/elevator-cmd-norm",aileron:"fcs/aileron-cmd-norm",rudder:"fcs/rudder-cmd-norm",throttle:"fcs/throttle-cmd-norm[0]",flaps:"fcs/flap-cmd-norm",gear:"gear/gear-cmd-norm",spoilers:"fcs/speedbrake-cmd-norm"});
export const STATE_PROPERTIES=Object.freeze({latitudeDeg:"position/lat-geod-deg",longitudeDeg:"position/long-gc-deg",altitudeFt:"position/h-sl-ft",aglFt:"position/h-agl-ft",phiRad:"attitude/phi-rad",thetaRad:"attitude/theta-rad",psiRad:"attitude/psi-rad",uFps:"velocities/u-fps",vFps:"velocities/v-fps",wFps:"velocities/w-fps",wow0:"gear/unit[0]/WOW",wow1:"gear/unit[1]/WOW",wow2:"gear/unit[2]/WOW"});
const clamp=(v,lo,hi)=>Math.max(lo,Math.min(hi,Number(v)||0));
export function normalizeControls(i={}){return{elevator:clamp(i.pitch,-1,1),aileron:clamp(i.roll,-1,1),rudder:clamp(i.yaw,-1,1),throttle:clamp(i.throttle,0,1),flaps:clamp(i.flaps,0,1),gear:i.gearDown?1:0,spoilers:clamp(i.spoilers,0,1)};}
export function nedToThree(n){return{x:n.east,y:-n.down,z:-n.north};}

const FT_TO_M=0.3048;
const DEG_TO_RAD=Math.PI/180;
const EARTH_RADIUS_M=6378137;
/** Project geodetic coordinates into a local tangent plane; north/east/up in metres. */
export function geodeticToLocalThree({latitudeDeg,longitudeDeg,altitudeFt},origin){
 if(!origin||![latitudeDeg,longitudeDeg,altitudeFt,origin.latitudeDeg,origin.longitudeDeg,origin.altitudeFt].every(Number.isFinite))throw new TypeError("Finite aircraft and origin coordinates are required");
 const lat0=origin.latitudeDeg*DEG_TO_RAD, dLat=(latitudeDeg-origin.latitudeDeg)*DEG_TO_RAD, dLon=(longitudeDeg-origin.longitudeDeg)*DEG_TO_RAD;
 const north=dLat*EARTH_RADIUS_M, east=dLon*EARTH_RADIUS_M*Math.cos(lat0), up=(altitudeFt-origin.altitudeFt)*FT_TO_M;
 return{x:east,y:up,z:-north};
}
/** Read-only snapshot. Orientation remains JSBSim Euler radians pending verified quaternion mapping. */
export function readFlightState(raw,origin){
 if(!raw||typeof raw.getPropertyValue!=="function")throw new TypeError("JSBSim getPropertyValue is required");
 const get=raw.getPropertyValue.bind(raw),v=Object.fromEntries(Object.entries(STATE_PROPERTIES).map(([k,p])=>[k,get(p)]));
 for(const [k,value] of Object.entries(v))if(!Number.isFinite(value))throw new Error("Non-finite JSBSim state property: "+k);
 return{
  position:geodeticToLocalThree(v,origin),
  attitude:{rollRad:v.phiRad,pitchRad:v.thetaRad,headingRad:v.psiRad},
  quaternion:jsbsimAttitudeToThreeQuaternion({rollRad:v.phiRad,pitchRad:v.thetaRad,headingRad:v.psiRad}),
  velocityBodyMps:{u:v.uFps*FT_TO_M,v:v.vFps*FT_TO_M,w:v.wFps*FT_TO_M},
  altitudeMslM:v.altitudeFt*FT_TO_M,altitudeAglM:v.aglFt*FT_TO_M,
  weightOnWheels:[v.wow0,v.wow1,v.wow2].some(x=>x>0.5)
 };
}

export class FixedStepClock{
 constructor(dt=DT,maxSubSteps=8){if(!(dt>0)||!Number.isInteger(maxSubSteps)||maxSubSteps<1)throw new TypeError("Invalid fixed-step clock configuration");this.dt=dt;this.maxSubSteps=maxSubSteps;this.accumulator=0;}
 advance(delta,step){this.accumulator+=clamp(delta,0,.25);let count=0;while(this.accumulator>=this.dt&&count<this.maxSubSteps){step(this.dt);this.accumulator-=this.dt;count++;}if(count===this.maxSubSteps&&this.accumulator>=this.dt)this.accumulator%=this.dt;return count;}
}
export class JsbsimRuntime{
 constructor(raw,{clock=new FixedStepClock()}={}){if(!raw||typeof raw.run!=="function"||typeof raw.setPropertyValue!=="function")throw new TypeError("A loaded JSBSim raw instance is required");this.raw=raw;this.clock=clock;this.totalSteps=0;this.lastControls=normalizeControls();}
 applyControls(input={}){const c=normalizeControls(input),set=this.raw.setPropertyValue.bind(this.raw);this.lastControls=c;set(INPUT_PROPERTIES.elevator,c.elevator);set(INPUT_PROPERTIES.aileron,c.aileron);set(INPUT_PROPERTIES.rudder,c.rudder);set("fcs/throttle-cmd-norm[0]",c.throttle);set("fcs/throttle-cmd-norm[1]",c.throttle);set(INPUT_PROPERTIES.flaps,c.flaps);set(INPUT_PROPERTIES.gear,c.gear);set(INPUT_PROPERTIES.spoilers,c.spoilers);return c;}
 advance(delta,input={},beforeStep){const controls=this.applyControls(input);if(beforeStep!==undefined&&typeof beforeStep!=="function")throw new TypeError("beforeStep must be a function");const steps=this.clock.advance(delta,()=>{if(beforeStep)beforeStep(this.raw);this.raw.run();this.totalSteps++;});return{steps,controls,totalSteps:this.totalSteps,fixedDt:this.clock.dt};}
 reset(initialConditions={},setup){if(typeof this.raw.runIc!=="function")throw new TypeError("JSBSim runIc is required for reset");const set=this.raw.setPropertyValue.bind(this.raw);for(const[k,v]of Object.entries(initialConditions)){if(!Number.isFinite(v))throw new TypeError("Invalid reset initial condition: "+k);set(k,v);}this.clock.accumulator=0;this.totalSteps=0;this.lastControls=normalizeControls();this.raw.runIc();if(typeof setup==="function")setup(this.raw);return this;}
}


/**
 * Convert JSBSim aerospace 3-2-1 attitude to Three.js world quaternion.
 * Three.js axes: X east/right, Y up, Z south/back; aircraft forward is local -Z.
 * Heading is clockwise from north, so Three.js yaw is -heading.
 */
export function jsbsimAttitudeToThreeQuaternion({rollRad,pitchRad,headingRad}){
 for(const [k,v] of Object.entries({rollRad,pitchRad,headingRad}))if(!Number.isFinite(v))throw new TypeError("Finite attitude required: "+k);
 const hx=-headingRad/2, px=pitchRad/2, rz=-rollRad/2;
 const qy={x:0,y:Math.sin(hx),z:0,w:Math.cos(hx)};
 const qx={x:Math.sin(px),y:0,z:0,w:Math.cos(px)};
 const qz={x:0,y:0,z:Math.sin(rz),w:Math.cos(rz)};
 const mul=(a,b)=>({x:a.w*b.x+a.x*b.w+a.y*b.z-a.z*b.y,y:a.w*b.y-a.x*b.z+a.y*b.w+a.z*b.x,z:a.w*b.z+a.x*b.y-a.y*b.x+a.z*b.w,w:a.w*b.w-a.x*b.x-a.y*b.y-a.z*b.z});
 const q=mul(mul(qy,qx),qz);
 const n=Math.hypot(q.x,q.y,q.z,q.w);
 return{x:q.x/n,y:q.y/n,z:q.z/n,w:q.w/n};
}

/** Apply a JSBSim snapshot to existing Three.js objects without owning their lifecycle. */
export function applyFlightStateToThree(state,targets,offsets={}){
 const {position,quaternion,velocity}=targets||{};
 if(!state||!position||typeof position.set!=="function"||!quaternion||typeof quaternion.set!=="function")throw new TypeError("Three.js position and quaternion targets are required");
 const ox=offsets.x??0,oy=offsets.y??0,oz=offsets.z??0;
 position.set(ox+state.position.x,oy+state.position.y,oz+state.position.z);
 quaternion.set(state.quaternion.x,state.quaternion.y,state.quaternion.z,state.quaternion.w);
 if(velocity){
  if(typeof velocity.set!=="function"||typeof velocity.applyQuaternion!=="function")throw new TypeError("Three.js velocity target must support set and applyQuaternion");
  const b=state.velocityBodyMps;
  velocity.set(b.v,-b.w,-b.u).applyQuaternion(quaternion);
 }
 return targets;
}

/**
 * Advance JSBSim and apply its latest state to the existing game's pos/vel/q objects.
 * Game-side terrain, HUD, camera, audio and crash logic remain owned by the caller.
 */
export function advanceGameState(runtime,delta,input,game,origin,offsets={},beforeStep){
 if(!runtime||!game||!game.pos||!game.vel||!game.q)throw new TypeError("Runtime and game pos/vel/q targets are required");
 const tick=runtime.advance(delta,input,beforeStep);
 const state=readFlightState(runtime.raw,origin);
 applyFlightStateToThree(state,{position:game.pos,quaternion:game.q,velocity:game.vel},offsets);
 game.onG=state.weightOnWheels;
 game.altitudeMslM=state.altitudeMslM;
 game.altitudeAglM=state.altitudeAglM;
 game.throttleNorm=runtime.raw.getPropertyValue("fcs/throttle-cmd-norm[0]");
 game.gearPositionNorm=runtime.raw.getPropertyValue("gear/gear-pos-norm");
 game.flapPositionNorm=runtime.raw.getPropertyValue("fcs/flap-pos-norm");
 return{tick,state};
}


/** Update JSBSim's writable local ground plane from the game's terrain function. */
export function syncTerrainElevation(raw,origin,offsets,terrainHeightAt){
 if(!raw||typeof raw.getPropertyValue!=="function"||typeof raw.setPropertyValue!=="function")throw new TypeError("JSBSim property access is required");
 if(!origin||typeof terrainHeightAt!=="function")throw new TypeError("Origin and terrain height function are required");
 const latitudeDeg=raw.getPropertyValue("position/lat-geod-deg");
 const longitudeDeg=raw.getPropertyValue("position/long-gc-deg");
 const local=geodeticToLocalThree({latitudeDeg,longitudeDeg,altitudeFt:origin.altitudeFt},origin);
 const x=(offsets?.x??0)+local.x,z=(offsets?.z??0)+local.z;
 const terrainM=terrainHeightAt(x,z);
 if(!Number.isFinite(terrainM))throw new TypeError("Terrain height must be finite");
 const terrainFt=Math.max(0,terrainM)/FT_TO_M;
 raw.setPropertyValue("position/terrain-elevation-asl-ft",terrainFt);
 return{x,z,terrainM:Math.max(0,terrainM),terrainFt};
}

/** Convert the original game's six flap detents (degrees) to JSBSim 0..1. */
export const GAME_FLAP_DETENTS_DEG=Object.freeze([0,1,5,15,30,40]);
export function flapDetentToNorm(index){
 if(!Number.isFinite(index))throw new TypeError("Flap detent index must be finite");
 const i=Math.max(0,Math.min(GAME_FLAP_DETENTS_DEG.length-1,Math.round(index)));
 return GAME_FLAP_DETENTS_DEG[i]/40;
}

/** Map the original game's pI/rI/yI/thrC/fi/gearT/sp variables to JSBSim controls. */
export function legacyGameControlsToJsbsim({pI=0,rI=0,yI=0,thrC=0,fi=0,gearT=0,spo=0}={},trim={}){
 return {
  pitch:clamp((trim.pitch??0)-pI,-1,1),
  roll:clamp((trim.roll??0)+rI,-1,1),
  yaw:clamp((trim.yaw??0)-yI,-1,1),
  throttle:clamp(thrC,0,1),
  flaps:flapDetentToNorm(fi),
  gearDown:gearT>.5,
  spoilers:clamp(spo,0,1)
 };
}
