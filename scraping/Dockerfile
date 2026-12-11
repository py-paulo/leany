FROM python:3.13-slim AS build

ENV PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

COPY requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt \
    && rm -rf /opt/venv/lib/python*/site-packages/pip* \
        /opt/venv/lib/python*/site-packages/setuptools* \
        /opt/venv/lib/python*/site-packages/wheel* \
        /opt/venv/lib/python*/site-packages/pkg_resources* \
        /opt/venv/bin/pip* \
    && find /opt/venv -type d -name __pycache__ -prune -exec rm -rf {} +

FROM python:3.13-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/venv/bin:$PATH" \
    URL_BASE=https://quotes.toscrape.com \
    TIMEOUT_RETRIES=3 \
    TIMEOUT_BASE_DELAY=1 \
    AUTH_RETRIES=3 \
    AUTH_INTERVAL=2 \
    REQUEST_INTERVAL=0 \
    STORAGE=sqlite \
    SQLITE_PATH=/data/quotes.db

RUN groupadd --system --gid 1001 app \
    && useradd --system --uid 1001 --gid app --home-dir /home/app --create-home --shell /usr/sbin/nologin app \
    && mkdir -p /data \
    && chown app:app /data

COPY --from=build /opt/venv /opt/venv
COPY . /opt/scraping

WORKDIR /opt/scraping
USER app

CMD ["python", "index.py"]
