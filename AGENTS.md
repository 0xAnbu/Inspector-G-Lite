# AGENTS.md · Inspector-G Lite

- Contrato: R001–R210 y AC-01–AC-95 (documentos de especificación fuera del repositorio). Estado en [PROJECT_STATUS.md](PROJECT_STATUS.md); evidencia por requisito en [REQUIREMENTS.md](REQUIREMENTS.md).
- Código activo: `inspector_g/lite/`, `frontend/src/lite/`, `catalog/{tools,methodology}.json`, `tests/lite/`. Referencia visual: `docs/v8/reference/Inspector-G-Cyberpunk-V8.html`.
- Verifica con `./inspector-g test -q` (svelte-check, build y pytest). Un requisito solo pasa a VERIFIED con prueba citada.
- Conserva datos privados fuera del repositorio, procedencia y controles de seguridad (Host/Origin, cabecera `X-Inspector-G`, sandbox). Ningún motor se ejecuta sin aislamiento comprobado.
- Interfaz siempre en español. Vocabulario en [GLOSSARY.md](GLOSSARY.md) (la nota de precedencia Lite manda).
- Commits y publicación solo con autorización expresa.
