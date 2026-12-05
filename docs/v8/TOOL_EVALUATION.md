# Evaluación de herramientas OSINT — Cyberpunk V8

Entregable A de §21 y tarea T04 de `.scratch/cyberpunk-v8/HANDOFF.md`. Evalúa, según §5, las siete herramientas
pedidas: Maigret, WhatsMyName, Holehe, GHunt, h8mail, PhoneInfoga e Ignorant. Las decisiones por defecto las
fija la tarea T04 y el apartado §3 del HANDOFF (D14, D15). Solo cambiarían si este documento aportara evidencia
escrita en contra: la única que ha cambiado es la de **Maigret**, que pasa de `CONDITIONAL` a **`INTEGRATE`** con la
medición real de T21 (P8); las otras seis siguen como se decidieron en T04.

## Método y convenciones

- **Fecha de consulta de todos los datos: 2026-12-04.** Fuentes primarias: repositorio oficial (API de GitHub vía
  `gh api repos/<owner>/<repo>`, `…/releases`, `…/commits`, `…/contents/<fichero>`), JSON de PyPI
  (`https://pypi.org/pypi/<paquete>/json`), ficheros `LICENSE` y documentación oficial. Cada dato cita su fuente
  como `[Sn]` (tabla de fuentes al final).
- **`NO VERIFICADO`** marca lo que no se ha comprobado con una prueba propia o con una fuente primaria. Una
  instalación correcta no demuestra que la herramienta funcione (§5.1): solo se dice «funciona» cuando hay una
  prueba registrada en «Pruebas realizadas» (P1–P8).
- Las pruebas P1–P7 se hicieron fuera del repositorio, en `/tmp/t04`, sin instalar nada en el repositorio. **Ninguna de
  ellas envió consultas a sitios de terceros**: las ejecuciones de PhoneInfoga, phonenumbers y Maigret se hicieron
  dentro de `bwrap --unshare-all`, sin red, con números de ejemplo de la propia biblioteca. La única prueba que sí
  consultó sitios de terceros es **P8 (T21)**, con el mismo venv y escribiendo en `/tmp/t21-run`, y solo con dos
  identificadores: `octocat` (cuenta pública de prueba de GitHub) y un alias sintético aleatorio de 16 caracteres
  `[a-z0-9]`, sobre conjuntos de sitios acotados, sin recursión, sin extracción de páginas, sin cookies y sin
  resolver CAPTCHA ni autenticación.
  Holehe, Ignorant, GHunt y h8mail no se ejecutaron, de forma deliberada: interactúan con flujos de autenticación,
  necesitan sesiones o claves, o devuelven datos comprometidos (§5.4–§5.8).
- Componentes que ya existen y sirven de referencia ([S40] `dependencies.json`, [S41] `inspector_g/adapters.py`,
  [S42] `inspector_g/runner.py`): Sherlock 0.16.0 (wheel fijado, Entrada `045`), SpiderFoot 4.0.0 (paquete de Kali
  `4.0-0kali5`, Entrada `014`). Aislamiento actual [S42]: bubblewrap con namespaces nuevos y **sin red**, salvo el
  proceso revisado de Sherlock y el de SpiderFoot. También: entorno mínimo, `HOME`/`TMPDIR` = directorio del job,
  sin montar casos, claves ni `$HOME`, límites de `prlimit`, y fallo cerrado si falta el sandbox.
- Presencia en el catálogo: `rg -n -i 'maigret|ghunt|h8mail|ignorant' inspector_g/data/assets` → **sin
  resultados**. Sí existen WhatsMyName `044`, Holehe `081`, PhoneInfoga `088` y Have I Been Pwned `134` en
  `inspector_g/data/assets/OSINT-indice-de-cobertura.md` (líneas 52, 89, 96 y 142) [S43].
- Licencia de Inspector-G: no hay `LICENSE` en la raíz y `pyproject.toml` no declara licencia. La compatibilidad
  se valora para ejecutar la herramienta como **proceso independiente**, con su propio entorno virtual (modelo
  actual de Sherlock), sin redistribuir su código dentro del repositorio. No es una valoración jurídica.

## Matriz (§21.A)

