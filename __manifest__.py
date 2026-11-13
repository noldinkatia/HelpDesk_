
{
    'name': 'Mantenimiento de Equipos - Helpdesk',
    'version': '19.0.1.4.0',
    'category': 'Services/Helpdesk',
    'summary': 'Sistema de tickets de mantenimiento con estadísticas y respuestas del técnico',
    'author': 'Tu nombre',
    'license': 'LGPL-3',

    'depends': [
        'base',
        'mail',
        'web',
        'hr',
    ],

    'data': [
        'security/ir.model.access.csv',
        'views/equipment_request_views.xml',
        'data/dashboard_data.xml',
    ],

    'assets': {
        'web.assets_backend': [
            # Estilos
            'equipment_maintenance/static/src/scss/dashboard.scss',
            'equipment_maintenance/static/src/scss/tickets.scss',
            'equipment_maintenance/static/src/scss/stats.scss',
            'equipment_maintenance/static/src/scss/helpdesk.scss',

            # Estadísticas
            'equipment_maintenance/static/src/stats/stats.xml',
            'equipment_maintenance/static/src/stats/stats.js',

            # Interfaz Helpdesk
            'equipment_maintenance/static/src/helpdesk/helpdesk.xml',
            'equipment_maintenance/static/src/helpdesk/helpdesk.js',
        ],
    },

    'installable': True,
    'application': True,
    'auto_install': False,
}
