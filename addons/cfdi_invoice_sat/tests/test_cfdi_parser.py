# -*- coding: utf-8 -*-

import os

from odoo.tests import tagged
from odoo.tests.common import TransactionCase

from odoo.addons.cfdi_invoice_sat.services.cfdi_xml_parser import CfdiXmlParser


@tagged('post_install', '-at_install')
class TestCfdiXmlParser(TransactionCase):
    """Pruebas del parser XML CFDI."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        fixture_path = os.path.join(os.path.dirname(__file__), 'fixtures', 'sample_cfdi.xml')
        with open(fixture_path, 'rb') as xml_file:
            cls.sample_xml = xml_file.read()

    def test_parse_uuid(self):
        parsed = CfdiXmlParser.parse(self.sample_xml)
        self.assertEqual(parsed['uuid'], 'D4E5F6A7-B8C9-0123-DEF0-123456789ABC')

    def test_parse_rfc(self):
        parsed = CfdiXmlParser.parse(self.sample_xml)
        self.assertEqual(parsed['rfc_emisor'], 'AAA010101AAA')
        self.assertEqual(parsed['rfc_receptor'], 'CCC030303CCC')

    def test_parse_taxes(self):
        parsed = CfdiXmlParser.parse(self.sample_xml)
        self.assertEqual(parsed['iva'], 160.0)
        self.assertEqual(parsed['subtotal'], 1000.0)
        self.assertEqual(parsed['total'], 1160.0)

    def test_parse_payment_fields(self):
        parsed = CfdiXmlParser.parse(self.sample_xml)
        self.assertEqual(parsed['forma_pago'], '03')
        self.assertEqual(parsed['metodo_pago'], 'PUE')
        self.assertEqual(parsed['moneda'], 'MXN')
