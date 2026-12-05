FROM node:26.14.0-bookworm-slim AS frontend
WORKDIR /build
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

FROM python:3.14.8-slim-bookworm
ARG INSPECTOR_G_UID=1000
ARG INSPECTOR_G_GID=1000
WORKDIR /app
COPY requirements.txt ./
RUN pip install --no-cache-dir --disable-pip-version-check -r requirements.txt \
    && groupadd --gid "$INSPECTOR_G_GID" inspector \
    && useradd --uid "$INSPECTOR_G_UID" --gid "$INSPECTOR_G_GID" --no-create-home inspector \
    && install -d -m 0700 -o inspector -g inspector /data
COPY inspector_g/ ./inspector_g/
COPY --from=frontend /build/dist ./frontend/dist
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 INSPECTOR_G_CONTAINER=1 INSPECTOR_G_DATA=/data
USER inspector
EXPOSE 8765
ENTRYPOINT ["python", "-m", "inspector_g.lite"]
