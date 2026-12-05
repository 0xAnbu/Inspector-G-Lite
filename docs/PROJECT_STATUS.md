# Estado del proyecto

- Repositorio local nuevo `Inspector-G-Lite` (rama `main`, commit inicial `9bb8951`, sin remoto). Cambios posteriores sin commit: requieren autorización.
- Contrato: `../Inspector-G.md`. Trazabilidad: [REQUIREMENTS.md](docs/REQUIREMENTS.md) → 45 VERIFIED, 163 IMPLEMENTED, 2 BLOCKED (R009 Docker/Windows, R061 Maltego).
- Desde el commit inicial:
  - Corregido: Firefox no podía crear expedientes (`Referrer-Policy: no-referrer` → `Origin: null` → 403). Regresión `test_firefox_can_create_a_case`.
  - Motores Holehe 1.61, GHunt 2.3.4, h8mail 2.5.6 e Ignorant 1.2 integrados; credenciales en `inspector_g/lite/credentials.py` y Configuración. Maltego como en el repositorio anterior: instalación manual y diagnóstico.
  - Diseño: cascada final del HTML V8 en `frontend/src/lite/v8.css`; Herramientas, Evidencias, Metodología, Informes y Configuración alineados con la referencia; modales con marco cortado y fondo semitransparente.
  - Verificador de migración sin Git: fuentes en `docs/knowledge-sources/` e `inspector_g/data/assets/` con SHA-256 fijo.
- Segunda ronda (sin commit): selectores propios con búsqueda (`frontend/src/lite/selects.ts`), confirmaciones en modal (`ConfirmHost.svelte`), modales semitransparentes sin velo, recomendaciones plegables, grafo con nodo central del expediente, informe por defecto al crear expediente con texto inicial y pestañas Vista/Edición, categorías = tipos de dato (catálogo migrado; nombre antiguo en notas), formulario de herramienta con básicos ampliados y categoría desplegable con casillas.
- Decisión del usuario: se elimina la casilla de autorización previa a ejecutar motores (implícita en el uso); afecta R040, R073 y AC-90.
- Decisión del usuario: «Funciona» sin verificación obligatoria (R137) y sin motivo obligatorio si falta URL; categoría «Utilidades» solo para herramientas.
- Docker/Windows: imagen Kali fijada por digest con motores y bwrap (seccomp/systempaths unconfined, documentado); catálogo sembrado en el volumen; lanzador `Inspector-G.cmd`. Verificado en Docker rootless Linux; Windows real pendiente (R009 sigue BLOCKED).
- Ampliación pedida por el usuario (fuera del contrato original, sin filas propias): WhatsMyName (lista fijada `abcb19d` + SHA-256), Filtraciones (XposedOrNot y LeakCheck, solo nombres y fechas), Búsqueda web (DuckDuckGo HTML; captcha → fallo `blocked` y 30 min sin ofrecerse, nunca se reintenta ni se elude). Workers de biblioteca estándar en `inspector_g/lite/workers/`, ejecutados en bwrap con límites ampliados para concurrencia (`CRAWLER`). Preferencias en `preferences.json` (Maigret top N, NSFW de WhatsMyName, país por defecto). El detalle de evidencia muestra el dato de partida (`data.query` de cada observación automática).
- Última prueba: `./inspector-g test -q` → 75 passed (incluidas N4 de red), svelte-check 0 errores.
- Pendiente: N4 de GHunt (necesita credenciales del usuario); aserción específica por fila para las 163 IMPLEMENTED; capturas comparativas sistemáticas a las 4 resoluciones; Docker cuando se retome.
