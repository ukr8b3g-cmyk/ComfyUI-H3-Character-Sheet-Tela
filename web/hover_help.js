import { api } from "../../scripts/api.js";

export function installHoverHelp(app, nodeType) {
    const tip = document.createElement("div");
    tip.id = "h3-tela-hover-help";
    tip.setAttribute("role", "tooltip");
    tip.hidden = true;
    document.body.append(tip);

    const style = document.createElement("style");
    style.textContent = `
        #h3-tela-hover-help {
            position: fixed; z-index: 10000; pointer-events: none;
            max-width: min(350px, calc(100vw - 16px)); padding: 7px 10px;
            border: 1px solid var(--border-color, #555); border-radius: 5px;
            background: var(--comfy-menu-bg, #242424); color: var(--input-text, #eee);
            font: 12px/1.4 sans-serif; overflow-wrap: anywhere;
        }
        body:has(#h3-tela-hover-help:not([hidden])) .node-tooltip { visibility: hidden; }
    `;
    document.head.append(style);

    const definitions = new Map();
    function getDefinitions(locale) {
        if (!definitions.has(locale)) {
            const json = async path => {
                const response = await api.fetchApi(path);
                if (!response.ok) throw new Error("Failed to read node help");
                return response.json();
            };
            const request = Promise.all([
                json("/object_info/" + nodeType),
                locale === "en" ? null : json("/i18n").catch(() => null),
            ]).then(([nodes, translations]) => ({
                base: nodes[nodeType],
                localized: translations?.[locale]?.nodeDefs?.[nodeType],
            })).catch(error => {
                definitions.delete(locale);
                throw error;
            });
            definitions.set(locale, request);
        }
        return definitions.get(locale);
    }

    let key, timer, generation = 0, pointer;
    function hide() {
        clearTimeout(timer);
        key = undefined;
        tip.hidden = true;
        generation++;
    }

    function targetAt(event) {
        const canvas = app.canvas;
        if (!canvas?.graph || canvas.linkConnector?.isConnecting) return;
        if (event.target !== canvas.canvas) {
            const root = event.target.closest?.("[data-node-id]");
            const node = root && canvas.graph.getNodeById(root.dataset.nodeId);
            if (node?.type !== nodeType) return;
            const element = event.target.closest("[data-node-tooltip]");
            const text = element?.dataset.nodeTooltip;
            if (text) return {node, kind: "text", id: text, text};
            const field = event.target.closest("[data-widget-name]")?.dataset.widgetName;
            if (field) {
                const widget = node.widgets?.find(w => w.name === field);
                return {node, kind: "input", id: field, text: widget?.tooltip};
            }
            const caption = event.target.closest("button")?.textContent.trim();
            const button = node.widgets?.find(w => w.type === "button" && w.name === caption);
            if (button?.tooltip) return {node, kind: "text", id: button.name, text: button.tooltip};
            const slot = event.target.closest(".lg-slot--input, .lg-slot--output");
            if (slot) {
                const isInput = slot.classList.contains("lg-slot--input");
                const selector = isInput ? ".lg-slot--input" : ".lg-slot--output";
                const index = Array.from(root.querySelectorAll(selector)).indexOf(slot);
                if (!isInput && index >= 0) return {node, kind: "output", id: index};
                if (node.inputs?.[index]) return {node, kind: "input", id: node.inputs[index].name};
            }
            return;
        }

        const rect = canvas.canvas.getBoundingClientRect();
        const [x, y] = canvas.ds.convertCanvasToOffset([event.clientX - rect.left, event.clientY - rect.top]);
        const node = canvas.graph.getNodeOnPos(x, y);
        if (node?.type !== nodeType || node.flags?.collapsed) return;
        const widget = node.getWidgetOnPos(x, y, true);
        if (widget) return {node, kind: "input", id: widget.name, text: widget.tooltip};
        const near = (input, index) => {
            const [slotX, slotY] = node.getConnectionPos(input, index);
            const horizontal = input ? x - slotX : slotX - x;
            return horizontal >= -10 && horizontal <= 140 && Math.abs(y - slotY) <= 8;
        };
        const input = node.inputs?.findIndex((_, i) => near(true, i));
        if (input >= 0) return {node, kind: "input", id: node.inputs[input].name};
        const output = node.outputs?.findIndex((_, i) => near(false, i));
        if (output >= 0) return {node, kind: "output", id: output};
        if (y < node.pos[1]) return {node, kind: "title", id: ""};
    }

    async function show(target, current) {
        const locale = (app.ui?.settings?.getSettingValue("Comfy.Locale") || navigator.language).split("-")[0];
        let text = target.text;
        if (!text) {
            const {base, localized} = await getDefinitions(locale);
            if (target.kind === "input") {
                const input = base?.input;
                text = localized?.inputs?.[target.id]?.tooltip ??
                    (input?.required?.[target.id] ?? input?.optional?.[target.id])?.[1]?.tooltip;
            } else if (target.kind === "output") {
                text = localized?.outputs?.[target.id]?.tooltip ?? base?.output_tooltips?.[target.id];
            } else {
                text = localized?.description ?? base?.description;
            }
        }
        if (current !== generation || !text) return;
        tip.textContent = text;
        tip.hidden = false;
        const x = Math.max(8, Math.min(pointer.x + 12, innerWidth - tip.offsetWidth - 8));
        const y = pointer.y + tip.offsetHeight + 22 < innerHeight
            ? pointer.y + 14 : Math.max(8, pointer.y - tip.offsetHeight - 10);
        tip.style.left = x + "px";
        tip.style.top = y + "px";
    }

    window.addEventListener("pointermove", event => {
        const target = event.pointerType !== "touch" && event.buttons === 0 && targetAt(event);
        if (!target) {
            hide();
            return;
        }
        pointer = {x: event.clientX, y: event.clientY};
        const next = target.node.id + ":" + target.kind + ":" + target.id;
        if (key === next) return;
        hide();
        key = next;
        const current = generation;
        timer = setTimeout(() => { void show(target, current).catch(() => {}); }, 250);
    }, true);
    for (const event of ["pointerdown", "wheel", "blur"]) window.addEventListener(event, hide, true);
    document.addEventListener("pointerout", event => { if (!event.relatedTarget) hide(); });
}
