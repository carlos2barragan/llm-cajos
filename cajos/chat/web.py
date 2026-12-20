# Interfaz web de llm-cajos con Gradio: chatea desde el navegador.
# Uso:  python -m cajos.chat.web   -> abre http://127.0.0.1:7860
#
# Diseño: "cuaderno de entrenamiento". Fondo de papel milimetrado y los colores
# de las gráficas de loss de matplotlib (azul = entreno, naranja = validación).
# La cabecera muestra la genealogía de llm-cajos: cuántos parámetros tuvo cada
# generación y un texto real que escribió cada una.
import gradio as gr
from .tutor import DRAFT_JS, tutoring
from .nucleo import SISTEMA, cargar_cajos, cargar_buscador, cargar_pintor, generar_en_vivo
from .rag import prompt_con_contexto, lista_fuentes
from .imagenes import es_pedido_de_dibujo, escribir_prompt

MARCA_FUENTES = "\n\n---\n📚 **Fuentes consultadas**\n"

print("Cargando llm-cajos en la GPU...")
modelo, tok = cargar_cajos()
buscador = cargar_buscador()
print("Cargando SD-Turbo para dibujar...")
pintor = cargar_pintor()


def texto_de(contenido):
    """Gradio puede dar el contenido como texto o como lista de partes; nos quedamos con el texto."""
    if isinstance(contenido, str):
        return contenido
    if isinstance(contenido, list):
        return "".join(p.get("text", "") if isinstance(p, dict) else str(p) for p in contenido)
    if isinstance(contenido, dict):
        return contenido.get("text", "")
    return str(contenido)


def responder(mensaje, historial, temperatura, usar_rag):
    pregunta = texto_de(mensaje)
    guidance = tutoring(pregunta, [texto_de(m["content"]) for m in historial if m["role"] == "user"])
    if pregunta.strip() == "/normal":
        yield "Volvemos al chat normal."
        return

    # ---- ¿Pide un dibujo? cajos escribe el prompt y SD-Turbo pinta ----
    if not guidance and pintor and es_pedido_de_dibujo(pregunta):
        yield "🎨 Pensando cómo dibujarlo…"
        prompt_en = escribir_prompt(modelo, tok, pregunta)
        ruta, segundos = pintor.dibujar(prompt_en)
        yield [f"Aquí lo tienes. Se lo pedí así a SD-Turbo: *{prompt_en}* ({segundos:.1f} s)",
               gr.Image(value=str(ruta), show_label=False)]
        return

    conversacion = [{"role": "system", "content": SISTEMA + guidance}]
    for m in historial:
        # Las fuentes que mostramos al usuario no hace falta reenviarlas al modelo;
        # las imágenes no tienen texto y se saltan
        contenido = texto_de(m["content"]).split(MARCA_FUENTES)[0]
        if contenido:
            conversacion.append({"role": m["role"], "content": contenido})

    # ---- RAG: la base de conocimiento propia y tus documentos ----
    resultados = buscador.buscar(pregunta) if usar_rag and buscador else []
    conversacion.append({"role": "user", "content": prompt_con_contexto(pregunta, resultados)})

    respuesta = ""
    for trozo in generar_en_vivo(modelo, tok, conversacion, temperatura):   # actualizamos con cada token
        respuesta += trozo
        yield respuesta
    if resultados:
        yield respuesta + MARCA_FUENTES + lista_fuentes(resultados)


# ---------------------------------------------------------------------------
# Cabecera: la genealogía de llm-cajos.
# --y = altura del punto en la curva (0 arriba, 100 abajo), calculada con
# log10(parámetros) en el rango 3.5-9.5: así 8 mil y 1.500 millones caben juntos.
# ---------------------------------------------------------------------------
GENERACIONES = [
    ("Bigrama", "8 mil parámetros", 84.7, "querenofunorir l so a ce pun e pos code terenos"),
    ("GPT del Quijote", "10,8 millones", 42.9, "—Eso digo yo —respondió Sancho—: que la señora es mucho más honrado"),
    ("GPT de cuentos", "27,5 millones", 37.5, "The little dragon was sad because it could not fly high like the other birds."),
    ("llm-cajos", "1.500 millones", 14.3, "¡Soy llm-cajos! Pregúntame lo que quieras."),
]
puntos_curva = " ".join(f"{50 + 100 * i},{y}" for i, (_, _, y, _) in enumerate(GENERACIONES))
items = "\n".join(
    f'<li class="gen gen-{i + 1}" style="--y:{y}">'
    f'<span class="gen-punto" aria-hidden="true"></span>'
    f'<h3>{nombre}</h3><p class="gen-dato">{dato}</p><blockquote>{cita}</blockquote></li>'
    for i, (nombre, dato, y, cita) in enumerate(GENERACIONES)
)
CABECERA = f"""
<header class="cajos-cabecera">
  <h1>llm-cajos</h1>
  <p class="cajos-intro">Un modelo de lenguaje hecho en casa con una RTX 5060 Ti.
  Empezó escribiendo letras al azar; hoy conversa en español y dibuja.</p>
  <figure class="cajos-linaje">
    <svg class="cajos-curva" viewBox="0 0 400 100" preserveAspectRatio="none" aria-hidden="true">
      <polyline points="{puntos_curva}" vector-effect="non-scaling-stroke"/>
    </svg>
    <ol>{items}</ol>
    <figcaption>Parámetros de cada generación, en escala logarítmica, y un texto que escribió cada una.</figcaption>
  </figure>
</header>
"""

