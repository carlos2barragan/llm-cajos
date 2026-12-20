# 🤖 llm-cajos

Un modelo de lenguaje construido paso a paso, desde un bigrama de letras hasta un
asistente conversacional con memoria, RAG y generación de imágenes, más **cajos
programador**: un asistente de código para la terminal al estilo de Claude Code.
Todo corre en local, en una GPU de consumo (probado en una NVIDIA RTX 5060 Ti).

El proyecto está organizado por **fases**: cada una añade una idea nueva y deja
su curva de *loss* y un log con textos reales generados por el modelo.

| Fase | Qué se construye | Datos | Tamaño |
|------|------------------|-------|--------|
| 0 | Verificar que PyTorch ve la GPU y medir GPU vs CPU | — | — |
| 2 | Bigrama de caracteres: predecir la siguiente letra | El Quijote | diminuto |
| 3 | GPT desde cero (atención, bloques Transformer) | El Quijote | 10,8 M parámetros |
| 4 | GPT v2 con tokenizer BPE, Flash Attention, warmup + coseno, checkpoints | TinyStories (inglés) | 27,5 M parámetros |
| 5 | Fine-tuning con LoRA sobre Qwen2.5-1.5B-Instruct: identidad y estilo de cajos | Diálogos propios + *replay* | 18,5 M entrenables de 1.562 M |
| + | RAG local, interfaz web y dibujos con SD-Turbo | Base de conocimiento propia | — |

## Estructura

```
llm-cajos/
├── cajos/                       Código fuente (paquete de Python)
│   ├── rutas.py                 Rutas del proyecto en un solo sitio
│   ├── programador/             cajos programador (asistente de código)
│   │   ├── cli.py                 Comandos del chat y main()
│   │   ├── agente.py              Bucle del agente: modelo -> herramientas -> verificación
│   │   ├── herramientas.py        read_file, edit_file, run_command, git_sync...
│   │   ├── habilidades.py         Skills: carga los SKILL.md (las incluidas están en skills/)
│   │   ├── proveedores.py         Ollama, nube (API compatible con OpenAI) y servidor HF
│   │   ├── arranque.py            Deja listos los proveedores al iniciar
│   │   ├── interfaz.py            Colores, banners, selectores y reloj de la terminal
│   │   ├── registro.py            Consumo de tokens y lista de modelos
│   │   ├── vision_proyecto.py     project_overview: foto del proyecto, pruebas y hallazgos
│   │   ├── modelo_hf.py           Carga de modelos de Hugging Face y control del servidor
│   │   └── servidor.py            Servidor local con el modelo cargado en la GPU
│   ├── chat/                    Chat con el LoRA de cajos
│   │   ├── nucleo.py              Cargar el modelo y generar en streaming
│   │   ├── terminal.py            Chat en la terminal
│   │   ├── web.py                 Chat en el navegador (Gradio)
│   │   ├── rag.py, rag_indexar.py Búsqueda semántica en documentos propios
│   │   └── imagenes.py            Dibujos con SD-Turbo
│   └── laboratorio/             Las fases de aprendizaje
│       ├── fase0_verificar_gpu.py       CUDA, VRAM y soporte bf16
│       ├── preparar_datos.py            Limpia el Quijote de Project Gutenberg
│       ├── fase2_bigrama.py             Primer modelo: bigrama de caracteres
│       ├── modelo_gpt.py                GPT de la Fase 3 (comentado para aprender)
│       ├── fase3_entrenar_gpt.py        Entrena el GPT       -> modelos/llm_cajos.pt
│       ├── hablar.py                    Continúa un texto al estilo del Quijote
│       ├── modelo_gpt_v2.py             GPT optimizado (QKV fusionado, SDPA, weight tying)
│       ├── fase4_tokenizer.py           Tokenizer BPE y tokenización de TinyStories
│       ├── fase4_entrenar.py            Entrena v2 (reanudable) -> modelos/llm_cajos_v2.pt
│       ├── hablar_cuentos.py            Termina cuentos en inglés con v2
│       ├── fase5_finetune.py            LoRA sobre Qwen      -> modelos/llm_cajos_lora/
│       └── utiles.py                    Evaluación y gráficas de loss compartidas
├── tests/                       Tests del asistente de código (no cargan el modelo)
├── datos/                       Corpus, diálogos de personalidad y base de conocimiento RAG
├── modelos/                     Pesos entrenados y adaptador LoRA (los pesos no se versionan)
├── resultados/                  Curvas de loss y logs de cada fase
├── salidas/                     Imágenes generadas (no se versionan)
├── scripts/                     Lanzador de cajos-code y utilidades (Ollama)
├── cajos-code.bat, cajos.bat    Lanzadores de cajos programador desde cualquier carpeta
├── CAJOS.md                     Reglas del proyecto que lee el propio asistente
├── .cajos.json                  Comando de verificación automática del asistente
└── requirements.txt
```

