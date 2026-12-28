import { EffectComposer, Bloom, ToneMapping, Vignette, SMAA } from '@react-three/postprocessing';
import { BlendFunction, Effect, KernelSize, ToneMappingMode } from 'postprocessing';
import { useFrame } from '@react-three/fiber';
import { useMemo } from 'react';
import * as THREE from 'three';
import { usePrefs } from '../state/store';
import { live } from './live';
import { U } from './uniforms';

/** Exposure before tone mapping, then fine grain that also hides banding. */
class ExposureEffect extends Effect {
  constructor() {
    super(
      'Exposure',
      `uniform float uE; void mainImage(const in vec4 c, const in vec2 uv, out vec4 o){ o = vec4(max(c.rgb, 0.) * uE, c.a); }`,
      { uniforms: new Map([['uE', new THREE.Uniform(1)]]) },
    );
  }
}
class GrainEffect extends Effect {
  constructor() {
    super(
      'Grain',
      /* glsl */ `
      uniform float uT; uniform float uAmt;
      float h(vec2 p){ vec3 q = fract(vec3(p.xyx) * .1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
      void mainImage(const in vec4 c, const in vec2 uv, out vec4 o){
        vec2 p = uv * resolution;
        float n = h(p + uT * 61.7) + h(p * 1.3 + uT * 17.1 + 9.) - 1.;
        float l = dot(c.rgb, vec3(.3,.6,.1));
        o = vec4(c.rgb + n * uAmt * mix(1., .35, clamp(l * 2., 0., 1.)), c.a);
      }`,
      { blendFunction: BlendFunction.SRC, uniforms: new Map([['uT', new THREE.Uniform(0)], ['uAmt', new THREE.Uniform(0.0032)]]) },
    );
  }
}

export function Effects() {
  const quality = usePrefs((s) => s.resolvedQuality);
  const exposure = useMemo(() => new ExposureEffect(), []);
  const grain = useMemo(() => new GrainEffect(), []);
  useFrame(() => {
    exposure.uniforms.get('uE')!.value = U.uExposure.value * U.uFade.value * (1 + U.uAssist.value * (live.enclosed ? 0.15 : 1.1));
    grain.uniforms.get('uT')!.value = usePrefs.getState().reducedMotion ? 0 : (U.uWall.value * 24) % 97 | 0;
  });
  const bloom = (
    <Bloom
      mipmapBlur
      intensity={quality === 'low' ? 0.7 : 0.85}
      luminanceThreshold={0.55}
      luminanceSmoothing={0.5}
      radius={0.72}
      levels={quality === 'low' ? 5 : 7}
      kernelSize={KernelSize.MEDIUM}
    />
  );
  return (
    <EffectComposer multisampling={quality === 'high' ? 4 : quality === 'medium' ? 2 : 0} stencilBuffer={false}>
      <primitive object={exposure} />
      {bloom}
      <ToneMapping mode={ToneMappingMode.ACES_FILMIC} />
      <Vignette offset={0.28} darkness={0.52} />
      {quality === 'low' ? <SMAA /> : <></>}
      <primitive object={grain} />
    </EffectComposer>
  );
}
