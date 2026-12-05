import os
import shutil
import socket
import subprocess
import sys
import time
from pathlib import Path
from urllib.request import urlopen

import pytest


ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture
def page(tmp_path):
    from playwright.sync_api import sync_playwright

    assert (ROOT / "frontend/dist/index.html").is_file(), "Build the Lite frontend before running browser regressions"
    knowledge = tmp_path / "knowledge"
    knowledge.mkdir()
    for filename in ("tools.json", "methodology.json"):
        shutil.copyfile(ROOT / "catalog" / filename, knowledge / filename)
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    origin = f"http://127.0.0.1:{port}"
    env = {**os.environ, "INSPECTOR_G_DATA": str(tmp_path / "data"), "INSPECTOR_G_KNOWLEDGE": str(knowledge),
           "INSPECTOR_G_FRONTEND": str(ROOT / "frontend/dist")}
    with subprocess.Popen([sys.executable, "-m", "inspector_g.lite", "--port", str(port)], cwd=ROOT, env=env) as server:
        try:
            for _ in range(100):
                try:
                    with urlopen(origin, timeout=1) as response:
                        if response.status == 200:
                            break
                except OSError:
                    if server.poll() is not None:
                        pytest.fail(f"Inspector-G Lite exited with status {server.returncode}")
                    time.sleep(0.1)
            else:
                pytest.fail("Inspector-G Lite did not start")
            with sync_playwright() as playwright:
                browser = playwright.chromium.launch()
                try:
                    yield browser.new_page(viewport={"width": 1366, "height": 768}), origin
                finally:
                    browser.close()
        finally:
            server.terminate()
            server.wait(timeout=10)


def test_template_preview_does_not_send_data_to_third_parties(page):
    from playwright.sync_api import expect

    browser, origin = page
    outgoing = []

    def no_external(route):
        if route.request.url.startswith(origin + "/"):
            route.continue_()
        else:
            outgoing.append(route.request.url)
            route.abort()

    browser.context.route("**/*", no_external)
    browser.goto(origin + "/#/herramientas?tool=people-001")
    browser.get_by_role("button", name="Preparar apertura con dato").click()
    dialog = browser.get_by_role("dialog", name="Abrir consulta externa")
    dialog.get_by_label("Dato autorizado").fill("Texto de prueba & otro")
    expect(dialog.get_by_text("https://www.google.com/search?q=%22Texto%20de%20prueba%20%26%20otro%22", exact=True)).to_be_visible()
    expect(dialog.get_by_role("button", name="Abrir sitio externo")).to_be_disabled()
    assert outgoing == []
    dialog.get_by_label("Autorizo enviar este dato al sitio indicado").check()
    expect(dialog.get_by_role("button", name="Abrir sitio externo")).to_be_enabled()
    assert outgoing == []


def test_methodology_has_location_and_historical_routes(page):
    from playwright.sync_api import expect

    browser, origin = page
    browser.goto(origin + "/#/metodologia?route=ubicacion")
    expect(browser.get_by_role("heading", name="Precisar el lugar")).to_be_visible()
    expect(browser.get_by_role("link", name="Investigar: Ubicación")).to_have_attribute("href", "#/investigar?type=location")
    browser.get_by_role("link", name="Nombre y apellidos").click()
    expect(browser.get_by_role("heading", name="Primera consulta")).to_be_visible()
