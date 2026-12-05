import os
import shutil
import socket
import subprocess
import sys
import time
import urllib.request
from json import dumps
from pathlib import Path

import pytest
from playwright.sync_api import expect, sync_playwright

from tests.lite.test_reports import PNG, PRIVATE_PNG

pytestmark = pytest.mark.e2e


@pytest.fixture
def lite_origin(tmp_path):
    frontend = Path(os.environ.get("INSPECTOR_G_FRONTEND", "frontend/dist")).resolve()
    assert (frontend / "index.html").is_file(), "Build the Lite SPA before browser tests"
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    origin = f"http://127.0.0.1:{port}"
    script = f"""
from pathlib import Path
import uvicorn
from inspector_g.lite.app import create_app
app = create_app(Path({str(tmp_path / 'case-data')!r}), frontend=Path({str(frontend)!r}), port={port})
uvicorn.run(app, host='127.0.0.1', port={port}, log_level='warning')
"""
    process = subprocess.Popen([sys.executable, "-c", script])
    try:
        for _ in range(100):
            assert process.poll() is None, "Lite server exited during startup"
            try:
                with urllib.request.urlopen(origin + "/api/health", timeout=0.3):
                    break
            except OSError:
                time.sleep(0.1)
        else:
            pytest.fail("Lite server did not start")
        yield origin
    finally:
        process.terminate()
        process.wait(timeout=10)


@pytest.fixture
def report_browser(lite_origin):
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        try:
            yield browser.new_page(viewport={"width": 1180, "height": 800}), lite_origin
        finally:
            browser.close()


def test_reports_browser_edit_print_and_keep_pdf(report_browser, tmp_path):
    page, origin = report_browser
    headers = {"X-Inspector-G": "1"}
    case_id = checked_browser(page.request.post(origin + "/api/cases", headers=headers,
                                                data={"name": "Prueba de entrega", "scope": "people"}))["id"]
    created = checked_browser(page.request.post(f"{origin}/api/cases/{case_id}/evidence?scope=people", headers=headers, multipart={
        "payload": dumps({"title": "Imagen de prueba", "description": "CAMPO RESERVADO DE PRUEBA",
                          "url": "https://example.org/" + "referencia-" * 32}),
        "files": {"name": "imagen-visible.png", "mimeType": "image/png", "buffer": PNG},
    }))
    evidence_url = f"{origin}/api/cases/{case_id}/evidence/{created['id']}"
    checked_browser(page.request.post(evidence_url + "/attachments?scope=people", headers=headers, multipart={
        "files": {"name": "adjunto-reservado.png", "mimeType": "image/png", "buffer": PRIVATE_PNG},
    }))
    page.goto(origin + "/#/informes")
    selector = page.get_by_label("Expediente activo")
    expect(selector).to_be_visible()
    selector.select_option(case_id)
    page.get_by_role("button", name="Nuevo informe", exact=True).click()
    creation = page.get_by_role("dialog", name="Nuevo informe")
    creation.get_by_label("Título", exact=True).fill("Informe para impresión")
    creation.get_by_role("button", name="Crear borrador", exact=True).click()
    expect(page.get_by_text("Borrador creado", exact=True)).to_be_visible()
    reports_url = f"{origin}/api/cases/{case_id}/reports"
    [report] = [row for row in checked_browser(page.request.get(reports_url + "?scope=people")) if row["title"] == "Informe para impresión"]
    expect(page.get_by_role("tab", name="Vista")).to_have_attribute("aria-selected", "true")
    page.get_by_role("tab", name="Edición").click()
    base = f"{reports_url}/{report['id']}"
    page.get_by_label("Título del informe").fill("Informe revisado")
    page.get_by_label("Conclusiones y limitaciones", exact=True).fill("Conclusión humana conservada.")
    page.get_by_role("button", name="Guardar borrador", exact=True).click()
    expect(page.get_by_text("Borrador guardado", exact=True)).to_be_visible()
    page.get_by_role("button", name="Selección y omisiones", exact=True).click()
    selection = page.get_by_role("dialog", name="Selección y omisiones")
    selection.get_by_text("Campos e imágenes", exact=True).click()
    page.get_by_label("Omitir descripción de Imagen de prueba", exact=True).check()
    selection.get_by_label("Incluir imagen-visible.png", exact=True).check()
    page.get_by_role("button", name="Revisar impacto", exact=True).click()
    impact = page.get_by_role("dialog", name="Vista de impacto")
    expect(impact.frame_locator("iframe").get_by_role("img", name="imagen-visible.png")).to_be_visible()
    expect(impact.frame_locator("iframe").get_by_text("CAMPO RESERVADO DE PRUEBA", exact=True)).to_have_count(0)
    impact.get_by_role("button", name="Confirmar regeneración", exact=True).click()
    expect(page.get_by_text("Bloque regenerado", exact=True)).to_be_visible()
    page.get_by_role("tab", name="Vista").click()
    expect(page.get_by_role("button", name="Imprimir / PDF", exact=True)).to_be_visible()

    page.goto(base + "/print")
    expect(page.get_by_role("heading", level=1, name="Informe revisado")).to_be_visible()
    page.get_by_role("navigation", name="Índice del informe").get_by_role("link", name="05 / Conclusiones").click()
    assert page.evaluate("location.hash") == "#conclusions"
    expect(page.get_by_text("Conclusión humana conservada.")).to_be_visible()
    page.emulate_media(media="print")
    expect(page.get_by_role("navigation", name="Índice del informe")).to_be_hidden()
    expect(page.get_by_role("button")).to_have_count(0)
    expect(page.get_by_role("img", name="imagen-visible.png")).to_be_visible()
    assert page.evaluate("document.images[0].naturalWidth") == 1
    assert page.evaluate("document.documentElement.scrollWidth <= document.documentElement.clientWidth")
    assert "CAMPO RESERVADO DE PRUEBA" not in page.content()
    pdf = tmp_path / "entrega.pdf"
    page.pdf(path=str(pdf), prefer_css_page_size=True)
    assert pdf.read_bytes().startswith(b"%PDF-")
    extractor = shutil.which("pdftotext")
    assert extractor, "Install Poppler's pdftotext to verify the generated PDF"
    text = subprocess.check_output([extractor, str(pdf), "-"], text=True)
    assert "Conclusión humana conservada." in text
    assert "imagen-visible.png" in text
    assert "CAMPO RESERVADO DE PRUEBA" not in text and "adjunto-reservado.png" not in text

    page.emulate_media(media="screen")
    page.goto(origin + "/#/informes")
    page.get_by_label("Expediente activo").select_option(case_id)
    page.get_by_role("button", name="Informe revisado", exact=True).click()
    page.get_by_label("Seleccionar PDF").set_input_files(pdf)
    page.get_by_role("button", name="Conservar PDF", exact=True).click()
    expect(page.get_by_role("link", name="entrega.pdf", exact=True)).to_be_visible()
    [saved] = checked_browser(page.request.get(base))["pdfs"]
    assert page.request.get(base + "/files/" + saved["id"]).body() == pdf.read_bytes()
    assert checked_browser(page.request.get(evidence_url + "?scope=people"))["description"] == "CAMPO RESERVADO DE PRUEBA"


def checked_browser(response):
    assert response.ok, response.text()
    return response.json()
