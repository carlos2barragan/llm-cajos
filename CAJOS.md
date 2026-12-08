# Reglas y Arquitectura de llm-cajos

## Entorno y Hardware
- Sistema operativo: Windows (cmd.exe / PowerShell). Usar comillas dobles en comandos con espacios.
- GPU: NVIDIA RTX 5060 Ti (8 GB VRAM). Cargar modelos de 7B+ siempre en 4-bit (NF4) con `attn_implementation="eager"` y `float16`.

## Estándares de Código
- Idioma: Todo el código, comentarios, docstrings, commits y respuestas deben estar en español claro y técnico.
- Seguridad: Ninguna herramienta puede leer ni escribir fuera de `self.raiz`. Validar sintaxis Python con `ast.parse` antes de guardar.
- Pruebas: Ejecutar `pytest` después de modificar lógica del agente o herramientas.
- Arquitectura: Mantener separada la interfaz visual (ANSI/terminal) de la lógica de `Agente` y `Herramientas`.