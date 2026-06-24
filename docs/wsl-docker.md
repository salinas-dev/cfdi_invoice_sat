# CFDI Invoice SAT — Documentación WSL + Docker

Guía para desarrollar y ejecutar el proyecto en **WSL Ubuntu 24.04**.

## Requisitos en WSL

```bash
sudo apt update
sudo apt install -y git docker.io docker-compose-v2
sudo usermod -aG docker $USER
newgrp docker
```

Verifique Docker:

```bash
docker --version
docker compose version
```

## Clonar e iniciar

```bash
git clone https://github.com/your-org/cfdi_invoice_sat.git
cd cfdi_invoice_sat
cp .env.example .env
docker compose up -d --build
docker ps
```

Acceda a Odoo: **http://localhost:8069**

## Primera configuración

1. Cree la base de datos `cfdi_invoice_sat_db` desde el asistente web.
2. Instale el módulo **CFDI Invoice SAT**.
3. Configure el RFC de la empresa en **Ajustes → Compañía** (campo VAT/NIF).
4. Asigne grupos de seguridad a los usuarios contables.

## Comandos Docker

```bash
# Ver logs
docker compose logs -f odoo

# Reiniciar
docker compose restart

# Detener
docker compose down

# Actualizar módulo
docker compose exec odoo odoo -u cfdi_invoice_sat -d cfdi_invoice_sat_db --stop-after-init
docker compose restart odoo
```

## Ejecutar pruebas

```bash
docker compose exec odoo odoo -d cfdi_invoice_sat_db \
  -i cfdi_invoice_sat --test-enable --stop-after-init \
  --log-level=test
```

## Volúmenes

| Volumen | Contenido |
|---------|-----------|
| `cfdi_postgres_data` | Datos PostgreSQL 15 |
| `cfdi_odoo_data` | Filestore y sesiones Odoo |
| `./addons` | Módulos personalizados (montado) |

## Respaldo

```bash
docker compose exec db pg_dump -U odoo cfdi_invoice_sat_db > backups/backup_$(date +%Y%m%d).sql
```

## Git — flujo recomendado

```bash
git checkout -b feature/mi-cambio
# ... editar código en addons/cfdi_invoice_sat ...
docker compose exec odoo odoo -u cfdi_invoice_sat -d cfdi_invoice_sat_db --stop-after-init
git add .
git commit -m "Descripción del cambio"
git push origin feature/mi-cambio
```

## Solución de problemas

| Problema | Solución |
|----------|----------|
| Puerto 8069 ocupado | Cambie el mapeo en `docker-compose.yml` |
| Permiso denegado Docker | `sudo usermod -aG docker $USER` y reinicie WSL |
| Módulo no visible | Verifique montaje de `./addons` y reinicie Odoo |
| Excel no exporta | Reconstruya imagen: `docker compose up -d --build` |
