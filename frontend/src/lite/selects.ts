// Every native <select> is drawn as the V8 custom select with search. The native element stays in the DOM
// (transparent, same box) as the source of truth: Svelte bindings, forms and labels keep working unchanged.

type Enhanced = { refresh: () => void };
const enhanced = new WeakMap<HTMLSelectElement, Enhanced>();
let counter = 0;

function schedule(select: HTMLSelectElement | null | undefined) {
  const item = select && enhanced.get(select);
  if (item) queueMicrotask(item.refresh);
}

// Svelte sets `value`, `selectedIndex` or `option.selected` directly; those writes do not mutate the DOM.
function intercept(proto: object, name: string, owner: (self: Element) => HTMLSelectElement | null) {
  const descriptor = Object.getOwnPropertyDescriptor(proto, name);
  if (!descriptor?.set) return;
  Object.defineProperty(proto, name, {
    ...descriptor,
    set(this: Element, value: unknown) { descriptor.set!.call(this, value); schedule(owner(this)); },
  });
}
const itself = (self: Element) => self as HTMLSelectElement;
intercept(HTMLSelectElement.prototype, "value", itself);
intercept(HTMLSelectElement.prototype, "selectedIndex", itself);
intercept(HTMLOptionElement.prototype, "selected", (self) => self.parentElement?.closest("select") ?? null);

function labelText(select: HTMLSelectElement): string {
  const aria = select.getAttribute("aria-label");
  if (aria) return aria;
  const label = select.labels?.[0];
  if (!label) return "";
  const copy = label.cloneNode(true) as HTMLElement;
  copy.querySelectorAll("select, .ig-select, input, textarea, button").forEach((node) => node.remove());
  return copy.textContent?.trim() ?? "";
}

