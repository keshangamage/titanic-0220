import { useFrame, useThree } from '@react-three/fiber';
import { useEffect, useRef, useState } from 'react';
import { usePhoto } from '../photo/store';
import { useBoot } from '../state/boot';
import { usePrefs, type ResolvedQuality } from '../state/store';
import { live } from './live';

const MAX_DPR: Record<ResolvedQuality, number> = { high: 2, medium: 1.5, low: 1 };
/** A ceiling on drawn pixels, so a large sharp display costs no more than a laptop. */
const MAX_PIXELS: Record<ResolvedQuality, number> = { high: 5.4e6, medium: 2.8e6, low: 1.3e6 };
const NEXT: Record<ResolvedQuality, ResolvedQuality> = { high: 'medium', medium: 'low', low: 'low' };

function firstGuess(): ResolvedQuality {
  const coarse = matchMedia('(pointer: coarse)').matches;
  const cores = navigator.hardwareConcurrency || 4;
  if (cores <= 4) return coarse ? 'low' : 'medium';
  return coarse ? 'medium' : 'high';
}

/** Applies the chosen detail. On Automatic, steps down if frames run long. */
export function QualityManager() {
  const size = useThree((s) => s.size);
  const pref = usePrefs((s) => s.quality);
  const quality = usePrefs((s) => s.resolvedQuality);
  const [scale, setScale] = useState(1);
  const finer = usePhoto((s) => s.job?.dpr);
  const m = useRef({ sum: 0, n: 0, skip: 90 });

  useEffect(() => {
    usePrefs.getState().setResolvedQuality(pref === 'auto' ? firstGuess() : pref);
    setScale(1);
  }, [pref]);

  useEffect(() => {
    const fit = Math.sqrt(MAX_PIXELS[quality] / Math.max(1, size.width * size.height));
    useBoot.setState({ dpr: finer ?? Math.max(0.6, Math.min(window.devicePixelRatio || 1, MAX_DPR[quality], fit) * scale) });
    m.current = { sum: 0, n: 0, skip: 45 };
  }, [quality, size, scale, finer]);

  useFrame((_, delta) => {
    if (pref !== 'auto' || finer || live.covered) return;
    const r = m.current;
    // Ignore shader compilation, tab switches and other one-off stalls.
    if (r.skip > 0 || delta > 0.4) {
      r.skip--;
      return;
    }
    r.sum += delta;
    r.n++;
    if (r.sum < 2.5) return;
    const ms = (r.sum / r.n) * 1000;
    r.sum = r.n = 0;
    if (ms < 24) return;
    if (scale > 0.75) setScale(0.75);
    else if (quality !== 'low') {
      setScale(1);
      usePrefs.getState().setResolvedQuality(NEXT[quality]);
    }
  });
  return null;
}
