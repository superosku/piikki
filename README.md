
# About

TODO: Write this

This is a tool for managing tab's

You can try it out at: https://piikki-staging.herokuapp.com/

# How to run locally

## Install everything

Clone this repository

Install postgres https://postgresapp.com/

Create database

```
createdb piikki
```

Create python virtualenv (Python 3.14)

```
python3.14 -m venv .venv
```

Put these to `.env` file

```
source .venv/bin/activate
export FLASK_DEBUG=1
export FLASK_APP='autoapp.py'
export SECRET_KEY='super-secret'
export DATABASE_URL='postgresql://localhost:5432/piikki'
export API_URL='http://127.0.0.1:5000'
```

Install python packages

```
pip install -r requirements.txt -r requirements-dev.txt

```

Install node packages

```
npm install
```

Initialize the database

```
flask initdb
```

## Starting server

Start backend server

```
flask threaded
```

Start the Vite dev server, which reloads changes automatically. It needs
Node 24 or newer. In production `npm run build` builds the frontend to `build`
and Flask serves it.

```
npm run dev
```

You can now go to http://localhost:8080/ with your browser

## Updating python packages

Edit `requirements.in` or `requirements-dev.in` and lock the versions with
[uv](https://docs.astral.sh/uv/). Add `--upgrade` to update everything.

```
uv pip compile --python-version 3.14 --universal requirements.in -o requirements.txt
uv pip compile --python-version 3.14 --universal requirements-dev.in -o requirements-dev.txt
```

# Combining old entries

`flask compact-old-entries` replaces each person's over 2 years old entries
with a single "Older entries" entry, which doesn't tell what was added, when or
by whom. Balances stay the same. The limit is rounded back to the start of a
month.

By default it only shows what would be combined. Saving the changes can't be
undone, so take a backup first:

```
flask compact-old-entries
flask compact-old-entries --apply
```

Databases created before this feature need this change once. Deploy the new
code before using `--apply`, because older versions can't show these entries:

```
ALTER TABLE tab_item ALTER COLUMN adder_id DROP NOT NULL;
```

# How to run automated tests

## Python unit tests

Create test database

```
createdb piikki_test
```

Run unit tests

```
py.test
```

## End to end (e2e) tests

Install a browser for the tests once

```
npx playwright install chromium
```

Make sure the Flask server and the Vite dev server are running and run the tests.
They create new users and teams in the local database.

```
E2E_API_URL=http://127.0.0.1:5000 npm run test:e2e
```

If Flask serves the built frontend, set its address instead:

```
E2E_BASE_URL=http://127.0.0.1:5000 npm run test:e2e
```

