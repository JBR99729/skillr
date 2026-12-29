const { test, expect, devices } = require('@playwright/test');

const viewports = [
  ['iPhone compact', devices['iPhone SE'], 375, 667],
  ['iPhone standard', devices['iPhone 13'], 390, 844],
  ['Galaxy narrow', devices['Galaxy S9+'], 320, 658],
  ['Galaxy standard', devices['Galaxy S9+'], 360, 780],
  ['8-inch tablet portrait', devices['Galaxy S9+'], 600, 960],
  ['8-inch tablet landscape', devices['Galaxy S9+'], 960, 600],
  ['10-inch tablet portrait', devices['iPad (gen 7)'], 768, 1024],
  ['10-inch tablet landscape', devices['iPad (gen 7)'], 1024, 768],
  ['wide tablet landscape', devices['Galaxy S9+'], 1280, 800]
];
for (const [name, device, width, height] of viewports) {
  test(name, async ({ browser }) => {
    const { defaultBrowserType, ...options } = device;
    const context = await browser.newContext({ ...options, viewport: { width, height } });
    try {
      const page = await context.newPage();
      // Keep the check local; no analytics or app submissions from the test suite.
      await page.route(/^https?:\/\//, route =>
        new URL(route.request().url()).hostname === '127.0.0.1' ? route.continue() : route.abort()
      );
      await page.goto('http://127.0.0.1:8176/');
      const sample = page.getByRole('link', { name: 'Try 5 sample questions' });
      const picker = page.getByRole('link', { name: 'Choose a year or topic' });
      const search = page.getByRole('searchbox', { name: 'Find practice by topic or code' });
      await expect(sample).toHaveAttribute('href', 'https://app.skillrhub.com/?try=1&skill=AC9M3M04&starter=5');
      await expect(picker).toHaveAttribute('href', 'https://app.skillrhub.com/?try=1');
      await expect(sample).toHaveAccessibleDescription(/No account needed/);
      const [sampleBox, pickerBox] = await Promise.all([sample.boundingBox(), picker.boundingBox()]);
      if (width <= 480) {
        expect(pickerBox.y).toBeGreaterThanOrEqual(sampleBox.y + sampleBox.height);
        expect(sampleBox.width).toBeCloseTo(pickerBox.width, 0);
      } else {
        expect(sampleBox.y).toBeCloseTo(pickerBox.y, 0);
        expect(pickerBox.x).toBeGreaterThanOrEqual(sampleBox.x + sampleBox.width);
      }
      expect(pickerBox.y + pickerBox.height).toBeLessThanOrEqual(height);
      for (const element of [sample, picker, search, page.getByRole('button', { name: 'Search', exact: true }), page.locator('#search-year'), page.locator('#search-subject')]) {
        expect((await element.boundingBox()).height).toBeGreaterThanOrEqual(48);
      }
      await expect(search).toHaveCSS('font-size', '16px');
      await expect(page.locator('#search-year')).toHaveCSS('font-size', '16px');
      const noOverflow = () => page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth);
      expect(await noOverflow()).toBe(true);
      const free = page.getByRole('region', { name: 'Free worksheets and digital practice' });
      await expect(free).toBeVisible();
      await expect(free.getByRole('link', { name: 'Year 3 telling time (PDF)' })).toHaveAttribute('href', '/downloads/free-resources/skillr-free-year-3-telling-time-mini-pack.pdf');
      await expect(free.getByRole('link', { name: 'Year 4 fractions (PDF)' })).toHaveAttribute('href', '/downloads/free-resources/skillr-free-year-4-fractions-mini-pack.pdf');
      await expect(free.getByRole('link', { name: 'Browse free Australian worksheets' })).toHaveAttribute('href', '/worksheets/#free-worksheets-au');
      await expect(free.getByRole('link', { name: 'Free US Common Core worksheets' })).toHaveAttribute('href', '/worksheets/#free-worksheets-us');
      await expect(free.getByRole('link', { name: 'Start free digital practice' })).toHaveAttribute('href', 'https://app.skillrhub.com/?try=1');
      await expect(free.getByRole('link', { name: 'Create a free parent account' })).toHaveAttribute('href', 'https://app.skillrhub.com/?signup=1');
      await expect(free).toContainText('20 questions a day as a guest');
      await expect(free).toContainText('TpT requires a free account to download');
      for (const link of await free.getByRole('link').all()) {
        expect((await link.boundingBox()).height).toBeGreaterThanOrEqual(44);
      }
      const cards = free.locator('.home-free-card');
      const [print, digital] = await Promise.all([cards.nth(0).boundingBox(), cards.nth(1).boundingBox()]);
      if (width <= 680) expect(digital.y).toBeGreaterThan(print.y + print.height - 1);
      else expect(digital.x).toBeGreaterThan(print.x + print.width - 1);
      const jump = page.getByRole('link', { name: 'Free printable worksheets and homeschool practice' });
      await expect(jump).toHaveAttribute('href', '#free-learning-resources');
      await jump.click();
      await expect(page).toHaveURL(/#free-learning-resources$/);
      expect(await noOverflow()).toBe(true);
      await search.fill('AC9M3M04');
      await page.getByRole('button', { name: 'Search', exact: true }).click();
      const practice = page.locator('#site-search-list a.sp-result-practice');
      await expect(practice).toHaveAttribute('href', 'https://app.skillrhub.com/?try=1&skill=AC9M3M04');
      expect((await practice.boundingBox()).height).toBeGreaterThanOrEqual(48);
      expect(await noOverflow()).toBe(true);
    } finally {
      await context.close();
    }
  });
}
