
import { Component, onWillStart, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { user } from "@web/core/user";

const MODEL = "equipment.maintenance.request";

const CATEGORIES = [
    {
        key: "sent",
        label: "Recibidos",
        cardLabel: "Tickets Recibidos",
        color: "#4a86e0",
        css: "o_blue",
        icon: "fa-envelope-o",
    },
    {
        key: "in_progress",
        label: "En Reparación",
        cardLabel: "En Reparación",
        color: "#f5b942",
        css: "o_orange",
        icon: "fa-wrench",
    },
    {
        key: "delivered",
        label: "Entregados",
        cardLabel: "Entregados",
        color: "#5bbd8a",
        css: "o_green",
        icon: "fa-check",
    },
    {
        key: "done",
        label: "Terminados (Pendientes)",
        cardLabel: "Terminados (pendientes de retiro)",
        color: "#8e4fd6",
        css: "o_purple",
        icon: "fa-clock-o",
    },
];

const BAR_COLORS = [
    "#4a86e0",
    "#7a68ab",
    "#5bbd8a",
    "#f9a65a",
    "#e26d8a",
    "#3bb3c3",
];

const STATE_LABELS = {
    draft: "Borrador",
    sent: "Recibido",
    in_progress: "En reparación",
    done: "Terminado",
    delivered: "Entregado",
};

export class EquipmentHelpdesk extends Component {
    static template = "equipment_maintenance.Helpdesk";
    static props = ["*"];

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.notification = useService("notification");

        this.state = useState({
            page: "tickets",
            scope: "mine",
            records: [],
            loaded: false,
            search: "",
            statusFilter: "all",
            sort: "newest",
            view: "grid",
        });

        onWillStart(() => this.loadTickets());
    }

    // Dominio según el alcance de las estadísticas.
    get domain() {
        return this.state.scope === "mine"
            ? [["create_uid", "=", user.userId]]
            : [];
    }

    // Cargar tickets.
    async loadTickets() {
        this.state.loaded = false;

        try {
            this.state.records = await this.orm.searchRead(
                MODEL,
                this.domain,
                [
                    "name",
                    "description",
                    "state",
                    "department",
                    "area",
                    "equipment_model",
                    "priority",
                    "assigned_to_id",
                    "create_date",
                    "reply_unread",
                ],
                {
                    order: "create_date desc",
                }
            );

            this.state.loaded = true;
        } catch (error) {
            this.state.loaded = true;

            this.notification.add(
                "No se pudieron cargar los tickets. Verificá los permisos y los campos del modelo.",
                { type: "danger" }
            );

            console.error("Error al cargar tickets:", error);
        }
    }

    // Cambiar de página.
    async changePage(page) {
        this.state.page = page;

        if (page === "tickets") {
            this.state.scope = "mine";
            await this.loadTickets();
        } else {
            await this.loadTickets();
        }
    }

    // Cambiar el alcance de las estadísticas.
    async setScope(scope) {
        this.state.scope = scope;
        await this.loadTickets();
    }

    // Cambiar entre tarjetas y lista.
    setView(view) {
        this.state.view = view;
    }

    // Crear un ticket.
    createTicket() {
        this.action.doAction({
            type: "ir.actions.act_window",
            name: "Crear Ticket",
            res_model: MODEL,
            views: [[false, "form"]],
            target: "current",
            context: {
                default_state: "draft",
            },
        });
    }

    // Abrir un ticket existente.
    openTicket(ticket) {
        this.action.doAction({
            type: "ir.actions.act_window",
            name: ticket.name || "Ticket",
            res_model: MODEL,
            res_id: ticket.id,
            views: [[false, "form"]],
            target: "current",
        });
    }

    // Generar número visual del ticket.
    getTicketNumber(id) {
        return "#TCK-" + String(id).padStart(4, "0");
    }

    // Nombre del estado.
    getStateLabel(state) {
        return STATE_LABELS[state] || state;
    }

    // Clase CSS del estado.
    getStateClass(state) {
        const classes = {
            draft: "draft",
            sent: "received",
            in_progress: "progress",
            done: "done",
            delivered: "delivered",
        };

        return classes[state] || "draft";
    }

    // Obtener nombre de un campo relacional o de texto.
    getRelationName(value) {
        if (Array.isArray(value)) {
            return value[1] || "-";
        }

        return value || "-";
    }

    // Formatear fecha.
    formatDate(value) {
        if (!value) {
            return "-";
        }

        const date = new Date(value.replace(" ", "T") + "Z");

        if (Number.isNaN(date.getTime())) {
            return value;
        }

        return date.toLocaleDateString("es-PY");
    }

    // Tickets visibles según filtros.
    get visibleTickets() {
        let records = [...this.state.records];

        if (this.state.statusFilter !== "all") {
            records = records.filter(
                (ticket) => ticket.state === this.state.statusFilter
            );
        }

        const search = this.state.search.trim().toLowerCase();

        if (search) {
            records = records.filter((ticket) => {
                const technician = this.getRelationName(
                    ticket.assigned_to_id
                );

                const department = ticket.department || "";

                const text = [
                    ticket.name,
                    ticket.description,
                    department,
                    ticket.area,
                    ticket.equipment_model,
                    technician,
                ]
                    .filter(Boolean)
                    .join(" ")
                    .toLowerCase();

                return text.includes(search);
            });
        }

        if (this.state.sort === "oldest") {
            records.reverse();
        }

        return records;
    }

    // Cantidad de tickets cargados.
    get ticketCount() {
        return this.state.records.length;
    }

    // Excluir borradores de las estadísticas.
    get statsRecords() {
        return this.state.records.filter((ticket) =>
            CATEGORIES.some(
                (category) => category.key === ticket.state
            )
        );
    }

    get total() {
        return this.statsRecords.length;
    }

    // Indicadores.
    get categories() {
        return CATEGORIES.map((category) => {
            const count = this.statsRecords.filter(
                (ticket) => ticket.state === category.key
            ).length;

            return {
                ...category,
                count,
                pct: this.total
                    ? ((count / this.total) * 100).toFixed(1)
                    : "0.0",
            };
        });
    }

    // Segmentos del gráfico circular.
    get segments() {
        const radius = 70;
        const circumference = 2 * Math.PI * radius;
        let offset = 0;

        return this.categories.map((category) => {
            const length = this.total
                ? (category.count / this.total) * circumference
                : 0;

            const segment = {
                color: category.color,
                dash: `${length} ${circumference - length}`,
                offset: -offset,
            };

            offset += length;

            return segment;
        });
    }

    // Tickets por departamento.
    get departments() {
        const counts = {};

        for (const ticket of this.statsRecords) {
            const name = ticket.department || "Sin departamento";

            counts[name] = (counts[name] || 0) + 1;
        }

        const entries = Object.entries(counts).sort(
            (a, b) => b[1] - a[1]
        );

        const max = Math.max(
            1,
            ...entries.map((entry) => entry[1])
        );

        return entries.map(([name, count], index) => ({
            name,
            count,
            height: Math.round((count / max) * 100),
            color: BAR_COLORS[index % BAR_COLORS.length],
        }));
    }

    // Abrir tickets de una categoría.
    openCategory(category) {
        this.action.doAction({
            type: "ir.actions.act_window",
            name: category.cardLabel,
            res_model: MODEL,
            views: [
                [false, "kanban"],
                [false, "list"],
                [false, "form"],
            ],
            domain: [
                ...this.domain,
                ["state", "=", category.key],
            ],
        });
    }
}

registry.category("actions").add(
    "equipment_maintenance.helpdesk",
    EquipmentHelpdesk
);
