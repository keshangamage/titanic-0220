import { existsSync, statSync } from 'node:fs';
import sharp from 'sharp';
import { describe, expect, it } from 'vitest';
import { siteAddress } from '../../tools/preview-tags';

describe('the preview picture', () => {
  it('is the size sites ask for, and light', async () => {
    expect(existsSync('public/preview.jpg')).toBe(true);
    const { width, height, format } = await sharp('public/preview.jpg').metadata();
    expect([width, height, format]).toEqual([1200, 630, 'jpeg']);
    expect(statSync('public/preview.jpg').size).toBeLessThan(300_000);
  });

  it.each([
    [{}, null],
    [{ SITE_URL: 'https://a.example' }, 'https://a.example/'],
    [{ SITE_URL: 'a.example/titanic' }, 'https://a.example/titanic/'],
    [{ SITE_URL: 'https://a.example/titanic/?x=1' }, 'https://a.example/titanic/'],
    [{ VERCEL_PROJECT_PRODUCTION_URL: 'a.example' }, 'https://a.example/'],
    [{ URL: 'https://a.example' }, null],
    [{ NETLIFY: 'true', URL: 'https://a.example' }, 'https://a.example/'],
    [{ SITE_URL: 'https://mine.example', VERCEL_PROJECT_PRODUCTION_URL: 'a.example' }, 'https://mine.example/'],
  ])('takes the address from %j', (env, address) => expect(siteAddress(env as Record<string, string>)).toBe(address));

  it('stops the build on an address that is not one', () => expect(() => siteAddress({ SITE_URL: 'https://' })).toThrow('not a web address'));
});
