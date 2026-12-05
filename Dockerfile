FROM node:26.14.0-bookworm-slim AS frontend
WORKDIR /build
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

# Kali provides the same system pieces as the native Linux install: Python, bubblewrap and prlimit for the
# engine sandbox, Perl for ExifTool and the SpiderFoot package. Pinned by digest for reproducible builds.
FROM kalilinux/kali-rolling@sha256:84f3e2652478d27ec240743a5935be6948c409e099207f407517f7891ab56321
ARG INSPECTOR_G_UID=1000
ARG INSPECTOR_G_GID=1000
RUN apt-get update \
    && apt-get install -y --no-install-recommends python3 python3-venv bubblewrap util-linux perl spiderfoot ca-certificates \
    && rm -rf /var/lib/apt/lists/* \
    && groupadd --gid "$INSPECTOR_G_GID" inspector \
    && useradd --uid "$INSPECTOR_G_UID" --gid "$INSPECTOR_G_GID" --no-create-home inspector \
    && install -d -m 0700 -o inspector -g inspector /data
WORKDIR /app
COPY requirements.txt ./
RUN python3 -m venv /opt/inspector-g \
    && /opt/inspector-g/bin/pip install --no-cache-dir --disable-pip-version-check -r requirements.txt
# Pinned engine releases, installed exactly as `./inspector-g install` does on Linux. Only the installer and its
# import are copied first, so this slow layer is rebuilt only when the pinned versions change.
COPY inspector_g/__init__.py ./inspector_g/
COPY inspector_g/lite/__init__.py inspector_g/lite/db.py inspector_g/lite/install_tools.py ./inspector_g/lite/
RUN /opt/inspector-g/bin/python -m inspector_g.lite.install_tools && chmod -R a+rX /app/.tools
COPY inspector_g/ ./inspector_g/
COPY catalog/ ./catalog/
RUN chmod -R a+rX /app/inspector_g /app/catalog
COPY --from=frontend /build/dist ./frontend/dist
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 INSPECTOR_G_CONTAINER=1 INSPECTOR_G_DATA=/data
USER inspector
EXPOSE 8765
ENTRYPOINT ["/opt/inspector-g/bin/python", "-m", "inspector_g.lite"]
