import { useEffect, useState } from 'react';
import { usePrefs, useView } from '../state/store';
import { BookIcon, EyeIcon, FullscreenIcon, LinkIcon, PhotoIcon, SettingsIcon, SoundOffIcon, SoundOnIcon } from './icons';
import { togglePhoto } from './Photo';
import { shareMoment, sharesDirectly } from './share';

export const canFullscreen = () => typeof document !== 'undefined' && document.fullscreenEnabled === true;

export function toggleFullscreen() {
  if (!canFullscreen()) {
    useView.getState().notify('This browser doesn’t allow full screen here.');
    return;
  }
  const p = document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen();
  p.catch(() => useView.getState().notify('The browser blocked full screen.'));
}

export function TopBar() {
  const { soundOn, visibilityAssist, set } = usePrefs();
  const openSheet = useView((s) => s.openSheet);
  const sheet = useView((s) => s.sheet);
  const [full, setFull] = useState(false);
  useEffect(() => {
    const f = () => setFull(document.fullscreenElement !== null);
    document.addEventListener('fullscreenchange', f);
    return () => document.removeEventListener('fullscreenchange', f);
  }, []);
  const share = sharesDirectly() ? 'Share this moment' : 'Copy a link to this moment';
  const toggle = (kind: 'settings' | 'sources') => openSheet(sheet?.kind === kind ? null : { kind });

  return (
    <header className="top">
      <h1 className="mark">
        <span className="mark__num">02:20</span>
        <span className="mark__sub">Titanic’s Final Hours</span>
      </h1>
      <nav className="top__tools" aria-label="Display and sources">
        <button className="ib" aria-pressed={soundOn} onClick={() => set({ soundOn: !soundOn })}
          aria-label={soundOn ? 'Mute sound' : 'Turn sound on'} title={`${soundOn ? 'Mute sound' : 'Turn sound on'} (M)`}>
          {soundOn ? <SoundOnIcon /> : <SoundOffIcon />}
        </button>
        {/* On a phone this one is in Settings only. */}
        <button className="ib only-wide top__eye" aria-pressed={visibilityAssist} onClick={() => set({ visibilityAssist: !visibilityAssist })}
          aria-label="Visibility assist" title="Visibility assist: brightens the night for dim screens">
          <EyeIcon />
        </button>
        <button className="ib top__photo" onClick={togglePhoto} aria-label="Photo mode" title="Photo mode: hide the controls and save a picture (P)">
          <PhotoIcon />
        </button>
        <button className="ib" onClick={() => void shareMoment()} aria-label={share} title={`${share} (L)`}>
          <LinkIcon />
        </button>
        <button className="ib" aria-expanded={sheet?.kind === 'settings'} onClick={() => toggle('settings')} aria-label="Settings" title="Settings">
          <SettingsIcon />
        </button>
        {canFullscreen() && (
          <button className="ib only-wide" aria-pressed={full} onClick={toggleFullscreen}
            aria-label={full ? 'Leave full screen' : 'Full screen'} title="Full screen (F)">
            <FullscreenIcon />
          </button>
        )}
        <button className="tb" aria-expanded={sheet?.kind === 'sources'} onClick={() => toggle('sources')} title="Sources and reconstruction">
          <BookIcon /><span className="only-wide">Sources</span>
        </button>
      </nav>
    </header>
  );
}
