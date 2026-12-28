/**
 * Everything the scene, the sound and the interface need to know about one
 * moment. Produced only by getSceneState(elapsed).
 *
 * World frame, metres: the ship's midships stays at x = z = 0 and the sea moves
 * past it. +x is towards the bow, +y is up from the sea surface, +z starboard.
 * Ship frame: same axes, but y is measured up from the keel.
 */
export type Vec3 = readonly [number, number, number];

/** world = position + R(yaw, roll, pitch) · (ship − pivot). Angles in radians. */
export interface SectionPose {
  pivot: Vec3;
  position: Vec3;
  /** About +z. Negative puts the bow down. */
  pitch: number;
  /** About +x. Positive lists to starboard. */
  roll: number;
  /** About +y. */
  yaw: number;
}

export type FloodStage = 'dry' | 'entering' | 'flooding' | 'flooded';

export interface CompartmentState {
  id: string;
  /** 0 = dry, 1 = level with the sea outside. Drives the drawn water surface. */
  head: number;
  /** World height of the water surface inside, or null while dry. */
  surfaceY: number | null;
  stage: FloodStage;
}

export type BoatStatus = 'stowed' | 'swung-out' | 'lowering' | 'afloat' | 'floated-off';

export interface BoatState {
  id: string;
  status: BoatStatus;
  /** While on the ship: ship frame. Once afloat: world frame, y on the water. */
  frame: 'ship' | 'world';
  position: Vec3;
  /** Heading of the bow of the boat about +y, radians, in its frame. */
  yaw: number;
  /** Capsized collapsible B. */
  inverted: boolean;
}

export interface RocketState {
  id: string;
  /** Seconds since it left the ship. */
  age: number;
  /** World position of the climbing light, or of the burst. */
  position: Vec3;
  /** 0 while climbing, then 0 → 1 as the white stars fall. */
  burst: number;
  /** Combined brightness, 0–1. Lights the ship and the sea. */
  light: number;
}

export interface Churn {
  x: number;
  z: number;
  radius: number;
  amount: number;
}

export interface SceneState {
  t: number;

  /** Speed through the water, m/s, and the distance run since 11:35 PM. */
  speed: number;
  travel: number;
  /** True course, degrees. Turns the sky, not the ship. */
  heading: number;

  /** Attitude of the unbroken hull, degrees and metres. Bow down is positive trim. */
  trim: number;
  list: number;
  sinkage: number;

  broken: boolean;
  /** 0 intact – 1 fully parted. */
  parting: number;
  bow: SectionPose;
  stern: SectionPose;
  /** True once no part of the ship is above the surface. */
  gone: boolean;
  /** Highest point still above water, world metres (negative once gone). */
  highestPoint: number;

  engines: number;
  /** Steam roaring from the pipes beside the funnels, 0–1. */
  steam: number;
  /** Funnel smoke, 0–1. */
  smoke: number;

  lights: {
    /** Overall electric light, 0–1, including the last flicker. */
    main: number;
    /** 0 normal white-gold, 1 deep red as the voltage sinks. */
    redness: number;
    /** Per section after the break. */
    bow: number;
    stern: number;
    /** Masthead and side lights. */
    nav: number;
  };

  iceberg: { visible: boolean; x: number; z: number; yaw: number };
  /** 1 at the instant of contact, tailing off. */
  contact: number;
  /** Ice lying on the forward well deck, 0–1. */
  deckIce: number;

  compartments: CompartmentState[];
  /** How hard water is moving through the forward spaces, 0–1. */
  inrush: number;

  boats: BoatState[];
  rockets: RocketState[];
  /** The Marconi set is transmitting. */
  wireless: number;

  /** Lean of each funnel after its stays part. 0 upright – 1 down. */
  funnelFall: readonly [number, number, number, number];
  /** Groaning and tearing of the structure, 0–1. */
  strain: number;
  /** Disturbed water around sinking structure. */
  churn: Churn[];
}
