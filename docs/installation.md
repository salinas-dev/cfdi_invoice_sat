# Instalación

## Opción A — Docker en WSL Ubuntu 24.04 (recomendada)

Ver guía completa: [wsl-docker.md](wsl-docker.md)

```bash
git clone https://github.com/your-org/cfdi_invoice_sat.git
cd cfdi_invoice_sat
docker compose up -d --build
```

Acceda a http://localhost:8069, cree `cfdi_invoice_sat_db` e instale el módulo.

## Opción B — Odoo nativo

1. Copie `addons/cfdi_invoice_sat` a su ruta de addons.
2. Agregue la ruta en `odoo.conf`.
3. Instale dependencias: `pip install -r requirements.txt`
4. Instale el módulo desde Apps.

## Post-instalación

1. Configure RFC en la compañía (VAT).
2. Asigne grupos de seguridad CFDI.
3. Importe XML desde **CFDI SAT → Importación masiva**.

## Actualizar módulo

```bash
docker compose exec odoo odoo -u cfdi_invoice_sat -d cfdi_invoice_sat_db --stop-after-init
```
