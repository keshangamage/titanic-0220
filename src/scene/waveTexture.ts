import * as THREE from 'three';
import { mulberry32 } from '../simulation/keyframes';

function fft(re: Float64Array, im: Float64Array, n: number, stride: number, offset: number) {
  // In-place radix-2, inverse sign.
  for (let i = 1, j = 0; i < n; i++) {
    let bit = n >> 1;
    for (; j & bit; bit >>= 1) j ^= bit;
    j ^= bit;
    if (i < j) {
      const a = offset + i * stride;
      const b = offset + j * stride;
      [re[a], re[b]] = [re[b], re[a]];
      [im[a], im[b]] = [im[b], im[a]];
    }
  }
  for (let len = 2; len <= n; len <<= 1) {
    const ang = (2 * Math.PI) / len;
    const half = len >> 1;
    for (let k = 0; k < half; k++) {
      const wr = Math.cos(ang * k);
      const wi = Math.sin(ang * k);
      for (let i = k; i < n; i += len) {
        const a = offset + i * stride;
        const b = offset + (i + half) * stride;
        const xr = re[b] * wr - im[b] * wi;
        const xi = re[b] * wi + im[b] * wr;
        re[b] = re[a] - xr;
        im[b] = im[a] - xi;
        re[a] += xr;
        im[a] += xi;
      }
    }
  }
}

/**
 * A seamless tile of surface slope, synthesised from a seeded wave spectrum.
 * RG hold slope with unit RMS; B holds slope squared, so mip levels keep the
 * energy of ripples too small to resolve and the glitter widens correctly.
 */
export function createWaveTexture(size = 256, seed = 1912): THREE.DataTexture {
  const n = size;
  const rnd = mulberry32(seed);
  const gauss = () => Math.sqrt(-2 * Math.log(1 - rnd())) * Math.cos(2 * Math.PI * rnd());
  const re = new Float64Array(n * n);
  const im = new Float64Array(n * n);
  for (let y = 0; y < n; y++) {
    for (let x = 0; x < n; x++) {
      const kx = x < n / 2 ? x : x - n;
      const ky = y < n / 2 ? y : y - n;
      const k = Math.hypot(kx, ky);
      if (k < 2 || k > n * 0.36) continue;
      const dir = 0.55 + 0.45 * (kx / k) ** 2;
      const amp = Math.pow(k, -2.05) * Math.exp(-((k / (n * 0.3)) ** 2)) * dir;
      re[y * n + x] = gauss() * amp;
      im[y * n + x] = gauss() * amp;
    }
  }
  for (let y = 0; y < n; y++) fft(re, im, n, 1, y * n);
  for (let x = 0; x < n; x++) fft(re, im, n, n, x);

  const sx = new Float32Array(n * n);
  const sy = new Float32Array(n * n);
  let sum = 0;
  for (let y = 0; y < n; y++) {
    for (let x = 0; x < n; x++) {
      const a = re[y * n + ((x + 1) % n)] - re[y * n + ((x + n - 1) % n)];
      const b = re[((y + 1) % n) * n + x] - re[((y + n - 1) % n) * n + x];
      sx[y * n + x] = a;
      sy[y * n + x] = b;
      sum += a * a + b * b;
    }
  }
  const inv = 1 / Math.sqrt(sum / (2 * n * n));
  const data = new Uint16Array(n * n * 4);
  for (let i = 0; i < n * n; i++) {
    const a = sx[i] * inv;
    const b = sy[i] * inv;
    data[i * 4] = THREE.DataUtils.toHalfFloat(a);
    data[i * 4 + 1] = THREE.DataUtils.toHalfFloat(b);
    data[i * 4 + 2] = THREE.DataUtils.toHalfFloat((a * a + b * b) / 2);
    data[i * 4 + 3] = THREE.DataUtils.toHalfFloat(1);
  }
  const tex = new THREE.DataTexture(data, n, n, THREE.RGBAFormat, THREE.HalfFloatType);
  tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
  tex.magFilter = THREE.LinearFilter;
  tex.minFilter = THREE.LinearMipmapLinearFilter;
  tex.generateMipmaps = true;
  tex.anisotropy = 8;
  tex.needsUpdate = true;
  return tex;
}

/** The long, barely perceptible swell. Mirrored by `swell()` in the sea shader. */
export const SWELL = [
  { ax: 0.071, az: 0.033, w: 0.62, a: 0.075 },
  { ax: -0.046, az: 0.062, w: 0.5, a: 0.06 },
  { ax: 0.128, az: -0.081, w: 0.86, a: 0.028 },
] as const;

export function swellHeight(x: number, z: number, wall: number): number {
  let h = 0;
  for (const s of SWELL) h += s.a * Math.sin(s.ax * x + s.az * z + s.w * wall);
  return h;
}
