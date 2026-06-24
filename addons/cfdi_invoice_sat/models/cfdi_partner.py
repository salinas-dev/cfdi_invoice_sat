# -*- coding: utf-8 -*-

from odoo import api, fields, models


class CfdiPartner(models.Model):
    _name = 'cfdi.partner'
    _description = 'Contacto fiscal CFDI'
    _rec_name = 'name'
    _order = 'name'

    name = fields.Char(string='Nombre', required=True, index=True)
    rfc = fields.Char(string='RFC', required=True, index=True)
    regimen_fiscal = fields.Char(string='Régimen fiscal')
    partner_type = fields.Selection(
        selection=[
            ('client', 'Cliente'),
            ('supplier', 'Proveedor'),
            ('both', 'Cliente y proveedor'),
        ],
        string='Tipo',
        default='both',
    )
    res_partner_id = fields.Many2one('res.partner', string='Contacto Odoo')
    email = fields.Char(string='Correo')
    phone = fields.Char(string='Teléfono')
    active = fields.Boolean(default=True)
    company_id = fields.Many2one(
        'res.company',
        default=lambda self: self.env.company,
    )

    issued_invoice_ids = fields.One2many(
        'cfdi.invoice', 'partner_emisor_id', string='CFDIs emitidos',
    )
    received_invoice_ids = fields.One2many(
        'cfdi.invoice', 'partner_receptor_id', string='CFDIs recibidos',
    )
    issued_total = fields.Monetary(
        string='Total emitido',
        compute='_compute_totals',
        currency_field='currency_id',
    )
    received_total = fields.Monetary(
        string='Total recibido',
        compute='_compute_totals',
        currency_field='currency_id',
    )
    currency_id = fields.Many2one(
        'res.currency',
        default=lambda self: self.env.company.currency_id,
    )

    _sql_constraints = [
        ('rfc_company_uniq', 'unique(rfc, company_id)', 'El RFC ya existe para esta compañía.'),
    ]

    @api.depends('issued_invoice_ids.total', 'received_invoice_ids.total')
    def _compute_totals(self):
        for record in self:
            record.issued_total = sum(
                record.issued_invoice_ids.filtered(
                    lambda i: i.state in ('validated', 'reviewed')
                ).mapped('total')
            )
            record.received_total = sum(
                record.received_invoice_ids.filtered(
                    lambda i: i.state in ('validated', 'reviewed')
                ).mapped('total')
            )

    @api.model
    def find_or_create_from_rfc(self, rfc, name=None, regimen=None):
        rfc = (rfc or '').upper().strip()
        partner = self.search([
            ('rfc', '=', rfc),
            ('company_id', '=', self.env.company.id),
        ], limit=1)
        if partner:
            if name and partner.name != name:
                partner.name = name
            return partner
        partner_type = self._guess_partner_type(rfc)
        return self.create({
            'rfc': rfc,
            'name': name or rfc,
            'regimen_fiscal': regimen,
            'partner_type': partner_type,
        })

    @api.model
    def _guess_partner_type(self, rfc):
        company_vat = (self.env.company.vat or '').upper().strip()
        if rfc == company_vat:
            return 'both'
        return 'both'
