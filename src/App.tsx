import { Canvas } from '@react-three/fiber';
import { useEffect, useMemo, useState } from 'react';
import { AssetContext, loadAssets, type Assets } from './scene/assets';
import { Scene } from './scene/Scene';
import { useBoot } from './state/boot';
import { useRooms } from './rooms/store';
import { usePhoto } from './photo/store';
import { usePrefs, useView } from './state/store';
import { AccountCard, AccountPin } from './ui/Accounts';
import { ClockPanel } from './ui/ClockPanel';
import { Fallback, hasWebGL2, SceneBoundary } from './ui/Fallback';
import { Ending, Notice, Opening } from './ui/Messages';
import { Captions, CutLabels, Loading, ViewLabel } from './ui/Overlays';
import { PhotoMode } from './ui/Photo';
import { MapLine, RescueMap } from './ui/RescueMap';
import { RoomLabel, RoomMarkers, useRoomPanels, useWalkingKeys } from './ui/Room';
import { Sheet } from './ui/Sheet';
import { Timeline } from './ui/Timeline';
import { TopBar } from './ui/TopBar';
import { Transport } from './ui/Transport';
import { useShortcuts } from './ui/useShortcuts';
import { ViewPicker } from './ui/ViewPicker';
import { useToday, WreckDock } from './ui/Wreck';

export function App() {
  const [assets, setAssets] = useState<Assets | null>(null);
  const [zoomed, setZoomed] = useState(false);
  const { ready, failure, dpr } = useBoot();
  const reduced = usePrefs((s) => s.reducedMotion);
  const webgl = useMemo(hasWebGL2, []);
  useShortcuts();
  useWalkingKeys();
  useRoomPanels();

  useEffect(() => {
    if (!webgl) {
      useBoot.setState({ failure: 'This browser can’t show the 3D scene, because WebGL 2 is unavailable.' });
      return;
    }
    loadAssets((progress) => useBoot.setState({ progress })).then(setAssets, (e: unknown) => {
      console.error(e);
      useBoot.setState({ failure: 'The ship’s files didn’t load.' });
    });
  }, [webgl]);

  const room = useRooms((s) => s.shown);
  const over = useView((s) => s.over);
  const shape = usePhoto((s) => s.shape);
  const today = useToday();
  return (
    <div className={`app${reduced ? ' reduce-motion' : ''}`} data-room={room ?? undefined} data-today={today ?? undefined}
      data-over={over ?? undefined} data-shape={over === 'photo' ? shape : undefined}>
      {assets && !failure && (
        <SceneBoundary>
          <AssetContext.Provider value={assets}>
            <div className={`canvas${ready ? ' is-ready' : ''}`} role="img" aria-label="3D view of RMS Titanic at sea on the night of 14 April 1912">
              <Canvas flat gl={{ antialias: false, powerPreference: 'high-performance', stencil: false }} dpr={dpr}>
                <Scene />
              </Canvas>
            </div>
          </AssetContext.Provider>
        </SceneBoundary>
      )}
      {failure && <Fallback reason={failure} />}
      <CutLabels />
      <RoomMarkers />
      {!today && <AccountPin />}
      <RescueMap />
      <div className="ui">
        <TopBar />
        <div className="mid">
          <div className="head">
            <MapLine />
            <ViewLabel />
            <RoomLabel />
            <Notice />
          </div>
          <div className="foot">
            {!today && <Captions />}
            {!today && <AccountCard />}
            <Opening />
          </div>
          <Ending />
        </div>
        <Sheet />
        <footer className="dock">
          {today ? (
            <WreckDock room={today} />
          ) : (
            <>
              <div className="dock__row">
                <ClockPanel />
                <ViewPicker />
              </div>
              <Timeline zoomed={zoomed} />
              <Transport zoomed={zoomed} onZoom={() => setZoomed(!zoomed)} />
            </>
          )}
        </footer>
      </div>
      <PhotoMode />
      <Loading />
    </div>
  );
}
