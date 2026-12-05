# Pruebas

```sh
./inspector-g test -q          # instala, svelte-check, build y pytest tests/lite
.venv/bin/python -m pytest -q tests/lite -k "not browser"   # solo API
.venv/bin/python scripts/lite/knowledge_migration.py --verify
```

Última ejecución completa: `./inspector-g test -q` → 66 aprobadas, svelte-check 0 errores.

| Archivo | Cubre |
|---|---|
| `test_platform.py` | Persistencia, base anterior intacta, permisos, Host/Origin/CSRF/CORS |
| `test_inputs.py` | 12 tipos × ámbito, positivos y negativos |
| `test_engines.py` | Motores reales N3 (ExifTool, Phonenumbers, PhoneInfoga), positivo/negativo, idempotencia, procedencia; sandbox sin archivos privados ni red, cancelación de descendientes |
| `test_knowledge*.py` | JSON atómico, conflictos de revisión, JSON inválido, importación con vista previa, metodología y progreso |
| `test_evidence*.py`, `test_graph.py` | Alta rápida, estados, agrupación, adjuntos, grafo y soporte |
| `test_reports*.py` | Selección, omisiones, instantáneas, impresión, PDF, estadísticas y corte |
| `test_portability.py` | Exportar/importar, copia con remapeo, archivos maliciosos, backup/restore con fallo inducido |
| `test_investigation.py` | Agregados y recomendaciones |
| `test_workspace_browser.py` | Seis vistas, modal, contexto, sin desbordamiento a 4 resoluciones, sin tráfico externo |

Niveles de motor: N1 parser, N2 adaptador controlado, N3 motor real local, N4 servicio externo autorizado. Solo hay N3 para los tres motores locales; N4 no aplica a ellos. Docker Linux y Docker Desktop/WSL2 **no probados** (sin acceso al daemon ni Windows).
