# Build a partir da raiz do repositório:
# docker build -f web/Dockerfile -t quotes-web .

FROM python:3.13-slim AS build

ENV PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

COPY web/requirements.txt /tmp/web-requirements.txt
COPY scraping/requirements.txt /tmp/scraping-requirements.txt
RUN pip install --no-cache-dir -r /tmp/web-requirements.txt -r /tmp/scraping-requirements.txt \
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
    API_HOST=0.0.0.0 \
    API_PORT=5000 \
    STORAGE=sqlite \
    SQLITE_PATH=/data/quotes.db \
    JOB_STRATEGY=local \
    PYTHON_PATH=/opt/venv/bin/python \
    PROJECT_ROOT=/opt/scraping \
    WEBSOCKET_HOST=127.0.0.1 \
    WEBSOCKET_PORT=8765 \
    URL_BASE=https://quotes.toscrape.com \
    TIMEOUT_RETRIES=3 \
    TIMEOUT_BASE_DELAY=1 \
    AUTH_RETRIES=3 \
    AUTH_INTERVAL=2 \
    REQUEST_INTERVAL=0

RUN groupadd --system --gid 1001 app \
    && useradd --system --uid 1001 --gid app --home-dir /home/app --create-home --shell /usr/sbin/nologin app \
    && mkdir -p /data \
    && chown app:app /data

COPY --from=build /opt/venv /opt/venv
COPY web /opt/web
COPY scraping /opt/scraping

WORKDIR /opt/web
USER app

EXPOSE 5000

CMD ["python", "index.py"]
