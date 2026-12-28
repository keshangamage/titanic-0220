import * as THREE from 'three';

/**
 * Uniforms shared by reference between every custom material. The Director
 * writes them once a frame. No material keeps its own copy of the world.
 */
export const U = {
  /** Wall-clock seconds, for ripples and twinkle only. Never drives history. */
  uWall: { value: 0 },
  /** Ship-time seconds, for anything that must be reversible. */
  uSim: { value: 0 },
  uCam: { value: new THREE.Vector3() },
  /** 1 while the camera is under the surface. */
  uUnder: { value: 0 },
  /** Visibility assist, 0–1. */
  uAssist: { value: 0 },
  uExposure: { value: 1.9 },

  uZenith: { value: new THREE.Color(0.0024, 0.0058, 0.0122) },
  uHorizon: { value: new THREE.Color(0.0105, 0.0265, 0.0435) },
  uDeep: { value: new THREE.Color(0.0009, 0.0036, 0.0062) },
  uExtinction: { value: new THREE.Vector3(0.115, 0.04, 0.034) },
  /** Rotates world directions into the equatorial frame of the star map. */
  uSkyRot: { value: new THREE.Matrix3() },

  /** Metres the ship has run through the water since 11:35 PM. */
  uTravel: { value: 0 },
  uShipSpeed: { value: 0 },

  /** Ship-local → sea section plane used by the cutaway. */
  uShipInv: { value: new THREE.Matrix4() },
  uCutZ: { value: 100 },
  uCutaway: { value: 0 },
  /** 1 when no sea stands between the eye and the hull. */
  uDry: { value: 0 },
  /** Rocket light on the sky, sea and ship. */
  uFlash: { value: new THREE.Color(0, 0, 0) },
  /** World height of the water in each compartment; far below when dry. */
  uLevels: { value: new Float32Array(16).fill(-1000) },
  uHoverC: { value: -1 },
  /** Parts of the outside of the ship left out while a room that replaces them is shown. Ship frame. */
  uHideN: { value: 0 },
  uHideMin: { value: Array.from({ length: 8 }, () => new THREE.Vector3()) },
  uHideMax: { value: Array.from({ length: 8 }, () => new THREE.Vector3()) },
  /** 1 normally, 0 while the picture changes between a room and anywhere else. */
  uFade: { value: 1 },
  /** Electric light inside the hull, 0–1. */
  uLampOn: { value: 1 },
  uHullTex: { value: null as THREE.Texture | null },
};
