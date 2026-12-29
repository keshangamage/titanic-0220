import { inject } from '@vercel/analytics';
import { withoutMoment } from './state/link';

/** Set in vite.config.ts: true only in the build that Vercel makes for the public site. */
declare const __COUNT_VISITS__: boolean;

/**
 * Counts one page view each time the public site is opened, with Vercel Web
 * Analytics. It adds no more as time or the view moves on, because those never
 * change the page’s path. The moment in a link is left out of what is sent.
 */
export function countVisit(): void {
  if (!__COUNT_VISITS__) return;
  inject({ mode: 'production', beforeSend: (event) => ({ ...event, url: withoutMoment(event.url) }) });
}
