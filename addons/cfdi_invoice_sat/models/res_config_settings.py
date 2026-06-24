# -*- coding: utf-8 -*-

from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    cfdi_auto_validate = fields.Boolean(
        string='Validar automáticamente al importar XML',
        config_parameter='cfdi_invoice_sat.auto_validate',
    )
    cfdi_auto_query_sat = fields.Boolean(
        string='Consultar SAT al validar',
        config_parameter='cfdi_invoice_sat.auto_query_sat',
    )
