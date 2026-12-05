import re

import pytest
from playwright.sync_api import expect

from tests.lite.test_reports_browser import lite_origin as lite_origin, report_browser as report_browser

pytestmark = pytest.mark.e2e


def test_workspace_has_six_views_case_context_and_native_dialog(report_browser):
    page, origin = report_browser
    traffic = []
    page.on('request', lambda request: traffic.append(request.url))
    page.goto(origin)
    nav = page.get_by_role('navigation', name='Menú principal')
    assert [label.strip() for label in nav.get_by_role('link').all_text_contents()][2:] == [
        'Investigar', 'Evidencias', 'Informes', 'Herramientas', 'Metodología', 'Configuración',
    ]
    add = page.get_by_role('button', name='Añadir caso')
    add.click()
    dialog = page.get_by_role('dialog', name='Nuevo expediente')
    expect(dialog).to_be_visible()
    assert dialog.evaluate("node => getComputedStyle(node).backgroundColor").startswith('rgba(')
    page.keyboard.press('Escape')
    expect(dialog).to_be_hidden()
    expect(add).to_be_focused()
    add.click()
    dialog.get_by_label('Nombre', exact=True).fill('Expediente sintético')
    dialog.get_by_role('button', name='Crear expediente').click()
    expect(dialog).to_be_hidden()
    selector = page.get_by_label('Expediente activo')
    expect(selector.locator('option:checked')).to_have_text('Expediente sintético')
    page.get_by_label('Ámbito', exact=True).select_option('companies')
    nav.get_by_role('link', name='Evidencias', exact=True).click()
    expect(page).to_have_url(re.compile(r'#/evidencias(?:\?|$)'))
    nav.get_by_role('link', name='Informes', exact=True).click()
    page.go_back()
    expect(page).to_have_url(re.compile(r'#/evidencias(?:\?|$)'))
    expect(page.get_by_label('Ámbito', exact=True)).to_have_value('companies')
    expect(selector.locator('option:checked')).to_have_text('Expediente sintético')
    for width, height in ((1280,720),(1366,768),(1920,1080),(2560,1440)):
        page.set_viewport_size({'width':width,'height':height})
        for name in ('Investigar','Evidencias','Informes','Herramientas','Metodología','Configuración'):
            link = nav.get_by_role('link', name=name, exact=True)
            link.click()
            expect(link).to_have_attribute('aria-current','page')
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), (width,height,name)
        assert round(add.bounding_box()['height']) == 36
    assert all(url.startswith(origin + '/') for url in traffic)


def test_firefox_can_create_a_case(lite_origin):
    """Regression: Firefox sends `Origin: null` under `Referrer-Policy: no-referrer`; creating a case failed with 403."""
    from playwright.sync_api import Error, sync_playwright

    origin = lite_origin
    with sync_playwright() as playwright:
        try:
            browser = playwright.firefox.launch()
        except Error:
            pytest.skip('Firefox de Playwright no instalado')
        page = browser.new_page()
        page.goto(origin)
        page.get_by_role('button', name='Añadir caso').click()
        dialog = page.get_by_role('dialog', name='Nuevo expediente')
        dialog.get_by_label('Nombre', exact=True).fill('Expediente Firefox')
        dialog.get_by_role('button', name='Crear expediente').click()
        expect(dialog).to_be_hidden()
        expect(page.get_by_label('Expediente activo').locator('option:checked')).to_have_text('Expediente Firefox')
        browser.close()


def test_custom_select_search_confirm_modal_and_tools_grouped_by_category(report_browser):
    page, origin = report_browser
    native_dialogs = []
    page.on('dialog', lambda dialog: (native_dialogs.append(dialog.message), dialog.dismiss()))
    page.goto(origin)
    page.get_by_role('button', name='Añadir caso').click()
    dialog = page.get_by_role('dialog', name='Nuevo expediente')
    dialog.get_by_label('Nombre', exact=True).fill('Expediente de interfaz')
    dialog.get_by_role('button', name='Crear expediente').click()
    expect(dialog).to_be_hidden()
    # Unsaved changes are confirmed in the application's own modal, never a native alert.
    page.get_by_role('button', name='Gestionar').click()
    manage = page.get_by_role('dialog', name='Gestionar expediente')
    manage.get_by_label('Nombre', exact=True).fill('Expediente modificado')
    manage.get_by_role('button', name='Cancelar').click()
    confirm = page.get_by_role('dialog', name='¿Descartar cambios?')
    expect(confirm).to_be_visible()
    confirm.get_by_role('button', name='Descartar').click()
    expect(manage).to_be_hidden()
    assert native_dialogs == []

    page.get_by_role('navigation', name='Menú principal').get_by_role('link', name='Herramientas', exact=True).click()
    expect(page.get_by_role('button', name='Nueva categoría')).to_have_count(0)
    groups = page.locator('.cataloggroup > summary')
    expect(groups.first).to_contain_text('Alias')
    # Searchable select: the native select stays the source of truth.
    category_filter = page.locator('label.toolbar-field', has_text='Categoría')
    filter_select = category_filter.locator('select')
    category_filter.locator('.ig-select-trigger').click()
    page.get_by_role('searchbox', name='Buscar opción').fill('correo')
    options = page.get_by_role('listbox', name='Opciones').get_by_role('option')
    expect(options.filter(visible=True)).to_have_count(1)
    options.filter(visible=True).click()
    expect(filter_select).to_have_value('email')
    expect(groups).to_have_count(1)
    expect(groups.first).to_contain_text('Correo')

    page.get_by_role('button', name='＋ Añadir herramienta').click()
    form = page.get_by_role('dialog', name='Añadir herramienta')
    expect(form.get_by_label('Nombre de la herramienta')).to_be_visible()
    # A select inside the modal opens right below its own field.
    cost = form.locator('.editor-field', has_text='Coste').locator('.ig-select-trigger')
    cost.click()
    menu = form.locator('.ig-select-menu:visible')
    trigger_box, menu_box = cost.bounding_box(), menu.bounding_box()
    assert abs(menu_box['x'] - trigger_box['x']) < 2 and 0 <= menu_box['y'] - (trigger_box['y'] + trigger_box['height']) < 8
    page.keyboard.press('Escape')
    expect(form).to_be_visible()
    form.get_by_label('Nombre de la herramienta').fill('Herramienta sin categoría')
    form.get_by_role('button', name='Guardar ficha').click()
    expect(form.get_by_role('alert')).to_have_text('Selecciona al menos una categoría.')
