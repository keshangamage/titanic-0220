import { Component, useEffect, type ReactNode } from 'react';
import { useBoot } from '../state/boot';
import { useClock } from '../state/store';
import { EventList } from './Sheet';

export function hasWebGL2(): boolean {
  try {
    const gl = document.createElement('canvas').getContext('webgl2');
    gl?.getExtension('WEBGL_lose_context')?.loseContext();
    return Boolean(gl);
  } catch {
    return false;
  }
}

export class SceneBoundary extends Component<{ children: ReactNode }, { failed: boolean }> {
  state = { failed: false };
  static getDerivedStateFromError() {
    return { failed: true };
  }
  componentDidCatch(e: unknown) {
    console.error('The 3D scene stopped.', e);
    useBoot.setState({ failure: 'The 3D scene stopped working in this browser.' });
  }
  render() {
    return this.state.failed ? null : this.props.children;
  }
}

/** The whole night as text. The clock, timeline and panels work without 3D. */
export function Fallback({ reason }: { reason: string }) {
  useEffect(() => {
    let last = performance.now();
    let id = requestAnimationFrame(function step(now) {
      if (document.visibilityState === 'visible') useClock.getState().tick((now - last) / 1000);
      last = now;
      id = requestAnimationFrame(step);
    });
    return () => cancelAnimationFrame(id);
  }, []);
  return (
    <main className="plain">
      <div className="plain__in">
        <h2>The night as text</h2>
        <p>{reason} You can still follow every event here, and the clock and timeline below work as usual.</p>
        <button className="tb tb--line" onClick={() => location.reload()}>Try the 3D scene again</button>
        <EventList />
      </div>
    </main>
  );
}
