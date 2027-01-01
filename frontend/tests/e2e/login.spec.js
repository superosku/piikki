import {
  test, expect, PASSWORD, randomEmail, logIn, openAs, expectPopup, logOut
} from './helpers.js';

test('register, log in, create a team and open it', async ({ page }) => {
  const email = randomEmail();
  await page.goto('/');
  await page.getByRole('link', { name: 'register' }).click();
  await expect(page).toHaveURL(/#\/register/);
  await page.locator('#email').fill(email);
  await page.locator('#password').fill(PASSWORD);
  await page.locator('#first-name').fill('Tom');
  await page.locator('#last-name').fill('Tester');
  await page.getByRole('button', { name: 'Register' }).click();
  await expectPopup(page, 'Registered succesfully');

  await expect(page).toHaveURL(/#\/login/);
  await page.locator('#email').fill(email);
  await page.locator('#password').fill(PASSWORD);
  await page.getByRole('button', { name: 'Log in' }).click();

  await expect(page).toHaveURL(/#\/choose/);
  await expect(page.locator('.choose-team')).toContainText('You are not part of any team');
  await page.getByRole('link', { name: 'Create new team' }).click();
  await expect(page).toHaveURL(/#\/create-team/);
  await page.getByRole('link', { name: 'back' }).click();
  await expect(page).toHaveURL(/#\/choose/);
  await page.getByRole('link', { name: 'Create new team' }).click();
  await page.locator('#team-name').fill('Toms club');
  await page.getByRole('button', { name: 'Create' }).click();
  await expectPopup(page, 'Team created');

  await page.locator('.team-item a', { hasText: 'Toms club' }).click();
  await expect(page).toHaveURL(/#\/toms-club-[a-z]{3}\/tab/);
  await expect(page.locator('h1')).toHaveText('Toms club');
  await expect(page.locator('.person-listing')).toContainText('Tom Tester');
});

test('registering shows validation errors', async ({ page, api }) => {
  const user = await api.createUser();
  await page.goto('/#/register');
  await page.locator('#email').fill(user.email);
  await page.locator('#password').fill(PASSWORD);
  await page.locator('#first-name').fill('Tom');
  await page.locator('#last-name').fill('Tester');
  await page.getByRole('button', { name: 'Register' }).click();
  await expectPopup(page, 'Email already in use');
});

test('wrong password is rejected', async ({ page, api }) => {
  const user = await api.createUser();
  await logIn(page, user.email, 'wrong-password');
  await expectPopup(page, 'Invalid credentials');
  await expect(page.getByRole('button', { name: 'Log in' })).toBeVisible();
});

test('logged in user skips the login and register pages', async ({ page, api }) => {
  const user = await api.createUser();
  await openAs(page, user, '/login');
  await expect(page).toHaveURL(/#\/choose/);
  await page.goto('/#/register');
  await expect(page).toHaveURL(/#\/choose/);
  await page.reload();
  await expect(page.locator('.choose-team')).toBeVisible();
});

test('user with one team goes straight to it', async ({ page, api }) => {
  const user = await api.createUser();
  const team = await api.createTeam(user);
  await logIn(page, user.email);
  await expect(page).toHaveURL(new RegExp(`#/${team.slug}/tab`));
  await expect(page.locator('.person-listing')).toContainText('Tom Tester');
});

test('pages need a login', async ({ page, api }) => {
  const user = await api.createUser();
  await openAs(page, user, '/choose');
  await logOut(page);
  await expect(page).toHaveURL(/#\/login/);
  await page.goto('/#/choose');
  await expect(page.locator('.login-container')).toBeVisible();
  await expect(page).toHaveURL(/#\/login/);
  await expectPopup(page, 'Logged out');
  await page.reload();
  await expect(page.locator('.login-container')).toBeVisible();
});

test('addresses saved from older versions work', async ({ page, api }) => {
  const user = await api.createUser();
  const team = await api.createTeam(user);
  await openAs(page, user, `/${team.slug}/tab/${team.person.id}?_k=abc123`);
  await expect(page.locator('.add-tab h2')).toHaveText('Tom Tester');
});

test('unknown address leads to the front page', async ({ page }) => {
  await page.goto('/#/no/such/page');
  await expect(page.locator('.login-container')).toBeVisible();
});

test('invalid saved login leads to the login page', async ({ page }) => {
  await page.addInitScript(() => localStorage.setItem('access_token', 'broken'));
  await page.goto('/');
  await expect(page).toHaveURL(/#\/login/);
  await expect(page.locator('.login-container')).toBeVisible();
});
