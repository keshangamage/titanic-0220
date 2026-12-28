import { availability, cutawayAvailability, VIEWS, viewName, WALKS, type ViewInfo } from '../cameras/views';
import { isRoom } from '../rooms/info';
import { hintRoom } from '../rooms/loader';
import { setRoomStatus, useRooms } from '../rooms/store';
import { cameraShared } from '../cameras/shared';
import { useView, type CameraId } from '../state/store';
import { CameraIcon, CloseIcon, ListIcon, MapIcon, ResetIcon, SectionIcon, WalkIcon } from './icons';
import { showOnMap, toggleMap, useFit } from './RescueMap';
import { currentState, useElapsed } from './useNow';

/** Switches view, or explains why it isn't there and offers the way to it. */
export function chooseCamera(id: CameraId) {
  const v = useView.getState();
  const a = availability(id, currentState());
  // The wreck of a room is there whatever the hour of that night.
  if (a.ok || (v.today && isRoom(id))) {
    // Asking again for a room that would not load tries again.
    if (isRoom(id) && useRooms.getState().status[id] === 'failed') setRoomStatus(id, 'idle');
    v.setCamera(id);
    if (v.sheet?.kind === 'cameras') v.openSheet(null);
  } else v.openSheet({ kind: 'cameras' });
}

export function toggleCutaway() {
  const v = useView.getState();
  if (v.over === 'map' && v.cutaway) return v.setOver(null);
  if (v.cutaway) {
    v.setCutaway(false);
    // The camera it came from may have gone under while the hull was open.
    const back = useView.getState().camera;
    const a = availability(back, currentState());
    if (!a.ok) {
      v.setCamera('orbit');
      v.notify(`${a.reason} Showing Orbit instead.`);
    }
    return;
  }
  const a = cutawayAvailability(currentState());
  if (a.ok) v.setCutaway(true);
  else v.notify(a.reason);
}

export function ViewPicker() {
  return useView((s) => s.over === 'map') ? <MapPicker /> : <Views />;
}

function MapPicker() {
  const fit = useFit((s) => s.fit);
  const listed = useView((s) => s.sheet?.kind === 'ships');
  return (
    <div className="views views--map">
      <div className="views__fit" role="group" aria-label="How much of the map">
        <button className="view" aria-pressed={fit === 'near'} onClick={() => showOnMap('near')} title="The sea around Titanic (R)">Nearby</button>
        <button className="view" aria-pressed={fit === 'all'} onClick={() => showOnMap('all')} title="Every ship that heard">All ships</button>
      </div>
      <button className="tb" aria-pressed={listed} onClick={() => useView.getState().openSheet(listed ? null : { kind: 'ships' })} title="Every ship, as text"><ListIcon /><span>List</span></button>
      <button className="tb tb--line" onClick={toggleMap} title="Back to the ship (C)"><CloseIcon /><span>Close the map</span></button>
    </div>
  );
}

function Views() {
  const camera = useView((s) => s.camera);
  const cutaway = useView((s) => s.cutaway);
  const openSheet = useView((s) => s.openSheet);
  useElapsed(10);
  const s = currentState();
  const cut = cutawayAvailability(s);

  const button = (v: ViewInfo) => {
    const a = availability(v.id, s);
    const active = !cutaway && camera === v.id;
    const early = () => isRoom(v.id) && a.ok && hintRoom(v.id);
    return (
      <button key={v.id} className="view" aria-pressed={active} data-off={!a.ok || undefined} onPointerEnter={early} onFocus={early}
        onClick={() => chooseCamera(v.id)} title={a.ok ? `${v.hint} (${v.key})` : a.reason}>
        {v.name}
        {!a.ok && <span className="vh"> (not available now)</span>}
      </button>
    );
  };

  return (
    <div className="views">
      <div className="views__row" role="group" aria-label="Camera">
        {VIEWS.filter((v) => !WALKS.includes(v.id)).map(button)}
        <span className="views__walk" title="Places you can walk about"><WalkIcon /><span className="vh">Walk about:</span></span>
        {VIEWS.filter((v) => WALKS.includes(v.id)).map(button)}
        <button className="ib ib--small" onClick={() => cameraShared.reset()} aria-label="Reset this view" title="Reset this view (R)">
          <ResetIcon />
        </button>
      </div>
      <button className="tb views__sheet" onClick={() => openSheet({ kind: 'cameras' })}>
        <CameraIcon /><span>{cutaway ? 'Cutaway' : viewName(camera)}</span>
      </button>
      <button className="hullbtn" aria-pressed={cutaway} data-off={!cut.ok || undefined} onClick={toggleCutaway}
        title={cut.ok ? 'Open the near side of the hull (X)' : cut.reason}>
        <SectionIcon />
        <span>{cutaway ? 'Close the hull' : 'Inside the hull'}</span>
      </button>
      <button className="tb views__map" onClick={toggleMap} aria-label="Rescue map" title="Rescue map"><MapIcon /></button>
    </div>
  );
}
