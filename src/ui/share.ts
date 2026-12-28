import { formatLate } from '../simulation/clock';
import { here, nameOf, showInAddress, writeLink } from '../state/link';
import { useView } from '../state/store';

/** Phones pass links on through their own sheet. Elsewhere the link goes on the clipboard. */
export const sharesDirectly = (): boolean =>
  typeof navigator !== 'undefined' && typeof navigator.share === 'function' && matchMedia('(pointer: coarse)').matches;

async function copy(text: string): Promise<boolean> {
  try {
    await navigator.clipboard.writeText(text);
    return true;
  } catch {
    // No clipboard on plain http, or not allowed. The old way still works in most browsers.
    const box = document.createElement('textarea');
    box.value = text;
    box.readOnly = true;
    box.style.cssText = 'position:fixed;top:0;opacity:0';
    const had = document.activeElement;
    document.body.append(box);
    box.select();
    const done = document.execCommand('copy');
    box.remove();
    if (had instanceof HTMLElement) had.focus({ preventScroll: true });
    return done;
  }
}

/** Hands on a link to the moment on screen. Time carries on as it was. */
export async function shareMoment(): Promise<void> {
  const place = here();
  const query = writeLink(place);
  const url = location.origin + location.pathname + query;
  const { notify } = useView.getState();
  if (sharesDirectly()) {
    try {
      await navigator.share({ title: document.title, text: place.today ? `Titanic today: the ${nameOf(place.view).toLowerCase()} in the wreck` : `Titanic’s final hours: ${formatLate(place.t)}`, url });
      return;
    } catch (e) {
      if (e instanceof DOMException && e.name === 'AbortError') return;
    }
  }
  if (await copy(url)) notify(`Link copied: ${nameOf(place.view)}, ${place.today ? 'in the wreck today' : formatLate(place.t, true)}.`);
  else {
    showInAddress(query);
    notify('This browser doesn’t allow copying here. The link is in the address bar.');
  }
}