| Herramienta | Versión evaluada | Estado de mantenimiento | Licencia | Capacidades | Solapamiento | Valor incremental | Limitaciones | Decisión | Justificación | Pruebas realizadas |
|---|---|---|---|---|---|---|---|---|---|---|
| Maigret | 0.6.7 (release y PyPI, 2026-11-21) [S1][S2] | Activo: último commit el 2026-12-04 [S1] | MIT [S1][S2] | Busca un alias en una base de 11 071 sitios (10 335 activos), con informes CSV, JSON, HTML, PDF y otros [S3][P3] | Sherlock: 332 pares de sitios comparables de los 394 no NSFW, con la misma base de dominios [P8][P4]. 90 pares con positivo en ambos motores; 16 solo en Maigret y 30 solo en Sherlock [P8]. SpiderFoot: ninguno directo | **Medido**: 19 plataformas adicionales verificadas una a una (Twitch, Substack, Odysee, OpenSea, DigitalOcean, GOG, Codecanyon, VideoHive, Laracasts, ImageShack, LiveInternet, Otzovik, CCM, Brusheezy, Jigsawplanet, Paragraph, Picsart, Diigo y AmazfitWatchFaces) y 16 sitios del solapamiento que Sherlock no detectó [P8]. Falsos positivos: 0,3 % frente al 8,1 % de Sherlock [P8] | 57–76 sitios por conjunto quedan en `Unknown` (protección anti-bot y 429) [P8]. El 47 % de las comprobaciones son de señal débil [P3]. Exige `--no-recursion --no-extracting --no-autoupdate --db` fijados [S3]. 67 dependencias y venv de 239 MB [P3] | **INTEGRATE** | Suma cobertura demostrada y es más preciso que Sherlock, con contrato de adaptador viable (CSV con todos los estados, base fijada, sin red salvo el hijo revisado). Sherlock **no** se sustituye: T23 añade Maigret (D14) | P3 (instalación y arranque sin red), P4 (comparación de catálogos) y **P8** (comparación real: 332 pares de sitios, `octocat` y un alias sintético) |
| WhatsMyName | Dataset final `wmn-data.json`, commit `abcb19d680` del 2026-11-09; sin releases [S4][S5] | **Archivado** el 2026-11-09 y sin mantenimiento [S4][S5] | Dataset CC BY-SA 4.0 [S6] | Reglas de detección de alias en 691 sitios, sin motor propio [S5][P4] | Sherlock: 221 de sus 652 dominios. Maigret: 408. Sin cubrir por ninguno de los dos: 225 [P4]. SpiderFoot `sfp_accounts` descarga una URL antigua del dataset que hoy devuelve 404 [P5] | 225 dominios no cubiertos, con reglas congeladas que nadie actualiza [S5] | Reglas sin fecha por sitio. Precisión decreciente según su propio autor [S5]. Un tercer motor está fuera del alcance (§5.3) | **EXTERNAL** | Archivado. No se presenta como fuente actualizada. Se conserva la Entrada `044` como referencia | P4 (análisis estático del dataset), P5 |
| Holehe | PyPI 1.61 (2022-07-21; solo sdist); repositorio en `14da70f588` (2024-09-10); sin releases [S7][S8] | Inactivo desde 2024-09-10 [S7] | GPL-3.0 [S7] | Comprueba si un correo tiene cuenta en 121 servicios usando registro, inicio de sesión o recuperación de contraseña. Puede devolver correo o teléfono de recuperación parcialmente ocultos [S9] | Sin equivalente en Sherlock ni en SpiderFoot | Ninguno para el ejecutor pasivo | Interactúa con flujos de autenticación (§5.4). Límites de frecuencia. Resultados inconclusos [S9] | **EXTERNAL** + registro manual | Incompatible con la naturaleza pasiva del ejecutor (§5.4). Se mantiene la Entrada `081` con las notas de D15 | Ninguna ejecución (deliberado) |
| GHunt | PyPI 2.3.4 (2026-03-16); última release de GitHub v2.2.0 (2024-06-06); último commit `5ee893929c` del 2026-04-10 [S10][S11] | Mantenido de forma intermitente: último commit el 2026-04-10 [S10] | AGPL-3.0 [S12][S11] | Módulos `email`, `gaia`, `drive`, `geolocate` y `spiderdal` sobre APIs de Google, con exportación JSON [S13] | Sin equivalente | No evaluable sin sesión | Necesita cookies de una cuenta de Google (`ghunt login`, extensión «Companion») guardadas en `~/.malfrats/ghunt/creds.m` [S13][S14] | **EXTERNAL** (aplazado) | Las sesiones de Google son incompatibles con el aislamiento (sin `$HOME` ni credenciales en los jobs, §16) | Ninguna ejecución (deliberado) |
| h8mail | 2.5.6 (release y PyPI, 2022-06-25) [S15][S16] | Inactivo: último commit el 2022-06-25 [S15] | Licencia BSD según `LICENSE` y PyPI; GitHub no identifica la variante SPDX (`NOASSERTION`) [S17][S16] | Busca un correo en HIBP, Snusbase, Leak-Lookup, Dehashed, IntelX y otros servicios. También busca en volcados locales y amplía la búsqueda a correos relacionados (`--chase`) [S18] | SpiderFoot `sfp_haveibeenpwned` [S44]. Entrada `134` (HIBP) | Ninguno frente a la API oficial de HIBP | Mezcla metadatos con contraseñas en claro y hashes según el proveedor [S18]. Sin una clave, informa «Not Compromised» sin consultar ninguna fuente que funcione (issue #191 [S19], NO VERIFICADO) | **EXTERNAL** | No permite excluir credenciales en origen (§5.6). La API oficial de HIBP cubre los metadatos | P6 (hash del wheel y lectura estática de los endpoints) |
| PhoneInfoga | v2.11.0 (2024-02-21) [S20] | «Stable but unmaintained» [S21]. Último commit el 2026-08-25, solo de tests [S20] | GPL-3.0 [S20][S21] | Escáner local (formato, E.164, país), Numverify (clave), OVH, enlaces de búsqueda en Google y Google CSE (clave). Incluye API REST y una interfaz web [S21][S22] | SpiderFoot `sfp_phone` (biblioteca `phonenumbers`, operador) [S44]. Entrada `088` | Nada que `phonenumbers` no cubra de forma local [P1][P2] | Acepta `+34123` como válido y da el escaneo por bueno [P2]. Sin tipo de línea, operador ni zona horaria sin claves [P2][S22]. Binario de 30,6 MB [P2] | **ALTERNATIVE** → `phonenumbers` 9.0.45 (T24) | `phonenumbers` resuelve los 9 puntos de §5.7 sin red, sin servicio adicional y con mantenimiento al día [P1] | P1, P2 (las dos herramientas, sin red, con los mismos números) |
| Ignorant | PyPI 1.2 (2021-03-26); repositorio en `40b3eb734e` (2023-12-29); sin releases [S23][S24] | Inactivo desde 2023-12-29 [S23] | GPL-3.0 [S23][S25] | Comprueba si un teléfono está asociado a Amazon (login), Instagram (registro) y Snapchat [S25] | Sin equivalente | Ninguno: solo cubre 3 servicios | Usa flujos de autenticación y registro. Su README dice «Rate limit, just change your IP» [S25] | **REJECTED** para integración (referencia externa) | Cobertura mínima e incompatible con el ejecutor pasivo (§5.8). Sin ficha (D15) | Ninguna ejecución (deliberado) |

## Pruebas realizadas

Todas en `/tmp/t04` el 2026-12-04, con Python 3.14.8 del sistema o del `.venv` del proyecto, fuera del árbol del
repositorio. «Sin red» significa `bwrap --unshare-all --die-with-parent --ro-bind / / --tmpfs /tmp`, con el mismo
tipo de namespace que usa el runner.

| ID | Prueba | Resultado observado |
|---|---|---|
| P1 | Descargar `phonenumbers-9.0.45-py2.py3-none-any.whl` de PyPI, comprobar su sha256, instalarlo con `--no-index --no-deps` en un venv y ejecutar sin red un script de prueba con `example_number_for_type("ES", …)` (MOBILE, FIXED_LINE, TOLL_FREE, PREMIUM_RATE) y con `+34 123` | sha256 `2bfce602…f93b80`, igual que PyPI. Salida en la tabla de §5.7. `+34 123`: `is_possible_number=False` e `is_valid_number=False`. Exit 0 sin red. 47 MB instalado |
| P2 | `gh release download v2.11.0 -R sundowndev/phoneinfoga` (Linux x86_64 y `phoneinfoga_checksums.txt`), comprobar el sha256 y ejecutar sin red `phoneinfoga scan -n <número>` con los mismos números de P1 y con `+34123` | sha256 `6173dfc4…b12a52`, igual que el fichero de checksums. El escáner local solo da formato, E.164 y `Country: ES`. Con `+34123` responde `E164: +34123`, `Country: ES` y «1 scanner(s) succeeded». Por defecto intenta `api.ovh.com` (falla sin red) y genera unas 40 URL de búsqueda en Google por número. `--disable a,b` no desactiva varios escáneres (hay que repetir `-D`) |
| P3 | Descargar `maigret-0.6.7-py3-none-any.whl`, comprobar el sha256, `pip install --dry-run --report` con el `.venv` (Python 3.14.8) e instalarlo en un venv temporal. Sin red: `maigret --version --no-autoupdate` y `maigret --stats --no-autoupdate` | sha256 `70ab6801…897ff5`, igual que PyPI. Resolución: 68 paquetes (Maigret y 67 dependencias), todos con wheel para cp314 o `py3`. Venv de 239 MB. `--version` muestra «maigret 0.6.7 … Python 3.14.8», exit 0. `--stats` sin red: 10 335/11 071 sitios activos, el 47,02 % con comprobaciones de señal débil, 2 304 «sites with probing», 247 tras protección anti-bot y 86 etiquetados `es` |
| P4 | Comparación estática de catálogos por dominio registrable (heurística: las dos últimas etiquetas, o tres si la penúltima es un SLD corto con ccTLD; aproximada). Fuentes: `wmn-data.json` final, `sherlock_project/resources/data.json` del wheel 0.16.0 instalado y `maigret/resources/data.json` del wheel 0.6.7 | WMN 691 sitios y 652 dominios. Sherlock 413 sitios (19 NSFW) y 402 dominios. Maigret activos: 10 335 sitios y 9 543 dominios. Maigret−Sherlock: 9 197. Sherlock−Maigret: 56. Sherlock∩Maigret: 346. WMN−Sherlock: 431. WMN−Maigret: 244. WMN−(Sherlock∪Maigret): 225. Dominios `.es`: WMN 2, Sherlock 0, Maigret 38 |
| P5 | `curl -sI` a la URL del dataset que usa SpiderFoot 4.0.0 (`/usr/share/spiderfoot/modules/sfp_accounts.py:79`) y a la URL actual | `…/WhatsMyName/master/web_accounts_list.json` → **HTTP 404**. `…/main/wmn-data.json` → HTTP 200 |
| P6 | Descargar el wheel de h8mail 2.5.6, comprobar el sha256 y buscar con `grep` las URL de los proveedores en `h8mail/utils/*.py` | sha256 `86ae0bb8…6e6d3c`, igual que PyPI. Endpoints `haveibeenpwned.com/api/v3/breachedaccount/` y `pasteaccount/`, Snusbase, Leak-Lookup, Dehashed, IntelX, BreachDirectory, WeLeakInfo, Scylla y Hunter. Además consulta `api.github.com/repos/khast3x/h8mail/releases/latest`. Sin ejecución |
| P7 | Leer el dataset de WMN con `jq` | 691 sitios. 1 con `valid:false` (`7cup`). 65 con protección (Cloudflare 33, CloudFront 6, otros 17…). 23 por POST. 20 categorías, 39 sitios NSFW. sha256 del fichero `a8b8385b…436324` |
| P8 | **Comparación real** con `scripts/v8/compare_maigret.py --out /tmp/t21-run`: Maigret 0.6.7 del venv `/tmp/t04/mgv` (wheel y sha256 de P3) y Sherlock 0.16.0 de `.tools/dependencies/sherlock-81bd9eec…/bin/sherlock`. 2026-12-04, 20:20:44–20:26:20 UTC, salida a Internet desde España (AS15704, red móvil). `--timeout 20` en los dos; Maigret además `--no-autoupdate --db <data.json del wheel> --no-recursion --no-extracting --retries 0 -n 20 -C` y `--site` repetido; Sherlock `--local --csv --no-txt --print-all` y el mismo `--site`. Alias `octocat` y sintético `rbrfkqq6paq4k52x` (16 caracteres `[a-z0-9]` de `secrets`). Conjuntos: 332 pares de sitios comunes, 394 sitios no NSFW en el ranking propio de cada motor y 82 sitios solo de Maigret con etiqueta o dominio `es`; ningún sitio NSFW | Tablas de «Medición real de T21». Falsos positivos con el alias sintético: Maigret 1/342 (0,3 %) y 0/406; Sherlock 27/332 (8,1 %) y 46/394 (11,7 %). 44 candidatos adicionales descargados una vez: 18 con título de perfil. Duración: Maigret 28,8 s y Sherlock 43,8 s sobre los mismos 332 sitios. Las tablas se reproducen con `--analyze-only` desde los CSV guardados (única diferencia: la marca de tiempo del título) |

## Evaluación por herramienta (14 criterios de §5.1)

### Maigret — INTEGRATE (T21)

1. **Capacidades reales de la versión actual.** Busca uno o varios alias en una base de 11 071 sitios, de los que
   10 335 están activos [S3][P3]. La recursión y la extracción de identificadores de las páginas están activadas por
   defecto (`settings.json`: `recursive_search: true`, `info_extracting: true`) [S3]. Opciones peligrosas que
   existen: `--permute`, `--enrich`, `--with-domains`, `--parse`, `--cloudflare-bypass`, `--ai` (OpenAI) y
   `--web` [S3]. Informes: `-C` CSV con todos los estados (`Claimed`, `Available`, `Unknown`, `Illegal`, con
   `http_status` y `error_reason`; los cuatro aparecen en los CSV de P8); `-J simple|ndjson` **solo con los
   `Claimed`**; HTML, PDF, MD, XMind, grafo y
   Neo4j [S3]. Funciona contra sitios reales: en P8 encontró la cuenta `octocat` en 107 de 342 sitios en 28,8 s.
2. **Estado de mantenimiento.** Activo. Release v0.6.7 del 2026-11-21, v0.6.6 del 2026-09-18 y último commit del
   2026-12-04 [S1]. La base de sitios es del 2026-11-21 (`db_meta.json.updated_at`) [P3].
3. **Licencia y compatibilidad.** MIT en el repositorio y en PyPI [S1][S2]. Compatible con la ejecución como paquete
   revisado (D14).
4. **Existencia previa en el catálogo.** No existe (`rg` vacío) [S43].
5. **Solapamiento.** Con Sherlock 0.16.0 comparte 346 de sus 402 dominios. Solo 56 dominios de Sherlock faltan en
   Maigret [P4]. SpiderFoot no tiene un motor de alias equivalente. `sfp_accounts` depende de WMN y su URL da 404
   [P5].
6. **Cobertura adicional demostrable.** En el catálogo, 9 197 dominios activos que no están en Sherlock [P4]. Las
   estadísticas del propio motor, sin embargo, muestran que la mayor parte son instancias de motores genéricos de
   foro y wiki: Discourse 1 573 + 1 220, XenForo 877, phpBB 857, uCoz 632, GitLab 499, Gitea 459 y MediaWiki 417 +
   172 [P3]. De esa cobertura solo una parte está **demostrada**: en P8, 44 positivos de Maigret en sitios que
   Sherlock no tiene se descargaron una vez y 19 resultaron cuentas reales del alias (18 del ranking propio y 1 del
   conjunto `es`); el resto de los 9 197 dominios sigue **NO VERIFICADO** y §5.2 prohíbe suponerlo por el tamaño del
   catálogo.
7. **Utilidad desde España.** 86 sitios etiquetados `es` según `--stats` (83 activos con la etiqueta en el JSON).
   Hay 38 dominios `.es` frente a 0 en Sherlock [P3][P4]. P8 confirma que la etiqueta funciona: de los 82 sitios
   activos solo de Maigret con etiqueta o dominio `es`, uno devolvió un miembro real (`AmazfitWatchFaces`, listado de
   miembros con la fila `Octocat`) y ninguno fue falso positivo. Es 1 plataforma, no 82: el resto queda
   **NO VERIFICADO**.
8. **Dependencias externas.** 28 `Requires-Dist`: 25 obligatorias y 3 del extra `pdf` [S2]. Resolución completa con
   Python 3.14.8: 67 dependencias (68 paquetes), entre ellas `curl_cffi`, `lxml`, `pycares`, `aiohttp`, `pillow`,
   `ipython` y `flask`. Hay wheels binarios para cp314 y el venv ocupa 239 MB [P3]. `Requires-Python: >=3.10,<4.0`
   [S2].
9. **Claves, sesiones o pago.** Ninguna para la búsqueda básica. `--ai` usa `OPENAI_API_KEY` y `--cookies-jar-file`
   admite cookies: ambas quedan prohibidas en el adaptador [S3].
10. **Resultados estructurados.** Sí: CSV con todos los estados (equivalente al `--csv` que ya usa el adaptador de
    Sherlock [S41]) y NDJSON o JSON solo con coincidencias [S3].
11. **Fiabilidad y falsos positivos.** El propio motor declara un 47,02 % de comprobaciones de señal débil (36,97 %
    solo por código HTTP) [P3]. Medición propia en P8 con un alias sintético de 16 caracteres: **1/342 (0,3 %)** en
    el conjunto de sitios comunes y **0/406** en su propio ranking, frente a **27/332 (8,1 %)** y **46/394 (11,7 %)**
    de Sherlock. El único positivo de Maigret en el conjunto común fue `Ani World`; en el ranking propio, `bit.ly`
    resultó ser un enlace corto a una imagen de GitHub y las 11 variantes regionales de `OP.GG` devuelven la misma
    página de resultados de búsqueda. Al revés, 57–76 sitios por conjunto quedaron en `Unknown` por protección
    anti-bot y 429: «pocos falsos positivos» no es «pocos errores».
12. **Compatibilidad con el aislamiento.** Arranca sin red dentro de `bwrap` [P3]. Necesita red para consultar, como
    Sherlock. Riesgos a cerrar en el adaptador: a) actualización automática desde
    `raw.githubusercontent.com/soxoj/maigret/main/…/db_meta.json` (se evita con `--no-autoupdate` y `--db <ruta
    fijada>`; una ruta explícita evita la actualización según `db_updater.resolve_db_path`) [S3]; b) lee
    configuración de `/etc/maigret/settings.json`, `~/.maigret/settings.json` y `./settings.json` [S3], así que el
    adaptador debe controlar los tres (en el sandbox `HOME` y `cwd` son el job; `/etc` se monta de solo lectura);
    c) resolvedor `aiodns` por defecto (alternativa `--dns-resolver threaded`) [S3].
