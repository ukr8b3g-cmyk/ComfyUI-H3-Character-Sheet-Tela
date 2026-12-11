import { app } from "../../scripts/app.js";
import { api } from "../../scripts/api.js";
import { installHoverHelp } from "./hover_help.js";

const nodeType = "H3CharacterSheetTelaRender";
const modelFields = ["checkpoint", "text_encoder", "image_vae", "video_vae"];
const previousOrder = ["steps", "cfg", "vram_budget", ...modelFields];
const widgetOrder = [...modelFields, "steps", "cfg", "use_model_schedule", "vram_budget"];

function migrateWidgets(graph) {
    for (const node of graph.nodes ?? []) {
        if (node.type !== nodeType) continue;
        const named = node.widgets_values_named;
        const values = node.widgets_values;
        const previous = typeof values?.[0] === "number" ||
            (named && Object.hasOwn(named, "steps") && !Object.hasOwn(named, "use_model_schedule"));
        if (!previous || typeof named?.use_model_schedule === "boolean") continue;

        const settings = {...Object.fromEntries(previousOrder.map((key, index) => [key, values?.[index]])), ...named};
        const connected = node.inputs?.some(input => input.name === "steps" && input.link != null);
        const usesSchedule = !connected && (!settings.steps || settings.steps === 0);
        const migrated = {
            ...settings,
            steps: settings.steps > 0 ? settings.steps : 6,
            cfg: settings.cfg ?? 1,
            vram_budget: settings.vram_budget ?? "auto",
            use_model_schedule: usesSchedule,
        };
        node.widgets_values = widgetOrder.map(key => migrated[key]);
        node.widgets_values_named = Object.fromEntries(widgetOrder.map(key => [key, migrated[key]]));
    }
    for (const subgraph of graph.definitions?.subgraphs ?? []) migrateWidgets(subgraph);
}

function connectSettings(node) {
    const fields = Object.fromEntries(node.widgets.map(w => [w.name, w]));
    const {checkpoint, steps, use_model_schedule: schedule} = fields;
    const defaults = modelFields.map(key => [fields[key], fields[key].value]);
    for (const [input] of defaults) {
        input.options.values = input.options.values.filter(value => value !== "Auto");
    }
    steps.options.min = 1;

    let pddSteps, lastManual, lastChoice;
    let requestId = 0;

    function setInput(input, value) {
        if (input.value === value) return;
        const previous = input.value;
        input.value = value;
        node.onWidgetChanged?.(input.name, value, previous, input);
    }

    function showModelSteps() {
        const auto = schedule.value;
        if (auto && pddSteps != null) setInput(steps, pddSteps);
        steps.options.hidden = auto && pddSteps == null;
        node.setDirtyCanvas(true, true);
    }

    async function refreshModel(force = false) {
        const linked = node.inputs?.some(input => input.name === "checkpoint" && input.link != null);
        const choice = linked ? null : checkpoint.value;
        if (!force && choice === lastChoice) return;
        lastChoice = choice;
        const current = ++requestId;
        pddSteps = undefined;
        showModelSteps();
        if (!choice || choice === "Select a file") return;
        try {
            const response = await api.fetchApi("/h3-sheet-tela/checkpoint?" + new URLSearchParams({choice}));
            if (!response.ok) throw Error();
            const info = await response.json();
            if (current !== requestId) return;
            pddSteps = info.pdd_steps;
        } catch {
            if (current !== requestId) return;
            lastChoice = undefined;
        }
        showModelSteps();
    }

    function sync() {
        for (const [input, initial] of defaults) {
            if (input.value === "Auto") setInput(input, initial);
        }
        if (!schedule.value && steps.value > 0) lastManual = steps.value;
        showModelSteps();
        void refreshModel();
    }

    for (const [target, hook, update] of [
        [checkpoint, "callback", sync],
        [steps, "callback", () => {
            lastManual = steps.value;
            setInput(schedule, false);
            showModelSteps();
        }],
        [schedule, "callback", () => {
            if (!schedule.value) setInput(steps, lastManual ?? steps.value);
            showModelSteps();
        }],
        [node, "onConfigure", sync], [node, "onConnectionsChange", sync],
    ]) {
        const previous = target[hook];
        target[hook] = function (...args) {
            const result = previous?.apply(this, args);
            update();
            return result;
        };
    }
    queueMicrotask(sync);
    return refreshModel;
}

app.registerExtension({
    name: "h3.characterSheet.tela",
    setup() { installHoverHelp(app, nodeType); },
    beforeConfigureGraph: migrateWidgets,
    nodeCreated(node) {
        if (node.comfyClass !== nodeType) return;
        const ja = (app.ui?.settings?.getSettingValue("Comfy.Locale") || navigator.language).startsWith("ja");
        const label = (en, jp) => ja ? jp : en;
        const refreshModel = connectSettings(node);
        const setupHelp = label("Check the selected weights and prepare the Tela and FFmpeg runtimes.",
            "選択中の重みと、Tela・FFmpegの準備状況を確認します。");
        const setupButton = node.addWidget("button", label("Setup", "セットアップ"), null, async () => {
            const models = Object.fromEntries(modelFields.map(key => [
                key, node.widgets.find(w => w.name === key).value,
            ]));
            async function check(install) {
                const response = await api.fetchApi("/h3-sheet-tela/setup", {
                    method: "POST", headers: {"Content-Type": "application/json"},
                    body: JSON.stringify({install, models})
                });
                const data = await response.json();
                if (!response.ok) throw Error(data.error || response.statusText);
                return data;
            }
            try {
                let info = await check(false);
                if (info.missing.length) {
                    const message = label("Download missing runtime components?", "不足するランタイムを取得しますか？");
                    const details = [message, info.missing.join(", "), info.assets.tela_issue].filter(Boolean);
                    if (!confirm(details.join("\n"))) return;
                    info = await check(true);
                }
                void refreshModel(true);
                alert([info.assets.version, info.model_error, ...Object.entries({...info.models, ...info.assets})
                    .filter(([k]) => k !== "version" && k !== "tela_issue")
                    .map(([k,v]) => k + " · " + v)].filter(Boolean).join("\n"));
            } catch (error) {
                alert(error.message);
            }
        }, {serialize: false, tooltip: setupHelp});
        setupButton.tooltip = setupHelp;
        const releaseHelp = label("Stop the idle Tela process and free its GPU memory.",
            "待機中のTelaを終了して、使用中のVRAMを解放します。");
        const releaseButton = node.addWidget("button", label("Release Tela", "Telaを解放"), null, async () => {
            const res = await api.fetchApi("/h3-sheet-tela/release", {method: "POST"});
            alert(await res.text());
        }, {serialize: false, tooltip: releaseHelp});
        releaseButton.tooltip = releaseHelp;
    }
});
