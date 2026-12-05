import re
import socket
import threading
from pathlib import Path

import pytest
import uvicorn
from fastapi.testclient import TestClient


@pytest.fixture
def evidence_browser(tmp_path):
    from inspector_g.lite.app import create_app
    from playwright.sync_api import sync_playwright

    frontend = Path(__file__).resolve().parents[2] / "frontend" / "dist"
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        host, port = listener.getsockname()
        origin = f"http://{host}:{port}"
        app = create_app(tmp_path / "data", frontend=frontend, port=port, knowledge_dir=tmp_path)
        with TestClient(app, base_url=origin, headers={"X-Inspector-G": "1"}) as client:
            created = client.post("/api/cases", json={"name": "Prueba de evidencias", "scope": "people"})
            assert created.status_code == 201, created.text
        server = uvicorn.Server(uvicorn.Config(app, host=host, port=port, log_level="warning"))
        worker = threading.Thread(target=server.run, kwargs={"sockets": [listener]}, daemon=True)
        worker.start()
        try:
            with sync_playwright() as playwright, playwright.chromium.launch() as browser:
                page = browser.new_page()
                page.goto(origin + "/#/evidencias?add=1")
                selector = page.get_by_label("Expediente activo")
                if selector.input_value() != created.json()["id"]:
                    selector.select_option(label="Prueba de evidencias")
                yield page
        finally:
            server.should_exit = True
            worker.join(timeout=10)


def test_quick_entry_keeps_modal_open_and_validated_context_is_addressable(evidence_browser):
    from playwright.sync_api import expect

    page = evidence_browser
    dialog = page.get_by_role("dialog", name="Añadir evidencia")
    expect(dialog.get_by_label("URL de la fuente")).to_be_focused()
    dialog.get_by_label("URL de la fuente").fill("https://example.test/one")
    dialog.get_by_label("Descripción", exact=True).fill("Primera referencia")
    dialog.get_by_role("button", name="Guardar y añadir otra").click()
    expect(dialog.get_by_label("URL de la fuente")).to_have_value("")
    dialog.get_by_label("URL de la fuente").fill("https://other.example.test/two")
    dialog.get_by_label("Descripción", exact=True).fill("Segunda referencia")
    dialog.get_by_role("button", name="Guardar", exact=True).click()
    expect(dialog).not_to_be_visible()
    page.get_by_role("link", name="Primera referencia", exact=True).click()
    detail = page.get_by_role("dialog")
    detail.get_by_role("button", name="Validar", exact=True).click()
    detail.get_by_label("Método de validación").select_option("manual")
    detail.get_by_role("button", name="Confirmar validación").click()
    expect(detail.get_by_text("Validada", exact=True)).to_be_visible()
    page.keyboard.press("Escape")
    page.get_by_label("Estado de evidencia").select_option("validated")
    expect(page).to_have_url(re.compile(r"state=validated"))
    expect(page.get_by_role("link", name="other.example.test", exact=False)).to_have_count(0)


def test_graph_exposes_an_accessible_support_link(evidence_browser):
    from playwright.sync_api import expect

    page = evidence_browser
    dialog = page.get_by_role("dialog", name="Añadir evidencia")
    dialog.get_by_label("URL de la fuente").fill("https://example.test/support")
    dialog.get_by_label("Descripción", exact=True).fill("Referencia de prueba")
    dialog.get_by_role("button", name="Guardar", exact=True).click()
    page.get_by_role("link", name="Grafo", exact=True).click()
    expect(page.get_by_role("heading", name="Grafo de relaciones")).to_be_visible()
    page.get_by_role("button", name="Observado en", exact=False).click()
    page.get_by_role("link", name="Referencia de prueba", exact=True).click()
    expect(page.get_by_role("dialog", name="Referencia de prueba").locator("p.description")).to_have_text("Referencia de prueba")


def test_card_validates_manually_and_discards_without_opening_detail(evidence_browser):
    from playwright.sync_api import expect

    page = evidence_browser
    dialog = page.get_by_role("dialog", name="Añadir evidencia")
    for url, text in (("https://example.test/a", "Tarjeta para validar"), ("https://example.test/b", "Tarjeta para descartar")):
        dialog.get_by_label("URL de la fuente").fill(url)
        dialog.get_by_label("Descripción", exact=True).fill(text)
        dialog.get_by_role("button", name="Guardar y añadir otra").click()
        expect(dialog.get_by_label("URL de la fuente")).to_have_value("")
    page.keyboard.press("Escape")
    expect(dialog).not_to_be_visible()

    page.get_by_role("button", name="Validar Tarjeta para validar", exact=True).click()
    validated = page.locator("article.card", has_text="Tarjeta para validar")
    expect(validated.locator(".badge")).to_have_text("Validada")
    expect(validated).to_contain_text("Manual")
    expect(validated.get_by_role("button", name="Validar Tarjeta para validar", exact=True)).to_have_count(0)
    validated.get_by_role("button", name="Desvalidar Tarjeta para validar").click()
    expect(validated.locator(".badge")).to_have_text("Pendiente")
    expect(validated.get_by_role("button", name="Validar Tarjeta para validar", exact=True)).to_be_visible()
    page.get_by_role("button", name="Descartar Tarjeta para descartar").click()
    # Discarded evidence leaves the default (active) list.
    expect(page.locator("article.card", has_text="Tarjeta para descartar")).to_have_count(0)
    page.get_by_label("Estado de evidencia").select_option("discarded")
    page.get_by_role("button", name="Restaurar Tarjeta para descartar").click()
    expect(page.locator("article.card", has_text="Tarjeta para descartar")).to_have_count(0)
    expect(page.get_by_role("dialog")).to_have_count(0)
    # The whole card opens the detail, including the blank part of the button row.
    page.get_by_label("Estado de evidencia").select_option("active")
    card = page.locator("article.card", has_text="Tarjeta para validar")
    box, button = card.locator(".card-actions").bounding_box(), card.get_by_role("button").last.bounding_box()
    page.mouse.click(button["x"] + button["width"] + 30, box["y"] + box["height"] / 2)
    expect(page.get_by_role("dialog", name="Tarjeta para validar")).to_be_visible()
