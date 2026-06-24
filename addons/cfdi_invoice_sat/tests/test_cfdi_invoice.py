# -*- coding: utf-8 -*-

import os

from odoo.exceptions import UserError, ValidationError
from odoo.tests import tagged
from odoo.tests.common import TransactionCase


@tagged('post_install', '-at_install')
class TestCfdiInvoice(TransactionCase):
    """Pruebas del modelo cfdi.invoice."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Invoice = cls.env['cfdi.invoice']
        cls.company = cls.env.company
        cls.company.vat = 'AAA010101AAA'
        fixture_path = os.path.join(os.path.dirname(__file__), 'fixtures', 'sample_cfdi.xml')
        with open(fixture_path, 'rb') as xml_file:
            cls.sample_xml = xml_file.read()

    def _create_from_xml(self, xml_bytes=None, filename='test.xml'):
        return self.Invoice.create_from_xml_bytes(xml_bytes or self.sample_xml, filename)

    def test_import_xml_creates_record(self):
        record = self._create_from_xml()
        self.assertTrue(record.uuid)
        self.assertEqual(record.rfc_emisor, 'AAA010101AAA')
        self.assertEqual(record.state, 'draft')

    def test_uuid_unique_constraint(self):
        self._create_from_xml()
        with self.assertRaises(UserError):
            self._create_from_xml()

    def test_duplicate_detection_on_reimport(self):
        self._create_from_xml()
        with self.assertRaises(UserError):
            self._create_from_xml()

    def test_validate_requires_xml(self):
        record = self.Invoice.create({
            'name': 'CFDI/TEST/001',
            'uuid': 'E5F6A7B8-C901-2345-EF01-234567890ABC',
            'rfc_emisor': 'AAA010101AAA',
            'rfc_receptor': 'CCC030303CCC',
            'fecha_emision': '2025-06-01 12:00:00',
            'total': 100.0,
        })
        with self.assertRaises(UserError):
            record.action_validate()

    def test_validate_success(self):
        record = self._create_from_xml()
        record.action_validate()
        self.assertEqual(record.state, 'validated')

    def test_state_reviewed(self):
        record = self._create_from_xml()
        record.action_validate()
        record.action_mark_reviewed()
        self.assertEqual(record.state, 'reviewed')
        self.assertTrue(record.is_reviewed)

    def test_cfdi_type_issued(self):
        record = self._create_from_xml()
        self.assertEqual(record.cfdi_type, 'issued')

    def test_total_negative_constraint(self):
        with self.assertRaises(ValidationError):
            self.Invoice.create({
                'name': 'CFDI/NEG',
                'uuid': 'F6A7B8C9-0123-4567-F012-345678901BCD',
                'rfc_emisor': 'AAA010101AAA',
                'rfc_receptor': 'CCC030303CCC',
                'fecha_emision': '2025-06-01 12:00:00',
                'total': -10.0,
            })

    def test_tax_summary_lines(self):
        record = self._create_from_xml()
        self.assertTrue(record.tax_summary_ids)
        self.assertGreater(record.iva, 0)
