# Arquitectura · Inspector-G Lite

Monolito local FastAPI + Svelte/TypeScript. Un proceso, un investigador, solo loopback.

## Módulos (`inspector_g/lite/`)

| Módulo | Responsabilidad |
|---|---|
| `app.py` | Composición, cabeceras de seguridad, Host/Origin, CSRF por cabecera `X-Inspector-G: 1`, salud |
| `db.py` | SQLite privado (`research.sqlite3`, 0600), una transacción por operación, claves foráneas activas |
| `cases.py` | Expedientes, notas y último expediente activo |
| `inputs.py` | Validación de los 12 tipos de dato por ámbito |
| `knowledge*.py` | Catálogo y metodología JSON: revisión por huella, bloqueo, escritura temporal + fsync + reemplazo atómico; progreso en SQLite |
| `evidence*.py`, `graph.py` | Evidencias, observaciones, adjuntos con SHA-256, agrupación conservadora, grafo proyectado + correcciones persistidas |
| `execution.py`, `engines.py`, `sandbox.py`, `install_tools.py` | Ejecutor de motores con registro estático, sin shell, aislado con bwrap/prlimit sin red; historial con estados |
| `credentials.py` | Credenciales de GHunt y claves de h8mail: archivos 0600 en `credentials/`, nunca devueltas por la API ni pasadas por argv |
| `investigation.py`, `statistics.py` | Agregados de Investigar, recomendaciones por reglas simples, métricas derivadas con punto de corte |
| `reports*.py` | Informes editables con instantánea, impresión HTML, PDF guardado |
| `portability*.py` | Exportar/importar expediente ZIP y copia/restauración validada con recuperación |

## Datos

- Conocimiento versionado: `catalog/tools.json`, `catalog/methodology.json` (única fuente; ninguna copia en SQLite).
- Privado: `$INSPECTOR_G_DATA/lite/` (por defecto `~/.local/share/inspector-g/lite/`): `research.sqlite3`, `attachments/` (por ID, 0600). Las bases V8 previas no se tocan.
- Tablas: `cases`, `operation_settings`, `evidence`, `observation`, `attachment`, `evidence_event`, `evidence_validation`, `evidence_change`, `graph_element`, `graph_support`, `graph_member`, `execution`, `execution_input`, `methodology_progress`, `report`, `report_file`, `statistics_cutoff`. Sin tablas de entidades, hallazgos ni contadores.

## Seguridad

- Escucha en `127.0.0.1`; en Docker se publica solo `127.0.0.1:8765`. Host fuera de lista → 400; Origin ajeno, `Sec-Fetch-Site: cross-site` o mutación sin cabecera → 403; sin CORS.
- CSP restrictiva, `nosniff`, `no-referrer`; telemetría de FastAPI desactivada.
- Motores: solo IDs registrados; argumentos estructurados; namespaces nuevos sin red, `/usr` de solo lectura, datos privados invisibles, límites de memoria, CPU, ficheros y salida; la cancelación mata el grupo. Si la sonda de arranque falla, o en Docker, no se ejecuta ningún motor.
- Plantillas externas: destino fijo HTTPS, previsualización y consentimiento antes de abrir; ninguna petición al mostrar recomendaciones.
- Importaciones ZIP: límites de tamaño/cantidad, sin rutas relativas ni enlaces, hashes, validación completa antes de aplicar con token de vista previa.
