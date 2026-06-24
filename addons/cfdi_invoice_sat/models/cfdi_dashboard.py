# -*- coding: utf-8 -*-

from datetime import datetime

from odoo import api, fields, models


class CfdiDashboard(models.TransientModel):
    _name = 'cfdi.dashboard'
    _description = 'Dashboard contable CFDI'

    company_id = fields.Many2one(
        'res.company',
        default=lambda self: self.env.company,
    )
    period_start = fields.Date(
        string='Inicio periodo',
        default=lambda self: fields.Date.today().replace(day=1),
    )
    period_end = fields.Date(
        string='Fin periodo',
        default=fields.Date.today,
    )

    # Indicadores
    count_issued = fields.Integer(compute='_compute_kpis')
    count_received = fields.Integer(compute='_compute_kpis')
    total_income = fields.Monetary(compute='_compute_kpis', currency_field='currency_id')
    total_expense = fields.Monetary(compute='_compute_kpis', currency_field='currency_id')
    iva_trasladado = fields.Monetary(compute='_compute_kpis', currency_field='currency_id')
    iva_acreditable = fields.Monetary(compute='_compute_kpis', currency_field='currency_id')
    count_cancelled = fields.Integer(compute='_compute_kpis')
    count_pending_review = fields.Integer(compute='_compute_kpis')
    count_duplicates = fields.Integer(compute='_compute_kpis')
    top_client_name = fields.Char(compute='_compute_kpis')
    top_client_total = fields.Monetary(compute='_compute_kpis', currency_field='currency_id')
    top_supplier_name = fields.Char(compute='_compute_kpis')
    top_supplier_total = fields.Monetary(compute='_compute_kpis', currency_field='currency_id')
    currency_id = fields.Many2one(
        'res.currency',
        default=lambda self: self.env.company.currency_id,
    )

    @api.depends('period_start', 'period_end', 'company_id')
    def _compute_kpis(self):
        Invoice = self.env['cfdi.invoice']
        Partner = self.env['cfdi.partner']
        for dashboard in self:
            domain_base = [
                ('company_id', '=', dashboard.company_id.id),
                ('fecha_emision', '>=', dashboard.period_start),
                ('fecha_emision', '<=', dashboard._end_of_day(dashboard.period_end)),
            ]
            validated = domain_base + [('state', 'in', ('validated', 'reviewed'))]

            issued = Invoice.search(validated + [('cfdi_type', '=', 'issued')])
            received = Invoice.search(validated + [('cfdi_type', '=', 'received')])

            dashboard.count_issued = len(issued)
            dashboard.count_received = len(received)
            dashboard.total_income = sum(issued.mapped('total'))
            dashboard.total_expense = sum(received.mapped('total'))
            dashboard.iva_trasladado = sum(issued.mapped('iva'))
            dashboard.iva_acreditable = sum(received.mapped('iva'))
            dashboard.count_cancelled = Invoice.search_count(
                domain_base + [('state', '=', 'cancelled')]
            )
            dashboard.count_pending_review = Invoice.search_count(
                domain_base + [('state', '=', 'validated'), ('is_reviewed', '=', False)]
            )
            dashboard.count_duplicates = Invoice.search_count(
                domain_base + [('is_duplicate', '=', True)]
            )

            top_client = Partner.search([], order='issued_total desc', limit=1)
            top_supplier = Partner.search([], order='received_total desc', limit=1)
            dashboard.top_client_name = top_client.name if top_client else '-'
            dashboard.top_client_total = top_client.issued_total if top_client else 0.0
            dashboard.top_supplier_name = top_supplier.name if top_supplier else '-'
            dashboard.top_supplier_total = top_supplier.received_total if top_supplier else 0.0

    @staticmethod
    def _end_of_day(date_value):
        if not date_value:
            return False
        return datetime.combine(date_value, datetime.max.time())

    def action_open_issued(self):
        return self._open_invoices([('cfdi_type', '=', 'issued')])

    def action_open_received(self):
        return self._open_invoices([('cfdi_type', '=', 'received')])

    def action_open_duplicates(self):
        return self._open_invoices([('is_duplicate', '=', True)])

    def action_open_pending_review(self):
        return self._open_invoices([('state', '=', 'validated'), ('is_reviewed', '=', False)])

    def action_open_cancelled(self):
        return self._open_invoices([('state', '=', 'cancelled')])

    def _open_invoices(self, extra_domain):
        self.ensure_one()
        domain = [
            ('company_id', '=', self.company_id.id),
            ('fecha_emision', '>=', self.period_start),
            ('fecha_emision', '<=', self._end_of_day(self.period_end)),
        ] + extra_domain
        return {
            'type': 'ir.actions.act_window',
            'name': 'CFDIs',
            'res_model': 'cfdi.invoice',
            'view_mode': 'tree,form,graph,pivot',
            'domain': domain,
        }

    @api.model
    def action_open_dashboard(self):
        dashboard = self.create({})
        return {
            'type': 'ir.actions.act_window',
            'name': 'Dashboard CFDI',
            'res_model': 'cfdi.dashboard',
            'view_mode': 'form',
            'res_id': dashboard.id,
            'target': 'current',
        }
