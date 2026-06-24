# -*- coding: utf-8 -*-

import base64

from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError

from ..services.cfdi_xml_parser import CfdiXmlParser, CfdiXmlParserError
from ..services.sat_consultation import SatConsultationService


class CfdiInvoice(models.Model):
    _name = 'cfdi.invoice'
    _description = 'CFDI SAT'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'fecha_emision desc, id desc'
    _rec_name = 'display_name'

    # --- Información general ---
    name = fields.Char(
        string='Referencia',
        required=True,
        copy=False,
        readonly=True,
        default=lambda self: _('Nuevo'),
        tracking=True,
    )
    display_name = fields.Char(compute='_compute_display_name', store=True)
    uuid = fields.Char(string='UUID', copy=False, index=True, tracking=True)
    serie = fields.Char(string='Serie', tracking=True)
    folio = fields.Char(string='Folio', tracking=True)
    fecha_emision = fields.Datetime(string='Fecha de emisión', tracking=True, index=True)
    fecha_timbrado = fields.Datetime(string='Fecha de timbrado', tracking=True)
    tipo_comprobante = fields.Selection(
        selection=[
            ('I', 'Ingreso'),
            ('E', 'Egreso'),
            ('T', 'Traslado'),
            ('N', 'Nómina'),
            ('P', 'Pago'),
        ],
        string='Tipo comprobante',
        default='I',
        tracking=True,
    )
    cfdi_type = fields.Selection(
        selection=[
            ('issued', 'Emitido'),
            ('received', 'Recibido'),
        ],
        string='Clasificación',
        compute='_compute_cfdi_type',
        store=True,
        index=True,
    )

    # --- Emisor ---
    rfc_emisor = fields.Char(string='RFC emisor', index=True, tracking=True)
    nombre_emisor = fields.Char(string='Nombre emisor', tracking=True)
    regimen_fiscal_emisor = fields.Char(string='Régimen fiscal emisor')
    partner_emisor_id = fields.Many2one('cfdi.partner', string='Contacto emisor')

    # --- Receptor ---
    rfc_receptor = fields.Char(string='RFC receptor', index=True, tracking=True)
    nombre_receptor = fields.Char(string='Nombre receptor', tracking=True)
    regimen_fiscal_receptor = fields.Char(string='Régimen fiscal receptor')
    uso_cfdi = fields.Char(string='Uso CFDI')
    partner_receptor_id = fields.Many2one('cfdi.partner', string='Contacto receptor')

    # --- Información fiscal ---
    forma_pago = fields.Char(string='Forma de pago')
    metodo_pago = fields.Selection(
        selection=[
            ('PUE', 'Pago en una sola exhibición'),
            ('PPD', 'Pago en parcialidades o diferido'),
        ],
        string='Método de pago',
    )
    moneda = fields.Char(string='Moneda', default='MXN')
    tipo_cambio = fields.Float(string='Tipo de cambio', digits=(16, 6), default=1.0)

    # --- Importes ---
    currency_id = fields.Many2one(
        'res.currency',
        default=lambda self: self.env.company.currency_id,
    )
    subtotal = fields.Monetary(string='Subtotal', currency_field='currency_id')
    descuento = fields.Monetary(string='Descuento', currency_field='currency_id')
    iva = fields.Monetary(string='IVA', currency_field='currency_id')
    ieps = fields.Monetary(string='IEPS', currency_field='currency_id')
    retenciones = fields.Monetary(string='Retenciones', currency_field='currency_id')
    impuestos = fields.Monetary(string='Impuestos totales', currency_field='currency_id')
    total = fields.Monetary(string='Total', currency_field='currency_id')

    # --- Archivos ---
    xml_file = fields.Binary(string='XML', attachment=True)
    xml_filename = fields.Char(string='Nombre XML')
    pdf_file = fields.Binary(string='PDF', attachment=True)
    pdf_filename = fields.Char(string='Nombre PDF')

    # --- Control ---
    sat_state = fields.Selection(
        selection=[
            ('not_checked', 'Sin consultar'),
            ('vigente', 'Vigente'),
            ('cancelado', 'Cancelado SAT'),
            ('no_encontrado', 'No encontrado'),
            ('error', 'Error consulta'),
        ],
        string='Estado SAT',
        default='not_checked',
        tracking=True,
    )
    sat_state_message = fields.Text(string='Detalle estado SAT')
    state = fields.Selection(
        selection=[
            ('draft', 'Borrador'),
            ('validated', 'Validado'),
            ('reviewed', 'Revisado'),
            ('cancelled', 'Cancelado'),
        ],
        string='Estado interno',
        default='draft',
        required=True,
        tracking=True,
        copy=False,
    )
    is_duplicate = fields.Boolean(string='Duplicado', default=False, index=True)
    duplicate_of_id = fields.Many2one('cfdi.invoice', string='Duplicado de', ondelete='set null')
    has_fiscal_inconsistency = fields.Boolean(string='Inconsistencia fiscal', default=False)
    fiscal_inconsistency_note = fields.Text(string='Detalle inconsistencia')
    is_reviewed = fields.Boolean(string='Revisado', default=False, tracking=True)
    review_date = fields.Datetime(string='Fecha revisión', tracking=True)
    review_user_id = fields.Many2one('res.users', string='Usuario revisión', tracking=True)

    # --- Observaciones ---
    notes = fields.Text(string='Notas')
    internal_comments = fields.Text(string='Comentarios internos')

    # --- Relaciones ---
    tax_summary_ids = fields.One2many('cfdi.tax.summary', 'invoice_id', string='Desglose impuestos')
    payment_ids = fields.One2many('cfdi.payment', 'invoice_id', string='Pagos')
    company_id = fields.Many2one(
        'res.company',
        default=lambda self: self.env.company,
        required=True,
        index=True,
    )
    active = fields.Boolean(default=True)

    # ------------------------------------------------------------------
    # Computes
    # ------------------------------------------------------------------

    @api.depends('uuid', 'name', 'serie', 'folio')
    def _compute_display_name(self):
        for record in self:
            parts = [record.name or '']
            if record.uuid:
                parts.append(record.uuid[:8])
            record.display_name = ' — '.join(filter(None, parts))

    @api.depends('rfc_emisor', 'rfc_receptor', 'company_id')
    def _compute_cfdi_type(self):
        for record in self:
            company_vat = (record.company_id.vat or '').upper().replace(' ', '')
            emisor = (record.rfc_emisor or '').upper().replace(' ', '')
            receptor = (record.rfc_receptor or '').upper().replace(' ', '')
            if company_vat and emisor == company_vat:
                record.cfdi_type = 'issued'
            elif company_vat and receptor == company_vat:
                record.cfdi_type = 'received'
            else:
                record.cfdi_type = False

    # ------------------------------------------------------------------
    # CRUD
    # ------------------------------------------------------------------

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', _('Nuevo')) == _('Nuevo'):
                vals['name'] = self.env['ir.sequence'].next_by_code('cfdi.invoice') or _('Nuevo')
        records = super().create(vals_list)
        for record in records:
            if record.xml_file:
                record._parse_cfdi_xml()
        return records

    def write(self, vals):
        res = super().write(vals)
        if 'xml_file' in vals:
            for record in self:
                if record.xml_file:
                    record._parse_cfdi_xml()
        return res

    # ------------------------------------------------------------------
    # Validaciones
    # ------------------------------------------------------------------

    @api.constrains('uuid')
    def _check_uuid_unique(self):
        for record in self:
            if not record.uuid:
                continue
            duplicate = self.search([
                ('uuid', '=', record.uuid),
                ('id', '!=', record.id),
            ], limit=1)
            if duplicate:
                raise ValidationError(
                    _('El UUID %(uuid)s ya existe en %(name)s.') % {
                        'uuid': record.uuid,
                        'name': duplicate.name,
                    }
                )

    @api.constrains('total')
    def _check_total(self):
        for record in self:
            if record.total is not None and record.total < 0:
                raise ValidationError(_('El total debe ser mayor o igual a cero.'))

    def _validate_required_fields(self):
        self.ensure_one()
        if not self.uuid:
            raise UserError(_('El UUID es obligatorio.'))
        if not self.rfc_emisor:
            raise UserError(_('El RFC emisor es obligatorio.'))
        if not self.rfc_receptor:
            raise UserError(_('El RFC receptor es obligatorio.'))
        if not self.fecha_emision:
            raise UserError(_('La fecha de emisión es obligatoria.'))
        if self.total is not None and self.total < 0:
            raise UserError(_('El total debe ser mayor o igual a cero.'))

    # ------------------------------------------------------------------
    # Acciones
    # ------------------------------------------------------------------

    def action_validate(self):
        for record in self:
            if not record.xml_file:
                raise UserError(_('No se puede validar sin archivo XML.'))
            record._validate_required_fields()
            record._check_fiscal_consistency()
            record.write({'state': 'validated'})
            record.message_post(body=_('CFDI validado.'))
        return True

    def action_mark_reviewed(self):
        for record in self:
            if record.state not in ('validated', 'reviewed'):
                raise UserError(_('Solo CFDIs validados pueden marcarse como revisados.'))
            record.write({
                'state': 'reviewed',
                'is_reviewed': True,
                'review_date': fields.Datetime.now(),
                'review_user_id': self.env.user.id,
            })
            record.message_post(body=_('CFDI marcado como revisado por %s.') % self.env.user.name)
        return True

    def action_cancel(self):
        for record in self:
            record.write({'state': 'cancelled'})
            record.message_post(body=_('CFDI cancelado internamente.'))
        return True

    def action_draft(self):
        for record in self:
            record.write({
                'state': 'draft',
                'is_reviewed': False,
                'review_date': False,
                'review_user_id': False,
            })
            record.message_post(body=_('CFDI regresado a borrador.'))
        return True

    def action_parse_xml(self):
        for record in self:
            if not record.xml_file:
                raise UserError(_('Debe cargar un XML.'))
            record._parse_cfdi_xml()
            record.message_post(body=_('XML procesado correctamente.'))
        return True

    def action_query_sat_status(self):
        for record in self:
            record._validate_required_fields()
            result = SatConsultationService.query_status(
                record.uuid,
                record.rfc_emisor,
                record.rfc_receptor,
                record.total,
            )
            vals = {
                'sat_state': result['state'],
                'sat_state_message': result['message'],
            }
            if result['state'] == 'cancelado':
                vals['has_fiscal_inconsistency'] = True
                vals['fiscal_inconsistency_note'] = _('CFDI cancelado ante el SAT.')
            record.write(vals)
            record.message_post(body=_('Consulta SAT: %s') % result['message'])
        return True

    def action_export_excel(self):
        wizard = self.env['cfdi.export.wizard'].create({})
        return wizard.with_context(
            active_ids=self.ids,
            active_model='cfdi.invoice',
        ).action_export()

    def action_open_import_wizard(self):
        return {
            'type': 'ir.actions.act_window',
            'name': _('Importar CFDI XML'),
            'res_model': 'cfdi.import.wizard',
            'view_mode': 'form',
            'target': 'new',
        }

    # ------------------------------------------------------------------
    # Parseo XML
    # ------------------------------------------------------------------

    @api.model
    def create_from_xml_bytes(self, xml_bytes, filename=None):
        """Crea un CFDI a partir de bytes XML (usado por importación masiva)."""
        parsed = self._parse_xml_bytes(xml_bytes)
        duplicate = self.search([('uuid', '=', parsed['uuid'])], limit=1)
        vals = self._prepare_vals_from_parsed(parsed, filename)
        vals['xml_file'] = base64.b64encode(xml_bytes)
        vals['xml_filename'] = filename or f"{parsed['uuid']}.xml"
        if duplicate:
            raise UserError(
                _('UUID duplicado %(uuid)s — ya registrado en %(name)s.') % {
                    'uuid': parsed['uuid'],
                    'name': duplicate.name,
                }
            )
        record = self.create(vals)
        record._sync_tax_summaries(parsed.get('tax_lines', []))
        record._sync_partners()
        return record

    def _parse_cfdi_xml(self):
        self.ensure_one()
        xml_bytes = base64.b64decode(self.xml_file)
        parsed = self._parse_xml_bytes(xml_bytes)
        duplicate = self.search([
            ('uuid', '=', parsed['uuid']),
            ('id', '!=', self.id),
        ], limit=1)
        vals = self._prepare_vals_from_parsed(parsed, self.xml_filename)
        if duplicate:
            vals.update({
                'is_duplicate': True,
                'duplicate_of_id': duplicate.id,
                'has_fiscal_inconsistency': True,
                'fiscal_inconsistency_note': _('UUID duplicado detectado automáticamente.'),
            })
        else:
            vals.update({
                'is_duplicate': False,
                'duplicate_of_id': False,
            })
        self.write(vals)
        self._sync_tax_summaries(parsed.get('tax_lines', []))
        self._sync_partners()
        self._check_fiscal_consistency()

    @api.model
    def _parse_xml_bytes(self, xml_bytes):
        try:
            return CfdiXmlParser.parse(xml_bytes)
        except CfdiXmlParserError as exc:
            raise UserError(str(exc)) from exc

    @api.model
    def _prepare_vals_from_parsed(self, parsed, filename=None):
        fecha_emision = parsed.get('fecha_emision')
        fecha_timbrado = parsed.get('fecha_timbrado')
        return {
            'uuid': parsed['uuid'],
            'serie': parsed.get('serie'),
            'folio': parsed.get('folio'),
            'fecha_emision': (
                fields.Datetime.to_string(fecha_emision) if fecha_emision else False
            ),
            'fecha_timbrado': (
                fields.Datetime.to_string(fecha_timbrado) if fecha_timbrado else False
            ),
            'rfc_emisor': parsed.get('rfc_emisor'),
            'nombre_emisor': parsed.get('nombre_emisor'),
            'regimen_fiscal_emisor': parsed.get('regimen_fiscal_emisor'),
            'rfc_receptor': parsed.get('rfc_receptor'),
            'nombre_receptor': parsed.get('nombre_receptor'),
            'regimen_fiscal_receptor': parsed.get('regimen_fiscal_receptor'),
            'uso_cfdi': parsed.get('uso_cfdi'),
            'tipo_comprobante': parsed.get('tipo_comprobante'),
            'forma_pago': parsed.get('forma_pago'),
            'metodo_pago': parsed.get('metodo_pago'),
            'moneda': parsed.get('moneda'),
            'tipo_cambio': parsed.get('tipo_cambio'),
            'subtotal': parsed.get('subtotal'),
            'descuento': parsed.get('descuento'),
            'iva': parsed.get('iva'),
            'ieps': parsed.get('ieps'),
            'retenciones': parsed.get('retenciones'),
            'impuestos': parsed.get('impuestos'),
            'total': parsed.get('total'),
        }

    def _sync_tax_summaries(self, tax_lines):
        self.ensure_one()
        self.tax_summary_ids.unlink()
        TaxSummary = self.env['cfdi.tax.summary']
        for line in tax_lines:
            TaxSummary.create({
                'invoice_id': self.id,
                'tax_type': line['tax_type'],
                'base_amount': line['base'],
                'rate': line['rate'],
                'amount': line['amount'],
                'is_retention': line['is_retention'],
            })

    def _sync_partners(self):
        Partner = self.env['cfdi.partner']
        for record in self:
            if record.rfc_emisor:
                emisor = Partner.find_or_create_from_rfc(
                    record.rfc_emisor,
                    record.nombre_emisor,
                    record.regimen_fiscal_emisor,
                )
                record.partner_emisor_id = emisor.id
            if record.rfc_receptor:
                receptor = Partner.find_or_create_from_rfc(
                    record.rfc_receptor,
                    record.nombre_receptor,
                    record.regimen_fiscal_receptor,
                )
                record.partner_receptor_id = receptor.id

    def _check_fiscal_consistency(self):
        for record in self:
            notes = []
            expected = (record.subtotal or 0) - (record.descuento or 0) + (record.impuestos or 0)
            if record.total and abs(expected - record.total) > 0.05:
                notes.append(
                    _('Total inconsistente: subtotal-descuento+impuestos=%(exp).2f vs total=%(tot).2f') % {
                        'exp': expected,
                        'tot': record.total,
                    }
                )
            if record.is_duplicate:
                notes.append(_('UUID duplicado.'))
            record.write({
                'has_fiscal_inconsistency': bool(notes),
                'fiscal_inconsistency_note': '\n'.join(notes) if notes else False,
            })
