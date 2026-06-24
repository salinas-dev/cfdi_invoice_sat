# -*- coding: utf-8 -*-

from odoo import fields, models


class CfdiTaxSummary(models.Model):
    _name = 'cfdi.tax.summary'
    _description = 'Resumen de impuestos CFDI'
    _order = 'invoice_id, tax_type'

    invoice_id = fields.Many2one(
        'cfdi.invoice',
        string='CFDI',
        required=True,
        ondelete='cascade',
        index=True,
    )
    tax_type = fields.Selection(
        selection=[
            ('iva', 'IVA'),
            ('ieps', 'IEPS'),
            ('isr', 'ISR'),
            ('retencion', 'Retención'),
            ('traslado', 'Traslado'),
        ],
        string='Tipo impuesto',
        required=True,
    )
    base_amount = fields.Float(string='Base', digits=(16, 2))
    rate = fields.Float(string='Tasa', digits=(16, 6))
    amount = fields.Float(string='Importe', digits=(16, 2))
    is_retention = fields.Boolean(string='Es retención', default=False)
    currency_id = fields.Many2one(
        related='invoice_id.currency_id',
        store=True,
    )
