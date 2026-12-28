import type { Plugin } from 'vite';

const PICTURE = 'preview.jpg';
const ALT = 'Titanic at night, her bow already under water, with her lights still burning and reflected in a calm sea.';

/**
 * Where the site will live, ending in a slash. SITE_URL says so; Vercel, Netlify
 * and Cloudflare Pages say so themselves. Null where nobody does.
 */
export function siteAddress(env: Record<string, string | undefined>): string | null {
  const said = env.SITE_URL || env.VERCEL_PROJECT_PRODUCTION_URL || (env.NETLIFY && env.URL) || env.CF_PAGES_URL;
  if (!said) return null;
  const text = said.trim();
  const full = /^https?:\/\//i.test(text) ? text : `https://${text}`;
  if (!URL.canParse(full)) throw new Error(`SITE_URL is not a web address: ${said}`);
  const url = new URL(full);
  return url.origin + url.pathname.replace(/\/*$/, '/');
}

/**
 * The picture that messages and social sites show beside a link. Most of them
 * only accept it with its full address, which is not known until the site has one.
 */
export function previewTags(): Plugin {
  let site: string | null = null;
  return {
    name: 'preview-tags',
    configResolved(config) {
      site = siteAddress(process.env);
      if (config.command === 'build' && !site)
        config.logger.warn('No site address given, so most sites will not show the preview picture. Build with SITE_URL=https://your.address once it is known.');
    },
    transformIndexHtml: () =>
      Object.entries({ 'og:image': (site ?? './') + PICTURE, 'og:image:type': 'image/jpeg', 'og:image:width': '1200', 'og:image:height': '630', 'og:image:alt': ALT })
        .map(([property, content]) => ({ tag: 'meta', attrs: { property, content }, injectTo: 'head' as const })),
  };
}
