from odoo import api, fields, models

MODULE = 'equipment_maintenance'


class EquipmentMaintenanceDashboard(models.Model):
    """Registro único que alimenta el tablero 'Resumen' (valores calculados por usuario)."""
    _name = 'equipment.maintenance.dashboard'
    _description = 'Resumen Helpdesk'

    name = fields.Char(default='Resumen')

    # --- Mis tickets (como solicitante) ---
    my_open = fields.Integer(compute='_compute_stats')
    my_high = fields.Integer(compute='_compute_stats')
    my_urgent = fields.Integer(compute='_compute_stats')
    my_avg_open = fields.Float(compute='_compute_stats')
    my_avg_high = fields.Float(compute='_compute_stats')
    my_avg_urgent = fields.Float(compute='_compute_stats')
    my_unread = fields.Integer(compute='_compute_stats')
    my_replied = fields.Integer(compute='_compute_stats')

    # --- Panel de TI ---
    it_pending = fields.Integer(compute='_compute_stats')
    it_in_progress = fields.Integer(compute='_compute_stats')
    it_to_deliver = fields.Integer(compute='_compute_stats')
    it_assigned_open = fields.Integer(compute='_compute_stats')
    it_assigned_urgent = fields.Integer(compute='_compute_stats')
    it_delivered_today = fields.Integer(compute='_compute_stats')

    # ---------- Dominios (compartidos entre cálculo y botones) ----------
    def _domains(self):
        uid = self.env.uid
        today = fields.Datetime.start_of(fields.Datetime.now(), 'day')
        mine_open = [('create_uid', '=', uid), ('state', '!=', 'delivered')]
        assigned_open = [('assigned_to_id', '=', uid), ('state', '!=', 'delivered')]
        return {
            'my_open': mine_open,
            'my_high': mine_open + [('priority', '=', '2')],
            'my_urgent': mine_open + [('priority', '=', '3')],
            'my_unread': [('create_uid', '=', uid), ('reply_unread', '=', True)],
            'my_replied': [('create_uid', '=', uid), ('sent_diagnostic', '!=', False)],
            'it_pending': [('state', '=', 'sent')],
            'it_in_progress': [('state', '=', 'in_progress')],
            'it_to_deliver': [('state', '=', 'done')],
            'it_assigned_open': assigned_open,
            'it_assigned_urgent': assigned_open + [('priority', '=', '3')],
            'it_delivered_today': [
                ('assigned_to_id', '=', uid),
                ('state', '=', 'delivered'),
                ('date_delivered', '>=', today),
            ],
        }

    def _avg_hours(self, domain):
        tickets = self.env['equipment.maintenance.request'].search(domain)
        if not tickets:
            return 0.0
        now = fields.Datetime.now()
        total = sum((now - t.create_date).total_seconds() for t in tickets)
        return total / len(tickets) / 3600.0

    @api.depends_context('uid')
    def _compute_stats(self):
        Ticket = self.env['equipment.maintenance.request']
        domains = self._domains()
        values = {key: Ticket.search_count(dom) for key, dom in domains.items()}
        values['my_avg_open'] = self._avg_hours(domains['my_open'])
        values['my_avg_high'] = self._avg_hours(domains['my_high'])
        values['my_avg_urgent'] = self._avg_hours(domains['my_urgent'])
        for rec in self:
            rec.update(values)

    # ---------- Apertura de listas filtradas ----------
    def _open_tickets(self, name, key, technician=False):
        ref = self.env.ref
        suffix = '' if technician else 'user_'
        list_view = ref(f'{MODULE}.view_equipment_maintenance_request_{suffix}tree')
        form_view = ref(
            f'{MODULE}.view_equipment_maintenance_request_form' if technician
            else f'{MODULE}.view_equipment_maintenance_request_user_form'
        )
        search_view = ref(f'{MODULE}.view_equipment_maintenance_request_search')
        return {
            'type': 'ir.actions.act_window',
            'name': name,
            'res_model': 'equipment.maintenance.request',
            'view_mode': 'list,form',
            'views': [(list_view.id, 'list'), (form_view.id, 'form')],
            'search_view_id': (search_view.id, search_view.name),
            'domain': self._domains()[key],
        }

    def action_open_my_open(self):
        return self._open_tickets('Mis tickets abiertos', 'my_open')

    def action_open_my_high(self):
        return self._open_tickets('Mis tickets: prioridad alta', 'my_high')

    def action_open_my_urgent(self):
        return self._open_tickets('Mis tickets urgentes', 'my_urgent')

    def action_open_my_unread(self):
        return self._open_tickets('Respuestas sin leer', 'my_unread')

    def action_open_my_replied(self):
        return self._open_tickets('Tickets con respuesta del técnico', 'my_replied')

    def action_open_it_pending(self):
        return self._open_tickets('Pendientes de atender', 'it_pending', technician=True)

    def action_open_it_in_progress(self):
        return self._open_tickets('En revisión', 'it_in_progress', technician=True)

    def action_open_it_to_deliver(self):
        return self._open_tickets('Por entregar', 'it_to_deliver', technician=True)

    def action_open_it_assigned_open(self):
        return self._open_tickets('Asignados a mí', 'it_assigned_open', technician=True)

    def action_open_it_assigned_urgent(self):
        return self._open_tickets('Mis asignados urgentes', 'it_assigned_urgent', technician=True)

    def action_open_it_delivered_today(self):
        return self._open_tickets('Entregados hoy', 'it_delivered_today', technician=True)