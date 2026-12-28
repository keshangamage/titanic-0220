import { useEffect } from 'react';
import { cameraShared } from '../cameras/shared';
import { VIEWS } from '../cameras/views';
import { useClock, usePrefs, useView } from '../state/store';
import { shareMoment } from './share';
import { toggleFullscreen } from './TopBar';
import { chooseCamera, toggleCutaway } from './ViewPicker';

/** True where a key already means something to the focused control. */
function ownsKey(el: Element | null, key: string): boolean {
  if (!(el instanceof HTMLElement)) return false;
  if (el.isContentEditable || el.closest('textarea, select')) return true;
  const input = el.closest('input');
  if (input) return !(input.type === 'checkbox' && key !== ' ');
  // Space and Enter press a focused button or link; everything else is free.
  if (el.closest('button, a, summary')) return key === ' ' || key === 'Enter';
  return false;
}

export function useShortcuts() {
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.defaultPrevented || e.ctrlKey || e.metaKey || e.altKey) return;
      if (e.key === 'Escape') {
        const v = useView.getState();
        if (v.sheet) v.openSheet(null);
        else if (v.notice) v.clearNotice();
        else if (v.cutaway) toggleCutaway();
        return;
      }
      if (ownsKey(document.activeElement, e.key)) return;
      const clock = useClock.getState();
      const prefs = usePrefs.getState();
      const run = () => {
        switch (e.key.toLowerCase()) {
          case ' ': clock.toggle(); return true;
          case 'arrowleft': clock.step(e.shiftKey ? -1 : -10); return true;
          case 'arrowright': clock.step(e.shiftKey ? 1 : 10); return true;
          case 'x': if (!e.repeat) toggleCutaway(); return true;
          case 'm': if (!e.repeat) prefs.set({ soundOn: !prefs.soundOn }); return true;
          case 'f': if (!e.repeat) toggleFullscreen(); return true;
          case 'l': if (!e.repeat) void shareMoment(); return true;
          case 'r': cameraShared.reset(); return true;
          case 'w': case 'a': case 's': case 'd': case 'q': case 'e': return false;
          default: {
            const v = VIEWS.find((x) => x.key === e.key);
            if (v) chooseCamera(v.id);
            return Boolean(v);
          }
        }
      };
      if (run()) e.preventDefault();
    };
    // After a click or a tap, give the keyboard back to the scene, so Space plays
    // instead of pressing the same button again. Keyboard focus is left alone.
    const onClick = (e: MouseEvent) => {
      const b = e.target instanceof Element ? e.target.closest<HTMLElement>('button') : null;
      if (b && e.detail > 0 && document.activeElement === b) b.blur();
    };
    window.addEventListener('keydown', onKey);
    window.addEventListener('click', onClick);
    return () => {
      window.removeEventListener('keydown', onKey);
      window.removeEventListener('click', onClick);
    };
  }, []);
}
