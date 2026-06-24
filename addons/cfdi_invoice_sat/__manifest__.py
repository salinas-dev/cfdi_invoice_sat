# -*- coding: utf-8 -*-
{
    'name': 'CFDI Invoice SAT',
    'version': '17.0.2.0.0',
    'category': 'Accounting/Localizations',
    'summary': 'Sistema contable-fiscal CFDI para contadores en México',
    'description': """
Sistema contable-fiscal para administrar CFDIs emitidos y recibidos del SAT.

Funcionalidades:
----------------
* Importación individual y masiva de XML (ZIP)
* Clasificación emitidos / recibidos
* Detección de duplicados e inconsistencias fiscales
* Consulta de estatus SAT
* Dashboard contable con KPIs e IVA
* Reportes, gráficas y exportación Excel
* Roles: Auxiliar, Contador, Supervisor Fiscal, Administrador
    """,
    'author': 'cfdi_invoice_sat',
    'website': 'https://github.com/your-org/cfdi_invoice_sat',
    'license': 'LGPL-3',
    'depends': [
        'base',
        'base_setup',
        'mail',
        'web',
    ],
    'external_dependencies': {
        'python': ['lxml', 'xlsxwriter'],
    },
    'data': [
        'security/cfdi_security.xml',
        'security/ir.model.access.csv',
        'data/ir_sequence_data.xml',
        'views/cfdi_invoice_views.xml',
        'views/cfdi_partner_views.xml',
        'views/cfdi_dashboard_views.xml',
        'views/cfdi_config_views.xml',
        'wizard/cfdi_import_wizard_views.xml',
        'wizard/cfdi_export_wizard_views.xml',
        'reports/cfdi_report_templates.xml',
        'reports/cfdi_report.xml',
        'views/cfdi_menus.xml',
    ],
    'demo': [
        'data/demo_data.xml',
    ],
    'installable': True,
    'application': True,
    'auto_install': False,
}
