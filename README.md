# cfdi_invoice_sat

Sistema **contable-fiscal** para Odoo 17 orientado a contadores en México. Administra CFDIs emitidos y recibidos, importa XML del SAT, detecta duplicados, consulta estatus, genera reportes y ofrece un dashboard para la toma de decisiones.

![Odoo](https://img.shields.io/badge/Odoo-17.0-714B67)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-15-336791)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED)
![License](https://img.shields.io/badge/License-LGPL--3-blue)

---

## Características

- Importación individual y **masiva** de XML (ZIP)
- Clasificación automática **emitidos / recibidos**
- Extracción fiscal: UUID, RFCs, IVA, IEPS, retenciones, totales
- **Detección de duplicados** e inconsistencias fiscales
- **Consulta de estatus SAT** (servicio público)
- Dashboard contable con KPIs e IVA trasladado/acreditable
- Reportes: ingresos, gastos, IVA, clientes, proveedores, PDF y Excel
- Seguridad por roles contables
- Pruebas unitarias incluidas
- Entorno **Docker** listo para **WSL Ubuntu 24.04**

---

## Estructura del repositorio

```
cfdi_invoice_sat/
├── addons/
│   └── cfdi_invoice_sat/     # Módulo Odoo
├── docs/                     # Documentación técnica
├── tests/fixtures/           # XML de prueba
├── screenshots/
├── backups/
├── docker-compose.yml
├── Dockerfile
├── odoo.conf
├── requirements.txt
└── README.md
```

---

## Inicio rápido (WSL Ubuntu 24.04)

### 1. Clonar

```bash
git clone https://github.com/your-org/cfdi_invoice_sat.git
cd cfdi_invoice_sat
```

### 2. Levantar entorno Docker

```bash
docker compose up -d --build
docker ps
```

### 3. Acceder a Odoo

Abra **http://localhost:8069** y cree la base de datos `cfdi_invoice_sat_db`.

### 4. Instalar módulo

Desde **Aplicaciones**, instale **CFDI Invoice SAT**.

### 5. Configurar RFC de la empresa

**Ajustes → Compañías → RFC (VAT)** — necesario para clasificar emitidos/recibidos.

---

## Comandos Docker

```bash
docker compose up -d              # Iniciar
docker compose logs -f odoo       # Ver logs
docker compose restart            # Reiniciar
docker compose down               # Detener

# Actualizar módulo tras cambios en código
docker compose exec odoo odoo -u cfdi_invoice_sat -d cfdi_invoice_sat_db --stop-after-init
docker compose restart odoo
```

---

## Menús

```
CFDI SAT
├── Dashboard
├── CFDIs Emitidos
├── CFDIs Recibidos
├── Importación masiva
├── Reportes
│   ├── Ingresos mensuales
│   ├── Gastos mensuales
│   ├── IVA mensual
│   ├── Ventas por cliente
│   ├── Compras por proveedor
│   └── Listado PDF
├── Conciliación Fiscal
├── Contactos fiscales
└── Configuración
```

---

## Modelos

| Modelo | Descripción |
|--------|-------------|
| `cfdi.invoice` | CFDI principal (emitido/recibido) |
| `cfdi.partner` | Contactos fiscales (clientes/proveedores) |
| `cfdi.tax.summary` | Desglose de impuestos por CFDI |
| `cfdi.payment` | Pagos asociados |
| `cfdi.dashboard` | Dashboard contable (KPIs) |

---

## Seguridad

| Grupo | Permisos |
|-------|----------|
| Auxiliar Contable | Lectura, carga XML |
| Contador | Crear, editar, validar |
| Supervisor Fiscal | Revisar, cancelar, reportes |
| Administrador | Acceso total |

---

## Pruebas

```bash
docker compose exec odoo odoo -d cfdi_invoice_sat_db \
  -i cfdi_invoice_sat --test-enable --stop-after-init
```

Cubre: importación XML, UUID, RFC, duplicados, impuestos y estados.

---

## Documentación

- [WSL + Docker](docs/wsl-docker.md)
- [Instalación](docs/installation.md)
- [Documentación técnica](docs/technical.md)

---

## Licencia

**LGPL-3** — ver [LICENSE](LICENSE).
