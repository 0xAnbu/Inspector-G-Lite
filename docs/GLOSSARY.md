# Inspector-G

> **Precedencia Lite:** el contrato sustituye las definiciones históricas que siguen. Ámbito = Persona/Empresa; expediente = contexto local compartido por ambos ámbitos; evidencia = hecho verificable como unidad; observación = registro con procedencia de ese hecho. Una ejecución guarda los hallazgos válidos directamente como evidencia pendiente. El progreso es una lista de pasos completados, no un registro de decisiones. Coste y estado desconocidos se muestran como `-`. No hay entidades, hallazgos, usos manuales ni retiradas como registros separados.

Application that lets a licensed private detective investigate people and companies from Spain, preserve evidence and write reviewable reports.

## Catalog

**Card** (UI: «Ficha»):
How an Entry appears in one Scope: its name and main action, plus what the catalog of that Scope says about it. A shared tool has one card in each Scope.
_Avoid_: tile, item

**Control ID** (UI: «Identificador interno»):
Three-digit identifier, with leading zeros, that the coverage index assigns to each Entry. It stays stable even if the order or category changes.
_Avoid_: number, tool code, «ID de control»

**Entry** (UI: «Entrada»):
A mention in the inventory identified by a Control ID; it may be a tool, a module, a reference or a technique.
_Avoid_: item, record

**Modality** (UI: «Forma de acceso»):
One way of reaching a tool: web, API, local CLI, extension, desktop or mobile application. Operation, price, geographic coverage, access from Spain, account, API and key are stated separately for each modality.
_Avoid_: channel, version, «Modalidad»

**Cost class** (UI: «Coste»):
One closed value per Card — «Gratis», «Freemium», «De pago» or «Sin verificar» — that never mixes price with functional status or geographic availability. The inventory's own wording is kept beside it as provenance and is not editable; an ambiguous inherited value becomes «Sin verificar» with its original text recorded as a conflict.
_Avoid_: price text, «Gratis o Freemium», cost as free text

**Scope** (UI: «Personas» / «Empresas»):
Each of the two working tabs, People or Companies. The same tool has independent status, position, visibility and counters in each scope.
_Avoid_: tab, section, mode, «Ámbito»

**Tool status** (UI: «Estado»):
Whether a tool's Card works in a Scope: unknown, documented, tested or broken. Tested means a useful output was observed and the test is described; a web response alone does not make a tool tested.
_Avoid_: health, availability

**Original destination** (UI: «Destino original»):
Where the coverage index places an Entry: both catalogs, People, Companies or only the final notes.
_Avoid_: target, location

**Project assignment** (UI: «Asignación del proyecto»):
The Scope, category and reason the project gives to an Entry that the index keeps only in its notes. It is kept apart from the Original destination so both counts can be reproduced.
_Avoid_: reassignment, mapping

**Nature** (UI: «Tipo de recurso»):
What an Entry really is: tool, module, reference, technique, context provider, historical reference or tool outside the methodology, shown with its explanation.
_Avoid_: kind, class, «Naturaleza»

**Integration mode** (UI: «Modo de integración»):
How the application lets the investigator use an Entry: link, parameterizable link, API, local CLI, extension, desktop application or reference only.
_Avoid_: access type, channel

**Pending identity** (UI: «Identidad pendiente»):
An Entry whose mention may be a typo or an unverified equivalence. It keeps its original name until the investigator records a resolution with its justification; look-alike Entries are never merged.
_Avoid_: duplicate, alias, unknown tool

**Manual order** (UI: «Posición manual»):
The order the detective gives the Cards of one category in one Scope. Every other sort criterion breaks ties with it, and it is kept while another criterion is active.
_Avoid_: ranking, priority

**Retired card** (UI: «Oculta»):
A Card hidden in one Scope without removing anything; it can be restored, and the eye of its category shows or hides it.
_Avoid_: deleted card, archived card, «Dada de baja», Retraction (that term belongs to Cases)

**Retirement record** (UI: «Registro de baja»):
What remains after a Card or a whole Entry is deleted for good: its Control ID, name, Scope and date, so earlier Citations stay traceable and a reimport does not bring it back. Its Control ID is never reused.
_Avoid_: tombstone, deletion log

**Adapter** (UI: «Herramienta local»):
The declarative contract that drives one local CLI tool from a typed form: allowlisted executable, typed fields with validation, argument template, parser and limits. It is attached to an Entry by its Control ID.
_Avoid_: plugin, wrapper, script

