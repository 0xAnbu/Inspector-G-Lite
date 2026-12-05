# Estado del proyecto

- Base `1a172dba128d2f8ee06391cbb466567607bb6f41`, rama local `refactor/inspector-g-lite`. Sin commits ni push (no autorizados).
- Contrato: `../Inspector-G-Prompt-Maestro-Definitivo.md`. Trazabilidad: [REQUIREMENTS.md](REQUIREMENTS.md) → 41 VERIFIED, 163 IMPLEMENTED, 6 BLOCKED.
- Código activo: `inspector_g/lite/`, `frontend/src/lite/`, `catalog/{tools,methodology}.json`, `tests/lite/`. Código V8 retirado del árbol (Git conserva historia). Ver [ARCHITECTURE.md](ARCHITECTURE.md) y [TESTING.md](TESTING.md).
- Última prueba: `./inspector-g test -q` → svelte-check 0 errores, build OK, **67 passed** (incluye N4 real de Sherlock/Maigret con el usuario de prueba oficial `blue` y SpiderFoot `sfp_dnsresolve` sobre `example.com`).
- Motores reales: Sherlock 0.16.0, Maigret 0.6.7, SpiderFoot 4.0.0 (paquete del sistema), ExifTool 13.64, Phonenumbers 9.0.45, PhoneInfoga 2.11.0. Red solo para los tres primeros y solo durante la ejecución autorizada.
- Revisión independiente (agente `RevisionLite`): sin críticos; corregidos agrupación entre motores (AC-10), impacto previo en restauración/importación con modal propio, etiquetas en español y TIFF por cabecera.
- Bloqueos: R009/AC-50/55/82 (sin acceso al daemon Docker ni Windows; motores deshabilitados en contenedor). R056–R058, R060, R061: sin interfaz o licencia legítima (ver [docs/G0.md](docs/G0.md)).
- Pendiente: aserciones específicas por fila para las 163 IMPLEMENTED y comparación visual sistemática con las capturas de referencia (`/tmp/ig-lite-visual/reference`).
