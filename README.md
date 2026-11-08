# 🤖 llm-cajos

Un modelo de lenguaje construido paso a paso, desde un bigrama de letras hasta un
asistente conversacional con memoria, RAG y generación de imágenes. Todo corre en
local, en una GPU de consumo (probado en una NVIDIA RTX 5060 Ti).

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
fase0_verificar_gpu.py     Comprueba CUDA, VRAM y soporte bf16
preparar_datos.py          Limpia el Quijote de Project Gutenberg
fase2_bigrama.py           Primer modelo: bigrama de caracteres
modelo_gpt.py              GPT de la Fase 3 (comentado para aprender)
fase3_entrenar_gpt.py      Entrena el GPT con el Quijote  -> llm_cajos.pt
hablar.py                  Continúa un texto al estilo del Quijote
modelo_gpt_v2.py           GPT optimizado (QKV fusionado, SDPA, weight tying)
fase4_tokenizer.py         Entrena un tokenizer BPE y tokeniza TinyStories
fase4_entrenar.py          Entrena v2 (reanudable)    -> llm_cajos_v2.pt
hablar_cuentos.py          Termina cuentos en inglés con v2
fase5_finetune.py          LoRA sobre Qwen            -> llm_cajos_lora/
cajos.py                   Piezas comunes: cargar modelo, generar en streaming
chat_cajos.py              Chat en la terminal
app_cajos.py               Chat en el navegador (Gradio)
programador_cajos.py       Asistente de código en la terminal (lee, edita y ejecuta)
cajos-code.bat             Lanzador del asistente de código desde cualquier carpeta
test_programador.py        Tests del asistente de código (no cargan el modelo)
rag.py / rag_indexar.py    Búsqueda semántica en documentos propios
imagenes.py                Generación de imágenes con SD-Turbo
utiles_entreno.py          Evaluación y gráficas de loss compartidas
datos/                     Corpus, diálogos de personalidad y base de conocimiento RAG
```

## Requisitos

- Python 3.10+ y una GPU NVIDIA con CUDA (las fases 3 en adelante usan bf16).
- Paquetes principales (versiones con las que se probó):

```bash
pip install torch --index-url https://download.pytorch.org/whl/cu128   # 2.11
pip install transformers peft tokenizers numpy matplotlib \
            gradio sentence-transformers diffusers pypdf
```

## Uso rápido

```bash
python fase0_verificar_gpu.py        # ¿se ve la GPU?

# Fases 2-3: el Quijote
python preparar_datos.py
python fase2_bigrama.py
python fase3_entrenar_gpt.py
python hablar.py

# Fase 4: TinyStories (descarga train.txt y valid.txt de
# huggingface.co/datasets/roneneldan/TinyStories en datos/tinystories/)
python fase4_tokenizer.py
python fase4_entrenar.py             # Ctrl+C y vuelve a ejecutar para reanudar
python hablar_cuentos.py

# Fase 5: llm-cajos conversacional
python fase5_finetune.py
python rag_indexar.py                # crea el índice de búsqueda
python chat_cajos.py                 # terminal
python app_cajos.py                  # navegador -> http://127.0.0.1:7860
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
C:\Users\bcarl\llm-cajos\cajos-code.bat          # o añade llm-cajos al PATH y usa: cajos-code
cajos-code C:\otro\proyecto                       # otro proyecto
cajos-code --modelo cajos                         # tu LoRA en vez del modelo de código
python -m unittest test_programador.py           # tests, sin GPU
```

- Herramientas del modelo: `read_file`, `list_dir`, `search`, `edit_file`, `write_file`, `run_command`.
- Permisos: `s` (sí), `n` (no) o `t` (sí a todo durante la sesión). No puede salir de la carpeta del proyecto.
- Comandos: `/ayuda`, `/nuevo` (borra la conversación), `/salir`. `Ctrl+C` corta una respuesta.
- Si el proyecto tiene un `CAJOS.md`, sus instrucciones se añaden al prompt (como `CLAUDE.md`).
- Cerebro por defecto: `Qwen/Qwen2.5-Coder-3B-Instruct` (~6 GB, se descarga la primera vez y cabe
  en 8 GB de VRAM). Con 1.5B (cajos o el Qwen base) se probó y habla de editar pero nunca llama a las
  herramientas: el LoRA de identidad le hace olvidar ese formato. `--modelo` acepta cualquier modelo
  instruct de Hugging Face que quepa en tu GPU.

## RAG

Antes de responder, cajos busca en sus documentos los fragmentos más parecidos a
la pregunta (embeddings de `intfloat/multilingual-e5-small` + similitud coseno) y
los pega en el prompt, citando las fuentes.

- `datos/rag/conocimiento/`: artículos sobre IA escritos para este proyecto.
- `datos/rag/mis_documentos/`: pon aquí tus `.txt`, `.md` o `.pdf` y vuelve a
  ejecutar `python rag_indexar.py`.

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
