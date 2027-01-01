const base = require('@playwright/test');

const { expect } = base;
const PASSWORD = 'secret';
// Set this when the API isn't served from the same address as the frontend
const API_URL = process.env.E2E_API_URL || '';

const test = base.test.extend({
  allowedErrors: [[], { option: true }],

  // Fails the test if the page throws an error, and keeps test errors out of Sentry
  page: async ({ page, allowedErrors }, use) => {
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
    await page.route(/ravenjs\.com/, route => route.fulfill({
      contentType: 'text/javascript',
      headers: { 'Access-Control-Allow-Origin': '*' },
      body: 'window.Raven = {config: () => ({install: () => {}})};'
    }));
    await page.route(/sentry\.io/, route => route.abort());
    await use(page);
    expect(errors.filter(error => !allowedErrors.includes(error))).toEqual([]);
  },

  api: async ({ request }, use) => {
    const call = async (method, url, { token, data } = {}) => {
      const response = await request.fetch(API_URL + url, {
        method,
        data,
        headers: token ? { Authorization: `JWT ${token}` } : {}
      });
      expect(response.ok(), `${method} ${url}: ${response.status()}`).toBe(true);
      return response.json();
    };

    await use({
      call,

      async createUser(firstName = 'Tom', lastName = 'Tester') {
        const email = randomEmail();
        await call('POST', '/register', {
          data: { email, password: PASSWORD, first_name: firstName, last_name: lastName }
        });
        const { access_token: token } = await call('POST', '/auth', {
          data: { username: email, password: PASSWORD }
        });
        return { email, token };
      },

      // New teams have the tab types Beer (1€) and Cider (2€), and their
      // creator as a person
      async createTeam(user, name = 'Toms club') {
        const before = (await call('GET', '/teams', user)).map(team => team.id);
        const teams = await call('POST', '/teams', { token: user.token, data: { name } });
        const team = teams.find(team => !before.includes(team.id));
        const [person] = await call('GET', `/teams/${team.slug}/persons`, user);
        return { ...team, person };
      },

      addTabs(user, team, items) {
        return call('POST', `/teams/${team.slug}/tab-items`, {
          token: user.token,
          data: { person_id: team.person.id, tab_items: items }
        });
      }
    });
  }
});

function randomEmail() {
  return `random-${Math.random().toString(36).substring(2)}@email.fi`;
}

async function logIn(page, email, password = PASSWORD) {
  await page.goto('/');
  await page.locator('#email').fill(email);
  await page.locator('#password').fill(password);
  await page.getByRole('button', { name: 'Log in' }).click();
}

async function openAs(page, user, path) {
  await logIn(page, user.email);
  await expect(page.locator('.main-menu')).toBeVisible();
  await expect(page).toHaveURL(/#\/(choose|[^/]+\/tab)/);
  await page.goto(`/#${path}`);
}

async function expectPopup(page, text) {
  const popup = page.locator('.popup', { hasText: text });
  await expect(popup).toBeVisible();
  await popup.click();
  await expect(popup).toHaveCount(0);
}

// The icons are a part of the links' names, so getByRole can't find exact names
function menuLink(page, text) {
  return page.locator('.main-menu a', { hasText: new RegExp(`^\\s*${text}\\s*$`) });
}

async function logOut(page) {
  await page.getByRole('link', { name: 'Menu' }).click();
  await page.locator('.logout-link').click();
  await expectPopup(page, 'Logged out');
}

module.exports = { test, expect, PASSWORD, randomEmail, logIn, openAs, expectPopup, menuLink, logOut };
