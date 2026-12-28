import { useEffect, useRef } from 'react';
import { cameraShared } from '../cameras/shared';
import { COMPARTMENTS } from '../data/compartments';
import { useBoot } from '../state/boot';
import { usePrefs, useView } from '../state/store';
import { STAGE_TEXT } from './Sheet';
import { currentState, useElapsed } from './useNow';

export function Loading() {
  const { progress, ready, failure } = useBoot();
  return (
    <div className={`loading${ready || failure ? '' : ' is-on'}`} role="status" aria-hidden={ready || undefined}>
      <strong>02:20</strong>
      <i style={{ '--p': progress } as React.CSSProperties} />
      <span className="vh">Loading the ship</span>
    </div>
  );
}

/** Important sounds in words. Shown whether or not sound is on. */
export function Captions() {
  const caption = useBoot((s) => s.caption);
  const on = usePrefs((s) => s.captions);
  useEffect(() => {
    if (!caption) return;
    const id = setTimeout(() => useBoot.setState({ caption: null }), 4200);
    return () => clearTimeout(id);
  }, [caption]);
  return (
    <div role="log" aria-live="polite">
      {on && caption && <p className="caption" key={caption.id}>{caption.text}</p>}
    </div>
  );
}

/** Says plainly when a view shows more than anyone could have seen. */
export function ViewLabel() {
  const cutaway = useView((s) => s.cutaway);
  const camera = useView((s) => s.camera);
  if (cutaway) return <p className="tagline"><b>Illustrative flooding model.</b> <span>Choose a compartment to see how water got in.</span></p>;
  if (camera === 'underwater') return <p className="tagline"><b>Illustrative view.</b> <span>The real sea was black. The openings are drawn wider than they were.</span></p>;
  return null;
}

/** Names under the keel. The scene moves them; React only fills them in. */
export function CutLabels() {
  const cutaway = useView((s) => s.cutaway);
  const hover = useView((s) => s.hoverCompartment);
  const labels = usePrefs((s) => s.labels);
  const ref = useRef<HTMLDivElement>(null);
  useElapsed(5);
  const show = cutaway && labels;
  useEffect(() => {
    cameraShared.labels = show ? ref.current : null;
    return () => {
      cameraShared.labels = null;
    };
  }, [show]);
  if (!show) return null;
  const state = currentState();
  return (
    <div className="cutlabels" ref={ref} role="group" aria-label="Compartments, bow at the right">
      {COMPARTMENTS.map((c, i) => {
        const stage = state.compartments[i].stage;
        return (
          <button key={c.id} className="cutlabel" style={{ visibility: 'hidden' }} data-hover={hover === c.id || undefined}
            aria-label={`${c.name}. ${STAGE_TEXT[stage]}`}
            onPointerEnter={() => useView.getState().setHoverCompartment(c.id)}
            onPointerLeave={() => useView.getState().setHoverCompartment(null)}
            onClick={() => useView.getState().openSheet({ kind: 'compartment', id: c.id })}>
            <span className="cutlabel__in">
              <span>{c.short}</span>
              <span className={`stage stage--${stage}`}>{STAGE_TEXT[stage]}</span>
            </span>
          </button>
        );
      })}
    </div>
  );
}
