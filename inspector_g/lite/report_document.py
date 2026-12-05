"""One printable document for preview, HTML download and the browser's PDF dialog."""

from html import escape


SECTIONS = (
    ("summary", "Resumen ejecutivo", "Resumen"),
    ("scope", "Alcance", "Alcance"),
    ("evidence", "Evidencias y fuentes", "Evidencias"),
    ("validation", "Validación y metodología", "Validación"),
    ("conclusions", "Conclusiones y limitaciones", "Conclusiones"),
)
STATE_NAMES = {"validated": "Validada", "pending": "Pendiente", "discarded": "Descartada · no válida"}
METHOD_NAMES = {"manual": "Revisión manual", "contraste": "Contraste de fuentes", "documental": "Comprobación documental",
                "tecnico": "Verificación técnica", "otro": "Otro método"}
SCOPE_NAMES = {"people": "Personas", "companies": "Empresas"}
CSS = """
:root { color-scheme: dark; font-family: system-ui, sans-serif; background: #101520; color: #e7eefb;
  --muted: #a7b3c9; --panel: #151d2b; --border: #3a4860; --accent: #e8ff48; --cyan: #66e4eb; }
* { box-sizing: border-box; }
body { margin: 0; }
nav { position: sticky; z-index: 1; top: 0; background: #151d2b; border-bottom: 1px solid var(--border);
  display: flex; flex-wrap: wrap; align-items: center; gap: .25rem .75rem; padding: .65rem max(1rem, (100% - 65rem) / 2); }
nav a { color: var(--muted); line-height: 1.5; padding: .2em; text-underline-offset: .25em; }
nav a:hover, nav a:focus-visible { color: var(--accent); }
article { max-width: 65rem; margin: 1rem auto; background: var(--panel); border: 1px solid var(--border);
  overflow-wrap: anywhere; min-width: 0; }
header { padding: clamp(1.2rem, 5vw, 2.5rem); background: linear-gradient(125deg,#243348,#151d2b 75%);
  border-bottom: 1px solid var(--border); }
h1, h2, .eyebrow { font-family: ui-monospace, monospace; }
h1 { margin: .45em 0; font-size: clamp(1.55rem,4vw,2.4rem); text-transform: uppercase; }
h2 { color: var(--cyan); font-size: 1.2rem; }
h3 { font-size: 1rem; }
.eyebrow { color: var(--accent); font-weight: 700; }
.content { padding: .4rem clamp(1.2rem, 5vw, 2.5rem); }
section { scroll-margin-block-start: 5rem; border-bottom: 1px solid var(--border); padding-block: .4rem 1rem; }
section:last-child { border-bottom: none; }
.cards { display: grid; grid-template-columns: repeat(auto-fit,minmax(min(100%, 16rem),1fr)); gap: .75rem; }
.card, figure { min-width: 0; border: 1px solid var(--border); padding: .8rem; margin: 0; }
.card h3 { margin-top: 0; }
figure { margin: .75rem 0 0; }
.muted { color: var(--muted); }
.text { white-space: pre-wrap; }
img { display: block; max-width: 100%; max-height: 28rem; object-fit: contain; height: auto; margin: auto; }
@media (max-width: 34rem) { section { scroll-margin-block-start: 8rem; } }
@page { size: A4; margin: 16mm; }
@media print {
  :root { color-scheme: light; background: white; color: #111; --muted: #444; --panel: white;
    --border: #aaa; --accent: #345000; --cyan: #14535a; }
  nav { display: none; }
  article { margin: 0; max-width: none; border: 0; }
  header { background: white; padding: 0 0 1rem; }
  .content { padding: 0; }
  h1, h2, h3 { break-after: avoid; }
  p, li { orphans: 3; widows: 3; }
  .cards { display: block; }
  .card { margin: .6rem 0; }
  figure { break-inside: avoid; }
  img { max-height: 125mm; }
}
"""


def _html(value: object) -> str:
    return escape(str(value), quote=True)


def _paragraph(value: str) -> str:
    return f'<p class="text">{_html(value)}</p>' if value else ""


def _list(items: list[str], *, label: str | None = None) -> str:
    if not items:
        return ""
    aria = f' aria-label="{_html(label)}"' if label else ""
    return f'<ul{aria}>' + "".join(f"<li>{item}</li>" for item in items) + "</ul>"


