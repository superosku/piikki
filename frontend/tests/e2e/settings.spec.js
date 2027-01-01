const {
  test, expect, PASSWORD, logIn, openAs, expectPopup, menuLink, logOut
} = require('./helpers');

test('tab types can be added and deleted', async ({ page, api }) => {
  const user = await api.createUser();
  const team = await api.createTeam(user);
  await openAs(page, user, `/${team.slug}/tab`);
  await page.getByRole('link', { name: 'Settings' }).click();
  await expect(page.getByText('Choose settings')).toBeVisible();
  const link = page.getByRole('link', { name: 'Tab types' });
  await link.click();
  await expect(link).toHaveClass(/active/);

  const beer = page.locator('.tab-type-item', { hasText: 'Beer' });
  await beer.getByText('Delete').click();
  await expectPopup(page, 'Tab type deleted');
  await expect(beer).toHaveCount(0);

  await page.locator('#name').fill('Premium cider');
  await page.locator('#price').fill('3.5');
  await page.getByRole('button', { name: 'Add' }).click();
  await expectPopup(page, 'Tab type added');
  await expect(page.locator('.tab-type-item', { hasText: 'Premium cider' })).toContainText('3.50€');
});

test('persons can be added, disabled and enabled', async ({ page, api }) => {
  const user = await api.createUser();
  const team = await api.createTeam(user);
  await openAs(page, user, `/${team.slug}/settings/persons`);
  await page.locator('#name').fill('Pam Breaker');
  await page.getByRole('button', { name: 'Add' }).click();
  await expectPopup(page, 'Person added');

  const pam = page.locator('tr', { hasText: 'Pam Breaker' });
  await pam.getByText('Disable').click();
  await expectPopup(page, 'Person settings changed');
  await expect(pam.getByText('Enable')).toBeVisible();
  await menuLink(page, 'Tabs').click();
  await expect(page.locator('.person-listing')).toContainText('Tom Tester');
  await expect(page.locator('.person-listing')).not.toContainText('Pam Breaker');

  await page.goto(`/#/${team.slug}/settings/persons`);
  await pam.getByText('Enable').click();
  await expectPopup(page, 'Person settings changed');
  await expect(pam.getByText('Disable')).toBeVisible();
});

test('users can be invited and removed', async ({ page, api }) => {
  const user = await api.createUser();
  const other = await api.createUser('Pam', 'Breaker');
  const team = await api.createTeam(user);
  await openAs(page, user, `/${team.slug}/settings/users`);

  await page.locator('#email').fill('nobody@email.fi');
  await page.getByRole('button', { name: 'Invite' }).click();
  await expectPopup(page, 'User must be registered');
  await page.locator('#email').fill(other.email);
  await page.getByRole('button', { name: 'Invite' }).click();
  await expectPopup(page, 'User invited');

  page.on('dialog', dialog => dialog.accept());
  await page.locator('tr', { hasText: other.email }).getByRole('button', { name: 'Remove' }).click();
  await expectPopup(page, 'User removed');
  await page.reload();
  await expect(page.locator('tr', { hasText: user.email })).toBeVisible();
  await expect(page.locator('tr', { hasText: other.email })).toHaveCount(0);
});

test('only admins see team settings', async ({ page, api }) => {
  const admin = await api.createUser();
  const user = await api.createUser('Pam', 'Breaker');
  const team = await api.createTeam(admin);
  await api.call('POST', `/teams/${team.slug}/users/invite`, {
    token: admin.token, data: { email: user.email, is_admin: false }
  });
  await openAs(page, user, `/${team.slug}/settings`);
  await expect(page.getByRole('heading', { name: 'Change password' })).toBeVisible();
  await expect(page.locator('.settings-menu')).toHaveCount(0);
});

test('password can be changed', async ({ page, api }) => {
  const user = await api.createUser();
  const team = await api.createTeam(user);
  await openAs(page, user, `/${team.slug}/settings/personal`);
  const fields = page.locator('input[type=password]');
  await fields.nth(0).fill(PASSWORD);
  await fields.nth(1).fill('new-secret');
  await fields.nth(2).fill('different');
  await expect(page.getByText('Passwords must match')).toBeVisible();
  await fields.nth(2).fill('new-secret');
  await expect(page.getByText('Passwords must match')).toHaveCount(0);
  await page.getByRole('button', { name: 'Change' }).click();
  await expectPopup(page, 'Password changed');

  await logOut(page);
  await logIn(page, user.email, 'new-secret');
  await expect(page).toHaveURL(new RegExp(`#/${team.slug}/tab`));
});
