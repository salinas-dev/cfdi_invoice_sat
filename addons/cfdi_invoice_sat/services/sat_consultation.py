# -*- coding: utf-8 -*-
"""Consulta de estatus CFDI ante el SAT (servicio público)."""

import logging
import re
import urllib.parse
import urllib.request

_logger = logging.getLogger(__name__)

SAT_CONSULTA_URL = (
    'https://consultaqr.facturaelectronica.sat.gob.mx/ConsultaCFDIService.svc'
)


class SatConsultationService:
    """Consulta el estatus de un CFDI en el servicio del SAT."""

    @classmethod
    def query_status(cls, uuid, rfc_emisor, rfc_receptor, total):
        """
        Consulta el estatus del CFDI en el SAT.

        Retorna dict: {'state': 'vigente'|'cancelado'|'no_encontrado'|'error', 'message': str}
        """
        if not all([uuid, rfc_emisor, rfc_receptor, total is not None]):
            return {
                'state': 'error',
                'message': 'Faltan datos para consultar el SAT (UUID, RFCs, total).',
            }

        expression = cls._build_expression(uuid, rfc_emisor, rfc_receptor, total)
        soap_body = cls._build_soap_request(expression)

        try:
            request = urllib.request.Request(
                SAT_CONSULTA_URL,
                data=soap_body.encode('utf-8'),
                headers={
                    'Content-Type': 'text/xml; charset=utf-8',
                    'SOAPAction': 'http://tempuri.org/IConsultaCFDIService/Consulta',
                },
                method='POST',
            )
            with urllib.request.urlopen(request, timeout=15) as response:
                content = response.read().decode('utf-8', errors='replace')
            return cls._parse_soap_response(content)
        except Exception as exc:
            _logger.warning('Error consultando SAT: %s', exc)
            return {
                'state': 'error',
                'message': f'No se pudo consultar el SAT: {exc}',
            }

    @staticmethod
    def _build_expression(uuid, rfc_emisor, rfc_receptor, total):
        total_str = f'{float(total):.6f}'.rstrip('0').rstrip('.')
        if '.' not in total_str:
            total_str = f'{total_str}.0'
        fe = uuid[-8:].upper()
        return (
            f"?re={rfc_emisor.upper()}&rr={rfc_receptor.upper()}"
            f"&tt={total_str}&id={uuid.upper()}&fe={fe}"
        )

    @staticmethod
    def _build_soap_request(expression):
        escaped = expression.replace('&', '&amp;')
        return f"""<?xml version="1.0" encoding="utf-8"?>
<soapenv:Envelope xmlns:soapenv="http://schemas.xmlsoap.org/soap/envelope/"
                  xmlns:tem="http://tempuri.org/">
  <soapenv:Header/>
  <soapenv:Body>
    <tem:Consulta>
      <tem:expresionImpresa>{escaped}</tem:expresionImpresa>
    </tem:Consulta>
  </soapenv:Body>
</soapenv:Envelope>"""

    @staticmethod
    def _parse_soap_response(content):
        codigo = re.search(r'CodigoEstatus[^>]*>([^<]+)', content)
        estado = re.search(r'Estado[^>]*>([^<]+)', content)
        cancelable = re.search(r'EsCancelable[^>]*>([^<]+)', content)

        estado_val = (estado.group(1) if estado else '').strip()
        codigo_val = (codigo.group(1) if codigo else '').strip()

        if 'Vigente' in estado_val:
            sat_state = 'vigente'
        elif 'Cancelado' in estado_val:
            sat_state = 'cancelado'
        elif codigo_val.startswith('N'):
            sat_state = 'no_encontrado'
        else:
            sat_state = 'error'

        message = estado_val or codigo_val or 'Respuesta SAT procesada.'
        if cancelable:
            message = f'{message} | Cancelable: {cancelable.group(1).strip()}'

        return {'state': sat_state, 'message': message}
