from odoo import fields, models


class EquipmentMaintenanceArea(models.Model):
    _name = 'equipment.maintenance.area'
    _description = 'Área de Departamento'
    _order = 'department_id, name'

    name = fields.Char(string='Área', required=True)
    department_id = fields.Many2one(
        'hr.department', string='Departamento',
        required=True, ondelete='cascade',
    )