13. **Privacidad y terceros.** Su descripción es «Collect a dossier on a person by username» [S1]. La recursión,
    `--permute` y `--enrich` amplían identidades, lo que prohíbe §5.2. Obligatorio: `--no-recursion
    --no-extracting` y nunca `--permute`, `--enrich`, `--with-domains`, `--parse`, `--cloudflare-bypass`,
    `--use-disabled-sites`, `--ai`, `--web`, `--proxy`, `--tor-proxy`, `--i2p-proxy`, `--cookies-jar-file`,
    `--self-check --auto-disable` (reescribe la base), `--submit` ni `--input-file`.
14. **Coste de implementación y mantenimiento.** Medio. Un wheel fijado más su árbol de 67 dependencias (venv de
    239 MB, frente a los 173 MB del venv de Sherlock, ambos medidos en P8), que cada actualización del sistema de
    Python puede romper (pillow y lxml son binarios). El parser CSV es análogo al de Sherlock: las mismas columnas
    salvo `error_reason` en lugar de `response_time_s`. Sobre los mismos 332 sitios es **más rápido** que Sherlock
    (28,8 s frente a 43,8 s). Revisar la base de sitios en cada versión fijada: actualizarla supone una nueva
    versión revisada, nunca una actualización automática.

**Medición real de T21 (P8)**

