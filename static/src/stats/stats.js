import { Component, onWillStart, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { user } from "@web/core/user";

const MODEL = "equipment.maintenance.request";

// Categorías del tablero (excluye "draft": aún no fue enviado a Informática)
const CATEGORIES = [
    { key: "sent", label: "Recibidos", cardLabel: "Tickets Recibidos", color: "#4a86e0", css: "o_blue", icon: "fa-envelope-o" },
    { key: "in_progress", label: "En Reparación", cardLabel: "En Reparación", color: "#f5b942", css: "o_orange", icon: "fa-wrench" },
    { key: "delivered", label: "Entregados", cardLabel: "Entregados", color: "#5bbd8a", css: "o_green", icon: "fa-check" },
    { key: "done", label: "Terminados (Pendientes)", cardLabel: "Terminados (pendientes de retiro)", color: "#8e4fd6", css: "o_purple", icon: "fa-clock-o" },
];

const BAR_COLORS = ["#4a86e0", "#7a68ab", "#5bbd8a", "#f9a65a", "#e26d8a", "#3bb3c3"];

export class EquipmentStats extends Component {
    static template = "equipment_maintenance.Stats";
    static props = ["*"];

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.state = useState({ scope: "mine", records: [], loaded: false });
        onWillStart(() => this.load());
    }

    get domain() {
        return this.state.scope === "mine" ? [["create_uid", "=", user.userId]] : [];
    }

    async load() {
        this.state.records = await this.orm.searchRead(
            MODEL,
            [...this.domain, ["state", "in", CATEGORIES.map((c) => c.key)]],
            ["state", "department"]
        );
        this.state.loaded = true;
    }

    async setScope(scope) {
        this.state.scope = scope;
        await this.load();
    }

    get total() {
        return this.state.records.length;
    }

    get categories() {
        const total = this.total;
        return CATEGORIES.map((c) => {
            const count = this.state.records.filter((r) => r.state === c.key).length;
            return { ...c, count, pct: total ? ((count / total) * 100).toFixed(1) : "0.0" };
        });
    }

    // Segmentos de la dona (SVG, sin librerías externas)
    get segments() {
        const r = 70;
        const circ = 2 * Math.PI * r;
        const total = this.total;
        let offset = 0;
        return this.categories.map((c) => {
            const len = total ? (c.count / total) * circ : 0;
            const seg = { color: c.color, dash: `${len} ${circ - len}`, offset: -offset };
            offset += len;
            return seg;
        });
    }

    get departments() {
        const counts = {};
        for (const rec of this.state.records) {
            const d = rec.department;
            const name = Array.isArray(d) ? d[1] : d || "Sin departamento";
            counts[name] = (counts[name] || 0) + 1;
        }
        const entries = Object.entries(counts).sort((a, b) => b[1] - a[1]);
        const max = Math.max(1, ...entries.map((e) => e[1]));
        return entries.map(([name, count], i) => ({
            name,
            count,
            height: Math.round((count / max) * 100),
            color: BAR_COLORS[i % BAR_COLORS.length],
        }));
    }

    openCategory(cat) {
        this.action.doAction({
            type: "ir.actions.act_window",
            name: cat.cardLabel,
            res_model: MODEL,
            views: [[false, "kanban"], [false, "list"], [false, "form"]],
            domain: [...this.domain, ["state", "=", cat.key]],
        });
    }
}

registry.category("actions").add("equipment_maintenance.stats", EquipmentStats);