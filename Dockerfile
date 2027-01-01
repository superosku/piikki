FROM node:26-slim AS frontend

WORKDIR /app

COPY package.json ./
COPY package-lock.json ./

RUN npm ci

COPY vite.config.js ./
COPY frontend ./frontend

RUN npm run build

FROM python:3.14-slim AS backend

WORKDIR /app

COPY requirements.txt ./

RUN pip install --no-cache-dir -r requirements.txt

COPY --from=frontend /app/build ./build

COPY backend ./backend
COPY autoapp.py ./

CMD ["gunicorn", "-b", "0.0.0.0:8000", "autoapp:app"]

FROM backend AS test

COPY requirements-dev.txt conftest.py pytest.ini ./

RUN pip install --no-cache-dir -r requirements-dev.txt

CMD ["python", "-m", "pytest"]

# The last stage is the default one, so this is what gets deployed
FROM backend
