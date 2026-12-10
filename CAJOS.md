# Reglas y Arquitectura de llm-cajos

## Entorno y Hardware
- Sistema operativo: Windows (cmd.exe / PowerShell). Usar comillas dobles en comandos con espacios.
- GPU: NVIDIA RTX 5060 Ti (8 GB VRAM). Cargar modelos de 7B+ siempre en 4-bit (NF4) con `attn_implementation="eager"` y `float16`.

## Estándares de Código
- Idioma: Todo el código, comentarios, docstrings, commits y respuestas deben estar en español claro y técnico.
- Seguridad: Ninguna herramienta puede leer ni escribir fuera de `self.raiz`. Validar sintaxis Python con `ast.parse` antes de guardar.
- Pruebas: tras modificar lógica del agente o herramientas, ejecutar `python -m unittest discover -s tests -t .` (la verificación automática de `.cajos.json` hace lo mismo).
- Tras cambiar el prompt, las muletas o el bucle del agente, medir con `python -m scripts.evaluar_agente` (usa la GPU).
- Arquitectura: Mantener separada la interfaz visual (`interfaz.py`, ANSI/terminal) de la lógica de `Agente` y `Herramientas`.

## Organización del proyecto
- `cajos/programador/`: el asistente de código (`cajos-code`).
  `cli.py` (comandos y `main`), `agente.py` (bucle del agente), `herramientas.py` (read/edit/run...),
  `proveedores.py` (Ollama, nube, servidor HF), `arranque.py` (preparar proveedores), `interfaz.py`,
  `registro.py` (consumo de tokens), `vision_proyecto.py` (`project_overview`), `modelo_hf.py` y `servidor.py` (servidor transformers).
- El contexto local es de 16k tokens: el agente debe leer por tramos (`start_line`/`end_line`), no archivos enteros.
- `cajos/chat/`: chat con el LoRA de cajos (`terminal.py`, `web.py`), `rag.py` e `imagenes.py`.
- `cajos/laboratorio/`: las fases de aprendizaje (bigrama → GPT → fine-tuning).
- `cajos/rutas.py`: única fuente de las rutas (`DATOS`, `MODELOS`, `RESULTADOS`, `IMAGENES`).
- `tests/`, `datos/`, `modelos/` (pesos, no versionados), `resultados/` (curvas y logs), `scripts/`.
- Todos los imports dentro de `cajos/` son relativos; las rutas de archivos salen de `cajos/rutas.py`, nunca de `__file__`.
