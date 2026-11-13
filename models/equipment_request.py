
from odoo import api, fields, models, _
from odoo.exceptions import UserError


class EquipmentMaintenanceRequest(models.Model):
    _name = 'equipment.maintenance.request'
    _description = 'Solicitud de Mantenimiento de Equipo'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'priority desc, create_date desc'

    name = fields.Char(
        string='Título',
        required=True,
        tracking=True,
    )

    department = fields.Many2one(
        'hr.department',
        string='Departamento',
        required=True,
        tracking=True,
    )

    equipment_model = fields.Char(
        string='Equipo / Modelo',
    )

    priority = fields.Selection(
        [
            ('0', 'Normal'),
            ('1', 'Baja'),
            ('2', 'Alta'),
            ('3', 'Urgente'),
        ],
        string='Prioridad',
        default='0',
        tracking=True,
    )

    state = fields.Selection(
        [
            ('draft', 'Borrador'),
            ('sent', 'Enviado a TI'),
            ('in_progress', 'En revisión'),
            ('done', 'Terminado'),
            ('delivered', 'Entregado'),
        ],
        string='Estado',
        default='draft',
        required=True,
        tracking=True,
        copy=False,
    )

    # Usuarios vinculados a empleados del departamento TI
    technician_user_ids = fields.Many2many(
        'res.users',
        string='Técnicos de TI',
        compute='_compute_technician_user_ids',
        compute_sudo=True,
    )

    assigned_to_id = fields.Many2one(
        'res.users',
        string='Asignado a',
        tracking=True,
    )

    description = fields.Text(
        string='Descripción del problema',
    )

    diagnostic = fields.Text(
        string='Informe técnico',
        copy=False,
    )

    sent_diagnostic = fields.Text(
        string='Diagnóstico enviado',
        readonly=True,
        copy=False,
    )

    diagnostic_sent_date = fields.Datetime(
        string='Fecha de envío del diagnóstico',
        readonly=True,
        copy=False,
    )

    reply_status = fields.Selection(
        [
            ('none', 'Sin respuesta'),
            ('unread', 'Sin leer'),
            ('read', 'Leída'),
        ],
        string='Estado de lectura',
        default='none',
        copy=False,
    )

    reply_unread = fields.Boolean(
        string='Respuesta sin leer',
        compute='_compute_reply_unread',
        store=True,
    )

    @api.depends_context('uid')
    def _compute_technician_user_ids(self):
        employees = self.env['hr.employee'].sudo().search([
            ('department_id.name', '=', 'Soporte TI'),
            ('user_id', '!=', False),
        ])

        users = employees.mapped('user_id')

        for rec in self:
            rec.technician_user_ids = users

    @api.depends('reply_status')
    def _compute_reply_unread(self):
        for rec in self:
            rec.reply_unread = rec.reply_status == 'unread'

    def web_read(self, specification):
        result = super().web_read(specification)

        unread = self.filtered(
            lambda r: r.reply_status == 'unread'
            and r.create_uid == self.env.user
        )

        if unread:
            unread.sudo().write({
                'reply_status': 'read',
            })

        return result

    def action_send_to_it(self):
        for rec in self:
            if not rec.description:
                raise UserError(_(
                    'Describí el problema antes de enviar el ticket a Informática.'
                ))

            rec.state = 'sent'
            rec.message_post(
                body=_('Ticket enviado a Informática.')
            )

        return True

    def action_set_in_progress(self):
        for rec in self:
            rec.write({
                'state': 'in_progress',
                'assigned_to_id': rec.assigned_to_id.id or self.env.user.id,
            })

            rec.message_post(
                body=_('El técnico inició la revisión del equipo.')
            )

        return True

    def action_set_done(self):
        for rec in self:
            rec.state = 'done'

            rec.message_post(
                body=_('La revisión del equipo fue terminada.')
            )

        return True

    def action_set_delivered(self):
        for rec in self:
            rec.state = 'delivered'

            rec.message_post(
                body=_('El equipo fue entregado al usuario.')
            )

        return True

    def action_send_diagnostic(self):
        for rec in self:
            if not rec.diagnostic:
                raise UserError(_(
                    'Escribí el informe técnico antes de enviarlo.'
                ))

            rec.write({
                'sent_diagnostic': rec.diagnostic,
                'diagnostic_sent_date': fields.Datetime.now(),
                'reply_status': 'unread',
            })

            partner = rec.create_uid.partner_id

            rec.message_post(
                body=_('El técnico envió un diagnóstico para tu ticket.'),
                partner_ids=partner.ids,
                subtype_xmlid='mail.mt_comment',
            )

        return True
