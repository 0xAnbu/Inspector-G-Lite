@echo off
rem Inspector-G para Windows: doble clic para arrancar; "Inspector-G.cmd stop" para detener.
rem Requiere Docker Desktop (https://www.docker.com/products/docker-desktop/). Los datos quedan en un volumen Docker.
setlocal
cd /d "%~dp0"
set "URL=http://127.0.0.1:8765"

where docker >nul 2>&1 || (
  echo [Inspector-G] Falta Docker Desktop. Instalalo desde https://www.docker.com/products/docker-desktop/ y vuelve a abrir este archivo.
  start "" "https://www.docker.com/products/docker-desktop/"
  pause & exit /b 1
)

if /i "%~1"=="stop" (
  docker compose stop
  exit /b %errorlevel%
)

docker info >nul 2>&1 || (
  echo [Inspector-G] Iniciando Docker Desktop...
  if exist "%ProgramFiles%\Docker\Docker\Docker Desktop.exe" start "" "%ProgramFiles%\Docker\Docker\Docker Desktop.exe"
  for /l %%i in (1,1,90) do (
    docker info >nul 2>&1 && goto docker_ready
    timeout /t 2 /nobreak >nul
  )
  echo [Inspector-G] Docker no responde. Abre Docker Desktop manualmente y vuelve a intentarlo.
  pause & exit /b 1
)
:docker_ready

echo [Inspector-G] Arrancando (la primera vez se construye la imagen; puede tardar varios minutos)...
docker compose up -d --build || (echo [Inspector-G] No se pudo arrancar el contenedor. & pause & exit /b 1)

for /l %%i in (1,1,60) do (
  powershell -NoProfile -Command "try { Invoke-WebRequest -UseBasicParsing -TimeoutSec 2 '%URL%' | Out-Null; exit 0 } catch { exit 1 }" && goto app_ready
  timeout /t 1 /nobreak >nul
)
echo [Inspector-G] La aplicacion no responde. Revisa: docker compose logs
pause & exit /b 1

:app_ready
echo [Inspector-G] Listo en %URL%  (para detener: Inspector-G.cmd stop)
start "" "%URL%"