CSS = """
:root {
  --papel: #F3F6F8; --cuadricula: #DCE5EC; --hoja: #FFFFFF;
  --tinta: #1B2A41; --grafito: #566576;
  --entreno: #1F77B4; --validacion: #FF7F0E; --validacion-texto: #B35300;
  --serif: 'Literata', Georgia, 'Times New Roman', serif;
}
.dark {
  --papel: #0E1A27; --cuadricula: #1A2B3C; --hoja: #13212F;
  --tinta: #DCE6EE; --grafito: #93A4B5;
  --entreno: #5DA9E9; --validacion: #FF9A3C; --validacion-texto: #FFB066;
}
body, .gradio-container {
  background-color: var(--papel) !important;
  background-image:
    linear-gradient(var(--cuadricula) 1px, transparent 1px),
    linear-gradient(90deg, var(--cuadricula) 1px, transparent 1px) !important;
  background-size: 24px 24px !important;
}
.gradio-container { max-width: 980px !important; margin: 0 auto !important; }

/* ---- Cabecera ---- */
.cajos-cabecera { color: var(--tinta); padding: 2.5rem 0 0.5rem; }
.cajos-cabecera h1 {
  font-family: var(--serif); font-weight: 600; font-size: clamp(2.25rem, 6vw, 3.5rem);
  line-height: 1.05; letter-spacing: -0.015em; margin: 0 0 0.75rem; color: var(--tinta);
}
.cajos-intro { font-size: 1.0625rem; line-height: 1.55; max-width: 34em; margin: 0 0 2rem; color: var(--tinta); }

.cajos-linaje { position: relative; margin: 0; }
.cajos-curva { position: absolute; top: 0; left: 0; width: 100%; height: 120px; overflow: visible; }
.cajos-curva polyline { fill: none; stroke: var(--entreno); stroke-width: 2; }
.cajos-linaje ol { list-style: none; margin: 0; padding: 0; display: grid; grid-template-columns: repeat(4, 1fr); }
.gen { position: relative; padding: 136px 0.9rem 0; }
.gen-punto {
  position: absolute; left: 50%; top: calc(var(--y) * 1.2px); width: 12px; height: 12px;
  margin: -6px 0 0 -6px; border-radius: 50%; background: var(--entreno); box-shadow: 0 0 0 3px var(--papel);
}
.gen-4 .gen-punto { background: var(--validacion); width: 16px; height: 16px; margin: -8px 0 0 -8px; }
.gen h3 { font-size: 0.95rem; font-weight: 700; margin: 0; color: var(--tinta); }
.gen-dato { font-size: 0.85rem; margin: 0.1rem 0 0.6rem; color: var(--grafito); font-variant-numeric: tabular-nums; }
.gen-4 .gen-dato { color: var(--validacion-texto); }
.gen blockquote {
  font-family: var(--serif); font-size: 0.98rem; line-height: 1.5; margin: 0; padding: 0; border: 0;
  color: var(--tinta);
}
/* Cada generación se lee con más claridad que la anterior */
.gen-1 blockquote { color: var(--grafito); font-style: italic; letter-spacing: 0.06em; word-break: break-all; }
.gen-2 blockquote { color: var(--grafito); }
.gen-4 blockquote { font-weight: 600; }
.cajos-linaje figcaption { font-size: 0.85rem; color: var(--grafito); margin: 1.25rem 0 0; }

/* ---- Chat: una hoja sobre el papel ---- */
.cajos-chat { margin-top: 1.5rem; }
.cajos-chat .block, .cajos-chat .bubble-wrap { background: var(--hoja) !important; }
.cajos-chat .placeholder { font-family: var(--serif); color: var(--grafito); padding: 0 1.25rem; }
:focus-visible { outline: 2px solid var(--validacion-texto) !important; outline-offset: 2px; }

/* ---- Móvil: la curva se vuelve una línea de tiempo vertical ---- */
@media (max-width: 720px) {
  .cajos-cabecera { padding-top: 1.5rem; }
  .cajos-curva { display: none; }
  .cajos-linaje ol { grid-template-columns: 1fr; border-left: 2px solid var(--entreno); margin-left: 6px; }
  .gen { padding: 0 0 1.25rem 1.25rem; }
  .gen-punto { left: -7px; top: 0.35rem; margin: 0; }
  .gen-4 .gen-punto { left: -9px; margin: 0; }
}
"""