## Requisitos

- Python 3.10+ y una GPU NVIDIA con CUDA (las fases 3 en adelante usan bf16).
- Paquetes principales (versiones con las que se probó, ver `requirements.txt`):

```bash
pip install torch --index-url https://download.pytorch.org/whl/cu128   # 2.11
pip install -r requirements.txt
```

## Uso rápido

Los scripts se lanzan como módulos desde la raíz del repositorio:

```bash
python -m cajos.laboratorio.fase0_verificar_gpu        # ¿se ve la GPU?

# Fases 2-3: el Quijote
python -m cajos.laboratorio.preparar_datos
python -m cajos.laboratorio.fase2_bigrama
python -m cajos.laboratorio.fase3_entrenar_gpt
python -m cajos.laboratorio.hablar

# Fase 4: TinyStories (descarga train.txt y valid.txt de
# huggingface.co/datasets/roneneldan/TinyStories en datos/tinystories/)
python -m cajos.laboratorio.fase4_tokenizer
python -m cajos.laboratorio.fase4_entrenar             # Ctrl+C y vuelve a ejecutar para reanudar
python -m cajos.laboratorio.hablar_cuentos

# Fase 5: llm-cajos conversacional
python -m cajos.laboratorio.fase5_finetune
python -m cajos.chat.rag_indexar                       # crea el índice de búsqueda
python -m cajos.chat.terminal                          # terminal
python -m cajos.chat.web                               # navegador -> http://127.0.0.1:7860
```

En el chat, empieza un mensaje con **"dibuja…"** para pedir una imagen. Comandos
de la terminal: `salir`, `nuevo` (borra la memoria) y `rag` (activa/desactiva los
documentos).

## cajos programador (IA de terminal para programar)

Un asistente de código al estilo de Claude Code que corre en local. Trabaja sobre la
carpeta donde lo lanzas: lee y busca en los archivos, los edita mostrando el diff y
ejecuta comandos, siempre pidiéndote permiso para lo que cambia algo.

```powershell
cd C:\ruta\de\tu\proyecto
cajos                                             # con llm-cajos en el PATH (también: cajos-code)
cajos-code C:\otro\proyecto                       # otro proyecto
cajos-code --modelo cajos                         # tu LoRA en vez del modelo de código
python -m cajos.programador                       # equivalente, desde la raíz del repo
python -m unittest discover -s tests -t .         # tests, sin GPU
```

