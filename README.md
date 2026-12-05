# Inspector-G Lite

Aplicación local, en español, para organizar una investigación, conservar evidencias y redactar informes. Solo escucha en loopback. No requiere cuenta, nube ni base de datos remota.

![](docs/img/Screenshot%20from%202026-12-05%2016-22-26.png)

## Linux

Python 3.12+ con `venv`, `curl` y acceso a los repositorios de dependencias para la primera instalación. En Linux nativo, los motores requieren `bubblewrap`, `prlimit`, namespaces de usuario y Perl para ExifTool. Si el aislamiento no pasa la sonda de arranque, la investigación manual sigue disponible y los motores se deshabilitan.

```sh
./inspector-g install
./inspector-g
./inspector-g diagnose
```

Abre <http://127.0.0.1:8765>. Hay seis vistas: Investigar, Evidencias (incluye el grafo), Informes, Herramientas, Metodología y Configuración. El selector de expediente y ámbito está en la cabecera; el ámbito no crea un expediente independiente.

Motores internos: Sherlock (todos sus sitios), Maigret (los N más populares, 500 por defecto), WhatsMyName, SpiderFoot (paquete del sistema, solo `sfp_dnsresolve`), ExifTool, Phonenumbers, PhoneInfoga (analizador local), Holehe, GHunt, h8mail (con la clave pública de Leak-Lookup incluida), Filtraciones (XposedOrNot y LeakCheck, sin claves), Ignorant y Búsqueda web (DuckDuckGo; si el buscador pide captcha se detiene 30 minutos y nunca reintenta). Se ejecutan aislados (bwrap/prlimit); los que consultan servicios públicos tienen red solo durante su ejecución. Si escribes plataformas en el contexto de un alias, Sherlock y Maigret revisan solo esas. GHunt necesita tu sesión de Google y h8mail admite claves de API opcionales: se configuran en **Configuración → Herramientas locales**, con instrucciones para obtener cada clave, y se guardan con permisos 0600 en la carpeta privada. Allí también están las preferencias: sitios de Maigret, sitios para adultos en WhatsMyName y país por defecto de los teléfonos. Maltego se instala manualmente desde el proveedor; Inspector-G no ejecuta sus transforms comerciales.

El instalador usa un entorno virtual y una versión comprobada de Node.js, sin instalar paquetes globales. `./inspector-g repair [exiftool|phoneinfoga]` reinstala dependencias fijadas desde el host; reinicia el servicio o vuelve a comprobar versiones en Herramientas locales. Los motores no verificados no se ejecutan. Consulta [G0](docs/G0.md) para fuentes y limitaciones.

## Windows (Docker Desktop)

1. Instala [Docker Desktop](https://www.docker.com/products/docker-desktop/) con el motor WSL2 (opción por defecto).
2. Descarga o clona el repositorio y haz doble clic en `Inspector-G.cmd`.

El lanzador inicia Docker Desktop si hace falta, construye la imagen la primera vez (varios minutos; incluye los motores fijados) y abre <http://127.0.0.1:8765>. Para detenerlo: `Inspector-G.cmd stop`. Las siguientes veces arranca en segundos.

## Docker Compose (Linux)

```sh
docker compose up --build
```

Los datos y el catálogo editable viven en el volumen `research` (el catálogo de la imagen solo lo inicializa la primera vez). No uses `down -v`: elimina el volumen. El puerto se publica solo en loopback; el servicio no monta el socket Docker ni carpetas del anfitrión.

Cada motor se ejecuta dentro de bubblewrap, igual que en Linux nativo. Para ello el contenedor usa `seccomp=unconfined` y `systempaths=unconfined` (necesarios para crear espacios de nombres y montar `/proc`); conserva usuario sin privilegios, raíz de solo lectura, sin capabilities y `no-new-privileges`. Si el aislamiento no se verifica al arrancar, todos los motores quedan deshabilitados. Verificado con Docker rootless 28.5 en Linux; Docker Desktop en Windows no se ha probado en una máquina Windows real.

## Datos y Git

- Investigación privada bajo `~/.local/share/inspector-g/lite/` (`INSPECTOR_G_DATA` permite indicar el directorio **padre**). La base y los originales anteriores no se migran ni se borran.
- `catalog/tools.json` y `catalog/methodology.json` contienen el conocimiento editable y versionado. Los expedientes, adjuntos, informes y métricas operativas no forman parte del catálogo.
- Edita el conocimiento en la aplicación. Revisa `git diff` y realiza las operaciones Git manualmente. Cierra las fichas antes de hacer pull y recarga el catálogo desde Configuración. No hay transacción compartida entre Git y una edición web concurrente: si cambia la revisión, vuelve a cargar antes de reaplicar.
- Desde Datos y copias puedes guardar el archivo privado de un expediente, hacer una copia de la instalación o revisar el impacto de una restauración. Mantén los ZIP fuera del repositorio y no los compartas sin revisar su contenido.

### Más de 100 herramientas configurables a tu gusto
![](docs/img/Screenshot%20from%202026-12-05%2016-31-22.png)

### Metodología editable
![](docs/img/Screenshot%20from%202026-12-05%2016-35-31.png)

### Generacion de informes
![](docs/img/Screenshot%20from%202026-12-05%2016-36-41.png)

## Validación

`./inspector-g test` compila y comprueba la interfaz y ejecuta la suite Lite. Consulta [la matriz de trazabilidad](docs/REQUIREMENTS.md) para distinguir evidencia observada, implementaciones aún no verificadas y bloqueos.