TEMA = gr.themes.Base(
    font=[gr.themes.GoogleFont("Atkinson Hyperlegible Next"), "system-ui", "sans-serif"],
    font_mono=["Consolas", "monospace"],
    radius_size=gr.themes.sizes.radius_sm,
).set(
    body_text_color="#1B2A41", body_text_color_dark="#DCE6EE",
    body_text_color_subdued="#566576", body_text_color_subdued_dark="#93A4B5",
    background_fill_primary="#FFFFFF", background_fill_primary_dark="#13212F",
    background_fill_secondary="#F3F6F8", background_fill_secondary_dark="#0E1A27",
    block_background_fill="#FFFFFF", block_background_fill_dark="#13212F",
    border_color_primary="#C9D6E0", border_color_primary_dark="#2A3E52",
    color_accent="#1F77B4", color_accent_soft="#E3EEF7", color_accent_soft_dark="#17324A",
    button_primary_background_fill="#1F77B4", button_primary_background_fill_dark="#5DA9E9",
    button_primary_background_fill_hover="#18639A", button_primary_background_fill_hover_dark="#7DBBEE",
    button_primary_text_color="#FFFFFF", button_primary_text_color_dark="#0E1A27",
    input_background_fill="#FFFFFF", input_background_fill_dark="#13212F",
    slider_color="#1F77B4", slider_color_dark="#5DA9E9",
    checkbox_background_color_selected="#1F77B4", checkbox_background_color_selected_dark="#5DA9E9",
    link_text_color="#1F77B4", link_text_color_dark="#5DA9E9",
)
HEAD = ('<link rel="preconnect" href="https://fonts.googleapis.com">'
        '<link href="https://fonts.googleapis.com/css2?family=Literata:ital,opsz,wght@0,7..72,400;0,7..72,600;1,7..72,400&display=swap" rel="stylesheet">')
LANZAR = dict(theme=TEMA, css=CSS, head=HEAD)

with gr.Blocks(title="llm-cajos") as demo:
    gr.HTML(CABECERA)
    with gr.Column(elem_classes="cajos-chat"):
        gr.Markdown("**Tutor de Forja** · Empieza con `/forja pista`, `/forja ejemplo` o "
                    "`/forja práctica` y escribe tu reto en la siguiente línea. "
                    "Usa `/normal` para salir del modo tutor.")
        draft = gr.Textbox(placeholder="Pregúntale algo a cajos", show_label=False,
                           submit_btn="Enviar", stop_btn="Detener", render=False)
        gr.ChatInterface(
            fn=responder,
            chatbot=gr.Chatbot(
                height=520, show_label=False,
                placeholder=("Escribe abajo para hablar con cajos. Empieza con «dibuja…» y hará una imagen. "
                             "Si consulta su base de conocimiento, verás las fuentes debajo de su respuesta."),
            ),
            textbox=draft,
            # Cada ejemplo solo con la pregunta: así salen como botones dentro del chat
            # vacío y usan los ajustes actuales (con valores de ajustes, Gradio dibuja
            # una tabla ancha que se desborda en el móvil)
            examples=[["¿Quién eres?"], ["¿Qué es el sobreajuste?"],
                      ["Dibuja un dragón triste en un bosque con niebla"], ["¿Cómo genera imágenes Stable Diffusion?"]],
            # render=False: si no, Gradio los dibuja donde se crean (encima del chat)
            # en vez de dentro del desplegable "Ajustes", debajo del chat
            additional_inputs=[
                gr.Slider(0.1, 1.2, value=0.4, step=0.1, label="Creatividad", render=False,
                          info="Bajo: respuestas más seguras. Alto: más inventiva, y más errores."),
                gr.Checkbox(value=buscador is not None, interactive=buscador is not None, render=False,
                            label="Consultar la base de conocimiento",
                            info="Busca en los artículos de cajos y en tus documentos antes de responder."),
            ],
            additional_inputs_accordion="Ajustes",
            fill_height=False,
        )

    demo.load(fn=None, inputs=draft, outputs=draft, js=DRAFT_JS)

if __name__ == "__main__":
    demo.launch(inbrowser=True, **LANZAR)   # solo accesible desde tu PC (127.0.0.1)
