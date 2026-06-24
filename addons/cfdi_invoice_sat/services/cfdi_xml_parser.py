# -*- coding: utf-8 -*-
"""Parser XML CFDI 3.3 / 4.0 — lógica reutilizable y testeable."""

from datetime import datetime

from lxml import etree

CFDI_NAMESPACES = {
    'cfdi4': 'http://www.sat.gob.mx/cfd/4',
    'cfdi3': 'http://www.sat.gob.mx/cfd/3',
    'tfd': 'http://www.sat.gob.mx/TimbreFiscalDigital',
}


class CfdiXmlParserError(Exception):
    """Error al procesar un XML CFDI."""


class CfdiXmlParser:
    """Extrae información fiscal de comprobantes CFDI."""

    @classmethod
    def parse(cls, xml_content):
        """Parsea bytes XML y retorna un diccionario con datos fiscales."""
        try:
            root = etree.fromstring(xml_content)
        except etree.XMLSyntaxError as exc:
            raise CfdiXmlParserError(f'XML inválido: {exc}') from exc

        comprobante = cls._find_comprobante(root)
        if comprobante is None:
            raise CfdiXmlParserError('No se encontró el nodo Comprobante.')

        attrs = comprobante.attrib
        emisor = cls._find_node(comprobante, 'Emisor')
        receptor = cls._find_node(comprobante, 'Receptor')
        timbre = cls._find_timbre(root)
        taxes = cls._extract_tax_breakdown(comprobante)

        uuid = timbre.get('UUID') if timbre is not None else None
        if not uuid:
            raise CfdiXmlParserError('UUID no encontrado en el timbre fiscal.')

        return {
            'uuid': uuid.upper(),
            'serie': attrs.get('Serie') or '',
            'folio': attrs.get('Folio') or '',
            'fecha_emision': cls._parse_datetime(attrs.get('Fecha')),
            'fecha_timbrado': cls._parse_datetime(
                timbre.get('FechaTimbrado') if timbre is not None else None
            ),
            'rfc_emisor': emisor.get('Rfc') if emisor is not None else '',
            'nombre_emisor': emisor.get('Nombre') if emisor is not None else '',
            'regimen_fiscal_emisor': emisor.get('RegimenFiscal') if emisor is not None else '',
            'rfc_receptor': receptor.get('Rfc') if receptor is not None else '',
            'nombre_receptor': receptor.get('Nombre') if receptor is not None else '',
            'regimen_fiscal_receptor': (
                (receptor.get('RegimenFiscalReceptor') or receptor.get('RegimenFiscal'))
                if receptor is not None else ''
            ),
            'uso_cfdi': receptor.get('UsoCFDI') if receptor is not None else '',
            'tipo_comprobante': attrs.get('TipoDeComprobante') or 'I',
            'forma_pago': attrs.get('FormaPago') or '',
            'metodo_pago': attrs.get('MetodoPago') or '',
            'moneda': attrs.get('Moneda') or 'MXN',
            'tipo_cambio': float(attrs.get('TipoCambio') or 1.0),
            'subtotal': float(attrs.get('SubTotal') or 0.0),
            'descuento': float(attrs.get('Descuento') or 0.0),
            'iva': taxes['iva'],
            'ieps': taxes['ieps'],
            'retenciones': taxes['retenciones'],
            'impuestos': taxes['iva'] + taxes['ieps'],
            'total': float(attrs.get('Total') or 0.0),
            'tax_lines': taxes['lines'],
        }

    @classmethod
    def _find_comprobante(cls, root):
        if root.tag.endswith('Comprobante'):
            return root
        for ns in (CFDI_NAMESPACES['cfdi4'], CFDI_NAMESPACES['cfdi3']):
            node = root.find(f'.//{{{ns}}}Comprobante')
            if node is not None:
                return node
        nodes = root.xpath('.//*[local-name()="Comprobante"]')
        return nodes[0] if nodes else None

    @classmethod
    def _find_node(cls, comprobante, tag_name):
        for ns in (CFDI_NAMESPACES['cfdi4'], CFDI_NAMESPACES['cfdi3']):
            node = comprobante.find(f'{{{ns}}}{tag_name}')
            if node is not None:
                return node
        nodes = comprobante.xpath(f'.//*[local-name()="{tag_name}"]')
        return nodes[0] if nodes else None

    @classmethod
    def _find_timbre(cls, root):
        node = root.find(f'.//{{{CFDI_NAMESPACES["tfd"]}}}TimbreFiscalDigital')
        if node is not None:
            return node
        nodes = root.xpath('.//*[local-name()="TimbreFiscalDigital"]')
        return nodes[0] if nodes else None

    @classmethod
    def _extract_tax_breakdown(cls, comprobante):
        iva = ieps = retenciones = 0.0
        lines = []
        impuestos_node = cls._find_node(comprobante, 'Impuestos')
        if impuestos_node is None:
            return {'iva': 0.0, 'ieps': 0.0, 'retenciones': 0.0, 'lines': lines}

        if impuestos_node.get('TotalImpuestosTrasladados'):
            iva = float(impuestos_node.get('TotalImpuestosTrasladados'))
        if impuestos_node.get('TotalImpuestosRetenidos'):
            retenciones = float(impuestos_node.get('TotalImpuestosRetenidos'))

        for traslado in impuestos_node.xpath('.//*[local-name()="Traslado"]'):
            impuesto = traslado.get('Impuesto', '')
            importe = float(traslado.get('Importe') or 0.0)
            tasa = float(traslado.get('TasaOCuota') or 0.0)
            base = float(traslado.get('Base') or 0.0)
            tax_type = cls._map_tax_type(impuesto, 'traslado')
            if tax_type == 'ieps':
                ieps += importe
            elif tax_type == 'iva':
                iva = max(iva, importe) if iva == 0 else iva
            lines.append({
                'tax_type': tax_type,
                'base': base,
                'rate': tasa,
                'amount': importe,
                'is_retention': False,
            })

        for retencion in impuestos_node.xpath('.//*[local-name()="Retencion"]'):
            impuesto = retencion.get('Impuesto', '')
            importe = float(retencion.get('Importe') or 0.0)
            tasa = float(retencion.get('TasaOCuota') or 0.0)
            base = float(retencion.get('Base') or 0.0)
            retenciones += importe
            lines.append({
                'tax_type': cls._map_tax_type(impuesto, 'retencion'),
                'base': base,
                'rate': tasa,
                'amount': importe,
                'is_retention': True,
            })

        return {
            'iva': iva,
            'ieps': ieps,
            'retenciones': retenciones,
            'lines': lines,
        }

    @staticmethod
    def _map_tax_type(impuesto_code, kind):
        mapping = {
            '002': 'iva',
            '003': 'ieps',
            '001': 'isr',
        }
        return mapping.get(impuesto_code, kind)

    @staticmethod
    def _parse_datetime(value):
        if not value:
            return False
        for fmt in ('%Y-%m-%dT%H:%M:%S', '%Y-%m-%d'):
            try:
                return datetime.strptime(value[:19], fmt)
            except ValueError:
                continue
        return False