Script reproducible: `scripts/v8/compare_maigret.py` (el CLI completo está en `--help`). Ejecución registrada:
2026-12-04, 20:20:44–20:26:20 UTC, salida a Internet desde España (AS15704, red móvil, comprobado con
`ipinfo.io/json`). Hay además una ejecución previa del mismo script guardada en `/tmp/t21` (alias sintético
`hbdajwrjnmr49zu6`), reanalizada con `--analyze-only`, usada solo para comprobar estabilidad.
Maigret 0.6.7 desde el wheel fijado, en un venv de `/tmp` (`--install` crea el venv, descarga el wheel, comprueba el
sha256 e instala); Sherlock 0.16.0 desde `.tools/dependencies/sherlock-…/bin/sherlock`, fuera de Inspector-G.
Condiciones iguales: `--timeout 20` en los dos motores, la misma lista de sitios pedida con `--site` repetido,
`-n 20` en Maigret (la concurrencia de Sherlock es fija internamente), ningún sitio NSFW, sin recursión, sin
extracción de páginas y sin cookies. Maigret corre con `HOME` y directorio de trabajo dentro de `/tmp/t21-run` y sin
`/etc/maigret`: no lee ninguna configuración del sistema.

Identificadores: `octocat` (cuenta pública de prueba de GitHub) y `rbrfkqq6paq4k52x`, generado con `secrets`
(16 caracteres `[a-z0-9]`), que no existe en ningún sitio.

Conjuntos: **A** = 332 pares de sitios que están en los dos catálogos con el mismo dominio registrable (misma
plataforma, no solo mismo dominio); **TOP** = los 394 sitios no NSFW del catálogo de Sherlock frente a los 394
primeros del ranking propio de Maigret; **ES** = los 82 sitios activos solo de Maigret con etiqueta `es` o dominio
`.es`.

| Conjunto | Motor | Sitios consultados | `Claimed` con `octocat` | `Unknown` | `Claimed` con el sintético | Falsos positivos | Duración |
|---|---|---|---|---|---|---|---|
| A | Sherlock | 332 | 120 | 7 | 27 | 8,1 % | 43,8 s |
| A | Maigret | 342 | 107 | 57 | 1 | 0,3 % | 28,8 s |
| TOP | Sherlock | 394 | 144 | 11 | 46 | 11,7 % | 44,1 s |
| TOP | Maigret | 406 | 132 | 76 | 0 | 0,0 % | 30,9 s |
| ES | Maigret | 82 | 1 | 4 | 0 | 0,0 % | 22,0 s |

Maigret consulta 10 y 12 sitios más de los pedidos porque añade mirrors propios de esos sitios (Dumpor, GitHubGist,
ImgInn, LibraryThing, Pixwox, Steamid…); los 332 y los 394 pedidos están todos en el CSV. «Falsos positivos» =
positivos con el alias sintético / sitios consultados: el alias no puede existir, así que cualquier positivo es un
falso positivo por construcción.

Emparejamiento en A, sitio a sitio: **90** con positivo en los dos motores, **30** solo en Sherlock, **16** solo en
Maigret y **196** en ninguno (ningún par sin fila en los dos CSV). Los 16 solo de Maigret son Academia.edu,
Code Snippet Wiki, Codepen, Cracked, Discogs, Genius (Artists), Instructables, Kaggle, LeetCode, Letterboxd,
LibraryThing, Smule, Speedrun.com, Topcoder, VSCO y freeCodeCamp; Sherlock los daba por `Available` o los dejaba
en `WAF`.

Comprobación manual: una descarga por URL (GET simple, sin cookies, sin resolver CAPTCHA ni autenticación).

| Grupo | Descargado | `profile` | `absent` | `blocked` | `unreachable` | `unclear` |
|---|---|---|---|---|---|---|
| Positivos de Maigret en sitios que Sherlock no tiene (todos) | 44 | 18 | 0 | 5 | 1 | 20 |
| Muestra de 20 positivos de Sherlock en TOP | 20 | 11 | 1 | 4 | 0 | 4 |
| Muestra de 20 positivos de Maigret ya cubiertos por Sherlock | 20 | 13 | 0 | 1 | 0 | 6 |
| Positivos de los dos motores con el alias sintético (74, 47 URL distintas) | 47 | 0 | 17 | 10 | 0 | 20 |
| Los 16 sitios de A que solo Maigret detectó (todos) | 16 | 4 | 0 | 10 | 0 | 2 |

Lectura de esos grupos:

- De los 18 con título de perfil, **17 son cuentas reales** con ese alias: Brusheezy, CCM, Codecanyon, DigitalOcean,
  GOG, ImageShack, Jigsawplanet, Laracasts, LiveInternet, Odysee, OpenSea, Otzovik, Paragraph, Picsart (cuenta de
  otra persona con ese alias), Substack, Twitch y VideoHive. La excepción es `bit.ly/octocat`: un enlace corto que
  redirige a `octocat_gradient.png` de GitHub, es decir un **falso positivo** por código HTTP.
- En el grupo `unclear` hay dos cuentas más demostrables: `Diigo` (la API devuelve `"real_name":"octocat"`,
  `user_id 38029`) y `AmazfitWatchFaces` (el listado de miembros muestra la fila `Octocat … 14 Jan 2022`, conjunto
  `ES`). En total, **19 plataformas adicionales verificadas**, una del conjunto `es`.
- 11 de los 20 `unclear` son las variantes regionales de `OP.GG`: todas devuelven la misma página («This is the search
  result for the summoner "octocat"»), un falso positivo por código HTTP contado 11 veces, no 11 plataformas.
- Ameblo, Calendly, PayPal.me, StackOverflow, TikTok, Tistory y TripAdvisor exigen JavaScript o devuelven listados de
  búsqueda: no se confirman con una descarga simple y quedan **NO VERIFICADO**; no cuentan como plataformas
  adicionales. `Tinkoff Invest` no respondió (error de red).
- De los 4 sitios de A confirmados (Cracked, Genius, Instructables y el foro de freeCodeCamp), los otros 10
  devolvieron el desafío de Cloudflare a la descarga simple aunque Maigret los marcó `Claimed` con su propio cliente
  HTTP: tampoco cuentan como verificados.
- En la muestra de Sherlock, 11 de 20 positivos se confirman y 1 es `absent` (falso positivo). Los 46 falsos positivos
  del alias sintético son casi todos páginas de error o genéricas que Sherlock acepta por código HTTP (Reddit,
  Spotify, YouTube, Wikipedia, threads…).

**Decisión: INTEGRATE**, según el paso 7 del protocolo:

i) falsos positivos de Maigret (0,3 % y 0,0 %) **por debajo** de los de Sherlock (8,1 % y 11,7 %) ✓;
ii) plataformas adicionales funcionales: **19** verificadas fuera del catálogo de Sherlock y **4** más en sitios
comunes que Sherlock no detecta ✓;
iii) el CSV distingue encontrado, no encontrado y desconocido (`Claimed` → encontrado; `Available` → no encontrado;
`Unknown` → no se pudo determinar, con `http_status` y `error_reason`; `Illegal` cuando el sitio prohíbe el alias)
✓.

El coste de mantenimiento entra en el presupuesto: base de sitios fijada dentro del wheel (`--db` + `--no-autoupdate`,
sin descargas), instalación solo con wheels (P3), 67 dependencias y un venv de 239 MB — 38 % más grande que el de
Sherlock (173 MB) — pero **más rápido** por ejecución (28,8 s frente a 43,8 s).

Sherlock **no se sustituye**: Maigret se añade como segundo motor (D14) y la agrupación de T10 une los dos.

Desviaciones del protocolo, justificadas: no se crearon las 10+10 cuentas de prueba controladas (crear cuentas en 20
plataformas queda fuera del alcance autorizado y §5.2 prohíbe usar alias de personas reales); se usaron `octocat` y
**un** alias sintético en vez de cinco, más la ejecución previa de `/tmp/t21` con otro sintético (los recuentos de
falsos positivos se repiten: 27 en A y 46 en TOP frente a 27 y 47); una repetición por conjunto en lugar de tres; sin
`--debug`, pero los CSV y el JSON de las dos ejecuciones quedan en `/tmp/t21-run` y `/tmp/t21` y se regeneran con el
script.

**Datos fijados para T22/T23** [S2], comprobados en P3:

| Campo | Valor |
|---|---|
| Versión | `0.6.7` (2026-11-21) |
| Wheel | `https://files.pythonhosted.org/packages/21/9d/99d04841c79e7312f5fabca8c1c2658be758103c304fddaf00b4774bc10b/maigret-0.6.7-py3-none-any.whl` |
| sha256 | `70ab6801f401b5de81e4b08e0d406e6762fc456e0be38597723d115e23897ff5` |
| `sha256_source` | `https://pypi.org/pypi/maigret/0.6.7/json` |
| Licencia | MIT |
| Python | `>=3.10,<4.0` |
| Dependencias | 25 obligatorias declaradas; 67 tras resolver |
| Base de sitios | `maigret/resources/data.json`, 11 071 sitios, `data_sha256` `99e70fe7167b1c884a221d41f8a1815e40ca1db7a07581b6b401fd590e5b6fa4` (`db_meta.json`) |
| Ejecutable | `maigret = maigret.maigret:run` |

