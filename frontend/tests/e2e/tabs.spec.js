import { test, expect, openAs, expectPopup, menuLink } from './helpers.js';

test('add tabs for a person', async ({ page, api }) => {
  const user = await api.createUser();
  const team = await api.createTeam(user);
  await openAs(page, user, `/${team.slug}/tab`);
  await expect(page.getByRole('heading', { name: 'Choose a person' })).toBeVisible();

  const person = page.locator('.person-listing a', { hasText: 'Tom Tester' });
  await person.click();
  await expect(page).toHaveURL(new RegExp(`#/${team.slug}/tab/${team.person.id}`));
  await expect(person).toHaveClass(/active/);
  await expect(page.locator('.add-tab h2')).toHaveText('Tom Tester');

  await page.getByRole('button', { name: 'Add' }).click();
  await expectPopup(page, 'Add items before submitting');

  const cider = page.locator('.form-item', { hasText: 'Cider' });
  await cider.getByRole('button', { name: '+' }).click();
  await cider.getByRole('button', { name: '+' }).click();
  await cider.getByRole('button', { name: '-' }).click();
  await expect(cider.locator('input')).toHaveValue('1');
  await page.locator('.form-item', { hasText: 'Beer' }).locator('input').fill('3');
  await page.locator('.other-input[type=number]').fill('0.5');
  await page.locator('.other-input[type=text]').fill('Crisps');
  await page.getByRole('button', { name: 'Add' }).click();

  await expectPopup(page, "Tab's added");
  await expect(page).toHaveURL(new RegExp(`#/${team.slug}/tab(\\?|$)`));
  await expect(person).toContainText('5.50€');
});

test('back button and links between people', async ({ page, api }) => {
  const user = await api.createUser();
  const team = await api.createTeam(user);
  await api.call('POST', `/teams/${team.slug}/persons`, {
    token: user.token, data: { name: 'Pam Breaker' }
  });
  // Opening the address directly has to work too
  await openAs(page, user, `/${team.slug}/tab/${team.person.id}`);
  await page.reload();
  await expect(page.locator('.add-tab h2')).toHaveText('Tom Tester');

  const beer = page.locator('.form-item', { hasText: 'Beer' });
  await beer.getByRole('button', { name: '+' }).click();
  await expect(beer.locator('input')).toHaveValue('1');
  await page.locator('.person-listing a', { hasText: 'Pam Breaker' }).click();
  await expect(page.locator('.add-tab h2')).toHaveText('Pam Breaker');
  await expect(beer.locator('input')).toHaveValue('0');

  await page.goBack();
  await expect(page.locator('.add-tab h2')).toHaveText('Tom Tester');
  await page.setViewportSize({ width: 400, height: 800 });
  await page.locator('.back-button').click();
  await expect(page).toHaveURL(new RegExp(`#/${team.slug}/tab(\\?|$)`));
});

test('log can be searched, paged and deleted from', async ({ page, api }) => {
  const user = await api.createUser();
  const team = await api.createTeam(user);
  await api.addTabs(user, team, [{ name: 'Crisps', price: 1.5, amount: 2 }]);
  await api.addTabs(
    user, team, Array.from({ length: 54 }, () => ({ name: 'Beer', price: 1, amount: 1 }))
  );
  await openAs(page, user, `/${team.slug}/tab`);
  await menuLink(page, 'Log').click();

  const items = page.locator('.tab-item');
  await expect(page.locator('.log-count')).toHaveText('55 items.');
  await expect(items).toHaveCount(50);
  await page.getByRole('button', { name: 'More...' }).click();
  await expect(items).toHaveCount(55);

  await page.locator('.log-container input').fill('crisps');
  await expect(items).toHaveCount(1);
  await expect(page.locator('.log-count')).toHaveText('1 items.');
  await expect(items).toContainText('Tom Tester');
  await expect(items.locator('.price-info')).toHaveText('3.00€ (1.50€ x 2)');
  await expect(items.locator('.time-thing')).toHaveText(/^\d\d\.\d\d\.\d\d\d\d:\d\d$/);

  await items.getByRole('button', { name: 'Delete' }).click();
  await expectPopup(page, 'Tab item deleted');
  await expect(page.locator('.log-count')).toHaveText('54 items.');
});

test.describe('in Finland', () => {
  test.use({ timezoneId: 'Europe/Helsinki' });

  for (const [season, addedAt, shown] of [
    ['summer', '2026-07-01T21:30:00.123456+00:00', '02.07.2600:30'],
    ['winter', '2026-12-31T22:05:00+00:00', '01.01.2700:05']
  ]) {
    test(`log shows local time in ${season}`, async ({ page, api }) => {
      const user = await api.createUser();
      const team = await api.createTeam(user);
      await api.addTabs(user, team, [{ name: 'Beer', price: 1, amount: 1 }]);
      await page.route(/\/tab-items\?/, async route => {
        const response = await route.fetch();
        const json = await response.json();
        json.data.forEach(item => { item.added_at = addedAt; });
        await route.fulfill({ response, json });
      });
      await openAs(page, user, `/${team.slug}/tab`);
      await menuLink(page, 'Log').click();

      await expect(page.locator('.tab-item .time-thing')).toHaveText(shown);
    });
  }
});

test('switching between teams', async ({ page, api }) => {
  const user = await api.createUser();
  const first = await api.createTeam(user, 'First club');
  const second = await api.createTeam(user, 'Second club');
  await openAs(page, user, `/${first.slug}/tab`);
  await expect(page.locator('h1')).toHaveText('First club');

  await page.getByRole('link', { name: 'Menu' }).click();
  await page.getByRole('link', { name: 'Teams' }).click();
  await expect(page).toHaveURL(/#\/choose/);
  await page.locator('.team-item a', { hasText: 'Second club' }).click();
  await expect(page).toHaveURL(new RegExp(`#/${second.slug}/tab`));
  await expect(page.locator('h1')).toHaveText('Second club');

  await page.goto(`/#/${first.slug}/tab`);
  await expect(page.locator('h1')).toHaveText('First club');
});

test('unknown team shows a warning', async ({ page, api }) => {
  const user = await api.createUser();
  await openAs(page, user, '/no-such-team/tab');
  await expectPopup(page, 'Unknown url');
  await expect(page).toHaveURL(/#\/choose/);
});
