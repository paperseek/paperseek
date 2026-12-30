// Against the documentation dev/preview server:
// PAPERSEEK_BROWSER_BASE_URL=... playwright test --config playwright.docs.config.ts scrolling.spec.ts
import { expect, test } from '@playwright/test';

test.use({ viewport: { width: 1440, height: 900 } });

test.beforeEach(async ({ page }) => {
  // Exercise the built-in still-image fallback: software-rendered WebGL on CI
  // can monopolize the renderer, unrelated to the wheel/navigation contract.
  await page.route('**/hero-painting.html?**', route => route.abort());
});

for (const prefix of ['/', '/zh/']) {
  test(`reference verification shows the comparison with reduced motion and links to the guide (${prefix})`, async ({ page }) => {
    await page.emulateMedia({ reducedMotion: 'reduce' });
    await page.goto(prefix);
    const demo = page.locator('[aria-labelledby="feature-verification-heading"]');
    await demo.scrollIntoViewIfNeeded();
    const steps = demo.getByRole('button');
    await expect(steps).toHaveCount(3);
    await expect(demo.locator('.vd-results strong')).toContainText('3 / 3');
    await expect(demo.locator('.vd-verdict')).toHaveText(prefix === '/'
      ? ['Verified', 'Needs review', 'No match'] : ['已核实', '需人工核对', '无法匹配']);
    await expect(demo.locator('.psd-mark')).toContainText('2017');
    for (const [i, selector] of ['.vd-input', '.vd-results', '.vd-source'].entries()) {
      await steps.nth(i).click();
      await expect(steps.nth(i)).toHaveAttribute('aria-current', 'step');
      await expect(demo.locator(selector)).toHaveCSS('opacity', '1');
    }
    for (const width of [1440, 320]) {
      await page.setViewportSize({ width, height: 820 });
      await expect.poll(() => demo.locator('.psd-frame').evaluate(frame => {
        const last = frame.querySelector('.vd-row:last-child')!.getBoundingClientRect();
        const bounds = frame.getBoundingClientRect();
        return last.bottom <= bounds.bottom && last.right <= bounds.right;
      })).toBe(true);
    }
    await demo.getByRole('link').click();
    await expect(page).toHaveURL(new RegExp(prefix + 'guide/verification$'));
    await expect(page.locator('.vp-doc h1')).toContainText(prefix === '/' ? 'Reference Verification' : '文献核验');
  });

  test(`the footer links to PaperSeek and opens policies in the current language (${prefix})`, async ({ page }) => {
    await page.goto(prefix);
    const footer = page.locator('.ps-footer');
    const partner = footer.getByRole('link', { name: /Vultr/ });
    await page.keyboard.press('End');
    await expect(partner).toBeInViewport();
    await expect(partner).toHaveAttribute('href', 'https://discover.vultr.com/open-source');
    await expect(footer.getByRole('link', { name: 'GitHub', exact: true })).toHaveAttribute('href', 'https://github.com/paperseek/paperseek');
    await expect(footer.getByRole('link', { name: 'X (@paperseekapp)' })).toHaveAttribute('href', 'https://x.com/paperseekapp');
    await expect(footer.getByRole('link', { name: /Email PaperSeek|联系 PaperSeek/ })).toHaveAttribute('href', 'mailto:support@paperseek.app');
    await footer.locator(`a[href="${prefix}terms"]`).click();
    await expect(page.locator('.vp-doc h1')).toContainText(prefix === '/' ? 'Terms of Service' : '服务条款');
    await page.locator('.vp-doc').getByRole('link', { name: prefix === '/' ? 'Privacy Policy' : '隐私政策' }).click();
    await expect(page.locator('.vp-doc h1')).toContainText(prefix === '/' ? 'Privacy Policy' : '隐私政策');
    await page.setViewportSize({ width: 320, height: 720 });
    await expect(footer.locator(`a[href="${prefix}privacy"]`)).toBeVisible();
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
  });

  test(`one scroll from the setup options reveals the whole footer painting (${prefix})`, async ({ page }) => {
    await page.setViewportSize({ width: 1280, height: 640 });
    await page.goto(prefix);
    await page.waitForSelector('html.ps-snap');
    await page.evaluate(() => document.fonts.ready);
    const features = page.locator('.ps-feature');
    await expect(features).toHaveCount(5);
    const setup = features.last();
    await expect.poll(() => features.evaluateAll(items => new Set(items.map(el => el.offsetHeight)).size)).toBe(1);
    await setup.evaluate(el => el.scrollIntoView());
    await expect(setup.locator('.ps-choice-grid')).toBeInViewport({ ratio: 0.99 });
    await expect(setup.locator('.ps-resource-links')).toBeInViewport({ ratio: 0.99 });
    const painting = page.locator('.ps-footer .seascape:visible');
    await page.mouse.move(640, 480);
    await page.mouse.wheel(0, 120);
    await page.waitForTimeout(800); // Let the wheel gesture finish before reversing direction.
    await expect(painting).toBeInViewport({ ratio: 0.99 });
    await expect.poll(() => painting.evaluate(el => (el as HTMLImageElement).naturalWidth)).toBeGreaterThan(0);
    await expect(page.locator('.ps-footer .columns')).toBeInViewport({ ratio: 0.99 });
    await page.mouse.wheel(0, -120);
    await expect(setup).toBeInViewport({ ratio: 0.99 });
  });

  test(`home sections turn one page per scroll and ignore stray trackpad input (${prefix})`, async ({ page }) => {
    await page.goto(prefix);
    await expect(page.locator('.ps-home')).toBeVisible();
    await page.evaluate(() => document.fonts.ready);
    await page.mouse.move(700, 780);
    await expect.poll(() => page.evaluate(() => scrollY)).toBe(0);
    const second = await page.evaluate(() => {
      const nav = parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--vp-nav-height')) || 64;
      return Math.round(document.querySelector('.ps-feature')!.getBoundingClientRect().top + scrollY - nav);
    });

    // Resting fingers and the end of momentum send sparse 1–3 px events; they never turn a page.
    for (const delta of [1, 2, 1, 3]) {
      await page.mouse.wheel(0, delta);
      await page.waitForTimeout(400);
    }
    await page.waitForTimeout(800);
    expect(await page.evaluate(() => scrollY)).toBe(0);

    // A deliberate scroll moves exactly one section.
    await page.mouse.wheel(0, 120);
    await page.waitForTimeout(1500);
    expect(Math.abs(await page.evaluate(() => scrollY) - second)).toBeLessThanOrEqual(2);

    // The momentum tail after that move stays on the same section.
    for (const delta of [3, 2, 1]) {
      await page.mouse.wheel(0, delta);
      await page.waitForTimeout(250);
    }
    await page.waitForTimeout(1200);
    expect(Math.abs(await page.evaluate(() => scrollY) - second)).toBeLessThanOrEqual(2);

    await page.mouse.wheel(0, -120);
    await page.waitForTimeout(1500);
    expect(await page.evaluate(() => scrollY)).toBe(0);
    expect(new URL(page.url()).pathname).toBe(prefix);
  });

  test(`document scrolling and explicit outline links work after leaving home (${prefix})`, async ({ page }) => {
    await page.goto(prefix);
    await expect(page.locator('.ps-home')).toBeVisible();
    await page.locator(`.VPNavBarMenuLink[href="${prefix}get-started/"]`).click();
    await expect(page.locator('.vp-doc h1')).toBeVisible();
    await page.evaluate(() => document.fonts.ready);
    await expect.poll(() => page.evaluate(() => scrollY)).toBe(0);
    const url = page.url();
    await page.mouse.move(800, 500);
    await page.mouse.wheel(0, 120);
    await page.waitForTimeout(1200);
    const y = await page.evaluate(() => scrollY);
    expect(y).toBeGreaterThan(60);
    expect(y).toBeLessThan(180);
    expect(page.url()).toBe(url);

    const link = page.locator('.VPDocAsideOutline a.outline-link').last();
    const hash = await link.getAttribute('href');
    await link.click();
    await expect.poll(() => decodeURIComponent(new URL(page.url()).hash)).toBe(decodeURIComponent(hash!));
    const heading = page.locator(`[id="${decodeURIComponent(hash!.slice(1))}"]`);
    await expect(heading).toBeInViewport();
    const before = await page.evaluate(() => scrollY);
    await page.waitForTimeout(1200);
    expect(Math.abs(await page.evaluate(() => scrollY) - before)).toBeLessThan(3);
  });
}