**Job** (UI: «Ejecución»):
One run of an Adapter requested by the investigator, in its own working directory, with progress, cancellation and limits. It is transient: only the results the investigator selects become Evidence.
_Avoid_: task, command, query

**Tested path** (UI: «Ruta probada»):
The Modality through which an Adapter's tool has actually been exercised, and the test that does it.
_Avoid_: verified channel

**Query template** (UI: «Plantilla de consulta»):
The URL of a tool's web query with one typed placeholder (domain, URL, e-mail, phone or name), filled with a Case value only when the investigator opens it. It is catalog data; the value never enters the catalog.
_Avoid_: search link, preset

**Data type** (UI: «Tipo de dato»):
Kind of value read from a Case's active evidence and entities for a Query template. Values are normalised and deduplicated, and each keeps its original texts and the rows they came from.
_Avoid_: field, parameter

## Investigation

**Case** (UI: «Caso»):
A specific investigation commissioned to the detective, with its entities, relationships, evidence and reports. It never leaves the local machine.
_Avoid_: dossier, file

**Collection date** (UI: «Fecha de recolección»):
Moment at which the investigator obtained a piece of evidence from its source. It is different from the publication or validity date stated in the source itself.
_Avoid_: query date, lookup date, capture date, creation date

**Evidence** (UI: «Evidencia»):
What the investigator observed in one source, with its provenance, observer, Collection date, excerpt, relation to the subject and the reason for trusting it.
_Avoid_: proof, source, capture

**Primary source** (UI: «Fuente primaria»):
The original publication that several copies of the same content point to; copies add no independent corroboration.
_Avoid_: original, master

**Attachment** (UI: «Archivo adjunto»):
An original file kept with a piece of Evidence, identified by its own ID and its SHA-256.
_Avoid_: upload, document (a Document is a kind of entity)

**Finding** (UI: «Hallazgo»):
A statement about the subject, classified as fact, inference, contradiction or pending, and supported by Evidence, entities, Attachments or tools.
_Avoid_: conclusion, result

**Alternative hypothesis** (UI: «Hipótesis alternativa»):
A Finding that competes with another Finding to explain the same observations.
_Avoid_: theory, option

**Namesake** (UI: «Homónimo»):
A candidate who shares a name with another candidate but is kept as a different person until Evidence links them.
_Avoid_: duplicate, alias

**Relationship** (UI: «Relación»):
A directed, free-form link from one entity to another in the same Case («madre de», «administró durante», «firmó»), with period, confidence, the Evidence that justifies it and an assessment: corroborated, hypothesis or disputed. The graph shows the active ones.
_Avoid_: link, edge (an edge is only its drawing in the graph), connection

**Sensitive document** (UI: «Documento sensible»):
A Document entity, such as a supplied medical report, flagged so that it only appears within its own Case and only enters a report if selected.
_Avoid_: private document, confidential file

**Retraction** (UI: «Retirada»):
Marking Evidence, an entity, a Relationship or a Finding as no longer valid, with date and reason; the original stays in the Case.
_Avoid_: deletion, removal

**Correction** (UI: «Corrección»):
Replacing Evidence, an entity, a Relationship or a Finding with a new version that supersedes it, with date and reason; the original stays in the Case.
_Avoid_: edit, update

**Citation** (UI: «Cita»):
Explicit, structured mention of a tool within a generated report, with a stable identifier and scope of origin. It is the only unit that counts as usage.
_Avoid_: usage, query, run

## Methodology

**Route** (UI: «Ruta»; in Companies: «Bloque de la ficha»):
An editable rule that recommends how to work from one starting point: in People, one of the eight starting data; in Companies, one of the four blocks of the organisation card. It recommends and never mandates.
_Avoid_: workflow, procedure, playbook

**Step** (UI: «Paso»):
One recommendation within a Route, such as the first step, the fallback for zero results or when to stop. No Step blocks another, and it may name tools by Control ID and the Routes a finding leads to.
_Avoid_: task, stage, requirement

**Decision** (UI: «Decisión»):
What the investigator chose for a Step in one Case (accept, skip, discard, reopen or follow another branch), with optional reasoning. Decisions are never deleted; the latest one is the Step's state.
_Avoid_: status, completion, check

**Walkthrough** (UI: «Progreso de la investigación»):
The Decisions of one Case, in order. It belongs to the Case; the Routes stay in the catalog.
_Avoid_: checklist, «Recorrido de la metodología»
