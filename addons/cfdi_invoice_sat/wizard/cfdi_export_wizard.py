# -*- coding: utf-8 -*-

import base64
from io import BytesIO

from odoo import _, api, fields, models
from odoo.exceptions import UserError

try:
    import xlsxwriter
except ImportError:
    xlsxwriter = None


class CfdiExportWizard(models.TransientModel):
    _name = 'cfdi.export.wizard'
    _description = 'Exportar CFDIs a Excel'

    file_data = fields.Binary(string='Archivo Excel', readonly=True)
    file_name = fields.Char(string='Nombre archivo', readonly=True)

    def action_export(self):
        if xlsxwriter is None:
            raise UserError(_(
                'La librería xlsxwriter no está instalada. '
                'Ejecute: pip install xlsxwriter'
            ))

        active_ids = self.env.context.get('active_ids') or []
        if not active_ids:
            raise UserError(_('Seleccione al menos un CFDI para exportar.'))

        invoices = self.env['cfdi.invoice'].browse(active_ids)
        output = BytesIO()
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})
        sheet = workbook.add_worksheet('CFDIs')

        headers = [
            'Referencia', 'UUID', 'Serie', 'Folio', 'Fecha emisión',
            'Tipo', 'Clasificación', 'RFC emisor', 'RFC receptor',
            'Subtotal', 'IVA', 'IEPS', 'Retenciones', 'Total',
            'Estado interno', 'Estado SAT', 'Duplicado', 'Revisado',
        ]
        for col, header in enumerate(headers):
            sheet.write(0, col, header)

        for row, inv in enumerate(invoices, start=1):
            sheet.write(row, 0, inv.name or '')
            sheet.write(row, 1, inv.uuid or '')
            sheet.write(row, 2, inv.serie or '')
            sheet.write(row, 3, inv.folio or '')
            sheet.write(row, 4, str(inv.fecha_emision or ''))
            sheet.write(row, 5, inv.tipo_comprobante or '')
            sheet.write(row, 6, inv.cfdi_type or '')
            sheet.write(row, 7, inv.rfc_emisor or '')
            sheet.write(row, 8, inv.rfc_receptor or '')
            sheet.write(row, 9, inv.subtotal or 0.0)
            sheet.write(row, 10, inv.iva or 0.0)
            sheet.write(row, 11, inv.ieps or 0.0)
            sheet.write(row, 12, inv.retenciones or 0.0)
            sheet.write(row, 13, inv.total or 0.0)
            sheet.write(row, 14, inv.state or '')
            sheet.write(row, 15, inv.sat_state or '')
            sheet.write(row, 16, 'Sí' if inv.is_duplicate else 'No')
            sheet.write(row, 17, 'Sí' if inv.is_reviewed else 'No')

        workbook.close()
        file_content = base64.b64encode(output.getvalue())
        filename = 'cfdi_export.xlsx'

        self.write({'file_data': file_content, 'file_name': filename})

        return {
            'type': 'ir.actions.act_window',
            'name': _('Exportar Excel'),
            'res_model': 'cfdi.export.wizard',
            'view_mode': 'form',
            'res_id': self.id,
            'target': 'new',
        }