**Protocolo de comparación real para T21** (§5.2; ejecutado en P8 — las desviaciones están al final de «Medición
real de T21»):

1. *Entorno.* Maigret 0.6.7 instalado desde el wheel y el sha256 de arriba, en un venv aislado. Sherlock 0.16.0 tal
   como lo instala `dependencies.json`. Misma máquina, misma red, en la misma franja horaria y alternando el orden
   de los motores. Registrar la IP de salida (país) y la hora de cada ejecución.
2. *Identificadores.* a) **Cuentas de prueba controladas**: creadas por el proyecto o por el usuario, con
   autorización escrita registrada, en N ≥ 10 plataformas presentes en ambos catálogos y en M ≥ 10 presentes solo
   en Maigret (prioridad a los dominios `.es` y a la etiqueta `es`). b) **Identificadores sintéticos**: 5 alias
   aleatorios de 16 caracteres `[a-z0-9]` generados con `secrets` y guardados en el informe, que no deben existir
   en ningún sitio. No usar `usernameClaimed` de los manifiestos ni alias de personas reales.
3. *Conjunto de sitios.* A = sitios cuyo dominio está en los dos catálogos (346 dominios, P4), mapeados nombre a
   nombre. B = sitios activos solo de Maigret con etiqueta `es` o dominio `.es`. C = las plataformas de las cuentas
   controladas. Sherlock con `--site` para cada uno de A∪C. Maigret con `--site` repetido para A∪B∪C (nunca `-a`).
4. *Invocación de Maigret.* `maigret <alias> --no-autoupdate --db <data.json fijado> --no-recursion
   --no-extracting --timeout 20 --retries 0 -n 20 --site … -C -J ndjson --folderoutput <dir> --no-color
   --no-progressbar`. Invocación de Sherlock: la del adaptador actual (`--csv`, mismo `--timeout`).
5. *Respuestas reproducibles.* Ejecutar Maigret también con `--debug` para guardar `debug.log` con las respuestas,
   y conservar los CSV de ambos motores como fixtures de replay para las pruebas de T23 (D03). Tres repeticiones
   por identificador en momentos distintos para medir la estabilidad.
6. *Métricas por motor y por conjunto.* a) Verdaderos positivos: `Claimed`/`found` en cuentas controladas.
   b) Falsos negativos: no `Claimed` en cuentas controladas. c) **Falsos positivos**: `Claimed` en alias sintéticos.
   d) `Unknown`/error por sitio. e) Duración total y por sitio. f) Formatos de salida y campos utilizables.
   g) Plataformas **adicionales funcionales**: sitios de B∪C solo de Maigret con verdadero positivo en una cuenta
   controlada y ningún falso positivo en los 5 sintéticos, estable en las 3 repeticiones.
7. *Regla de decisión propuesta (T21 puede ajustarla, justificándolo).* INTEGRATE si: i) la tasa de falsos
   positivos de Maigret sobre A no supera la de Sherlock sobre A; ii) hay al menos 5 plataformas adicionales
   funcionales relevantes desde España; iii) el CSV permite distinguir los estados encontrado, no encontrado y
   desconocido. Si no se cumple, queda **EXTERNAL**, con los números en el informe. Sherlock no se sustituye en
   ningún caso.
8. *Prohibido durante la prueba.* Todo lo enumerado en el criterio 13, y cualquier alias que no sea una cuenta
   controlada o un sintético.

**Contrato para T23 (adaptador), derivado de P8:**

| Aspecto | Valor medido |
|---|---|
| Invocación obligatoria | `maigret <alias> --no-autoupdate --db <data.json del wheel> --no-recursion --no-extracting --timeout 20 --retries 0 -n 20 -C -J ndjson --folderoutput <dir> --no-color --no-progressbar --print-not-found --print-errors --site …`. Nunca `-a`; `-C` es el CSV del parser |
| CSV (`-C`), fichero `report_<alias>.csv` | `username,name,url_main,url_user,exists,http_status,error_reason` |
| Estados de `exists` | `Claimed` (encontrado), `Available` (libre), `Unknown` (no se pudo determinar; `http_status` 403/429/5xx y `error_reason` con «Bot protection error…», «Rate limited error…», «Captcha…», «Login required…»), `Illegal` (el sitio prohíbe el alias). Los cuatro aparecen en P8; **no** hay estado equivalente a `WAF` de Sherlock |
| `-J ndjson` | Solo con los `Claimed`: insuficiente para el parser, que necesita los cuatro estados |
| Salida utilizable por el parser | `url_user` no vacío ⇒ ítem `profile` con `fact_key` por URL; `Unknown` debe quedar como resultado no concluyente, nunca como «no existe» |
| Aislamiento | `HOME` y `cwd` en el directorio del job; sin montar `/etc/maigret` (lee `/etc/maigret/settings.json`, `~/.maigret/settings.json` y `./settings.json`); sin `--cookies-jar-file`, `--proxy`, `--tor-proxy`, `--cloudflare-bypass`, `--ai`, `--parse`, `--enrich`, `--permute`, `--with-domains`, `--self-check --auto-disable` |
| Coste | 67 dependencias y venv de 239 MB; 28,8 s para 342 sitios con `-n 20`; `--version` imprime varias líneas (usar `python_health` o `ADAPTER_HEALTH`) |


### WhatsMyName — EXTERNAL (dataset archivado)

1. **Capacidades reales.** No es un motor: es un fichero JSON con reglas (`uri_check`, `e_code`, `e_string`,
   `m_code`, `m_string`, `known`) para 691 sitios. Lo leen otras herramientas [S5][P7].
