# -*- coding: utf-8 -*-

import base64
import zipfile
from io import BytesIO

from odoo import _, api, fields, models
from odoo.exceptions import UserError


class CfdiImportWizard(models.TransientModel):
    _name = 'cfdi.import.wizard'
    _description = 'Importación masiva de CFDI XML'

    xml_file = fields.Binary(string='Archivo XML')
    xml_filename = fields.Char(string='Nombre XML')
    zip_file = fields.Binary(string='Archivo ZIP con XMLs')
    zip_filename = fields.Char(string='Nombre ZIP')
    auto_validate = fields.Boolean(string='Validar automáticamente')
    result_message = fields.Text(string='Resultado', readonly=True)
    imported_count = fields.Integer(string='Importados', readonly=True)
    duplicate_count = fields.Integer(string='Duplicados', readonly=True)
    error_count = fields.Integer(string='Errores', readonly=True)

    def action_import(self):
        self.ensure_one()
        files = self._collect_files()
        if not files:
            raise UserError(_('Debe cargar al menos un archivo XML o un ZIP.'))

        Invoice = self.env['cfdi.invoice']
        imported = duplicates = errors = 0
        error_lines = []

        for filename, content in files:
            try:
                record = Invoice.create_from_xml_bytes(content, filename)
                imported += 1
                if self.auto_validate:
                    record.action_validate()
            except UserError as exc:
                if 'duplicado' in str(exc).lower():
                    duplicates += 1
                else:
                    errors += 1
                    error_lines.append(f'{filename}: {exc}')
            except Exception as exc:
                errors += 1
                error_lines.append(f'{filename}: {exc}')

        self.write({
            'imported_count': imported,
            'duplicate_count': duplicates,
            'error_count': errors,
            'result_message': '\n'.join(error_lines) if error_lines else _('Importación completada.'),
        })

        return {
            'type': 'ir.actions.act_window',
            'name': _('Resultado importación'),
            'res_model': 'cfdi.import.wizard',
            'view_mode': 'form',
            'res_id': self.id,
            'target': 'new',
        }

    def _collect_files(self):
        files = []
        if self.xml_file:
            files.append((
                self.xml_filename or 'cfdi.xml',
                base64.b64decode(self.xml_file),
            ))
        if self.zip_file:
            try:
                with zipfile.ZipFile(BytesIO(base64.b64decode(self.zip_file))) as zf:
                    for name in zf.namelist():
                        if name.lower().endswith('.xml') and not name.startswith('__MACOSX'):
                            files.append((name, zf.read(name)))
            except zipfile.BadZipFile as exc:
                raise UserError(_('El archivo ZIP no es válido: %s') % exc) from exc
        return files
