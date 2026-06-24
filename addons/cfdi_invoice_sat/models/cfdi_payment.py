# -*- coding: utf-8 -*-

from odoo import fields, models


class CfdiPayment(models.Model):
    _name = 'cfdi.payment'
    _description = 'Pago CFDI'
    _order = 'payment_date desc'

    invoice_id = fields.Many2one(
        'cfdi.invoice',
        string='CFDI',
        required=True,
        ondelete='cascade',
        index=True,
    )
    payment_date = fields.Date(string='Fecha pago', required=True)
    amount = fields.Monetary(string='Importe', currency_field='currency_id')
    forma_pago = fields.Char(string='Forma de pago')
    currency_id = fields.Many2one(
        related='invoice_id.currency_id',
        store=True,
    )
    notes = fields.Char(string='Notas')