2. **Mantenimiento.** **Archivado y de solo lectura** desde el 2026-11-09: «As of November 9, 2026, WhatsMyName is
   no longer maintained» [S5]. API: `archived: true` [S4]. Último commit `abcb19d680` del 2026-11-09, «Close the
   WhatsMyName project (#1112)» [S4].
3. **Licencia.** Dataset bajo CC BY-SA 4.0 (`LICENSE.md` y campo `license` del JSON) [S6][P7]. Exige atribución y
   compartir igual si se redistribuye una obra derivada. GitHub lo clasifica como `NOASSERTION` [S4].
4. **Catálogo.** Existe la Entrada `044`, que ya documenta el cierre del 2026-11-09 y las 691 reglas [S43].
5. **Solapamiento.** WMN−Sherlock: 431 dominios. WMN−Maigret: 244. WMN∩Sherlock∩Maigret: 202 [P4]. SpiderFoot 4.0.0
   lo usa en `sfp_accounts`, pero desde `master/web_accounts_list.json`, que devuelve **404** [P5]. Según el código,
   el módulo entra en `errorState` si no obtiene contenido; el comportamiento real en un escaneo es NO VERIFICADO.
6. **Cobertura adicional demostrable.** 225 dominios que no cubren ni Sherlock ni Maigret [P4]. Que alguna de sus
   reglas siga funcionando es **NO VERIFICADO**. El propio autor advierte: «the data will get less accurate over
   time. Treat results as leads to verify, not as facts» [S5].
7. **Utilidad desde España.** Mínima: solo 2 dominios `.es` exclusivos (`habbo.es`, `habtium.es`) [P4].
8. **Dependencias externas.** Ninguna; es un fichero estático. Usarlo exigiría un motor nuevo, que §5.3 excluye.
9. **Claves o pago.** No.
10. **Resultados estructurados.** El dataset sí (JSON con esquema `wmn-data-schema.json`) [S5]. Los resultados
    dependerían del motor que lo use.
11. **Fiabilidad.** Reglas congeladas y sin fecha de verificación por sitio. 65 sitios declaran protección
    anti-bot. 1 está marcado `valid:false` [P7].
12. **Aislamiento.** No aplica sin motor. Un motor necesitaría red, igual que Sherlock.
13. **Privacidad y terceros.** Las mismas consultas de alias que Sherlock; sin riesgo propio del dataset.
14. **Coste.** Alto si se integrara (un tercer motor y sus reglas sin mantenimiento). Ninguno si se mantiene como
    referencia.

**Dataset**: `https://raw.githubusercontent.com/WebBreacher/WhatsMyName/main/wmn-data.json`, sha256
`a8b8385bee4b4c79f1fcdd458749ec89ba9d8dab94230353d09020b90b436324` el 2026-12-04, 691 sitios, última actualización
el 2026-11-09 [S5][P7]. Se presenta siempre como **dataset final archivado**, nunca como fuente actualizada.

### Holehe — EXTERNAL + registro manual

1. **Capacidades.** Comprueba si un correo está registrado en servicios como Twitter, Instagram e Imgur
   recurriendo a la función de contraseña olvidada, al registro o al inicio de sesión [S9]. La tabla del README
   tiene 121 módulos: 100 por `register`, 15 por `login`, 3 por `password recovery` y 3 por `other`. El árbol tiene
   123 ficheros de módulo [S9][S8]. Que siga funcionando es **NO VERIFICADO**: no se ejecutó.
2. **Mantenimiento.** Inactivo. Último commit del 2024-09-10, última versión en PyPI 1.61 del 2022-07-21 (solo sdist,
   sin `requires_python`) y ninguna release en GitHub [S7][S8]. Hay incidencias abiertas recientes: #332 informa de
   un 100 % de falsos «rate limit» en el módulo de Facebook y #333 de un fallo sin conexión antes de leer los
   argumentos [S26] (ambas NO VERIFICADO).
3. **Licencia.** GPL-3.0 [S7][S9].
4. **Catálogo.** Existe la Entrada `081` («comprobación de registros de cuenta, fuera de la ruta pasiva») [S43].
5. **Solapamiento.** Ninguno con Sherlock (alias) ni con SpiderFoot (no hay un módulo equivalente entre los
   instalados en `/usr/share/spiderfoot/modules`).
6. **Cobertura adicional.** Tipo de dato nuevo (correo → registro), pero por un mecanismo que §5.4 excluye del
   ejecutor.
7. **Utilidad desde España.** Limitada a auditorías autorizadas de buzones propios o corporativos.
8. **Dependencias.** `termcolor`, `bs4`, `httpx`, `trio`, `tqdm`, `colorama` (`setup.py`) [S8].
9. **Claves o pago.** No. El README remite a una versión comercial en línea (osint.industries) [S9].
10. **Resultados estructurados.** Un diccionario por módulo con `rateLimit`, `exists`, `emailrecovery`,
    `phoneNumber` y `others` [S9].
11. **Fiabilidad.** Las respuestas pueden ser inconclusas cuando hay límite de frecuencia («Rate limit? Change your
    IP») [S9]. Ver también las incidencias del punto 2.
12. **Aislamiento.** Técnicamente podría ejecutarse con red, pero solo tocando flujos de autenticación de terceros:
    incompatible con el ejecutor pasivo (§5.4).
13. **Privacidad.** Alto riesgo: puede devolver **datos de recuperación parcialmente ocultos** (correo y teléfono)
    [S9], lo que §5.4 prohíbe recopilar. Que una cuenta exista no permite atribuir una identidad.
14. **Coste.** No se integra. Coste: notas de solo lectura en `advisories.py` (D15) y registro manual mediante el
    formulario rápido.

Contenido mínimo de la ficha (§5.4, para T16/T17): **finalidad** (comprobar si un correo está registrado en un
servicio); **requisitos de autorización** (solo buzones propios o con autorización escrita de su titular);
**limitaciones** (módulos sin mantenimiento desde 2024 y límites de frecuencia); **respuestas inconclusas**
(`rateLimit`, errores, módulos rotos); **registro ≠ identidad** (que un servicio acepte o rechace un correo no
atribuye la cuenta a una persona). Los resultados se registran a mano; los datos de recuperación no se transcriben.

### GHunt — EXTERNAL (aplazado)

1. **Capacidades.** Módulos `login`, `email`, `gaia`, `drive`, `geolocate` y `spiderdal`, con `--json` en `email`,
   `gaia`, `drive` y `geolocate` [S13]. Se describe como «Offensive Google framework» [S10].
2. **Mantenimiento.** Intermitente. PyPI 2.3.4 del 2026-03-16 y versión 2.3.4 en `pyproject.toml`, pero la última
   release de GitHub es v2.2.0 (2024-06-06). Último commit del 2026-04-10. Se incorporó un PR de compatibilidad con
   Python 3.14 el 2026-02-05 [S10][S11].
3. **Licencia.** AGPL-3.0 (`LICENSE.md` y PyPI). GitHub lo clasifica como `NOASSERTION` [S12][S11]. El README
   restringe el uso: «Use it only in personal, criminal investigations, pentesting, or open-source projects»
   [S13].
4. **Catálogo.** No existe (`rg` vacío) [S43]. D15: no se crea ficha.
5. **Solapamiento.** Ninguno.
6. **Cobertura adicional.** No evaluable sin sesión.
7. **Utilidad desde España.** Sin datos propios de España.
8. **Dependencias.** 17 `Requires-Dist`, entre ellas `httpx[http2]<0.28`, `pillow<11`, `protobuf<6` y
   `imagehash` [S11]. La instalación con Python 3.14 es NO VERIFICADO.
9. **Claves o sesiones.** **Sí**: `ghunt login` necesita cookies de una cuenta de Google, obtenidas con la extensión
   GHunt Companion, pegadas en base64 o introducidas a mano [S13]. Se guardan en
   `Path.home()/.malfrats/ghunt/creds.m` [S14]. `email`, `gaia`, `drive` y `geolocate` llaman a
   `auth.load_and_auth`, y `spiderdal` carga las credenciales [S14].
10. **Resultados estructurados.** JSON con `--json` [S13].
11. **Fiabilidad.** NO VERIFICADO.
12. **Aislamiento.** **Incompatible**: el runner no monta `$HOME` ni claves y prohíbe credenciales en los jobs (§16,
    HANDOFF «sin credenciales en jobs»). Introducir cookies personales de Google en el ejecutor está prohibido por
    §5.5. La única modalidad sin sesión de Google sería `spiderdal` (Digital Asset Links de un dominio), pero su
    código llama igualmente a `load_creds()` [S14]. Que funcione sin credenciales es **NO VERIFICADO**, y su valor
    para las investigaciones del proyecto es bajo, porque ya hay rutas de dominio en el catálogo. Queda
    **aplazado**.
13. **Privacidad.** Alto riesgo: perfila cuentas de Google de terceros con una sesión personal.
14. **Coste.** Alto: gestión de sesiones, roturas de las APIs internas de Google y AGPL.

### h8mail — EXTERNAL

1. **Capacidades.** Busca la exposición de un correo en HIBP v3 (filtraciones y pastes), Hunter, Snusbase,
   Leak-Lookup, Emailrep, Dehashed, IntelX, BreachDirectory y Scylla. También busca en volcados locales
   (`--local-breach`, `--gzip`, `--breachcomp`) y en consultas libres por contraseña, hash, IP o dominio (`-q`), y
   amplía la búsqueda a correos relacionados (`--chase`, `--power-chase`) [S18][P6].
2. **Mantenimiento.** Inactivo: release y commit 2.5.6 del 2022-06-25 [S15][S16]. Incidencias abiertas recientes
   sin respuesta (#191 del 2026-12-04) [S19].
3. **Licencia.** «BSD License» (texto del `LICENSE` y metadatos de PyPI). GitHub no identifica la variante SPDX [S17]
   [S16].
4. **Catálogo.** No existe (`rg` vacío) [S43]. D15: no se crea ficha. HIBP existe como Entrada `134`.
5. **Solapamiento.** SpiderFoot `sfp_haveibeenpwned` (API v3 con clave; emite `EMAILADDR_COMPROMISED` y, para pastes,
   `LEAKSITE_URL` y `LEAKSITE_CONTENT` con el **contenido** del paste) [S44]. Entrada `134` (HIBP).
6. **Cobertura adicional.** Ninguna útil dentro del alcance: lo que añade sobre HIBP son credenciales y datos
   comprometidos.
7. **Utilidad desde España.** Auditorías defensivas de buzones propios. Cubiertas por HIBP como referencia externa.
8. **Dependencias.** Solo `requests` [S16]. Comprueba actualizaciones en `api.github.com` [P6].
9. **Claves o pago.** HIBP, Snusbase, Leak-Lookup (servicio), Dehashed, IntelX, Hunter (servicio) y Emailrep
   requieren clave [S18]. Sin claves solo quedan servicios públicos limitados.
10. **Resultados estructurados.** CSV (`-o`) y JSON (`-j`) [S18].
11. **Fiabilidad.** La incidencia #191 afirma que una ejecución sin claves informa «Not Compromised» sin haber
    consultado ninguna fuente que funcione [S19]. Sería un falso negativo silencioso: NO VERIFICADO.
12. **Aislamiento.** Necesitaría red y claves dentro del job, que §16 prohíbe.
13. **Privacidad.** **Alto riesgo**: descarga contraseñas en claro, hashes y sales (Snusbase, Leak-Lookup,
    Dehashed, IntelX), y `--hide` solo oculta parcialmente [S18]. Inspector-G no debe convertirse en un gestor de
    credenciales filtradas (§5.6). No permite excluir estos datos en origen salvo limitándose a HIBP, y entonces
    no aporta nada sobre la API oficial.
14. **Coste.** Integrarlo sería barato (una dependencia), pero exigiría filtrar credenciales después de haberlas
    recibido, lo que §5.6 no admite.

**h8mail frente a la API oficial de HIBP (§5.6)** [S27][S28]:

| Necesidad | Endpoint oficial HIBP v3 | Requisito | ¿Devuelve credenciales? |
|---|---|---|---|
| Metadatos de exposición de un correo | `GET /breachedAccount/{email}` (por defecto solo `Name`; `?truncateResponse=false` da el modelo completo) | Clave de pago, desde **Core 1: 4,39 $/mes, 10 RPM**. Cabecera `hibp-api-key` y `user-agent` obligatorio | No: nombres de filtraciones |
| Búsqueda por k-anonimato (sin revelar el correo) | `GET /breachedAccount/range/{6 primeros caracteres del SHA-1}` | Solo planes **Pro** (desde 379 $/mes) o High RPM | No |
| Nombre y fecha de una filtración | `GET /breach/{name}`, `/breaches`, `/latestBreach` (`BreachDate`, `AddedDate`) | **Sin clave** | No |
| Categorías de información afectadas | `DataClasses` del modelo de filtración y `GET /dataclasses` | **Sin clave** | No: solo categorías («Passwords» como categoría, no el dato) |
| Pastes de un correo | `GET /pasteAccount/{email}` | Clave (Core, Pro o High RPM) | No: identificador y fuente del paste, no su contenido |
| Dominio propio | `GET /breachedDomain/{domain}` | Clave Core o Pro y dominio verificado | No: alias afectados por filtración |
| Stealer logs | `/stealerLogsByEmail/…` y similares | Solo **Pro** | No: dominios de sitio, pero muy sensibles |
| Contraseñas | Pwned Passwords `GET https://api.pwnedpasswords.com/range/{5 primeros caracteres del SHA-1}` | Libre | Fuera de alcance: Inspector-G no trata contraseñas |

- **Clave de prueba** `00000000000000000000000000000000` contra `*@hibp-integration-tests.com`: permite pruebas
  reproducibles sin suscripción [S27].
- **Licencia de los datos**: CC BY 4.0, con atribución visible a Have I Been Pwned [S27].
- **Conclusión.** Consumir HIBP directamente cubre los metadatos con una sola llamada HTTP tipada, sin credenciales
  y sin dependencias nuevas. h8mail no aporta nada en ese uso y en los demás introduce credenciales. Como la búsqueda
  por correo exige una clave de pago, **HIBP no puede ser obligatoria** y sigue como referencia externa (Entrada
  `134`). Una futura integración opcional, con la clave en Configuración y solo con endpoints de metadatos, queda
  fuera de este esfuerzo y no se ha planificado aquí.

### PhoneInfoga — ALTERNATIVE → `phonenumbers` (T24)

1. **Capacidades.** Tiene escáneres `local`, `numverify` (clave de apilayer), `googlesearch` (solo genera URL de
   dorks), `googlecse` (clave de Google) y `ovh`. Incluye API REST, interfaz web y plugins en Go [S21][S22]. El
   escáner local da formato, E.164 y país, sin validar el número [P2].
2. **Mantenimiento.** «This project is stable but unmaintained. Upcoming bugs won't be fixed and repository could be
   archived at any time» [S21]. Última release v2.11.0 del 2024-02-21. Último commit del 2026-08-25 («test: add
   NewFakeFRNumber») [S20].
3. **Licencia.** GPL-3.0 [S20][S21].
4. **Catálogo.** Existe la Entrada `088` [S43].
5. **Solapamiento.** SpiderFoot `sfp_phone` extrae números y su operador con `phonenumbers` (Debian 8.12.57) [S44].
   El escáner local de PhoneInfoga usa `github.com/nyaruka/phonenumbers v1.1.0`, otro port de libphonenumber [S29].
6. **Cobertura adicional.** Sobre `phonenumbers`, solo los dorks de Google y los servicios con clave. Fuera de §5.7
   (no automatizar búsquedas sobre personas).
7. **Utilidad desde España.** Los metadatos de numeración (E.164, región y tipo) son útiles. Los sustituye
   `phonenumbers` con más detalle [P1].
8. **Dependencias.** Binario Go de 30,6 MB (tar de 10,5 MB) [P2][S20].
9. **Claves o pago.** Numverify y Google CSE requieren clave [S22].
10. **Resultados estructurados.** Solo por la API REST (servidor web). El CLI `scan` imprime texto [P2][S21].
11. **Fiabilidad.** Da por válido `+34123` y declara el escaneo correcto [P2].
12. **Aislamiento.** El escáner local funciona sin red [P2]. Por defecto intenta salir a `api.ovh.com` y genera
    enlaces de Google [P2]. Un servicio web aparte va en contra de §5.7.
13. **Privacidad.** Sus escáneres de dorks y de reputación orientan a identificar al titular, lo que §5.7 prohíbe
    presentar como hecho.
14. **Coste.** Mantener un binario sin mantenimiento frente a una biblioteca Python pura, sin dependencias y
    publicada hoy.

**Comparativa de §5.7** (P1 y P2, mismos números, sin red):

| Punto | PhoneInfoga 2.11.0 (escáner `local`) | `phonenumbers` 9.0.45 |
|---|---|---|
| 1. Validación de formato | **No valida**: `+34123` → «1 scanner(s) succeeded» [P2] | `is_possible_number`/`is_valid_number`: `+34 123` → False/False. Ejemplos ES → True [P1] |
| 2. E.164 | `E164: +34612345678` [P2] | `+34612345678` [P1] |
| 3. País y región de numeración | `Country: ES` [P2] | `region_code_for_number` = `ES`. `geocoder.description_for_number(…, "es")` = «Madrid» (fijo 810…) o «España» [P1] |
| 4. Tipo de línea | No sin Numverify (clave) [P2][S22] | `MOBILE`, `FIXED_LINE`, `TOLL_FREE`, `PREMIUM_RATE` [P1] |
| 5. Operador orientativo | No sin Numverify u OVH (red) [P2][S22] | `carrier.name_for_number` = «Syma» para el 612…: operador al que **se asignó originalmente** el rango, no el actual (portabilidad) [P1][S30] |
| 6. Zona horaria | No [P2] | `('Atlantic/Canary', 'Europe/Madrid')` en móviles. `('Europe/Madrid',)` en el fijo 810 [P1] |
| 7. Sin conexión | El escáner local sí. Por defecto intenta OVH y genera dorks de Google [P2] | Sí, todo local [P1] |
| 8. Dependencias y tamaño | Binario de 30,6 MB y servidor web opcional [P2] | Wheel `py2.py3-none-any` de 2 596 396 B, 47 MB instalado y 0 dependencias [P1][S30]. Variante `phonenumberslite` (473 832 B) sin geocoder, carrier ni timezone: descartada porque los puntos 3, 5 y 6 los necesitan [S30][S31] |
| 9. Mantenimiento | «stable but unmaintained», release del 2024-02 [S21][S20] | 9.0.45 publicada el 2026-12-04, sigue a libphonenumber v9.0.45. Apache-2.0 [S30][S32] |

**Wheel elegido para T24** [S30], sha256 comprobado en P1:

| Campo | Valor |
|---|---|
| Versión | `9.0.45` (subida a PyPI el 2026-12-04T11:24:12Z) |
| Wheel | `https://files.pythonhosted.org/packages/92/f4/a5e4b654e532aeeb559f75d1a48b42c13e7aba211895b60751f30176bcdb/phonenumbers-9.0.45-py2.py3-none-any.whl` |
| sha256 | `2bfce602d4256317daedaf54749d09c37dca6013f2d35b6c640b763206f93b80` |
| `sha256_source` | `https://pypi.org/pypi/phonenumbers/9.0.45/json` |
| Licencia | Apache-2.0 (`license_expression`) |
| Python | `>=2.5` (`requires_python`); probado con 3.14 en P1 |
| Dependencias | 0 |

Lo que T24 **no debe presentar como hecho** (§5.7): titularidad, ubicación física actual, identidad del usuario,
operador actual confirmado ni línea activa. El operador es el **de asignación original** («which carrier originally
owned a phone number» [S30]). En España hay portabilidad, así que el operador actual puede ser otro. La región
corresponde a la numeración, no a la persona. Todo son **metadatos de numeración**, distintos de los hechos
observados sobre una persona.

### Ignorant — REJECTED para integración (referencia externa)

1. **Capacidades.** Comprueba si un teléfono está asociado a una cuenta en 3 servicios: Amazon (`login`), Instagram
   (`register`) y Snapchat (`other`) [S25][S24]. Que funcione es **NO VERIFICADO**: no se ejecutó.
2. **Mantenimiento.** Inactivo. PyPI 1.2 del 2021-03-26, último commit del 2023-12-29 («Update README.md») y
   ninguna release [S23][S24].
3. **Licencia.** GPL-3.0 [S23][S25].
4. **Catálogo.** No existe (`rg` vacío) [S43]. D15: no se crea ficha.
5. **Solapamiento.** Ninguno.
6. **Cobertura adicional.** 3 servicios.
7. **Utilidad desde España.** Mínima.
8. **Dependencias.** `argparse`, `bs4`, `httpx`, `termcolor`, `tqdm`, `trio` [S24].
9. **Claves o pago.** No.
10. **Resultados estructurados.** Un diccionario por módulo con `exists` y `rateLimit` [S25].
11. **Fiabilidad.** Límites de frecuencia frecuentes. El README recomienda cambiar de IP [S25].
12. **Aislamiento.** Usa flujos de autenticación y registro de terceros: incompatible con el ejecutor pasivo (§5.8).
13. **Privacidad.** Comprueba cuentas asociadas a teléfonos personales, lo que §5.8 prohíbe automatizar.
14. **Coste.** No se integra. Queda documentado aquí como referencia externa.

## Decisiones

| Herramienta | Decisión final | ¿Cambia la decisión por defecto? |
|---|---|---|
| Maigret | **INTEGRATE** | **Sí**: pasa de CONDITIONAL a INTEGRATE. P8 mide 0,3 %/0,0 % de falsos positivos frente al 8,1 %/11,7 % de Sherlock y 19 plataformas adicionales verificadas. Sherlock no se sustituye; T23 añade el segundo motor |
| WhatsMyName | EXTERNAL | No |
| Holehe | EXTERNAL + registro manual | No |
| GHunt | EXTERNAL (aplazado) | No |
| h8mail | EXTERNAL. HIBP sigue como referencia externa (Entrada `134`) | No |
| PhoneInfoga | ALTERNATIVE → `phonenumbers` 9.0.45 (T24) | No |
| Ignorant | REJECTED para integración; referencia externa | No |

Observaciones para otras tareas (no son decisiones de T04):
- **SpiderFoot 4.0.0 `sfp_accounts`** depende de una URL de WMN que ya devuelve 404 [P5]. Si el adaptador de
  SpiderFoot lo ofrece, la ficha debería indicarlo (NO VERIFICADO en un escaneo real).
- **SpiderFoot `sfp_haveibeenpwned`** emite `LEAKSITE_CONTENT` con el contenido de los pastes [S44]. Conviene
  revisarlo en T28 (§16, §5.6).
- **Sherlock** tiene una release v0.16.2 del 2026-09-08 [S33]. El proyecto fija la 0.16.0 [S40].

## Fuentes (consultadas el 2026-12-04)

| ID | URL |
|---|---|
| S1 | https://github.com/soxoj/maigret (API: `repos/soxoj/maigret`, `…/releases`, `…/releases/tags/v0.6.7`, `…/commits`) |
| S2 | https://pypi.org/pypi/maigret/json |
| S3 | Código del wheel `maigret-0.6.7-py3-none-any.whl` (`maigret/maigret.py`, `resources/settings.json`, `resources/db_meta.json`, `db_updater.py`, `settings.py`, `report.py`, `result.py`), en https://github.com/soxoj/maigret/tree/v0.6.7 |
| S4 | https://github.com/WebBreacher/WhatsMyName (API: `repos/WebBreacher/WhatsMyName`, `…/commits?path=wmn-data.json`) |
| S5 | https://github.com/WebBreacher/WhatsMyName/blob/main/README.md |
| S6 | https://github.com/WebBreacher/WhatsMyName/blob/main/LICENSE.md |
| S7 | https://github.com/megadose/holehe (API: `repos/megadose/holehe`, `…/commits`) |
| S8 | https://pypi.org/pypi/holehe/json y https://github.com/megadose/holehe/blob/master/setup.py (árbol `holehe/modules`) |
| S9 | https://github.com/megadose/holehe/blob/master/README.md |
| S10 | https://github.com/mxrch/GHunt (API: `repos/mxrch/GHunt`, `…/releases`, `…/tags`, `…/commits`) |
| S11 | https://pypi.org/pypi/ghunt/json y https://github.com/mxrch/GHunt/blob/master/pyproject.toml |
| S12 | https://github.com/mxrch/GHunt/blob/master/LICENSE.md |
| S13 | https://github.com/mxrch/GHunt/blob/master/README.md |
| S14 | https://github.com/mxrch/GHunt/blob/master/ghunt/objects/base.py, `ghunt/modules/{email,gaia,drive,geolocate,spiderdal}.py` |
| S15 | https://github.com/khast3x/h8mail (API: `repos/khast3x/h8mail`, `…/releases`, `…/commits`) |
| S16 | https://pypi.org/pypi/h8mail/json |
| S17 | https://github.com/khast3x/h8mail/blob/master/LICENSE |
| S18 | https://github.com/khast3x/h8mail/blob/master/README.md |
| S19 | https://github.com/khast3x/h8mail/issues/191 |
| S20 | https://github.com/sundowndev/phoneinfoga (API: `repos/sundowndev/phoneinfoga`, `…/releases/tags/v2.11.0`, `…/commits`) |
| S21 | https://github.com/sundowndev/phoneinfoga/blob/master/README.md |
| S22 | https://sundowndev.github.io/phoneinfoga/getting-started/scanners/ |
| S23 | https://github.com/megadose/ignorant (API: `repos/megadose/ignorant`, `…/commits`, árbol `ignorant/modules`) |
| S24 | https://pypi.org/pypi/ignorant/json |
| S25 | https://github.com/megadose/ignorant/blob/main/README.md |
| S26 | https://github.com/megadose/holehe/issues/332 y https://github.com/megadose/holehe/issues/333 |
| S27 | https://haveibeenpwned.com/API/v3 |
| S28 | https://haveibeenpwned.com/Subscription |
| S29 | https://github.com/sundowndev/phoneinfoga/blob/master/go.mod y `lib/remote/` |
| S30 | https://pypi.org/pypi/phonenumbers/9.0.45/json (incluye la descripción del proyecto) |
| S31 | https://pypi.org/pypi/phonenumberslite/json |
| S32 | https://github.com/daviddrysdale/python-phonenumbers (API: `repos/daviddrysdale/python-phonenumbers`, `…/commits`) |
| S33 | https://github.com/sherlock-project/sherlock/releases |
| S40 | `dependencies.json` (repositorio) |
| S41 | `inspector_g/adapters.py` (repositorio) |
| S42 | `inspector_g/runner.py` (docstring y `_sandboxed`, repositorio) |
| S43 | `inspector_g/data/assets/*.md` (repositorio; `rg -n -i` sobre los nombres) |
| S44 | `/usr/share/spiderfoot/modules/{sfp_accounts,sfp_phone,sfp_haveibeenpwned}.py` (paquete Kali `spiderfoot 4.0-0kali5`) |
| S45 | `scripts/v8/compare_maigret.py` (repositorio): comparación reproducible de Maigret 0.6.7 con Sherlock 0.16.0. Resultados de P8 en `/tmp/t21-run` (`summary.md`, `results.json`, CSV de los dos motores) |
