# OSINT de personas desde España

**Fecha de comprobación: 2026-12-02.** La comprobación se hizo sobre páginas, documentación y resultados públicos accesibles durante la sesión. La navegación no acreditó una IP física en España. La columna geográfica separa el acceso español comprobado o pendiente de la cobertura de datos. «Local» indica que el programa se ejecuta en el equipo, aunque sus proveedores externos pueden imponer límites.

**Cómo leer las tablas.** 1 = gratuita o freemium con función útil; 2 = de pago; 3 = limitada geográficamente para un caso español; 4 = función original retirada. «Documentada» acredita lo que publica la fuente; «probada» identifica una salida útil observada y los límites de la prueba. Las entradas pendientes quedan fuera del ranking. La dirección del producto puede ser histórica; en una fila pendiente se conserva como referencia aportada, no como sitio oficial autenticado. Cada ID enlaza conceptualmente con el índice de cobertura entregado aparte.

El orden es orientativo: se priorizan resultados contrastables en una fuente original, cobertura pertinente y fechas visibles. Dentro de un bloque sin evidencia comparativa, las herramientas están empatadas. No se midieron tasas de acierto ni se hicieron consultas sobre personas reales. Dos aplicaciones que consultan el mismo índice o reproducen el mismo asiento aportan una única fuente.

184 entradas. Los límites no comerciales se aplican también aquí: si investigas para un cliente, comprueba la licencia profesional. Las ocho rutas de investigación y el ejemplo ficticio cierran el catálogo.

## Distinguir nombres y localizar menciones públicas