- Arranca solo: escribe `cajos` y listo. Solo pregunta si confías en una carpeta la **primera** vez que entras en ella (la recuerda); el tema se cambia con `/tema` y se guarda. Si el modelo configurado no está descargado, usa el mejor que ya tengas en Ollama.
- Herramientas del modelo: `project_overview`, `read_file`, `list_dir`, `repo_map`, `search`, `edit_file`, `write_file`, `run_command`, `git_sync`, `usar_habilidad`, `actualizar_tareas`, `recordar`, `delegar`...
- **«revisa el proyecto»**: llama a `project_overview` (stack, git, archivos grandes, errores de sintaxis, **ejecuta las pruebas** y detecta problemas con `archivo:línea`: `except` silenciados, `shell=True`, argumentos mutables, rutas fijas...), lee solo los tramos que importan y entrega un informe priorizado (Crítico / Importante / Menor) con plan de acción. No edita nada hasta que le dices qué aplicar. «mejora el proyecto» sigue el mismo diagnóstico y luego aplica los cambios de más impacto, verificando con las pruebas.
- Permisos: `s` (sí), `n` (no) o `t` (sí a todo durante la sesión). No puede salir de la carpeta del proyecto. `t` vale para editar código y descargar páginas: los comandos (salvo pruebas y consultas de git), el commit/push, la memoria y los cambios en `.cajos.json`, `CAJOS.md`, `.cajos/` y `.git/` se preguntan siempre.
- **Skills** (instrucciones reutilizables): `/skills` las lista y `/nombre argumentos` lanza una (`/depurar el login falla`); el modelo también las carga solo cuando encajan. Vienen `crear-skill`, `depurar`, `pruebas` y `documentar`. Las tuyas van en `.cajos/skills/<nombre>/SKILL.md` (del proyecto) o `~/.cajos/skills/<nombre>/SKILL.md` (para todos); `/crear-skill` las escribe por ti. Formato: cabecera `name` y `description` entre `---`, debajo los pasos, y `$ARGUMENTS` donde va lo que escribas tras el nombre.
- Comandos: `/ayuda`, `/modelo`, `/modo`, `/nube`, `/consumo`, `/tema`, `/nuevo`, `/recordar`, `/estado`, `/apagar`, `/salir`. `Ctrl+C` corta una respuesta.
- Si el proyecto tiene un `CAJOS.md`, sus instrucciones se añaden al prompt (como `CLAUDE.md`).
- **Plan de trabajo:** en tareas de varios pasos anota una lista (`actualizar_tareas`) que ves en pantalla; `/tareas` la vuelve a mostrar.
- **Subagentes:** con `delegar`, otro agente de **solo lectura** investiga con su propio contexto y devuelve un informe corto, para no llenar el contexto principal.
- **Memoria:** puede guardar datos del proyecto en `CAJOS.md` (`recordar`, o tú con `/recordar`); siempre pide permiso.
- Si tiene un `.cajos.json` con `{"verificar": "comando de tests"}`, lo ejecuta solo al terminar los cambios. Sin él, si cambió código y detecta pruebas conocidas (pytest, unittest, `npm test`, cargo, go), las ejecuta igual.
- **Resultado comprobable:** después de editar, cajos espera el resultado del verificador antes de mostrar su respuesta final. Distingue `OK`, `sin comprobar` (por ejemplo, cero pruebas) y fallo. Si agota sus intentos, muestra el error de la última comprobación.
- **Rediseñar sin romper nada:** cada archivo que toca se respalda antes. `/deshacer` revierte el último turno (restaura lo editado y borra lo que cajos creó). `/auto` lo deja programar solo: aplica sin preguntar (la configuración sigue pidiendo permiso) y, si la verificación final falla, deshace el turno él mismo. `/auto off` lo apaga. Solo cubre los archivos que cajos escribe, no lo que cambie un comando de `run_command`.
- **Contexto:** antes de cada consulta recorta los resultados viejos para que una tarea larga no desborde los 16k.
- **Revisar es de solo lectura:** si pides revisar el proyecto sin pedir cambios, cajos no tiene herramientas de escritura en ese turno.
- **Medir si programa mejor:** `python -m scripts.evaluar_agente` le pone tareas reales en carpetas temporales con el modelo de verdad y dice cuántas resuelve.
- **Ver qué hace por dentro:** `python -m scripts.observar_agente CARPETA "pedido"` trabaja sobre una copia del proyecto (sin `.env` ni dependencias) y muestra cada consulta, cada herramienta, cuánto tarda y qué cambió.
- **Nunca se calla:** si el turno se corta por repetirse o por pasos, dice qué cambió y ejecuta las pruebas para avisar si quedó roto.
- Cerebro por defecto: un modelo local vía Ollama, con escalado opcional a la nube. Con `--local` carga
  `Qwen/Qwen2.5-Coder-7B-Instruct` directamente en la GPU. Con 1.5B (cajos o el Qwen base) se probó y habla
  de editar pero nunca llama a las herramientas: el LoRA de identidad le hace olvidar ese formato.
  `--modelo` acepta cualquier modelo instruct que quepa en tu GPU.
- Config de usuario (fuera del repo): `~/.cajos_proveedores.json`, `~/.cajos_consumo.json`, `~/.cajos_modelos.json`.

## RAG

Antes de responder, cajos busca en sus documentos los fragmentos más parecidos a
la pregunta (embeddings de `intfloat/multilingual-e5-small` + similitud coseno) y
los pega en el prompt, citando las fuentes.

- `datos/rag/conocimiento/`: artículos sobre IA escritos para este proyecto.
- `datos/rag/mis_documentos/`: pon aquí tus `.txt`, `.md` o `.pdf` y vuelve a
  ejecutar `python -m cajos.chat.rag_indexar`.

Nada se consulta en internet.

## Qué no está en el repo

Los pesos entrenados (`*.pt`, `*.safetensors`), el dataset TinyStories, el índice
RAG y las imágenes generadas no se suben: son pesados y se regeneran con los
scripts de cada fase. Los modelos base (Qwen, e5, SD-Turbo) se descargan solos de
Hugging Face la primera vez.

## Licencias de terceros

- **Qwen2.5-1.5B-Instruct**: licencia Apache 2.0.
- **SD-Turbo**: Stability AI Community License (gratis para uso personal; revisa
  sus condiciones para uso comercial).
- **El Quijote**: dominio público, vía Project Gutenberg.
- **TinyStories**: dataset de Eldan y Li (2023).

## Tutor para Forja

Activa el entorno virtual y ejecuta `python -m cajos.chat.web`. Comprueba que el chat
esté en http://127.0.0.1:7860. Desde Forja abre un reto y elige el tipo de ayuda.
El chat carga un borrador editable. Pulsa Enviar para consultar al modelo.

También puedes escribir `/forja pista`, `/forja ejemplo` o `/forja práctica` en la
primera línea y el enunciado debajo. El modo se mantiene durante las preguntas
siguientes. Usa `/normal` para salir o empieza un chat nuevo para borrar el contexto.