def initial_sections(case_name: str, scope: str) -> dict:
    """Deterministic starting text for every section; the investigator edits it freely (no AI)."""
    return {
        "summary": f"Informe del expediente «{case_name}». Resume las evidencias seleccionadas y su estado de validación.",
        "scope": f"Ámbito: {SCOPE_NAMES[scope]}. Se analizan los datos de partida y las evidencias registradas en el expediente.",
        "evidence": "Cada evidencia indica su fuente, fecha de adquisición y herramientas. Las pendientes se tratan como datos por verificar.",
        "validation": "Las evidencias validadas indican el método utilizado. La coincidencia entre herramientas no valida por sí sola un hecho.",
        "conclusions": "Hechos: (completar con evidencias validadas).\nHipótesis: (completar con datos pendientes de contraste).\n"
                       "Conclusiones: (redacción del investigador).\nLimitaciones: fuentes públicas en la fecha de consulta.",
    }


def render(title: str, scope: str, date: str, sections: dict, snapshot: dict, image_url) -> str:
    evidence = snapshot["evidence"]
    context = snapshot["context"]
    valid = sum(item["state"] == "validated" for item in evidence)
    pending = sum(item["state"] == "pending" for item in evidence)
    discarded = len(evidence) - valid - pending
    index = "".join(f'<a href="#{key}">{number:02} / {short}</a>'
                    for number, (key, _, short) in enumerate(SECTIONS, 1))
    cards = []
    methods = []
    for number, item in enumerate(evidence, 1):
        name = f"E{number:02}" + (f" · {_html(item['title'])}" if item.get("title") else "")
        classification = {"validated": "Hecho contrastado", "pending": "Hipótesis / dato por verificar",
                          "discarded": "Registro excluido del análisis"}[item["state"]]
        fields = [_html(item[key]) for key in ("acquired_at", "url") if item.get(key)]
        if item.get("confidence") is not None:
            fields.append(f"Confianza: {_html(item['confidence'])} %")
        fields.extend(_html(source) for source in item.get("sources", []))
        for tool in item.get("tools", []):
            value = tool["tool_name"] or tool["tool_id"]
            if tool["tool_version"]:
                value += " · " + tool["tool_version"]
            fields.append(_html(value))
        images = "".join(
            f'<figure><img src="{_html(image_url(image))}" alt="{_html(image["name"])}">'
            f'<figcaption class="muted">{_html(image["name"])}</figcaption></figure>'
            for image in item["images"]
        )
        cards.append(f'<div class="card"><h3>{name}</h3><p><strong>{STATE_NAMES[item["state"]]}</strong>'
                     f' · {classification}</p>{_paragraph(item.get("description", ""))}{_list(fields)}{images}</div>')
        if item.get("validation_method"):
            date_text = f" · {_html(item['validated_at'])}" if item.get("validated_at") else ""
            method = item["validation_method"]
            methods.append(f"{name} — {_html(METHOD_NAMES.get(method, method))}{date_text}")
    citations = _list([
        f"{_html(tool['tool_name'] or tool['tool_id'])} — {tool['active_evidence']} activas, "
        f"{tool['validated_evidence']} validadas"
        for tool in snapshot["citations"]
    ], label="Herramientas en la selección")
    derived = {
        "summary": f"<p>{len(evidence)} seleccionadas · {valid} validadas · {pending} pendientes · {discarded} descartadas</p>",
        "scope": f"<p>Expediente: {_html(context['case_name'])} · {SCOPE_NAMES[scope]}</p>",
        "evidence": '<div class="cards">' + "".join(cards) + "</div>" if cards else "<p>No hay evidencias seleccionadas.</p>",
        "validation": (_list(methods, label="Métodos de validación") or "<p>No se muestran métodos de validación.</p>")
                      + ("<h3>Herramientas en la selección</h3>" + citations if citations else ""),
        "conclusions": "<p>Los registros pendientes no sustentan por sí solos una conclusión; los descartados no cuentan como evidencia válida.</p>",
    }
    body = "".join(f'<section id="{key}" aria-labelledby="{key}-title"><h2 id="{key}-title">{n:02} / {heading}</h2>'
                   f'{_paragraph(sections.get(key, ""))}{derived[key]}</section>'
                   for n, (key, heading, _) in enumerate(SECTIONS, 1))
    return (f'<!doctype html><html lang="es"><meta charset="utf-8"><meta name="viewport" '
            f'content="width=device-width, initial-scale=1"><title>{_html(title)}</title><style>{CSS}</style><body>'
            f'<nav aria-label="Índice del informe"><span class="eyebrow">Índice</span>{index}</nav>'
            f'<article aria-label="Informe"><header><p class="eyebrow">INSPECTOR-G / BORRADOR</p>'
            f'<h1>{_html(title)}</h1><p>{_html(context["case_name"])}</p>'
            f'<div class="muted">{_html(date[:10])} · {SCOPE_NAMES[scope]}</div></header>'
            f'<div class="content">{body}</div></article></body></html>')