function enhance(select: HTMLSelectElement) {
  if (enhanced.has(select) || select.multiple || select.dataset.native !== undefined) return;
  const id = `ig-select-${++counter}`;
  const wrapper = document.createElement("div");
  wrapper.className = "ig-select";
  select.before(wrapper);
  wrapper.append(select);
  select.classList.add("ig-native");
  select.tabIndex = -1;

  const description = document.createElement("span");
  description.id = `${id}-label`;
  description.className = "ig-hidden";
  const trigger = document.createElement("button");
  trigger.type = "button";
  trigger.className = "ig-select-trigger";
  trigger.setAttribute("aria-haspopup", "listbox");
  trigger.setAttribute("aria-expanded", "false");
  trigger.setAttribute("aria-describedby", description.id);
  const menu = document.createElement("div");
  menu.className = "ig-select-menu";
  menu.hidden = true;
  const search = document.createElement("input");
  search.type = "search";
  search.className = "ig-select-search";
  search.placeholder = "Buscar…";
  search.autocomplete = "off";
  search.setAttribute("aria-controls", `${id}-list`);
  const list = document.createElement("div");
  list.id = `${id}-list`;
  list.setAttribute("role", "listbox");
  menu.append(search, list);
  wrapper.append(description, trigger, menu);

  let active = 0;
  const visible = () => [...list.querySelectorAll<HTMLButtonElement>("[role=option]:not([hidden])")];

  function refresh() {
    const selected = select.selectedOptions[0];
    trigger.textContent = selected?.textContent?.trim() || "—";
    trigger.disabled = select.disabled;
    description.textContent = labelText(select);
    // Generic names: the field's own label belongs to the native select only (no duplicate accessible names).
    search.setAttribute("aria-label", "Buscar opción");
    list.setAttribute("aria-label", "Opciones");
    if (!menu.hidden) render();
  }

  function render() {
    const query = search.value.trim().toLocaleLowerCase("es");
    list.replaceChildren(...[...select.options].map((option, index) => {
      const item = document.createElement("button");
      item.type = "button";
      item.tabIndex = -1;
      item.setAttribute("role", "option");
      item.setAttribute("aria-selected", String(option.selected));
      item.dataset.index = String(index);
      item.textContent = option.textContent?.trim() || "—";
      item.disabled = option.disabled;
      item.hidden = Boolean(query) && !item.textContent.toLocaleLowerCase("es").includes(query);
      item.addEventListener("mousedown", (event) => event.preventDefault());
      item.addEventListener("click", () => choose(index));
      return item;
    }));
    const shown = visible();
    active = Math.max(0, shown.findIndex((item) => item.getAttribute("aria-selected") === "true"));
    highlight(shown);
  }

  function highlight(shown = visible()) {
    shown.forEach((item, index) => item.classList.toggle("active", index === active));
    shown[active]?.scrollIntoView({ block: "nearest" });
  }

  function place() {
    const box = trigger.getBoundingClientRect();
    const below = innerHeight - box.bottom;
    menu.style.left = `${box.left}px`;
    menu.style.width = `${Math.max(box.width, 200)}px`;
    menu.style.bottom = "";
    menu.style.top = `${box.bottom + 4}px`;
    // Inside a modal <dialog> "fixed" may resolve against the dialog box: correct by the measured offset.
    const drawn = menu.getBoundingClientRect();
    const left = box.left + (box.left - drawn.left);
    let top = box.bottom + 4 + (box.bottom + 4 - drawn.top);
    if (below < Math.min(drawn.height, 260) + 8 && box.top > below) top -= drawn.height + box.height + 8;
    menu.style.left = `${left}px`;
    menu.style.top = `${top}px`;
  }

  function open() {
    if (select.disabled || !menu.hidden) return;
    search.value = "";
    search.hidden = select.options.length <= 6;
    render();
    menu.hidden = false;
    trigger.setAttribute("aria-expanded", "true");
    place();
    (search.hidden ? trigger : search).focus();
    document.addEventListener("pointerdown", outside, true);
    window.addEventListener("scroll", reposition, true);
    window.addEventListener("resize", reposition);
  }

  function close(focus = true) {
    if (menu.hidden) return;
    menu.hidden = true;
    trigger.setAttribute("aria-expanded", "false");
    document.removeEventListener("pointerdown", outside, true);
    window.removeEventListener("scroll", reposition, true);
    window.removeEventListener("resize", reposition);
    if (focus) trigger.focus();
  }

  function reposition(event: Event) {
    if (event.type === "scroll" && menu.contains(event.target as Node)) return;
    place();
  }

  function outside(event: Event) {
    if (!wrapper.contains(event.target as Node)) close(false);
  }

  function choose(index: number) {
    const option = select.options[index];
    if (!option || option.disabled) return;
    if (select.selectedIndex !== index) {
      select.selectedIndex = index;
      select.dispatchEvent(new Event("input", { bubbles: true }));
      select.dispatchEvent(new Event("change", { bubbles: true }));
    }
    close();
    refresh();
  }

  function keys(event: KeyboardEvent) {
    const shown = visible();
    if (event.key === "ArrowDown" || event.key === "ArrowUp") {
      event.preventDefault();
      if (menu.hidden) return open();
      active = (active + (event.key === "ArrowDown" ? 1 : -1) + shown.length) % Math.max(shown.length, 1);
      highlight(shown);
    } else if (event.key === "Enter" && !menu.hidden) {
      event.preventDefault();
      const item = shown[active];
      if (item) choose(Number(item.dataset.index));
    } else if (event.key === "Escape" && !menu.hidden) {
      event.preventDefault();
      event.stopPropagation();
      close();
    } else if (event.key === "Tab") {
      close(false);
    }
  }

  trigger.addEventListener("click", () => (menu.hidden ? open() : close()));
  trigger.addEventListener("keydown", keys);
  search.addEventListener("keydown", keys);
  search.addEventListener("input", () => { render(); active = 0; highlight(); });
  select.addEventListener("change", refresh);
  select.addEventListener("focus", () => trigger.focus());
  new MutationObserver(refresh).observe(select, { childList: true, subtree: true, characterData: true, attributes: true });
  enhanced.set(select, { refresh });
  refresh();
}

export function enhanceSelects(root: HTMLElement = document.body) {
  root.querySelectorAll("select").forEach(enhance);
  new MutationObserver((records) => {
    for (const record of records) {
      record.addedNodes.forEach((node) => {
        if (node instanceof HTMLSelectElement) enhance(node);
        else if (node instanceof HTMLElement) node.querySelectorAll("select").forEach(enhance);
      });
    }
  }).observe(root, { childList: true, subtree: true });
}
