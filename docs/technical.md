# Documentación técnica — cfdi_invoice_sat v2

## Arquitectura

```
addons/cfdi_invoice_sat/
├── models/           # ORM Odoo
├── services/         # Parser XML y consulta SAT (sin ORM)
├── wizard/           # Importación masiva y export Excel
├── views/            # Vistas XML
├── security/         # Grupos y ACL
├── reports/          # QWeb PDF
├── tests/            # Pruebas unitarias Odoo
└── data/             # Secuencias y demo
```

## Modelo `cfdi.invoice`

Estados internos: `draft` → `validated` → `reviewed` → `cancelled`

Estado SAT: `not_checked`, `vigente`, `cancelado`, `no_encontrado`, `error`

Clasificación `cfdi_type`:
- `issued` — RFC empresa = RFC emisor
- `received` — RFC empresa = RFC receptor

## Parser XML

`services/cfdi_xml_parser.py` — soporta CFDI 3.3 y 4.0, extrae impuestos IVA/IEPS/retenciones.

## Consulta SAT

`services/sat_consultation.py` — SOAP al servicio público `ConsultaCFDIService.svc`.

## Dashboard

Modelo transitorio `cfdi.dashboard` con KPIs calculados por periodo.

## Seguridad

4 niveles: Auxiliar → Contador → Supervisor → Administrador (herencia implícita).

## Pruebas

Ubicación: `addons/cfdi_invoice_sat/tests/`

Ejecutar con `--test-enable` en Odoo.
