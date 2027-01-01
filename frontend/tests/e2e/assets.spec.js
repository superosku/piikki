const { test, expect, openAs } = require('./helpers');

test('styles, fonts and images load', async ({ page, api }) => {
  const failed = [];
  page.on('response', response => {
    if (response.status() >= 400) failed.push(response.url());
  });
  const loaded = name => page.waitForResponse(response => response.url().includes(name));
  const images = Promise.all([loaded('background'), loaded('spinner')]);
  const user = await api.createUser();
  const team = await api.createTeam(user);
  await openAs(page, user, `/${team.slug}/log`);
  await images;
  await expect(page.locator('.log-container')).toBeVisible();

  expect(await page.evaluate(async () => {
    await document.fonts.ready;
    return document.fonts.check('16px FontAwesome', '\uf0fc');
  })).toBe(true);
  await expect(page.locator('body')).toHaveCSS('background-color', 'rgb(8, 126, 139)');
  expect(failed).toEqual([]);
});
