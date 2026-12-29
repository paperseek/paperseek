import { expect, test } from '@playwright/test';
import { readFileSync, readdirSync, statSync } from 'node:fs';
import { join, resolve } from 'node:path';

const root = resolve(import.meta.dirname, '../../..');
const dist = resolve(root, process.env.DOCS_OUT_DIR || 'docs/.vitepress/dist');
const origin = 'https://docs.paperseek.app';

test('the built site and README links go directly to published pages, sections and assets', async ({ page }) => {
  const files = readdirSync(dist, { recursive: true }).filter(name => statSync(join(dist, name)).isFile()).map(name => '/' + name.replaceAll('\\', '/'));
  const html = files.filter(name => name.endsWith('.html') && !['/404.html', '/hero-painting.html'].includes(name));
  const pages = await page.evaluate(entries => entries.map(([file, body]) => {
    const doc = new DOMParser().parseFromString(body, 'text/html');
    const prose = doc.querySelector('main')?.cloneNode(true) as Element | undefined;
    prose?.querySelectorAll('pre, code, script, style, textarea').forEach(el => el.remove());
    return {
      unrenderedBold: prose?.textContent?.match(/.{0,24}\*\*.{0,32}/u)?.[0],
      path: file.replace(/(?:\/index)?\.html$/, match => match === '.html' ? '' : '/'),
      ids: [...doc.querySelectorAll('[id]')].map(element => element.id),
      links: [...doc.querySelectorAll('a[href], img[src], video[poster], source[src]')].map(element =>
        element.getAttribute('href') || element.getAttribute('src') || element.getAttribute('poster') || ''),
      moved: Boolean(doc.querySelector('meta[name="robots"][content="noindex"]')),
      canonical: doc.querySelector('link[rel="canonical"]')?.getAttribute('href'),
    };
  }), html.map(file => [file, readFileSync(join(dist, file), 'utf8')]));

  const destinations = new Map(pages.filter(item => !item.moved).map(item => [item.path, new Set(item.ids)]));
  const sitemap = readFileSync(join(dist, 'sitemap.xml'), 'utf8');
  const failures = new Set<string>();
  function check(from: string, link: string) {
    const url = new URL(link, origin + from);
    if (url.origin !== origin) return;
    const path = decodeURIComponent(url.pathname);
    const ids = destinations.get(path);
    if (ids ? url.hash && !ids.has(decodeURIComponent(url.hash.slice(1))) : !assets.has(path)) {
      failures.add(from + ' -> ' + link);
    }
  }
  const assets = new Set(files.filter(name => !html.includes(name)));
  expect(destinations.has('/')).toBe(true);
  for (const item of pages) {
    if (item.unrenderedBold) failures.add(item.path + ' — ' + item.unrenderedBold);
    if (item.moved) {
      expect(item.links).toHaveLength(1);
      expect(sitemap).not.toContain('<loc>' + origin + item.path + '</loc>');
    }
    expect(item.canonical).toBe(origin + (item.moved ? item.links[0] : item.path));
    for (const link of item.links) check(item.path, link);
  }
  for (const source of ['README.md', 'README.zh-CN.md', 'CONTRIBUTING.md', 'backend/README.md', 'integrations/mcp/README.md']) {
    const body = readFileSync(join(root, source), 'utf8');
    for (const [url] of body.matchAll(/https:\/\/docs\.paperseek\.app\/[^\s)"'<>‘’\x60]*/g)) check('/' + source, url);
  }
  expect([...failures]).toEqual([]);
});

for (const [oldPath, currentPath] of [
  ['/guide/quick-start', '/get-started/local'],
  ['/zh/integrations/api.html', '/zh/developers/api'],
  ['/deployment', '/self-hosting/'],
]) {
  test('published link ' + oldPath + ' keeps its query and fragment', async ({ page }) => {
    const suffix = '?from=bookmark#details';
    await page.goto(oldPath + suffix, { waitUntil: 'commit' });
    await expect(page).toHaveURL(currentPath + suffix);
    await expect(page.locator('main h1')).toBeVisible();
  });
}
