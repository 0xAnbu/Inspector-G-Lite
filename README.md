# Inspector-G Lite

Aplicación local, en español, para organizar una investigación, conservar evidencias y redactar informes. Solo escucha en loopback. No requiere cuenta, nube ni base de datos remota.

## Linux

Python 3.12+ con `venv`, `curl` y acceso a los repositorios de dependencias para la primera instalación. En Linux nativo, los motores requieren `bubblewrap`, `prlimit`, namespaces de usuario y Perl para ExifTool. Si el aislamiento no pasa la sonda de arranque, la investigación manual sigue disponible y los motores se deshabilitan.

```sh
./inspector-g install
./inspector-g
./inspector-g diagnose
```

Abre <http://127.0.0.1:8765>. Hay seis vistas: Investigar, Evidencias (incluye el grafo), Informes, Herramientas, Metodología y Configuración. El selector de expediente y ámbito está en la cabecera; el ámbito no crea un expediente independiente.

Motores internos: Sherlock, Maigret, SpiderFoot (paquete del sistema, solo `sfp_dnsresolve`), ExifTool, Phonenumbers, PhoneInfoga (analizador local), Holehe, GHunt, h8mail e Ignorant. Se ejecutan aislados (bwrap/prlimit); los que consultan servicios públicos tienen red solo durante la ejecución que autorizas. GHunt necesita tu sesión de Google y h8mail admite claves de API opcionales: ambas se configuran en **Configuración → Herramientas locales** y se guardan con permisos 0600 en la carpeta privada. Maltego se instala manualmente desde el proveedor; Inspector-G no ejecuta sus transforms comerciales.

El instalador usa un entorno virtual y una versión comprobada de Node.js, sin instalar paquetes globales. `./inspector-g repair [exiftool|phoneinfoga]` reinstala dependencias fijadas desde el host; reinicia el servicio o vuelve a comprobar versiones en Herramientas locales. Los motores no verificados no se ejecutan. Consulta [G0](docs/G0.md) para fuentes y limitaciones.

## Docker Compose / Windows con WSL2

En Linux o desde la distribución WSL2 integrada en Docker Desktop (contenedores Linux), sitúa el clon en el sistema de archivos Linux, no en un montaje de Windows. Ejecuta desde la raíz:

```sh
INSPECTOR_G_UID="$(id -u)" INSPECTOR_G_GID="$(id -g)" docker compose up --build -d
```

Usa <http://127.0.0.1:8765> desde el anfitrión. El directorio `catalog/` se monta entero para que el reemplazo atómico funcione. Debe ser escribible por el UID/GID del usuario no privilegiado del contenedor. El volumen `research` conserva los datos al recrear el contenedor. No uses `down -v` para detener el servicio, porque elimina el volumen.

El puerto se publica solo en loopback y el servicio no monta el socket Docker ni todo el directorio personal. La reparación del contenedor se hace reconstruyendo la imagen desde el host. La comprobación estática de Compose no equivale a una instalación verificada; Docker Linux y Docker Desktop/WSL2 no se pudieron ejecutar en el entorno de auditoría. Los motores permanecen deshabilitados en Docker.

## Datos y Git

- Investigación privada bajo `~/.local/share/inspector-g/lite/` (`INSPECTOR_G_DATA` permite indicar el directorio **padre**). La base y los originales anteriores no se migran ni se borran.
- `catalog/tools.json` y `catalog/methodology.json` contienen el conocimiento editable y versionado. Los expedientes, adjuntos, informes y métricas operativas no forman parte del catálogo.
- Edita el conocimiento en la aplicación. Revisa `git diff` y realiza las operaciones Git manualmente. Cierra las fichas antes de hacer pull y recarga el catálogo desde Configuración. No hay transacción compartida entre Git y una edición web concurrente: si cambia la revisión, vuelve a cargar antes de reaplicar.
- Desde Datos y copias puedes guardar el archivo privado de un expediente, hacer una copia de la instalación o revisar el impacto de una restauración. Mantén los ZIP fuera del repositorio y no los compartas sin revisar su contenido.

## Validación

`./inspector-g test` compila y comprueba la interfaz y ejecuta la suite Lite. Consulta [la matriz de trazabilidad](REQUIREMENTS.md) para distinguir evidencia observada, implementaciones aún no verificadas y bloqueos. La [referencia visual](docs/v8/reference/Inspector-G-Cyberpunk-V8.html) es un prototipo estático histórico; nunca sirve datos de producción.