| Bloque | Herramienta y URL oficial o referencia original | Dato de entrada → resultado útil | Coste y límites | Acceso desde España / cobertura | Verificación y fuente |
|---|---|---|---|---|---|
| 1 | 017 · [ID Crawl](https://idcrawl.com) (idcrawl.com) | nombre y contexto → menciones y perfiles indexados | Búsqueda pública gratuita según el proveedor, límites sin medir | IP ES sin ensayo / Contenido público indexado, sin exhaustividad española | Documentada. Consulta individual sin ejecutar. [Fuente](https://www.idcrawl.com/privacy) |
| 1 | 021 · [Social Searcher](https://social-searcher.com) (social-seracher.com) | palabra o nombre → menciones sociales públicas | Búsqueda pública gratuita según el proveedor, límites sin medir | IP ES sin ensayo / Contenido público indexado, sin exhaustividad española | Documentada. Consulta individual sin ejecutar. [Fuente](https://www.social-searcher.com/) |

**Pendientes de verificar** (fuera del ranking).

| Bloque | Herramienta y URL oficial o referencia original | Dato de entrada → resultado útil | Coste y límites | Acceso desde España / cobertura | Verificación y fuente |
|---|---|---|---|---|---|
| — | 018 · ID Crowd | posible transcripción de ID Crawl, equivalencia pendiente | Sin verificar | IP ES sin ensayo / Cobertura sin verificar | Sin verificar para el bloque. Sin fuente que confirme que la mención corresponde a IDCrawl. Inventario |
| — | 019 · Webet | buscador personalizado mencionado para nombres y alias | Sin verificar | IP ES sin ensayo / Cobertura sin verificar | Sin verificar para el bloque. Sin URL inequívoca en el inventario. Inventario |
| — | 020 · [Pipl](https://pipl.com) | identificador → registros de identidad para clientes admitidos | Profesional, precio por oferta sin verificar | IP ES sin ensayo / Cobertura española sin muestra | Sin verificar para el bloque. Fuente secundaria describe venta profesional. Ficha española y condiciones oficiales pendientes. [Fuente](https://www.itechguides.com/products/pipl/pricing/) |

## Localizar perfiles públicos por alias

Sherlock y Blackbird son candidatos empatados. La presencia de una URL debe corroborarse leyendo la página.

| Bloque | Herramienta y URL oficial o referencia original | Dato de entrada → resultado útil | Coste y límites | Acceso desde España / cobertura | Verificación y fuente |
|---|---|---|---|---|---|
| 1 | 045 · [Sherlock](https://github.com/sherlock-project/sherlock) | alias conocido → enlaces candidatos que requieren autoría independiente | Software abierto. Algunas fuentes requieren claves o cuotas propias | Local / Uso local, cobertura por fuente | Documentada. Revisar la página pública devuelta; una respuesta HTTP positiva sola es insuficiente. [Fuente](https://github.com/sherlock-project/sherlock/blob/master/LICENSE) |
| 1 | 046 · [Blackbird](https://github.com/antoniaci/blackbird) (Black-Bird / github.com/p1ngul1n0/blackbird) | alias público → perfiles candidatos para revisar biografía y enlaces | Software abierto. Algunas fuentes requieren claves o cuotas propias | Local / Uso local, cobertura por fuente | Documentada. Repositorio original redirige a antoniaci/blackbird. Funciones por red sin prueba. [Fuente](https://github.com/p1ngul1n0/blackbird/releases) |

**Pendientes de verificar** (fuera del ranking).

| Bloque | Herramienta y URL oficial o referencia original | Dato de entrada → resultado útil | Coste y límites | Acceso desde España / cobertura | Verificación y fuente |
|---|---|---|---|---|---|
| — | 044 · [WhatsMyName](https://github.com/WebBreacher/WhatsMyName) (What's My Name) | alias → reglas históricas de detección; la eficacia actual se debe verificar sitio a sitio | Dataset final público | IP ES sin ensayo / 691 reglas históricas, resultado actual por plataforma incierto | Sin verificar para el bloque. Documentado el cierre del mantenimiento el 2026-11-09. El fichero sigue disponible. Sustitutas del inventario: Sherlock y Blackbird. [Fuente](https://github.com/WebBreacher/WhatsMyName/blob/main/README.md) · [Detalle](https://github.com/WebBreacher/WhatsMyName) |
| — | 047 · [KnowEm](https://knowem.com) | alias → URL candidata que exige corroboración | Sin verificar | IP ES sin ensayo / Cobertura sin verificar | Sin verificar para el bloque. API histórica documentada por KnowEm. No se verificó un resultado actual. [Fuente](https://github.com/KnowEm/knowemapi) |
| — | 048 · [Rino User Checker](https://usercheck.oscarzulu.org/api) (usercheck.oscarzulu.org/api / Rhino Profile User Checker (RPUC)) | alias → URL candidata que exige corroboración | Sin verificar | IP ES sin ensayo / Cobertura sin verificar | Sin verificar para el bloque. Referencia pública a RPUC/Rhino y OscarZULU. La ruta /api y sus resultados siguen sin probar. [Fuente](https://es.linkedin.com/posts/roberto-tejado_rpuc-rhino-profile-user-checker-activity-7344356988933279746-LgjP) |

## Consultar la presencia que publica una cuenta

| Bloque | Herramienta y URL oficial o referencia original | Dato de entrada → resultado útil | Coste y límites | Acceso desde España / cobertura | Verificación y fuente |
|---|---|---|---|---|---|
| 1 | 049 · [Facebook](https://facebook.com) | URL o nombre → publicaciones y enlaces visibles | Lectura básica gratuita según visibilidad. Algunas vistas requieren cuenta | IP ES sin ensayo / Perfiles o canales publicados, incluidos españoles | Documentada la plataforma. Una página privada o sin indexar puede quedar fuera. [Dirección consultada](https://facebook.com) |
| 1 | 050 · [Instagram](https://instagram.com) | URL o nombre → publicaciones y enlaces visibles | Lectura básica gratuita según visibilidad. Algunas vistas requieren cuenta | IP ES sin ensayo / Perfiles o canales publicados, incluidos españoles | Documentada la plataforma. Una página privada o sin indexar puede quedar fuera. [Dirección consultada](https://instagram.com) |
| 1 | 051 · [Twitter / X](https://x.com) | URL o nombre → publicaciones y enlaces visibles | Lectura básica gratuita según visibilidad. Algunas vistas requieren cuenta | IP ES sin ensayo / Perfiles o canales publicados, incluidos españoles | Documentada la plataforma. Una página privada o sin indexar puede quedar fuera. [Fuente](https://help.x.com/en/using-x/x-search) |
| 1 | 052 · [Telegram](https://telegram.org) | enlace público → canal, publicación o alias visible | Lectura básica gratuita según visibilidad. Algunas vistas requieren cuenta | IP ES sin ensayo / Perfiles o canales publicados, incluidos españoles | Documentada la plataforma. Una página privada o sin indexar puede quedar fuera. [Fuente](https://telegram.org/faq_premium?setln=en) |
| 1 | 053 · [Discord](https://discord.com) | enlace publicado → comunidad, según permisos | Lectura básica gratuita según visibilidad. Algunas vistas requieren cuenta | IP ES sin ensayo / Perfiles o canales publicados, incluidos españoles | Documentada la plataforma. Una página privada o sin indexar puede quedar fuera. [Dirección consultada](https://discord.com) |
| 1 | 054 · [LinkedIn](https://linkedin.com) | nombre y organización → trayectoria autodeclarada y periodo | Lectura básica gratuita según visibilidad. Algunas vistas requieren cuenta | IP ES sin ensayo / Perfiles o canales publicados, incluidos españoles | Documentada la plataforma. Una página privada o sin indexar puede quedar fuera. [Fuente](https://www.linkedin.com/help/linkedin/answer/a517990?lang=es-ES) |
| 1 | 055 · [Reddit](https://reddit.com) | URL o nombre → publicaciones y enlaces visibles | Lectura básica gratuita según visibilidad. Algunas vistas requieren cuenta | IP ES sin ensayo / Perfiles o canales publicados, incluidos españoles | Documentada. Publicaciones visibles por comunidad; algunas requieren sesión o pertenencia. [Fuente](https://about.reddit.com/) |
| 1 | 056 · [Gravatar](https://gravatar.com/site/check/) | identificador compartido → perfil o avatar público | Lectura básica gratuita según visibilidad. Algunas vistas requieren cuenta | IP ES sin ensayo / Perfiles o canales publicados, incluidos españoles | Documentada la plataforma. Una página privada o sin indexar puede quedar fuera. [Fuente](https://support.gravatar.com/basic/) |
| 1 | 057 · [GitHub Search](https://github.com/search) (Buscador de GitHub) | usuario, organización o texto → repositorio y autoría publicada | Repositorios públicos visibles. Búsqueda de código requiere sesión | IP ES sin ensayo / Repositorios públicos internacionales | Documentada la búsqueda. Lectura de control: octocat/Hello-World, repositorio público con historial. [Fuente](https://github.com/octocat/Hello-World) · [Detalle](https://docs.github.com/en/search-github/github-code-search/using-github-code-search) |

## Buscar un contacto profesional publicado

| Bloque | Herramienta y URL oficial o referencia original | Dato de entrada → resultado útil | Coste y límites | Acceso desde España / cobertura | Verificación y fuente |
|---|---|---|---|---|---|
| 1 | 064 · [Hunter.io](https://hunter.io) | nombre o dominio profesional → pista de contacto y páginas que lo publican | Cuenta gratuita, 50 créditos/mes compartidos | IP ES sin ensayo / Dominios profesionales internacionales | Documentada. Consulta individual sin ejecutar. [Fuente](https://help.hunter.io/en/articles/11060999-what-s-included-in-hunter-s-free-plan) |
| 1 | 066 · [GetProspect](https://chromewebstore.google.com/detail/email-finder-getprospect/bhbcbkonalnjkflmdkdodieehnmmeknp) | perfil profesional → correo empresarial sugerido en el panel de Chrome | Extensión gratuita con cuotas del proveedor | IP ES sin ensayo / Perfiles profesionales, cobertura por fuente | Documentada. Consulta individual sin ejecutar. [Fuente](https://chromewebstore.google.com/detail/email-finder-getprospect/bhbcbkonalnjkflmdkdodieehnmmeknp?hl=en-US&ucbcb=1) |
| 1 | 067 · [SignalHire](https://chromewebstore.google.com/detail/signalhire-find-email-or/aeidadjdhppdffggfgjpanbafaedankd) (Signal-hire / extensión «linkedin») | perfil profesional → datos de contacto disponibles por crédito | 10 créditos gratis/mes al instalar la extensión | IP ES sin ensayo / Contactos profesionales, fuentes internacionales | Documentada. Sin ejecución individual. [Fuente](https://www.signalhire.com/pricing) · [Detalle](https://chromewebstore.google.com/detail/signalhire-find-email-or/aeidadjdhppdffggfgjpanbafaedankd?hl=en-US) |
| 2 | 065 · [Phonebook.cz](https://phonebook.cz) | dominio → identificadores indexados por el servicio | Licencia de pago y sesión IntelX SSO. Importe no confirmado | IP ES sin ensayo / Dominios indexados, sin garantía de exhaustividad en España | Documentada. Consulta individual sin ejecutar. [Fuente](https://phonebook.cz/?trk=public_post_reshare-text) |

**Pendientes de verificar** (fuera del ranking).

| Bloque | Herramienta y URL oficial o referencia original | Dato de entrada → resultado útil | Coste y límites | Acceso desde España / cobertura | Verificación y fuente |
|---|---|---|---|---|---|
| — | 068 · [ContactOut](https://chromewebstore.google.com/detail/email-finder-by-contactou/jjdemeiffadmmjhkbbpglgnlgeafomjo) | perfil profesional → referencias de contacto recopiladas por la extensión | Sin verificar | IP ES sin ensayo / Cobertura sin verificar | Sin verificar para el bloque. Se localizó una descripción o interfaz. Quedan por acreditar resultado útil, coste efectivo o cobertura. [Fuente](https://chromewebstore.google.com/detail/email-finder-by-contactou/jjdemeiffadmmjhkbbpglgnlgeafomjo) |

## Verificar autoría publicada en un repositorio

| Bloque | Herramienta y URL oficial o referencia original | Dato de entrada → resultado útil | Coste y límites | Acceso desde España / cobertura | Verificación y fuente |
|---|---|---|---|---|---|
| 1 | 072 · [API de commits de GitHub](https://docs.github.com/en/rest/commits/commits) | repositorio → historial público, firma y campos de autor declarados | Lectura pública con límites de API, ampliables al identificarse | IP ES sin ensayo / Repositorios públicos internacionales | Documentada. Consulta individual sin ejecutar. [Dirección consultada](https://docs.github.com/en/rest/commits/commits) |

**Pendientes de verificar** (fuera del ranking).

| Bloque | Herramienta y URL oficial o referencia original | Dato de entrada → resultado útil | Coste y límites | Acceso desde España / cobertura | Verificación y fuente |
|---|---|---|---|---|---|
| — | 073 · [GitHub Email Finder](https://github-email-finder.netlify.app) | usuario → direcciones declaradas en commits según inventario | Sin verificar | IP ES sin ensayo / Cobertura sin verificar | Sin verificar para el bloque. Se localizó una descripción o interfaz. Quedan por acreditar resultado útil, coste efectivo o cobertura. [Fuente](https://github-email-finder.netlify.app/) |
| — | 074 · [GHIntel](https://ghintel.secrets.ninja) | usuario → información de GitHub según inventario | Sin verificar | IP ES sin ensayo / Cobertura sin verificar | Sin verificar para el bloque. Página consultada. Resultado y condiciones pendientes. [Dirección consultada](https://ghintel.secrets.ninja) |

## Contrastar perfiles o indicadores vinculados a un correo

| Bloque | Herramienta y URL oficial o referencia original | Dato de entrada → resultado útil | Coste y límites | Acceso desde España / cobertura | Verificación y fuente |
|---|---|---|---|---|---|
| 1 | 075 · [EmailRep](https://emailrep.io) | correo → indicadores de reputación | Consulta básica y clave gratuita. Cuota pendiente | IP ES sin ensayo / Señales por dirección, cobertura por proveedor | Documentada. Consulta individual sin ejecutar. [Fuente](https://emailrep.io/) |
| 1 | 076 · [Epieos](https://epieos.com) | correo o teléfono → indicios por módulo, algunos enlazan la fuente | Member 0 € con cuenta. Osinter 29,99 €/mes por 30 consultas completas | IP ES sin ensayo / Plataformas internacionales, diferencias por módulo | Documentada. Consulta individual sin ejecutar. [Fuente](https://epieos.com/pricing) |
| 1 | 079 · [Predicta Search](https://predictasearch.com) | correo, teléfono o alias → informe con perfiles candidatos según fuentes | 3 informes detallados al mes en el plan gratuito | IP ES sin ensayo / Depende de las plataformas indexadas | Documentada. Consulta individual sin ejecutar. [Fuente](https://www.predictasearch.com/pricing) |
| 2 | 080 · [OSINT Industries](https://osint.industries) | correo o teléfono → resultados de fuentes contratadas por crédito | Basic 19 GBP/mes por 30 créditos | IP ES sin ensayo / Fuentes internacionales, cobertura por módulo | Documentada. Consulta individual sin ejecutar. [Fuente](https://www.osint.industries/pricing) |

**Pendientes de verificar** (fuera del ranking).

| Bloque | Herramienta y URL oficial o referencia original | Dato de entrada → resultado útil | Coste y límites | Acceso desde España / cobertura | Verificación y fuente |
|---|---|---|---|---|---|
| — | 077 · EP / EPI | servicio oral posiblemente Epieos, identidad pendiente | Sin verificar | IP ES sin ensayo / Cobertura sin verificar | Sin verificar para el bloque. La función recuerda a Epieos. Sin fuente de la ponencia que permita fusionar ambas entradas. Inventario |
| — | 078 · [Castrick Clues](https://castrickclues.com) | correo divulgado → indicadores con procedencia por contrastar | Sin verificar | IP ES sin ensayo / Cobertura sin verificar | Sin verificar para el bloque. No se confirmó la función en la dirección indicada. [Fuente](https://mobile.twstalker.com/castrickclues) |

## Interpretar un número y su operador

Si buscas operador actual de un móvil español, empieza por la CNMC. Una asignación de prefijo puede ser anterior a la portabilidad.

| Bloque | Herramienta y URL oficial o referencia original | Dato de entrada → resultado útil | Coste y límites | Acceso desde España / cobertura | Verificación y fuente |
|---|---|---|---|---|---|
| 1 | 082 · [CNMC · Consulta de portabilidad móvil](https://numeracionyoperadores.cnmc.es/portabilidad/movil/) | móvil español → operador actual; sin relación probada con una persona | Consulta pública individual, un número por consulta | Servicio español; IP ES sin ensayo / Operador actual de móviles españoles | Documentada por CNMC/AOPM. No se consultó ningún teléfono personal. [Fuente](https://datos.gob.es/es/catalogo/ea0042931-servicio-de-consulta-de-numeracion-movil-cnmc) · [Detalle](https://numeracionyoperadores.cnmc.es/portabilidad/movil) |
| 1 | 085 · [Numverify](https://numverify.com) | número → validez de formato, país y datos disponibles | 100 solicitudes gratuitas para uso no comercial. Basic comercial 14,99 USD/mes | IP ES sin ensayo / Internacional, precisión por país y tipo de línea | Documentada. Consulta individual sin ejecutar. [Fuente](https://numverify.com/pricing) |
| 1 | 086 · [APILayer](https://apilayer.com) | producto numverify → documentación, acceso API y planes | Guía pública. Consumo sujeto al plan de Numverify y clave | IP ES sin ensayo / Misma cobertura que Numverify, no es una segunda fuente | Documentada. Sin ejecución individual. [Fuente](https://docs.apilayer.com/apilayer/docs/quickstart-guide-1) · [Detalle](https://apilayer.com/) |
| 1 | 087 · [IPQualityScore](https://ipqualityscore.com/free-phone-number-lookup) (ipquality) | número → tipo, operador e indicadores según disponibilidad | Cuenta gratuita, límites según plan | IP ES sin ensayo / Números internacionales, campos variables por país | Documentada. Sin ejecución individual. [Fuente](https://www.ipqualityscore.com/create-account/phone-validation) |
| 1 | 088 · [PhoneInfoga](https://sundowndev.github.io/phoneinfoga/) (infoga) | número → formato e indicadores por fuente, sin confirmar titularidad | Software abierto. Algunas fuentes requieren claves o cuotas propias | Local / Uso local, cobertura por fuente | Documentada en el proyecto. Disponibilidad por módulo o plataforma sin probar. [Fuente](https://sundowndev.github.io/phoneinfoga/getting-started/usage/) |
| 3 | 090 · [NPA NXX Source](https://npanxxsource.com/nalennd.php) | prefijo del plan norteamericano → área o asignación | Formulario público | IP ES sin ensayo / EE. UU., Canadá y Caribe dentro del plan norteamericano | Documentada. Consulta individual sin ejecutar. [Fuente](https://www.npanxxsource.com/termsofuse.htm) |

**Pendientes de verificar** (fuera del ranking).

| Bloque | Herramienta y URL oficial o referencia original | Dato de entrada → resultado útil | Coste y límites | Acceso desde España / cobertura | Verificación y fuente |
|---|---|---|---|---|---|
| — | 084 · [International Numbering Plans](https://numberingplans.com/?page=analysis&sub=phonenr) (Numb Analysis) | prefijo → plan y asignación original | Planes y límites por consulta sin cerrar | IP ES sin ensayo / Planes de numeración internacionales | Sin verificar para el bloque. No se confirmó la función en la dirección indicada. [Fuente](https://www.numberingplans.com/?page=contact&sub=faq) |
| — | 089 · [Phone Validator](https://phonevalidator.com) | número → país, tipo de línea u operador | Tarifa por consulta según campo, planes publicados. Coste final para +34 sin comprobar. | IP ES sin ensayo / Cobertura internacional documentada | Sin verificar para el bloque. Documentadas cobertura y tarifas. Resultado concreto para España pendiente. [Fuente](https://www.phonevalidator.com/pricing.aspx) · [Detalle](https://www.phonevalidator.com/coverage) |

## Interpretar prefijos y rangos de numeración

| Bloque | Herramienta y URL oficial o referencia original | Dato de entrada → resultado útil | Coste y límites | Acceso desde España / cobertura | Verificación y fuente |
|---|---|---|---|---|---|
| 1 | 083 · [Guía oficial de numeración española](https://avancedigital.mineco.gob.es/es-ES/Servicios/Numeracion/Documents/Guia_Numeracion.pdf) | prefijo → significado en el plan español, sin identificar titular | PDF público | Servicio español; IP ES sin ensayo / Plan español de numeración | Documentada. Consulta individual sin ejecutar. [Fuente](https://avancedigital.mineco.gob.es/es-ES/Servicios/Numeracion/Documents/Guia_Numeracion.pdf#page=3) |

## Buscar referencias públicas a llamadas o números comerciales

| Bloque | Herramienta y URL oficial o referencia original | Dato de entrada → resultado útil | Coste y límites | Acceso desde España / cobertura | Verificación y fuente |
|---|---|---|---|---|---|
| 1 | 095 · [Páginas Amarillas](https://paginasamarillas.es) | actividad, nombre o localidad → directorio español de empresas y profesionales | Directorio público, consulta básica | Servicio español; IP ES sin ensayo / España incluida, cobertura según fichas comerciales | Documentada. Consulta individual sin ejecutar. [Fuente](https://estaticos.paginasamarillas.es/paginasamarillas/images/home/landingapps/apps/) |
| 1 | 108 · [IntelTechniques Telephone](https://inteltechniques.com/tools/Telephone.html) | número → formularios de terceros, sin índice propio | Formularios públicos. Coste del destino variable | IP ES sin ensayo / Multiíndice, cada destino determina cobertura | Documentada. Consulta individual sin ejecutar. [Fuente](https://inteltechniques.com/tools/Telephone) |
| 1 | 094 · [ABCteléfonos](https://abctelefonos.com) | número → etiqueta o mención que requiere corroboración | Directorio público, consulta básica | IP ES sin ensayo / España incluida, cobertura según fichas comerciales | Documentada. Consulta individual sin ejecutar. [Fuente](https://it.abctelefonos.com/comercios) |
| 1 | 097 · [Truecaller](https://truecaller.com) | número → etiqueta o mención que requiere corroboración | Búsqueda básica gratuita con límites según cliente y región | IP ES sin ensayo / Etiquetas colaborativas internacionales | Documentada. Consulta individual sin ejecutar. [Fuente](https://support.truecaller.com/support/solutions/articles/81000392477-premium-and-free-version-what-s-the-difference-) |
| 1 | 098 · [Getcontact](https://getcontact.com) | número → etiquetas colaborativas, sin prueba de titularidad | Aplicación básica gratuita, opciones Premium | España incluida según proveedor / Consulta de números y etiquetas en todos los países salvo EE. UU. | Documentada la consulta por país. No se importaron agendas. [Fuente](https://getcontact.com/en/country-features) |
| 1 | 100 · [Sync.ME](https://sync.me) | número → etiqueta o mención que requiere corroboración | Identificador básico gratuito. Límites y extras según plan | IP ES sin ensayo / Etiquetas según datos disponibles por país | Documentada. Sin ejecución individual. [Fuente](https://sync.me/caller-id/) · [Detalle](https://sync.me/features/) |
| 3 | 104 · [Spy Dialer](https://spydialer.com) | número → etiqueta o mención que requiere corroboración | Consulta básica gratuita | IP ES sin ensayo / Números de EE. UU. | Documentada. Consulta individual sin ejecutar. [Fuente](https://www.spydialer.com/) |
| 4 | 093 · [RevealName](https://revealname.com) | número → antigua búsqueda inversa, sustituida por aviso del nuevo titular | Consulta retirada del dominio | IP ES sin ensayo / Dominio transferido a Atlas Data Privacy | Documentada. El nuevo titular publica el acuerdo y reemplaza el buscador por un aviso. [Fuente](https://revealname.com/) |
| 4 | 105 · [CallerIDTest](https://calleridtest.com) | número comercial → antigua comprobación del nombre mostrado al receptor | Servicio cesado, se anunciaron devoluciones | IP ES sin ensayo / Antiguo servicio de identificación de llamadas | Documentada. Aviso de cierre del operador. En el inventario, Truecaller ofrece una consulta de etiquetas distinta. [Fuente](https://calleridtest.com/) |

**Pendientes de verificar** (fuera del ranking).

| Bloque | Herramienta y URL oficial o referencia original | Dato de entrada → resultado útil | Coste y límites | Acceso desde España / cobertura | Verificación y fuente |
|---|---|---|---|---|---|
| — | 092 · [Números de Teléfono](https://numerosdetelefono.es) | número → etiqueta o mención que requiere corroboración | Sin verificar | IP ES sin ensayo / Teléfonos españoles según referencias, disponibilidad actual pendiente. | Sin verificar para el bloque. No se confirmó la función en la dirección indicada. [Fuente](https://yqqlm.com/web/numerosdetelefono.es) |
| — | 096 · [ListaSpam](https://listaspam.com) | número → relatos de llamadas de usuarios | Sin verificar | IP ES sin ensayo / Teléfonos españoles según referencias, disponibilidad actual pendiente. | Sin verificar para el bloque. Una resolución de la AEPD documenta comentarios históricos. La consulta en el dominio correcto sigue sin verificar. [Fuente](https://www.aepd.es/documento/e-09633-2019.pdf) |
| — | 099 · [Whoscall](https://whoscall.com) | número entrante → señal antispam según país y aplicación | Prueba gratuita, cuota por función sin confirmar | IP ES sin ensayo / Varía por país | Sin verificar para el bloque. Se localizó una descripción o interfaz. Quedan por acreditar resultado útil, coste efectivo o cobertura. [Fuente](https://web.whoscall.com/en/features) |
| — | 101 · [Comfi](https://comfi.com/abook/reverse) | número → etiqueta o mención que requiere corroboración | Sin verificar | IP ES sin ensayo / Cobertura sin verificar | Sin verificar para el bloque. No se confirmó la función en la dirección indicada. [Dirección consultada](https://comfi.com/abook/reverse) |
| — | 102 · [Search Yellow Directory](https://searchyellowdirectory.com) | número → etiqueta o mención que requiere corroboración | Sin verificar | IP ES sin ensayo / Cobertura sin verificar | Sin verificar para el bloque. No se confirmó la función en la dirección indicada. [Fuente](https://www.searchyellowdirectory.com/) |
| — | 103 · [NumLookup](https://numlookup.com) | número → informe básico, campos visibles según límite diario | 1 consulta/día gratuita sin registro. Información adicional de pago | IP ES sin ensayo / Cobertura del resultado para +34 sin verificar | Sin verificar para el bloque. Documentada. Consulta individual sin ejecutar. [Fuente](https://www.numlookup.com/api) · [Detalle](https://www.numlookup.com/faq) |
| — | 106 · [OldPhoneBook](https://oldphonebook.com) | número → etiqueta o mención que requiere corroboración | Sin verificar | IP ES sin ensayo / EE. UU. según inventario o mercado descrito. Alcance y acceso español pendientes | Sin verificar para el bloque. No se confirmó la función en la dirección indicada. [Dirección consultada](https://oldphonebook.com) |
| — | 107 · [United States Phone Book](https://unitedstatesphonebook.com) | número → etiqueta o mención que requiere corroboración | Sin verificar | IP ES sin ensayo / EE. UU. según inventario o mercado descrito. Alcance y acceso español pendientes | Sin verificar para el bloque. No se confirmó la función en la dirección indicada. [Dirección consultada](https://unitedstatesphonebook.com) |

## Recuperar la fuente del inventario telefónico

| Bloque | Herramienta y URL oficial o referencia original | Dato de entrada → resultado útil | Coste y límites | Acceso desde España / cobertura | Verificación y fuente |
|---|---|---|---|---|---|
| 1 | 091 · [Hilo de Jezer Ferreira](https://x.com/JezerFerreira/status/1554228041026519040) (QR al hilo telefónico / QR al Hilo de Twitter de Investigación Telefónica) | pregunta sobre telefonía española → recursos históricos del autor | Lectura pública de la copia del hilo | IP ES sin ensayo / Recursos históricos seleccionados para España | Documentada la transcripción del hilo. Cada servicio conserva su verificación individual. [Fuente](https://threadreaderapp.com/scrolly/1554228041026519040) |

## Localizar copias o el origen de una imagen

Para copias de una misma imagen, TinEye aporta orden de detección; Lens y Bing permiten buscar elementos visualmente similares.

| Bloque | Herramienta y URL oficial o referencia original | Dato de entrada → resultado útil | Coste y límites | Acceso desde España / cobertura | Verificación y fuente |
|---|---|---|---|---|---|
| 1 | 109 · [Google Images / Lens](https://images.google.com) | imagen pública → páginas con copias o coincidencias visuales | Interfaz pública o extensión gratuita. Límites por motor | IP ES sin ensayo / Índices internacionales, distintas colecciones | Documentada. Consulta individual sin ejecutar. [Fuente](https://support.google.com/websearch/answer/1325808?co=GENIE.Platform%3DDesktop&hl=es-ES) |
| 1 | 110 · [Bing Visual Search](https://bing.com/visualsearch) | imagen pública → páginas con copias o coincidencias visuales | Interfaz pública o extensión gratuita. Límites por motor | IP ES sin ensayo / Índices internacionales, distintas colecciones | Documentada. Consulta individual sin ejecutar. [Fuente](https://www.bing.com/visualsearch?cc=us) |
| 1 | 111 · [Yandex Images](https://yandex.com/images/) | imagen o texto visible → resultados visuales y reconocimiento de texto | Interfaz pública o extensión gratuita. Límites por motor | IP ES sin ensayo / Índices internacionales, distintas colecciones | Documentada. Consulta individual sin ejecutar. [Fuente](https://www.yandex.com/images) |
| 1 | 112 · [TinEye](https://tineye.com) | avatar ya público → copias indexadas, para distinguir autor y republicador | Web gratuita para uso no comercial. Uso profesional mediante licencia | IP ES sin ensayo / Copias incluidas en el índice internacional | Documentada. «Oldest» ordena por primera detección de TinEye. [Fuente](https://help.tineye.com/article/246-can-i-sort-my-results) · [Detalle](https://help.tineye.com/article/239-is-tineye-free-to-use) |
| 1 | 113 · [Search by Image (Firefox)](https://addons.mozilla.org/en-US/firefox/addon/search_by_image/) | imagen → envío al motor elegido, comparte su índice | Interfaz pública o extensión gratuita. Límites por motor | IP ES sin ensayo / Índices internacionales, distintas colecciones | Documentada. Consulta individual sin ejecutar. [Fuente](https://addons.mozilla.org/es-ES/firefox/addon/search_by_image/) |

**Pendientes de verificar** (fuera del ranking).

| Bloque | Herramienta y URL oficial o referencia original | Dato de entrada → resultado útil | Coste y límites | Acceso desde España / cobertura | Verificación y fuente |
|---|---|---|---|---|---|
| — | 114 · [NumLookup Reverse Image Search](https://numlookup.com/reverse-image-search) | imagen pública → páginas con copias o coincidencias visuales | Sin verificar | IP ES sin ensayo / Cobertura sin verificar | Sin verificar para el bloque. No se confirmó la función en la dirección indicada. [Fuente](https://www.numlookup.com/reverse-image-search) |

## Leer metadatos de material publicado

Para documentación del cliente, empieza por ExifTool local. Un dato EXIF puede haber sido modificado o heredado.

| Bloque | Herramienta y URL oficial o referencia original | Dato de entrada → resultado útil | Coste y límites | Acceso desde España / cobertura | Verificación y fuente |
|---|---|---|---|---|---|
| 1 | 115 · [ExifTool](https://exiftool.org) | copia local → autor o fecha declarados, sujetos a corroboración | Software o extensión gratuita, lectura local | Local / Sin dependencia geográfica | Documentada. Consulta individual sin ejecutar. [Fuente](https://exiftool.org/) |
| 1 | 116 · [FOCA](https://github.com/ElevenPaths/FOCA) | documentos → inventario de metadatos, usar solo copias ya obtenidas | Software o extensión gratuita, lectura local | Local / Sin dependencia geográfica | Documentada. Consulta individual sin ejecutar. [Fuente](https://github.com/ElevenPaths/FOCA/blob/master/README.md?plain=1) |
| 1 | 117 · [EXIF.tools](https://exif.tools) | imagen pública → metadatos declarados; verificar si el procesamiento local satisface el caso | Visor web gratuito. Solo material público adecuado | IP ES sin ensayo / Sin dependencia geográfica | Visor web documentado. Para material del cliente elegir ExifTool local. [Fuente](https://exif.tools/) |
| 1 | 118 · [Exif Viewer (Firefox)](https://addons.mozilla.org/en-US/firefox/addon/exif-viewer/) | imagen → etiquetas EXIF visibles en el navegador | Software o extensión gratuita, lectura local | Local / Sin dependencia geográfica | Documentada. Consulta individual sin ejecutar. [Fuente](https://addons.mozilla.org/es-ES/firefox/addon/exif-viewer/) |

## Contrastar rasgos visibles en un lugar público

El mapa orienta. Para corroborar un lugar usa rasgos independientes y comprueba la fecha de la imagen de calle.

| Bloque | Herramienta y URL oficial o referencia original | Dato de entrada → resultado útil | Coste y límites | Acceso desde España / cobertura | Verificación y fuente |
|---|---|---|---|---|---|
| 1 | 119 · [OpenStreetMap](https://openstreetmap.org) (OSM) | lugar o rasgos → mapa, imágenes o candidatos | Consulta pública gratuita. Disponibilidad según zona o edición | IP ES sin ensayo / Mapas o imágenes internacionales, detalle local variable | Documentada. Consulta individual sin ejecutar. [Fuente](https://wiki.openstreetmap.org/wiki/About_OpenStreetMap) |
| 1 | 120 · [Bellingcat OpenStreetMap Search Tool](https://osm-search.bellingcat.com) | rasgos como puente + vía + edificio → candidatos que cumplen la combinación en OSM | Consulta pública gratuita. Disponibilidad según zona o edición | IP ES sin ensayo / Mapas o imágenes internacionales, detalle local variable | Documentada. Consulta individual sin ejecutar. [Fuente](https://osm-search.bellingcat.com/tos) |
| 1 | 121 · [OSM Map Features](https://wiki.openstreetmap.org/wiki/Map_features) | rasgo visible → etiqueta OSM, p. ej., amenity=food_court | Consulta pública gratuita. Disponibilidad según zona o edición | IP ES sin ensayo / Mapas o imágenes internacionales, detalle local variable | Documentada. Consulta individual sin ejecutar. [Fuente](https://wiki.openstreetmap.org/wiki/Map_Features) |
| 1 | 122 · [Guía/vídeo de Bellingcat](https://bellingcat.com/resources/how-tos/2023/05/08/finding-geolocation-leads-with-bellingcats-openstreetmap-search-tool/) | ejemplo → interpretación de resultados OSM | Consulta pública gratuita. Disponibilidad según zona o edición | IP ES sin ensayo / Mapas o imágenes internacionales, detalle local variable | Documentada. Consulta individual sin ejecutar. [Fuente](https://www.bellingcat.com/resources/how-tos/2023/05/08/finding-geolocation-leads-with-bellingcats-openstreetmap-search-tool/) |
| 1 | 123 · [Google Maps](https://maps.google.com) | lugar o establecimiento → cartografía, ficha y contribuciones públicas | Consulta pública gratuita. Disponibilidad según zona o edición | IP ES sin ensayo / Mapas o imágenes internacionales, detalle local variable | Documentada. Consulta individual sin ejecutar. [Fuente](https://support.google.com/maps/answer/4610185?co=GENIE.Platform%3DDesktop&hl=es-es) |
| 1 | 125 · [Yandex Maps](https://yandex.com/maps) | topónimo → cartografía y lugares indexados por Yandex | Consulta pública gratuita. Disponibilidad según zona o edición | IP ES sin ensayo / Cartografía internacional, mayor detalle variable por región, no limitada a Rusia. | Documentada. Consulta individual sin ejecutar. [Fuente](https://yandex.com/support/maps/en/?lang=en) |
| 1 | 126 · [Apple Maps](https://maps.apple.com) | lugar o rasgos → mapa, imágenes o candidatos | Consulta pública gratuita. Disponibilidad según zona o edición | IP ES sin ensayo / Mapas o imágenes internacionales, detalle local variable | Documentada. Consulta individual sin ejecutar. [Fuente](https://www.apple.com/es/maps/) |
| 1 | 128 · [Dual Maps](https://data.mashedworld.com/dualmaps/map.htm) | lugar o rasgos → mapa, imágenes o candidatos | Consulta pública gratuita. Disponibilidad según zona o edición | IP ES sin ensayo / Mapas o imágenes internacionales, detalle local variable | Documentada. Consulta individual sin ejecutar. [Fuente](https://data.mashedworld.com/dualmaps/map.htm) |
| 1 | 129 · [Mapillary](https://mapillary.com) | lugar → secuencias de fotos de calle fechadas | Consulta pública gratuita. Disponibilidad según zona o edición | IP ES sin ensayo / Mapas o imágenes internacionales, detalle local variable | Documentada. Consulta individual sin ejecutar. [Fuente](https://help.mapillary.com/hc/en-us/articles/8348198426396-Mapillary-FAQ) |
| 1 | 130 · [KartaView](https://kartaview.org/landing) | lugar → imágenes de calle aportadas por usuarios | Consulta pública gratuita. Disponibilidad según zona o edición | IP ES sin ensayo / Mapas o imágenes internacionales, detalle local variable | Documentada. Consulta individual sin ejecutar. [Fuente](https://kartaview.org/) |
| 1 | 131 · [Google Earth](https://earth.google.com) | lugar → globo, medidas y cronología según edición; funciones históricas/de iluminación dependen del cliente | Consulta pública gratuita. Disponibilidad según zona o edición | IP ES sin ensayo / Mapas o imágenes internacionales, detalle local variable | Documentada. Consulta individual sin ejecutar. [Fuente](https://earth.google.com/intl/es-419/) |
| 3 | 133 · [Eyes on Russia](https://eyesonrussia.org) | lugar o incidente → mapa de hechos documentados del conflicto en Ucrania | Mapa de consulta pública | IP ES sin ensayo / Incidentes del conflicto en Ucrania, no cartografía general española | Documentada. Consulta individual sin ejecutar. [Dirección consultada](https://eyesonrussia.org) |

**Pendientes de verificar** (fuera del ranking).

| Bloque | Herramienta y URL oficial o referencia original | Dato de entrada → resultado útil | Coste y límites | Acceso desde España / cobertura | Verificación y fuente |
|---|---|---|---|---|---|
| — | 124 · [Bing Maps](https://bing.com/maps) | lugar o rasgos → mapa, imágenes o candidatos | Sin verificar | IP ES sin ensayo / Cobertura sin verificar | Sin verificar para el bloque. No se confirmó la función en la dirección indicada. [Dirección consultada](https://bing.com/maps) |
| — | 127 · [Satellites.pro](https://satellites.pro) | lugar o rasgos → mapa, imágenes o candidatos | Sin verificar | IP ES sin ensayo / Cobertura sin verificar | Sin verificar para el bloque. Se localizó una descripción o interfaz. Quedan por acreditar resultado útil, coste efectivo o cobertura. [Fuente](https://satellites.pro/base/home) |
| — | 132 · [GeoSpy](https://geospy.ai) | imagen → hipótesis de ubicación, comprobar por rasgos independientes | Licencia profesional bajo presupuesto | IP ES sin ensayo / Modelo por ciudad o país, disponibilidad española pendiente | Sin verificar para el bloque. Se localizó una descripción o interfaz. Quedan por acreditar resultado útil, coste efectivo o cobertura. [Fuente](https://geospy.ai/?trk=public_profile__reactions-text) |

## Explorar historia familiar y variantes onomásticas

FamilySearch muestra las colecciones españolas sin pagar. Comprueba después si la imagen concreta tiene restricciones.

| Bloque | Herramienta y URL oficial o referencia original | Dato de entrada → resultado útil | Coste y límites | Acceso desde España / cobertura | Verificación y fuente |
|---|---|---|---|---|---|
| 1 | 023 · [FamilySearch](https://familysearch.org) | nombre, lugar y periodo → fichas e imágenes según colección | Catálogo libre. Cuenta gratuita y permisos según imagen | IP ES sin ensayo / España y otros países | Probada la consulta de colecciones «Spain», 48 resultados, incluidos Alicante y Aragón. Sin consulta sobre personas. [Fuente](https://www.familysearch.org/en/search/collection/list?cqs=Spain) · [Detalle](https://www.familysearch.org/en/help/helpcenter/article/why-are-there-access-restrictions-on-historical-records) |

**Pendientes de verificar** (fuera del ranking).

| Bloque | Herramienta y URL oficial o referencia original | Dato de entrada → resultado útil | Coste y límites | Acceso desde España / cobertura | Verificación y fuente |
|---|---|---|---|---|---|
| — | 024 · [Ancestry](https://ancestry.com) | nombre → registros históricos según colección y suscripción | Índice público. Acceso a cada documento según suscripción | IP ES sin ensayo / Colecciones españolas documentadas | Sin verificar para el bloque. Documentada la colección de Girona. Precio del documento concreto sin verificar. [Fuente](https://www.ancestry.com/search/places/europe/spain) |

## Identificar sociedades y relaciones mercantiles

Para España, DatosCIF y eInforma devolvieron una ficha de Telefónica. DatosCIF mostró NIF y fechas de cargos en abierto. Contrasta cada acto con su publicación original.

| Bloque | Herramienta y URL oficial o referencia original | Dato de entrada → resultado útil | Coste y límites | Acceso desde España / cobertura | Verificación y fuente |
|---|---|---|---|---|---|
| 1 | 136 · [DatosCIF](https://datoscif.es) | sociedad conocida → nombramiento o cese fechado de un profesional | Ficha visible sin cuenta. Informes ampliados sujetos a condiciones | Servicio español; IP ES sin ensayo / Sociedades españolas | Probada con TELEFONICA SA. La ficha muestra A28015865, Madrid y cargos con fechas. [Fuente](https://www.datoscif.es/empresa/telefonica-sa) · [Detalle](https://www.datoscif.es/empresa/access-world-spain-sa) |
| 1 | 138 · [eInforma](https://einforma.com/rapp/solicitud/identificate) | sociedad conocida → ficha y referencias empresariales para contrastar trayectoria | Ficha básica pública. Oferta de 5 informes previa solicitud | Servicio español; IP ES sin ensayo / Sociedades españolas | Probada la ficha de TELEFONICA, SA en Madrid. El informe ampliado no se solicitó. [Fuente](https://www.einforma.com/informacion-empresa/telefonica) · [Detalle](https://www.einforma.com/sobre-einforma/condiciones-uso) |
| 1 | 137 · [LibreBOR](https://librebor.me) | empresa conocida → actos que permiten situar un cargo en el tiempo | Buscador freemium según la descripción del propio operador | Servicio español; IP ES sin ensayo / Actos mercantiles españoles publicados | Documentada. Sin ejecución individual. [Fuente](https://es.linkedin.com/company/libreborme) |
| 1 | 139 · [OpenCorporates](https://opencorporates.com) (openncorporates.com) | empresa y jurisdicción → referencias para distinguir homónimos profesionales | Ficha básica, parte de los campos requieren registro. API comercial | IP ES sin ensayo / Sociedades por jurisdicción, consultar cobertura de la fuente | Documentada. Sin ejecución individual. [Fuente](https://knowledge.opencorporates.com/knowledge-base/website-data-access-changes/) · [Detalle](https://opencorporates.com/pricing/) |
| 1 | 140 · [North Data](https://northdata.com) | empresa conocida → relaciones y periodo según fuente mercantil | Ficha básica y servicios Premium, profundidad según país | IP ES sin ensayo / Europa, incluida España. Fuente española BORME con profundidad variable. | Documentada. Consulta individual sin ejecutar. [Fuente](https://www.northdata.com/_coverage) |

## Localizar una publicación por su texto

Para encontrar la página original, empieza por una consulta exacta. La búsqueda regional simulada solo orienta.

| Bloque | Herramienta y URL oficial o referencia original | Dato de entrada → resultado útil | Coste y límites | Acceso desde España / cobertura | Verificación y fuente |
|---|---|---|---|---|---|
| 1 | 001 · [Google Search](https://google.com/advanced_search) (Google Dorks / Google dorking / Google search) | nombre, alias o cita exacta → menciones públicas y contexto original | Consulta web gratuita | IP ES sin ensayo / Web pública internacional, índice parcial | Documentada. Consulta individual sin ejecutar. [Fuente](https://www.google.com/intl/en_es/search/howsearchworks/) |
| 1 | 002 · [Bing](https://bing.com) | términos y dominio → páginas en el índice de Bing | Consulta web gratuita | IP ES sin ensayo / Web pública internacional, índice parcial | Documentada. Consulta individual sin ejecutar. [Dirección consultada](https://bing.com) |
| 1 | 003 · [DuckDuckGo](https://duckduckgo.com) | nombre o frase → enlaces públicos en sus fuentes de búsqueda | Consulta web gratuita | IP ES sin ensayo / Web pública internacional, índice parcial | Documentada. Consulta individual sin ejecutar. [Fuente](https://safe.duckduckgo.com/duckduckgo-help-pages/get-duckduckgo/how-much-does-duckduckgo-cost) |
| 1 | 004 · [Yandex Search](https://yandex.com) | texto o dominio → páginas indexadas | Consulta web gratuita | IP ES sin ensayo / Web pública internacional, índice parcial | Documentada. Consulta individual sin ejecutar. [Fuente](https://yandex.com/support/search/en/) |
| 1 | 006 · [impersonal.me](https://impersonal.me) (Google search as different locations) | consulta y país → vista previa regional; comprobar la URL en el sitio original | Vista previa geolocalizada gratuita, sin enlaces clicables | IP ES sin ensayo / Ubicación elegida, sin garantía de reproducir una sesión española | Documentada. Sin ejecución individual. [Fuente](https://www.impersonal.me/) · [Detalle](https://impersonal.me/) |

## Recuperar y conservar publicaciones

SingleFile conserva un documento individual. Hunchly añade captura durante la navegación y, en su edición de pago, gestión de casos.

| Bloque | Herramienta y URL oficial o referencia original | Dato de entrada → resultado útil | Coste y límites | Acceso desde España / cobertura | Verificación y fuente |
|---|---|---|---|---|---|
| 1 | 007 · [Wayback Machine](https://web.archive.org) (waybackmachine) | URL de publicación o biografía → versión archivada y fecha de observación | Lectura gratuita | IP ES sin ensayo / URL archivadas internacionalmente, lagunas por sitio | Documentada la consulta de capturas. Disponibilidad de la captura de control sin confirmar. [Fuente](https://archivesupport.zendesk.com/hc/en-us/articles/360004651732-Using-The-Wayback-Machine) · [Detalle](https://web.archive.org/) |
| 1 | 008 · [SingleFile](https://github.com/gildas-lormeau/SingleFile) | página abierta → copia HTML local | Extensión libre, instalación local | Local / Cualquier página accesible al navegador | Documentada. Consulta individual sin ejecutar. [Fuente](https://github.com/gildas-lormeau/singlefile) |
| 1 | 009 · [Hunchly](https://hunch.ly) (hunch.ly) | página → captura local; gestión de casos y organización avanzada en Classic | Basic gratuito sin caducidad para capturas. Classic 149 €/año. | IP ES sin ensayo / Local, independiente del país | Documentada la diferencia entre captura y gestión de casos. [Fuente](https://support.hunch.ly/article/130-hunchly-basic) · [Detalle](https://hunch.ly/pricing) |
| 1 | 010 · [Google Sheets](https://sheets.google.com) | fuentes → bitácora compartida o plantilla de variantes | Edición web gratuita con cuenta. Escritorio Excel sujeto a licencia | IP ES sin ensayo / Sin dependencia del país de los datos | Documentada. Consulta individual sin ejecutar. [Fuente](https://workspace.google.com/products/sheets/?hl=en) |
| 1 | 011 · [Microsoft Excel](https://microsoft.com/es-es/microsoft-365/excel) (Hoja de cálculo) | fuentes → bitácora o tabla de variantes local | Edición web gratuita con cuenta. Escritorio Excel sujeto a licencia | Local / Sin dependencia del país de los datos | Documentada. Consulta individual sin ejecutar. [Fuente](https://www.microsoft.com/es-es/microsoft-365/excel?msockid=256d7d2e530b68dc16f16b5852866915) |

## Elegir fuentes y relacionar hallazgos

| Bloque | Herramienta y URL oficial o referencia original | Dato de entrada → resultado útil | Coste y límites | Acceso desde España / cobertura | Verificación y fuente |
|---|---|---|---|---|---|
| 1 | 012 · [OSINT Framework](https://osintframework.com) | tipo de identificador → directorio temático | Consulta libre del índice | IP ES sin ensayo / Recursos internacionales, cada destino tiene sus límites | Documentada. Consulta individual sin ejecutar. [Fuente](https://digitalforensictool.org/tools/osint-framework.html) |
| 1 | 013 · [OSINT4ALL](https://start.me/p/L1rEYQ/osint4all) | tema → colección de recursos externos | Consulta libre del índice | IP ES sin ensayo / Recursos internacionales, cada destino tiene sus límites | Documentada. Consulta individual sin ejecutar. [Dirección consultada](https://start.me/p/L1rEYQ/osint4all) |
| 1 | 014 · [SpiderFoot](https://github.com/smicallef/spiderfoot) | identificador → relaciones según módulos y proveedores habilitados | Software abierto. Algunas fuentes requieren claves o cuotas propias | Local / Uso local, cobertura por fuente | Documentada en el proyecto. Disponibilidad por módulo o plataforma sin probar. [Fuente](https://github.com/smicallef/spiderfoot/blob/master/LICENSE) |
| 1 | 015 · [Recon-ng](https://github.com/lanmaster53/recon-ng) | fuentes seleccionadas → observaciones en un espacio de trabajo | Software abierto. Algunas fuentes requieren claves o cuotas propias | Local / Uso local, cobertura por fuente | Documentada en el proyecto. Disponibilidad por módulo o plataforma sin probar. [Fuente](https://github.com/lanmaster53/recon-ng/blob/master/recon-ng) |
| 1 | 016 · [Maltego](https://maltego.com) | entidades documentadas → grafo con procedencia por relación | Basic 0 €/año, Graph Community Edition. Revisar licencia empresarial | IP ES sin ensayo / Grafo local o datos de los proveedores contratados | Documentada. Consulta individual sin ejecutar. [Fuente](https://www.maltego.com/pricing/) |

## Interpretar variantes y origen estadístico de un nombre

| Bloque | Herramienta y URL oficial o referencia original | Dato de entrada → resultado útil | Coste y límites | Acceso desde España / cobertura | Verificación y fuente |
|---|---|---|---|---|---|
| 1 | 022 · [NamSor](https://namsor.app) (namesor.app) | nombre → estimación estadística de origen, insuficiente para atribución individual | Cuenta, 2.500 créditos/mes, hasta 250 análisis de origen | IP ES sin ensayo / Internacional, estimaciones dependientes del modelo | Documentada. Consulta individual sin ejecutar. [Fuente](https://namsor.app/faq/) |

## Consultar directorios de personas por jurisdicción

| Bloque | Herramienta y URL oficial o referencia original | Dato de entrada → resultado útil | Coste y límites | Acceso desde España / cobertura | Verificación y fuente |
|---|---|---|---|---|---|
| 3 | 026 · [TruePeopleSearch](https://truepeoplesearch.com) | nombre y estado → ficha agregada de registros estadounidenses | Consulta básica gratuita | IP ES sin ensayo / Registros de adultos de EE. UU. | Documentada. Consulta individual sin ejecutar. [Fuente](https://play.google.com/store/apps/details?id=com.freedataservices.truepeoplesearch) |

**Pendientes de verificar** (fuera del ranking).

| Bloque | Herramienta y URL oficial o referencia original | Dato de entrada → resultado útil | Coste y límites | Acceso desde España / cobertura | Verificación y fuente |
|---|---|---|---|---|---|
| — | 025 · [XLEK](https://xlek.com) | nombre o teléfono → ficha agregada que requiere fuente primaria | Consulta gratuita descrita por fuentes secundarias; condiciones actuales pendientes | IP ES sin ensayo / EE. UU. según inventario o mercado descrito. Alcance y acceso español pendientes | Sin verificar para el bloque. No se confirmó la función en la dirección indicada. [Fuente](https://sur.ly/i/xlek.com/) |
| — | 027 · [Newber](https://newber.com) (newber.com) | nombre original dudoso, posible confusión con Nuwber | Sin verificar | IP ES sin ensayo / Cobertura sin verificar | Sin verificar para el bloque. No se confirmó la función en la dirección indicada. [Dirección consultada](https://newber.com) |
| — | 028 · [Nuwber](https://nuwber.com) | nombre o teléfono → ficha agregada que requiere fuente primaria | Informe detallado históricamente de pago; precio actual pendiente | IP ES sin ensayo / EE. UU. según inventario o mercado descrito. Alcance y acceso español pendientes | Sin verificar para el bloque. No se confirmó la función en la dirección indicada. [Fuente](https://www.classaction.org/media/poppenhouse-et-al-v-nuwber-inc.pdf#page=2) |
| — | 029 · [FastPeopleSearch](https://fastpeoplesearch.com) | nombre o teléfono → ficha agregada que requiere fuente primaria | Consulta gratuita descrita por fuentes secundarias; condiciones actuales pendientes | IP ES sin ensayo / EE. UU. según inventario o mercado descrito. Alcance y acceso español pendientes | Sin verificar para el bloque. No se confirmó la función en la dirección indicada. [Fuente](https://com.lullar.com/en/guide/fastpeoplesearch-alternatives-2026) |
| — | 030 · [FastBackgroundSearch](https://fastbackgroundsearch.com) | mantener separado de FastBackgroundCheck hasta confirmar | Sin verificar | IP ES sin ensayo / EE. UU. según inventario o mercado descrito. Alcance y acceso español pendientes | Sin verificar para el bloque. No se confirmó la función en la dirección indicada. [Dirección consultada](https://fastbackgroundsearch.com) |
| — | 031 · [FastBackgroundCheck](https://fastbackgroundcheck.com) | nombre o teléfono → ficha agregada que requiere fuente primaria | Sin verificar | IP ES sin ensayo / EE. UU. según inventario o mercado descrito. Alcance y acceso español pendientes | Sin verificar para el bloque. Se localizó una descripción o interfaz. Quedan por acreditar resultado útil, coste efectivo o cobertura. [Fuente](https://www.fastbackgroundcheck.com/terms) · [Detalle](https://pro.fastbackgroundcheck.com/pricing) |
| — | 032 · [That’sThem](https://thatsthem.com) (ThatsThem) | nombre o teléfono → ficha agregada que requiere fuente primaria | Sin verificar | IP ES sin ensayo / EE. UU. según inventario o mercado descrito. Alcance y acceso español pendientes | Sin verificar para el bloque. No se confirmó la función en la dirección indicada. [Dirección consultada](https://thatsthem.com) |
| — | 033 · [Radaris](https://radaris.com) | nombre o teléfono → ficha agregada que requiere fuente primaria | Sin verificar | IP ES sin ensayo / EE. UU. según inventario o mercado descrito. Alcance y acceso español pendientes | Sin verificar para el bloque. No se confirmó la función en la dirección indicada. [Dirección consultada](https://radaris.com) |

## Buscar referencias en directorios agregados

**Pendientes de verificar** (fuera del ranking).

| Bloque | Herramienta y URL oficial o referencia original | Dato de entrada → resultado útil | Coste y límites | Acceso desde España / cobertura | Verificación y fuente |
|---|---|---|---|---|---|
| — | 034 · [DOBsearch](https://dobsearch.com) | nombre personal o comercial → referencias de directorio según modalidad | Sin verificar | IP ES sin ensayo / Cobertura sin verificar | Sin verificar para el bloque. Se documentan búsquedas de personas y empresas. Acceso a la ficha española sin verificar. [Fuente](https://www.dobsearch.com/) |
| — | 035 · [ClustrMaps](https://clustrmaps.com) | nombre o teléfono → ficha agregada que requiere fuente primaria | Sin verificar | IP ES sin ensayo / Orientación estadounidense según inventario, cobertura española no comprobada. | Sin verificar para el bloque. No se confirmó la función en la dirección indicada. [Dirección consultada](https://clustrmaps.com) |

## Localizar índices electorales y referencias públicas estadounidenses

| Bloque | Herramienta y URL oficial o referencia original | Dato de entrada → resultado útil | Coste y límites | Acceso desde España / cobertura | Verificación y fuente |
|---|---|---|---|---|---|
| 3 | 036 · [VoterRecords](https://voterrecords.com) | jurisdicción → registro o índice público | Gratuito según fuente secundaria | IP ES sin ensayo / Censos de determinados estados de EE. UU. | Documentada. Sin ejecución individual. [Fuente](https://osinttools.io/tools/voterrecords/) |
| 3 | 037 · [VoteRef](https://voteref.com) | nombre y estado → posible entrada de censo según versión del padrón | Consulta pública básica | IP ES sin ensayo / Estados Unidos, por estado y colección | Documentada. La disponibilidad varía por jurisdicción. [Fuente](https://voteref.com/) |

## Localizar directorios de registros públicos por jurisdicción

| Bloque | Herramienta y URL oficial o referencia original | Dato de entrada → resultado útil | Coste y límites | Acceso desde España / cobertura | Verificación y fuente |
|---|---|---|---|---|---|
| 3 | 038 · [Black Book Online](https://blackbookonline.info) | jurisdicción → directorio de registros públicos de varias clases | Directorio gratuito, condiciones propias de la fuente final | IP ES sin ensayo / Estados Unidos, por estado y colección | Documentada. La disponibilidad varía por jurisdicción. [Fuente](https://www.blackbookonline.info/customsearch.aspx) |

## Reconocer listas de eventos publicadas

| Bloque | Herramienta y URL oficial o referencia original | Dato de entrada → resultado útil | Coste y límites | Acceso desde España / cobertura | Verificación y fuente |
|---|---|---|---|---|---|
| 3 | 043 · [Target Registry](https://target.com/registry-kiosk) | evento divulgado → lista pública si sus titulares la han compartido | Registro básico gratuito | IP ES sin ensayo / Listas de clientes del comercio estadounidense | Documentada en la ayuda de Target. Una lista puede ser privada. [Fuente](https://www.target.com/help/articles/registries-lists/manage-your-registry) |

**Pendientes de verificar** (fuera del ranking).

| Bloque | Herramienta y URL oficial o referencia original | Dato de entrada → resultado útil | Coste y límites | Acceso desde España / cobertura | Verificación y fuente |
|---|---|---|---|---|---|
| — | 039 · [Amazon Baby Registry](https://amazon.com/baby-reg/search-results) | nombre o enlace compartido → lista de nacimiento publicada por su creador | Sin verificar | IP ES sin ensayo / Cobertura sin verificar | Sin verificar para el bloque. No se confirmó la función en la dirección indicada. [Dirección consultada](https://amazon.com/baby-reg/search-results) |
| — | 040 · [Amazon Wedding Registry](https://amazon.com/wedding/search) | nombre o enlace compartido → lista de boda publicada por sus titulares | Sin verificar | IP ES sin ensayo / Cobertura sin verificar | Sin verificar para el bloque. No se confirmó la función en la dirección indicada. [Dirección consultada](https://amazon.com/wedding/search) |
| — | 041 · [MyRegistry](https://myregistry.com) | evento divulgado → lista pública si sus titulares la han compartido | Creación gratuita. Lectura condicionada a publicación | IP ES sin ensayo / Listas voluntarias, cobertura española sin medir | Sin verificar para el bloque. Documentada. Consulta individual sin ejecutar. [Fuente](https://customercare.myregistry.com/es/support/solutions/folders/48000363626) |
| — | 042 · [The Knot](https://theknot.com) | evento → página de boda publicada | Creación gratuita. Lectura condicionada a publicación | IP ES sin ensayo / Listas voluntarias, cobertura española sin medir | Sin verificar para el bloque. Documentada. Consulta individual sin ejecutar. [Fuente](https://helpcenter.theknot.com/hc/en-us/articles/360042205912-What-is-Membership) |

## Reconocer plataformas con visibilidad limitada

| Bloque | Herramienta y URL oficial o referencia original | Dato de entrada → resultado útil | Coste y límites | Acceso desde España / cobertura | Verificación y fuente |
|---|---|---|---|---|---|
| 1 | 058 · [WhatsApp](https://whatsapp.com) | contacto profesional publicado → canal de contacto declarado | Lectura básica gratuita según visibilidad. Algunas vistas requieren cuenta | IP ES sin ensayo / Perfiles o canales publicados, incluidos españoles | Documentada la plataforma. Una página privada o sin indexar puede quedar fuera. [Fuente](https://faq.whatsapp.com/494964175875406/?cms_platform=android&locale=el_GR) |
| 1 | 059 · [Viber](https://viber.com) | enlace público → canal de mensajería declarado | Lectura básica gratuita según visibilidad. Algunas vistas requieren cuenta | IP ES sin ensayo / Perfiles o canales publicados, incluidos españoles | Documentada la plataforma. Una página privada o sin indexar puede quedar fuera. [Fuente](https://www.viber.com/en/features/) |
| 4 | 061 · [Skype](https://support.microsoft.com/skype) | número → antigua comprobación de presencia en Skype de consumo | Servicio de consumo retirado | IP ES sin ensayo / Retirada general | Retirada documentada por Microsoft el 2025-05-05. WhatsApp o Viber solo sirven para enlaces que su titular haya publicado. [Fuente](https://support.microsoft.com/en-us/skype/skype-is-retiring-in-may-2025-what-you-need-to-know) · [Detalle](https://support.microsoft.com/es-es/skype/contact-skype-support) |

**Pendientes de verificar** (fuera del ranking).

| Bloque | Herramienta y URL oficial o referencia original | Dato de entrada → resultado útil | Coste y límites | Acceso desde España / cobertura | Verificación y fuente |
|---|---|---|---|---|---|
| — | 060 · [viber.click](https://viber.click) | enlace telefónico → apertura de Viber según el hilo, servicio distinto | Sin verificar | IP ES sin ensayo / Cobertura sin verificar | Sin verificar para el bloque. Se localizó una descripción o interfaz. Quedan por acreditar resultado útil, coste efectivo o cobertura. [Fuente](https://viber.click/) |

## Interpretar plataformas citadas como ejemplo de alias

**Pendientes de verificar** (fuera del ranking).

| Bloque | Herramienta y URL oficial o referencia original | Dato de entrada → resultado útil | Coste y límites | Acceso desde España / cobertura | Verificación y fuente |
|---|---|---|---|---|---|
| — | 062 · [Tinder](https://tinder.com) | perfil en aplicación de citas, visibilidad condicionada | Sin verificar | IP ES sin ensayo / Cobertura sin verificar | Sin verificar para el bloque. Se localizó una descripción o interfaz. Quedan por acreditar resultado útil, coste efectivo o cobertura. [Fuente](https://www.help.tinder.com/hc/es-es/articles/46499067265037-Buscar) |
| — | 063 · [XVideos](https://xvideos.com) | plataforma citada como ejemplo de alias, sin atribución por coincidencia | Sin verificar | IP ES sin ensayo / Cobertura sin verificar | Sin verificar para el bloque. Plataforma mencionada como ejemplo. El alias o una brecha no acreditan actividad personal. [Dirección consultada](https://xvideos.com) |

## Formular hipótesis de correo profesional

| Bloque | Herramienta y URL oficial o referencia original | Dato de entrada → resultado útil | Coste y límites | Acceso desde España / cobertura | Verificación y fuente |
|---|---|---|---|---|---|
| 1 | 069 · [Email Permutator (Metric Sparrow)](https://metricsparrow.com/toolkit/email-permutator/) | nombre y dominio → combinaciones hipotéticas | Formulario público | IP ES sin ensayo / Combinaciones sintácticas independientes del país | Documentada. Consulta individual sin ejecutar. [Fuente](https://metricsparrow.com/toolkit/email-permutator/) |

**Pendientes de verificar** (fuera del ranking).

| Bloque | Herramienta y URL oficial o referencia original | Dato de entrada → resultado útil | Coste y límites | Acceso desde España / cobertura | Verificación y fuente |
|---|---|---|---|---|---|
| — | 070 · Nam | nombre y apellidos → combinaciones según la charla, identidad sin resolver | Sin verificar | IP ES sin ensayo / Cobertura sin verificar | Sin verificar para el bloque. NAMINT coincide con la función descrita; la ponencia no permite confirmar que sea el nombre pronunciado. [Fuente](https://osinttools.io/tools/namint/) |
| — | 275 · Nam2 | nombre y apellidos → combinaciones supuestas. No hay evidencia de si es un alias de Nam o una versión distinta. | Sin verificar | IP ES sin ensayo / Sin verificar | Sin verificar para el bloque. NAMINT coincide con la función descrita; la ponencia no permite confirmar que sea el nombre pronunciado. [Fuente](https://osinttools.io/tools/namint/) |

## Consultar registros de exposición ya notificada

| Bloque | Herramienta y URL oficial o referencia original | Dato de entrada → resultado útil | Coste y límites | Acceso desde España / cobertura | Verificación y fuente |
|---|---|---|---|---|---|
| 1 | 134 · [Have I Been Pwned](https://haveibeenpwned.com) (HaveIbeenPwned) | buzón propio o autorizado → aviso de exposición. Excluido de la atribución de identidades | Consulta individual gratuita. Brechas sensibles requieren verificación del correo | IP ES sin ensayo / Brechas notificadas al servicio, cobertura internacional | Documentada. Una aparición no acredita conducta ni control actual del buzón. [Fuente](https://haveibeenpwned.com/FAQs) · [Detalle](https://haveibeenpwned.com/Subscription) |

**Pendientes de verificar** (fuera del ranking).

| Bloque | Herramienta y URL oficial o referencia original | Dato de entrada → resultado útil | Coste y límites | Acceso desde España / cobertura | Verificación y fuente |
|---|---|---|---|---|---|
| — | 135 · [Pentester.com](https://pentester.com) (app.pentester.com) | servicio de exposición → informes según acceso, solo documentación | Escaneo inicial gratis según el proveedor, funciones de gestión de pago | IP ES sin ensayo / Cobertura española y modo estrictamente pasivo sin confirmar | Sin verificar para el bloque. Documentados los planes. Se excluye lanzar escaneos o consultar datos filtrados. [Fuente](https://www.pentester.com/pricing) |

## Contrastar menciones en listas e investigaciones publicadas

| Bloque | Herramienta y URL oficial o referencia original | Dato de entrada → resultado útil | Coste y límites | Acceso desde España / cobertura | Verificación y fuente |
|---|---|---|---|---|---|
| 1 | 141 · [ICIJ Offshore Leaks](https://offshoreleaks.icij.org) | mención publicada → papel atribuido en investigación editorial y fecha | Consulta pública del proyecto | IP ES sin ensayo / Investigaciones internacionales. Solo entidades incluidas en la colección | Documentada la consulta de relaciones ya publicadas por ICIJ. Comprueba el documento editorial y la fecha; no uses descargas de filtraciones. [Fuente](https://offshoreleaks.icij.org/pages/howtouse) |
| 1 | 142 · [OpenSanctions](https://opensanctions.org) | nombre y contexto → candidatos; cotejar lista emisora y datos públicos pertinentes | Datos gratuitos en uso no comercial, licencia comercial según uso | IP ES sin ensayo / Jurisdicciones de las listas fuente | Documentada. Consulta individual sin ejecutar. [Fuente](https://www.opensanctions.org/docs/commercial/exemption/) |

## Contextualizar reputación comercial y laboral

**Pendientes de verificar** (fuera del ranking).

| Bloque | Herramienta y URL oficial o referencia original | Dato de entrada → resultado útil | Coste y límites | Acceso desde España / cobertura | Verificación y fuente |
|---|---|---|---|---|---|
| — | 144 · [Glassdoor](https://glassdoor.es) (glassdor) | empresa → opiniones laborales y ofertas, con fecha y sesgos por muestra | Sin verificar | IP ES sin ensayo / Cobertura sin verificar | Sin verificar para el bloque. Se localizó una descripción o interfaz. Quedan por acreditar resultado útil, coste efectivo o cobertura. [Fuente](https://www.glassdoor.es/about/) |

## Comprobar registro del dominio y cambios históricos

ICANN Lookup ofrece el registro vigente por RDAP. Un servidor WHOIS puede dejar de responder aunque el dominio siga registrado.

| Bloque | Herramienta y URL oficial o referencia original | Dato de entrada → resultado útil | Coste y límites | Acceso desde España / cobertura | Verificación y fuente |
|---|---|---|---|---|---|
| 1 | 148 · [ICANN Lookup](https://lookup.icann.org) | dominio enlazado desde una biografía → registro y fechas, campos personales pueden estar ocultos | Consulta pública gratuita. Campos sujetos a publicación | IP ES sin ensayo / Según extensión, registro y protocolo | Documentada. Consulta individual sin ejecutar. [Fuente](https://www.icann.org/en/contracted-parties/registry-operators/registration-data-access-protocol/information-for-rdap-users-31-08-2018-en) · [Detalle](https://lookup.icann.org/) |
| 1 | 149 · [whois](https://manpages.debian.org/whois/whois.1.en.html) | dominio → respuesta del servidor WHOIS, según extensión | Consulta pública gratuita. Campos sujetos a publicación | Local / Según extensión, registro y protocolo | Documentada. Consulta individual sin ejecutar. [Fuente](https://packages.debian.org/stable/whois) |

## Recuperar el historial de registro de un dominio

| Bloque | Herramienta y URL oficial o referencia original | Dato de entrada → resultado útil | Coste y límites | Acceso desde España / cobertura | Verificación y fuente |
|---|---|---|---|---|---|
| 1 | 150 · [Whoxy WHOIS History](https://whoxy.com/whois-history) | dominio → registrador, fechas o histórico | Archivo web gratuito, API por consumo | IP ES sin ensayo / Dominios observados por el proveedor | Documentada. Consulta individual sin ejecutar. [Fuente](https://www.whoxy.com/archive.php) |
| 1 | 151 · [WhoisXML API · WHOIS History Search](https://tools.whoisxmlapi.com/whois-history-search) | dominio → registrador, fechas o histórico | Cuenta con 500 créditos iniciales. API histórica 50 créditos/consulta, inversa 1 crédito/consulta. | IP ES sin ensayo / Dominios y campos presentes en la colección | Documentada. Consulta individual sin ejecutar. [Fuente](https://whois-history.whoisxmlapi.com/api/pricing) |

## Elegir la interfaz de investigación de dominios

| Bloque | Herramienta y URL oficial o referencia original | Dato de entrada → resultado útil | Coste y límites | Acceso desde España / cobertura | Verificación y fuente |
|---|---|---|---|---|---|
| 1 | 153 · [WhoisXML API · Domain Research Suite (DRS)](https://drs.whoisxmlapi.com) | dominio → consola con búsquedas históricas e inversas | Cuenta con 500 créditos iniciales. API histórica 50 créditos/consulta, inversa 1 crédito/consulta. | IP ES sin ensayo / Dominios y campos presentes en la colección | Documentada. Consulta individual sin ejecutar. [Fuente](https://drs.whoisxmlapi.com/pricing) |

**Pendientes de verificar** (fuera del ranking).

| Bloque | Herramienta y URL oficial o referencia original | Dato de entrada → resultado útil | Coste y límites | Acceso desde España / cobertura | Verificación y fuente |
|---|---|---|---|---|---|
| — | 152 · [WhoisXML API · Tools](https://tools.whoisxmlapi.com) | tipo de consulta → catálogo de interfaces y condiciones | Consulta en DRS por créditos. Interfaz antigua sin confirmar | IP ES sin ensayo / Según registro y colección | Sin verificar para el bloque. No se confirmó la función en la dirección indicada. [Fuente](https://drs.whoisxmlapi.com/whois-history) |

## Relacionar dominios por datos publicados de registro

| Bloque | Herramienta y URL oficial o referencia original | Dato de entrada → resultado útil | Coste y límites | Acceso desde España / cobertura | Verificación y fuente |
|---|---|---|---|---|---|
| 1 | 154 · [WhoisXML API · Reverse WHOIS Search / tools.whoisxmlapi.com/reverse-whois-search](https://reverse-whois.whoisxmlapi.com) | dato de registro publicado → dominios que comparten ese valor | Cuenta con 500 créditos iniciales. API histórica 50 créditos/consulta, inversa 1 crédito/consulta. | IP ES sin ensayo / Dominios y campos presentes en la colección | Documentada. Consulta individual sin ejecutar. [Fuente](https://reverse-whois.whoisxmlapi.com/api/pricing) |

**Pendientes de verificar** (fuera del ranking).

| Bloque | Herramienta y URL oficial o referencia original | Dato de entrada → resultado útil | Coste y límites | Acceso desde España / cobertura | Verificación y fuente |
|---|---|---|---|---|---|
| — | 156 · [OSINT.SH Reverse WHOIS](https://osint.sh/reversewhois/) | campo público del registro → posibles dominios relacionados | Sin verificar | IP ES sin ensayo / Cobertura sin verificar | Sin verificar para el bloque. Se localizó una descripción o interfaz. Quedan por acreditar resultado útil, coste efectivo o cobertura. [Fuente](https://osint.sh/) · [Detalle](https://osint.sh/reversewhois/) |

## Buscar dominios por una palabra publicada

**Pendientes de verificar** (fuera del ranking).

| Bloque | Herramienta y URL oficial o referencia original | Dato de entrada → resultado útil | Coste y límites | Acceso desde España / cobertura | Verificación y fuente |
|---|---|---|---|---|---|
| — | 155 · [OSINT.SH Domain](https://osint.sh/domain/) | palabra clave → dominios que la contienen | Sin verificar | IP ES sin ensayo / Cobertura sin verificar | Sin verificar para el bloque. Formulario documentado. Sin prueba de resultado ni tarifa web. [Fuente](https://osint.sh/domain/) |

## Evaluar automatización histórica de una cuenta

| Bloque | Herramienta y URL oficial o referencia original | Dato de entrada → resultado útil | Coste y límites | Acceso desde España / cobertura | Verificación y fuente |
|---|---|---|---|---|---|
| 4 | 186 · [Botometer](https://botometer.iuni.iu.edu) | cuenta → puntuación histórica según edición | Sin cálculo actual | IP ES sin ensayo / Archivo de cuentas observadas hasta mayo de 2023 | Documentada. El mantenedor retiró la puntuación en vivo. Botometer X solo muestra resultados históricos precalculados. [Fuente](https://osome.iu.edu/research/blog/introducing-botometer-x) |

**Pendientes de verificar** (fuera del ranking).

| Bloque | Herramienta y URL oficial o referencia original | Dato de entrada → resultado útil | Coste y límites | Acceso desde España / cobertura | Verificación y fuente |
|---|---|---|---|---|---|
| — | 185 · [Botcheck.me](https://botcheck.me) | alias de X → antigua estimación de automatización, vigencia desconocida | Sin verificar | IP ES sin ensayo / Cobertura sin verificar | Sin verificar para el bloque. No se confirmó la función en la dirección indicada. [Fuente](https://www.saashub.com/botcheck-me-status) |

## Reconstruir publicaciones y cambios en redes

| Bloque | Herramienta y URL oficial o referencia original | Dato de entrada → resultado útil | Coste y límites | Acceso desde España / cobertura | Verificación y fuente |
|---|---|---|---|---|---|
| 1 | 191 · [Who Posted What](https://whopostedwhat.com) | palabra y ventana temporal → consultas en varias redes; algunas usan índices externos | Dos búsquedas gratis. Plan desde 10 €/mes sin IVA | IP ES sin ensayo / 22 plataformas, dependencia de sus índices y filtros | Documentada. Consulta individual sin ejecutar. [Fuente](https://www.whopostedwhat.com/plans/) |
| 1 | 195 · [Instaloader](https://instaloader.github.io) | perfil público → material publicado, sujeto a límites de Instagram | Software abierto. Acceso público condicionado por Instagram | Local / Publicaciones según visibilidad y límites de la plataforma | Documentada. Consulta individual sin ejecutar. [Fuente](https://instaloader.github.io/installation.html) |
| 4 | 193 · Removeddit · `removeddit.com` | permalink de Reddit → antigua copia de comentarios eliminados | Función original retirada de la URL | IP ES sin ensayo / Retirada en la URL histórica | Documentada. La URL histórica redirige a una página de casinos. Alternativa parcial: Wayback Machine cuando preservó la publicación. Inventario (URL conservada como texto) |
| 4 | 194 · SearchUsers · `searchusers.com` | alias → antiguo buscador de usuarios de Instagram | Función original retirada de la URL | IP ES sin ensayo / Retirada en la URL histórica | Documentada. El dominio está en venta en Atom. Alternativa parcial: búsqueda de páginas públicas de Instagram en Google. Inventario (URL conservada como texto) |

**Pendientes de verificar** (fuera del ranking).

| Bloque | Herramienta y URL oficial o referencia original | Dato de entrada → resultado útil | Coste y límites | Acceso desde España / cobertura | Verificación y fuente |
|---|---|---|---|---|---|
| — | 187 · [Twayback Machine](https://staringspolite.github.io/twayback-machine) (Twitter waybackmachine) | cuenta → búsqueda de capturas en Internet Archive | Sin verificar | IP ES sin ensayo / Cobertura sin verificar | Sin verificar para el bloque. No se confirmó la función en la dirección indicada. [Dirección consultada](https://staringspolite.github.io/twayback-machine) |
| — | 188 · [Twint](https://github.com/twintproject/twint) | consulta → recopilación histórica de tuits | Repositorio abierto archivado | IP ES sin ensayo / Twitter histórico | Sin verificar para el bloque. Archivo documentado. Sin prueba de funcionamiento actual del recopilador. [Fuente](https://github.com/twintproject/twint/blob/master/README.md?plain=1) |
| — | 189 · [Spoonbill](https://spoonbill.io) | cuenta → cambios de biografía según inventario | Sin verificar | IP ES sin ensayo / Cobertura sin verificar | Sin verificar para el bloque. No se confirmó la función en la dirección indicada. [Fuente](https://bprd.mha.gov.in/uploads/pdf/202204050418003682055mannualonSOCMINTforLEAs.pdf#page=49) |
| — | 190 · [StalkFace](https://stalkface.com/en) | perfil de Facebook → búsqueda de menciones según inventario | Sin verificar | IP ES sin ensayo / Cobertura sin verificar | Sin verificar para el bloque. Se localizó una descripción o interfaz. Quedan por acreditar resultado útil, coste efectivo o cobertura. [Fuente](https://stalkface.com/en/facebook-anonymous-profile-viewer/) |
| — | 192 · [Resavr](https://resavr.com) | publicación de Reddit → posibles comentarios archivados | Sin verificar | IP ES sin ensayo / Cobertura sin verificar | Sin verificar para el bloque. No se confirmó la función en la dirección indicada. [Dirección consultada](https://resavr.com) |
| — | 196 · [iGram](https://igram.io) | URL de publicación → descarga de contenido visible según servicio | Sin verificar | IP ES sin ensayo / Cobertura sin verificar | Sin verificar para el bloque. No se confirmó la función en la dirección indicada. [Dirección consultada](https://igram.io) |

## Contrastar referencias públicas sobre inmuebles

| Bloque | Herramienta y URL oficial o referencia original | Dato de entrada → resultado útil | Coste y límites | Acceso desde España / cobertura | Verificación y fuente |
|---|---|---|---|---|---|
| 3 | 197 · [BiggerPockets](https://biggerpockets.com) (biggerpockets.com/rei) | mercado → información y comunidad de inversión inmobiliaria | Ficha y contenido básicos, ampliación por suscripción | IP ES sin ensayo / Mercados inmobiliarios de EE. UU. | Documentada. Sin ejecución individual. [Fuente](https://www.biggerpockets.com/markets) · [Detalle](https://www.biggerpockets.com/membership-types?return_to=https%3A%2F%2Fwww.biggerpockets.com%2Fblog%2Fnew-feature-comparison-data-airbnb-revenue) |
| 3 | 198 · [Redfin](https://redfin.com) | ubicación → anuncios y datos inmobiliarios según mercado | Lectura gratuita de anuncios, servicios adicionales aparte | IP ES sin ensayo / Mercado inmobiliario norteamericano, sin parque español equivalente | Documentada. Consulta individual sin ejecutar. [Fuente](https://www.redfin.com/about/data-quality-study) · [Detalle](https://support.redfin.com/hc/en-us/articles/360001433192-Buying-FAQ) |
| 3 | 199 · [Zillow](https://zillow.com) | ubicación → anuncios y estimaciones en su mercado | Lectura gratuita de anuncios, servicios adicionales aparte | IP ES sin ensayo / Mercado inmobiliario norteamericano, sin parque español equivalente | Documentada. Consulta individual sin ejecutar. [Fuente](https://www.zillow.com/us/) · [Detalle](https://www.zillow.com/news/understanding-how-zillows-marketplace-works/) |

## Interpretar referencias a vehículos sin atribuir un conductor

| Bloque | Herramienta y URL oficial o referencia original | Dato de entrada → resultado útil | Coste y límites | Acceso desde España / cobertura | Verificación y fuente |
|---|---|---|---|---|---|
| 1 | 203 · [CarNet.ai](https://carnet.ai) | fotografía de vehículo → familia, marca y modelo estimados, sin identificar conductor | Gratis en determinados usos personales, educativos o con atribución. API por cuota para otros | IP ES sin ensayo / Modelos reconocidos, sin base de titulares por país | Documentada. Consulta individual sin ejecutar. [Fuente](https://carnet.ai/faq) |
| 2 | 201 · [CARFAX / carfax.com](https://carfax.eu/es) | vehículo → informe histórico según mercado y registros disponibles | Informe individual europeo anunciado a 39,99 € IVA incluido. Ver precio aplicable al VIN | IP ES sin ensayo / España mediante la edición europea, historial según vehículo | Documentada. Consulta individual sin ejecutar. [Fuente](https://www.carfax.eu/pricing) · [Detalle](https://support.carfax.com/article/can-i-get-free-carfax-vehicle-history-reports/) |
| 3 | 200 · [InfoTracer](https://infotracer.com) | identificador → informes agregados según jurisdicción | Informe de pago, tarifa final sin confirmar | IP ES sin ensayo / Registros públicos de EE. UU. | Documentada. Sin ejecución individual. [Fuente](https://osinttools.io/tools/infotracer/) |
| 3 | 202 · [FindByPlate](https://findbyplate.com) | matrícula y jurisdicción → aportaciones o referencias según país | Consulta básica gratuita | IP ES sin ensayo / Principalmente matrículas de EE. UU. por estado | Documentada. Consulta individual sin ejecutar. [Fuente](https://findbyplate.com/) |

**Pendientes de verificar** (fuera del ranking).

| Bloque | Herramienta y URL oficial o referencia original | Dato de entrada → resultado útil | Coste y límites | Acceso desde España / cobertura | Verificación y fuente |
|---|---|---|---|---|---|
| — | 204 · [O’Reilly Auto Parts](https://oreillyauto.com) | vehículo → compatibilidad de repuestos, valor limitado para OSINT | Sin verificar | IP ES sin ensayo / Cobertura sin verificar | Sin verificar para el bloque. Se localizó una descripción o interfaz. Quedan por acreditar resultado útil, coste efectivo o cobertura. [Fuente](https://www.oreillyauto.com/store-services) |

## Interpretar avisos públicos y denuncias

| Bloque | Herramienta y URL oficial o referencia original | Dato de entrada → resultado útil | Coste y límites | Acceso desde España / cobertura | Verificación y fuente |
|---|---|---|---|---|---|
| 3 | 205 · [NSOPW](https://nsopw.gov) (nsopv.gov) | jurisdicción estadounidense → índice oficial de registros participantes, con condiciones estatales | Consulta pública gratuita | IP ES sin ensayo / EE. UU., territorios, DC y jurisdicciones tribales | Documentada. Consulta individual sin ejecutar. [Fuente](https://www.nsopw.gov/faqs) |

**Pendientes de verificar** (fuera del ranking).

| Bloque | Herramienta y URL oficial o referencia original | Dato de entrada → resultado útil | Coste y límites | Acceso desde España / cobertura | Verificación y fuente |
|---|---|---|---|---|---|
| — | 206 · [CrimeReports](https://crimereports.com) | ubicación → incidentes policiales publicados por organismos participantes | Sin verificar | IP ES sin ensayo / Cobertura sin verificar | Sin verificar para el bloque. No se confirmó la función en la dirección indicada. [Fuente](https://www.tysonsreporter.com/2020/12/14/fairfax-county-police-neighborhood-crime-map-takes-on-new-name/) |
| — | 207 · [ScamDigger](https://scamdigger.com) | referencia → denuncias de terceros, sin atribución automática | Sin verificar | IP ES sin ensayo / Cobertura sin verificar | Sin verificar para el bloque. Se localizó una descripción o interfaz. Quedan por acreditar resultado útil, coste efectivo o cobertura. [Fuente](https://scamdigger.com/) |

## Contrastar actividad pública en Bitcoin

| Bloque | Herramienta y URL oficial o referencia original | Dato de entrada → resultado útil | Coste y límites | Acceso desde España / cobertura | Verificación y fuente |
|---|---|---|---|---|---|
| 1 | 208 · [BitRef](https://bitref.com) | dirección publicada voluntariamente → movimientos visibles, sin atribución de identidad civil | Explorador o consulta básica pública, extras según servicio | IP ES sin ensayo / Cadena Bitcoin, sin jurisdicción del titular | Documentada. Consulta individual sin ejecutar. [Fuente](https://bitref.com/security/) |
| 1 | 209 · [BitcoinWhosWho](https://bitcoinwhoswho.com) | dirección → referencias y etiquetas aportadas | Explorador o consulta básica pública, extras según servicio | IP ES sin ensayo / Cadena Bitcoin, sin jurisdicción del titular | Documentada. Consulta individual sin ejecutar. [Fuente](https://www.bitcoinwhoswho.com/webappearance) |

**Pendientes de verificar** (fuera del ranking).

| Bloque | Herramienta y URL oficial o referencia original | Dato de entrada → resultado útil | Coste y límites | Acceso desde España / cobertura | Verificación y fuente |
|---|---|---|---|---|---|
| — | 210 · [Onchain Industries](https://onchain.industries) | identificador → resultados según módulos disponibles | Sin verificar | IP ES sin ensayo / Cobertura sin verificar | Sin verificar para el bloque. Sin evidencia de identidad con OSINT Industries; se conserva como entrada distinta. [Dirección consultada](https://onchain.industries) |

## Comprobar la naturaleza de un activo coleccionable de Telegram

**Pendientes de verificar** (fuera del ranking).

| Bloque | Herramienta y URL oficial o referencia original | Dato de entrada → resultado útil | Coste y límites | Acceso desde España / cobertura | Verificación y fuente |
|---|---|---|---|---|---|
| — | 211 · [Fragment](https://fragment.com) | alias o número coleccionable → ficha del activo, sin identificar al usuario | Sin verificar | IP ES sin ensayo / Activos coleccionables de Telegram en TON, independiente del prefijo español | Sin verificar para el bloque. Telegram documenta los coleccionables. Sin prueba de acceso al mercado desde España. [Fuente](https://core.telegram.org/api/fragment) |

## Preparar copias de trabajo de imágenes públicas

**Pendientes de verificar** (fuera del ranking).

| Bloque | Herramienta y URL oficial o referencia original | Dato de entrada → resultado útil | Coste y límites | Acceso desde España / cobertura | Verificación y fuente |
|---|---|---|---|---|---|
| — | 220 · [remove.bg](https://remove.bg) | elimina fondos, conservar original | Sin verificar | IP ES sin ensayo / Cobertura sin verificar | Sin verificar para el bloque. Documentada la edición. Conservar original y anotar transformación; precio de exportación según resolución. [Fuente](https://www.remove.bg/help/a/what-is-the-difference-between-the-free-plan-subscription-and-pay-as-you-go.iso) |
| — | 221 · [Let’s Enhance](https://letsenhance.io) | aumenta resolución con detalle inferido, nunca usar como evidencia original | Sin verificar | IP ES sin ensayo / Cobertura sin verificar | Sin verificar para el bloque. Documentada la edición. Conservar original y anotar transformación; precio de exportación según resolución. [Fuente](https://letsenhance.io/es/pricing) |

## Reconocer el alcance de los índices faciales

| Bloque | Herramienta y URL oficial o referencia original | Dato de entrada → resultado útil | Coste y límites | Acceso desde España / cobertura | Verificación y fuente |
|---|---|---|---|---|---|
| 2 | 222 · [FaceCheck.ID](https://facecheck.id) (Face Tech ID) | imagen facial → candidatos por similitud | 3 créditos/búsqueda. Paquete anunciado de 150 por 19 USD en cripto, caduca en 14 días | IP ES sin ensayo / Índice internacional, alcance español sin muestra | Documentada. El proveedor indica que entrena su sistema para excluir rostros infantiles. [Condiciones](https://facecheck.id/Terms). Acceso a enlaces por créditos según el proveedor, sin prueba desde una IP española. [Fuente](https://facecheck.id/en/Buy) · [Detalle](https://facecheck.id/en/Face-Search/FAQ) |
| 2 | 223 · [PimEyes](https://pimeyes.com) (Pinis) | imagen facial → páginas candidatas | Suscripción para abrir las fuentes; Open Plus anuncia 25 búsquedas/día | IP ES sin ensayo / Colecciones indexadas por el proveedor | Documentada. Función descrita por el proveedor. Sin prueba biométrica ni atribuciones. [Fuente](https://pimeyes.com/ja/faq) · [Detalle](https://pimeyes.com/en/pricing) |

**Pendientes de verificar** (fuera del ranking).

| Bloque | Herramienta y URL oficial o referencia original | Dato de entrada → resultado útil | Coste y límites | Acceso desde España / cobertura | Verificación y fuente |
|---|---|---|---|---|---|
| — | 226 · [Search4faces](https://search4faces.com) | rostro → coincidencias en colecciones específicas | Sin verificar | IP ES sin ensayo / Colecciones específicas por plataforma. Representatividad española sin verificar. | Sin verificar para el bloque. Motor descrito en sus condiciones. Índice concreto, coste y acceso español pendientes. [Fuente](https://search4faces.com/termsofuse.html) · [Detalle](https://search4faces.com/faq.html) |

## Comparar dos imágenes facilitadas para esa finalidad

| Bloque | Herramienta y URL oficial o referencia original | Dato de entrada → resultado útil | Coste y límites | Acceso desde España / cobertura | Verificación y fuente |
|---|---|---|---|---|---|
| 1 | 224 · [Face++](https://faceplusplus.com) (Face Plus) | dos imágenes → puntuación de similitud | API de comparación con prueba limitada: 500 llamadas/mes en el aviso para clientes internacionales | IP ES sin ensayo / Comparación de dos imágenes, independiente de un índice de países | Documentada. Sin ejecución individual. [Fuente](https://www.faceplusplus.com/blog/face-overseas-free-policy-adjustment-notice/?cate=announcements) · [Detalle](https://www.faceplusplus.com/v2/pricing/) |
| 1 | 225 · [Betaface](https://betaface.com) (Betafas) | dos imágenes consentidas → comparación o distancia estimada en la demo | Demo web, API comercial por separado | IP ES sin ensayo / Comparación de imágenes, independiente del país | Documentada. Sin ejecución individual. [Fuente](https://www.betaface.com/demo.html) · [Detalle](https://www.betaface.com/products.html) |

**Nota de cobertura.** Las menciones sin función pasiva, sin identificar y los materiales auxiliares se conservan en el índice general con su destino o motivo. Los recursos identificados con alcance incierto figuran también como pendientes en su categoría.

## Metodología según el punto de partida

Usa un identificador de caso por candidato. Conserva URL original, fecha de publicación si consta, fecha de consulta, dato mínimo observado y fuente de la que procede. Una referencia de autoría, un enlace recíproco o un programa institucional que relaciona cargo y fecha justifican seguir otra ruta. Guarda el salto como hipótesis hasta corroborarlo. Un número, un rostro parecido o un alias idéntico pueden corresponder a personas distintas.

| Si partes de… | Primer paso | Si obtienes un hallazgo… | Cómo corroborarlo | Cuándo parar o descartar |
|---|---|---|---|---|
| **Nombre y apellidos** | Google Search → nombre exacto con profesión, organización o evento conocido. Probar ambos apellidos, tildes y orden. Con cero resultados, retirar un filtro y probar una variante en Bing. | Con varios, abrir fichas A/B por organización y periodo. Si una fuente firmada enlaza una cuenta, seguir **perfil**; si aporta un cargo fechado, seguir **empresa/cargo**. | Leer programa, firma o directorio original. Contrastar con otra publicación que tenga procedencia independiente. | Si solo coincide el nombre, mantener separados. Si las fechas o funciones son incompatibles, descartar esa relación. |
| **Alias** | Buscar el alias exacto en Google y después con Sherlock o Blackbird. Abrir la URL pública devuelta. Con cero resultados, usar variantes que el interesado ya haya publicado. | Separar candidatos por plataforma. Si una biografía enlaza un sitio o perfil concreto, pasar a **perfil** o **web personal** conservando la URL de origen. | Confrontar créditos de autoría, enlaces recíprocos y fechas. Dos buscadores que devuelven el mismo perfil aportan una observación. | Alias solo, avatar genérico o respuesta automática de “usuario encontrado” no bastan. Detener si la cuenta exige acceso privado. |
| **Correo electrónico público** | Buscar la dirección literal en Google y abrir la página que la publicó. Con cero resultados, revisar el directorio institucional vigente o GitHub Search si se publicó en un proyecto conocido. | Si hay varios autores, separar buzón de equipo, autor de una página y destinatario. Dominio profesional publicado → **empresa/cargo**. Firma explícita con enlace → **perfil**. | Revisar fecha y propósito de publicación, y que otra fuente atribuya el buzón a la misma función. Hunter ayuda a localizar la fuente; un patrón generado no prueba que exista el buzón. | Si solo hay una permutación o un commit con autor autodeclarado, dejar pendiente. Sin validación SMTP, restablecimientos, mensajes de prueba ni consulta de filtraciones. |
| **Teléfono de contacto divulgado** | Normalizar a formato internacional, conservar original y buscar variantes con +34, 0034 y agrupaciones nacionales en Google. Con cero resultados, revisar Páginas Amarillas si es profesional. | Si varias fichas comparten número, separar centralita, sede y profesional. Si la página institucional lo publica como contacto de un servicio, seguir **empresa/cargo**. | Comprobar la página vigente y su fecha frente a una anterior en Wayback Machine. CNMC acredita el operador móvil actual; la guía de numeración interpreta prefijos. Ninguna acredita titularidad. | Reasignación, centralita, apodo de agenda o denuncia anónima impiden atribuir una persona. Acotar a la entidad que lo publicó. |
| **Fotografía o avatar público** | Guardar referencia de la publicación. TinEye → copias y primera detección; Google Lens o Bing Visual Search → versiones reencuadradas. Con cero resultados, probar un recorte contextual de una copia de trabajo. | Separar cada candidato en autor/a, persona retratada y cuenta republicadora. Un crédito o enlace al original permite pasar a **perfil/publicación**. | Comparar encuadre, secuencia, pie y fecha pública; Wayback Machine puede acreditar que la página ya existía en determinada fecha. ExifTool local solo aporta una pista. | Primera indexación no equivale a toma ni autoría. Si solo existe parecido facial o se perdió el contexto, dejar pendiente. |
| **URL de perfil o publicación** | Abrir permalink; registrar autor mostrado, fecha y enlaces externos. Si desapareció, consultar Wayback Machine y buscar una frase exacta del título. | Si hay varias copias, separar republicación y fuente inicial. Un enlace explícito a un dominio lleva a **web personal**; una firma a **nombre**. | Comprobar enlace de retorno, nota de autoría y captura fechada. Distinguir nombre visible de identificador estable de la plataforma. | Si la copia solo cita otra copia o el perfil cambió de propietario sin fecha demostrable, dejar sin atribuir el periodo dudoso. |
| **Empresa, cargo o centro educativo** | Google Search → directorio público, programa de evento o publicación institucional. LinkedIn como referencia declarada. Con cero resultados, consultar web institucional archivada para el periodo. | Separar candidatos por institución, campus, cargo y fechas. Un programa que enlaza una ponencia individual lleva a **publicación**; un nombramiento con nombre completo a **nombre**. | Para cargos mercantiles, DatosCIF o LibreBOR → asiento de nombramiento y posibles ceses. Para estudios o empleo, exigir fuente que describa esa relación concreta. | Una ponencia en una universidad solo acredita participación. Si el periodo es histórico, fechar la afirmación y dejar el cargo actual pendiente. |
| **Documento, dominio o web personal** | Abrir su página de publicación. Para un documento, guardar original y leer localmente con ExifTool. Para dominio, ICANN Lookup y Wayback Machine. Con cero resultados, revisar portada, créditos y versiones anteriores. | Separar firmante, editor, propietario del sitio y organización que alojó el fichero. Enlace público «mi perfil» → **perfil**; contacto divulgado → **correo**. | Contrastar firma visible, contexto editorial y enlace de retorno. Copias de la misma plantilla o servidores compartidos cuentan como una sola pista débil. | Si solo coincide Author, registrador, IP o proveedor de alojamiento, parar la atribución. Registrar qué evidencia falta. |

### Ejemplo ficticio · de un nombre a una publicación

Las URL bajo `example.org` son ilustrativas. La fecha es la de la anotación simulada.

| Clase | Conclusión registrada | URL y fecha |
|---|---|---|
| Hecho observado | En el supuesto, el programa de las Jornadas Delta acredita a «A. Riu» como autora de la ponencia y enlaza su página. Esto permite pasar de **nombre** a **publicación**. | https://example.org/jornadas/programa · 2026-12-02 |
| Hecho observado | La página de la ponencia enlaza el perfil «ariu-cartografia»; el perfil enlaza de vuelta a la ponencia. Esto permite pasar a **perfil**. | https://example.org/ponencias/mapas y https://example.org/perfiles/ariu-cartografia · 2026-12-02 |
| Inferencia | La cuenta probablemente está vinculada a la autoría de esa ponencia. Ambas páginas pertenecen al mismo editor, por lo que la corroboración es limitada. | https://example.org/perfiles/ariu-cartografia · 2026-12-02 |
| Pendiente | Un segundo perfil «ariu» carece de firma y de enlace al evento. Se conserva como candidato distinto. La identidad civil de «A. Riu» sigue abierta. | https://example.org/perfiles/ariu · 2026-12-02 |
