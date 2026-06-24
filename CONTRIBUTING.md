# Contributing to cfdi_invoice_sat

¡Gracias por su interés en contribuir!

## Configuración del entorno

1. Clone el repositorio y configure Odoo 17 con este módulo en el `addons_path`.
2. Instale dependencias opcionales: `pip install -r requirements.txt`
3. Cree una base de datos de desarrollo e instale el módulo.

## Estándares de código

- Seguir las convenciones de Odoo 17 para modelos, vistas y seguridad.
- Nombres de modelos en `snake_case` con prefijo del módulo.
- Documentar lógica de negocio no obvia con comentarios breves.
- Mantener las traducciones en español para strings visibles al usuario.

## Pull Requests

1. Cree una rama descriptiva desde `main`.
2. Asegúrese de que el módulo instala y actualiza sin errores.
3. Describa claramente el cambio y cómo probarlo.
4. Incluya capturas en `screenshots/` si modifica la interfaz.

## Reportar bugs

Use las plantillas de GitHub Issues e incluya:

- Versión de Odoo
- Pasos para reproducir
- XML de ejemplo (sin datos sensibles)
- Traceback completo si aplica
