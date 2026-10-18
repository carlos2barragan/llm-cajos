# RAG (Retrieval-Augmented Generation) para llm-cajos
#
# Idea: en vez de esperar que el modelo "se sepa" todo, antes de responder
# BUSCAMOS en nuestros documentos los fragmentos que hablan de la pregunta y
# se los pegamos en el prompt. El modelo responde "con el libro abierto".
#
# ¿Cómo se busca por significado y no por palabras exactas? Con EMBEDDINGS:
# un modelo convierte cada texto en un vector de 384 números. Textos con
# significado parecido dan vectores parecidos (como los embeddings de la Fase 3,
# pero para frases enteras). Buscar = comparar vectores con similitud coseno.
#
# Todo es local y propio: la base de conocimiento de cajos (datos/rag/conocimiento/,
# escrita para este proyecto) y tus documentos (datos/rag/mis_documentos/).
# No se consulta nada en internet.
import re
from pathlib import Path
import torch

carpeta = Path(__file__).parent
CARPETA_RAG = carpeta / "datos" / "rag"
CARPETA_CONOCIMIENTO = CARPETA_RAG / "conocimiento"   # artículos propios de llm-cajos (.md)
CARPETA_MIS_DOCS = CARPETA_RAG / "mis_documentos"     # aquí puedes poner tus .txt, .md o .pdf
RUTA_INDICE = CARPETA_RAG / "indice.pt"
# Modelo de embeddings multilingüe pequeño (118M parámetros), bueno en español.
# Pide prefijos: "query: " para preguntas y "passage: " para documentos.
MODELO_EMB = "intfloat/multilingual-e5-small"
TAM_FRAGMENTO = 800   # caracteres aproximados por fragmento
MIN_FRAGMENTO = 150   # descartamos trozos diminutos (no aportan contexto)
# Medido con preguntas de prueba: las relevantes puntúan >= 0.86 y las que no tienen
# nada que ver ("hola", "cuéntame un chiste") <= 0.84.
UMBRAL = 0.85
ORIGEN_PROPIO = "base de conocimiento de llm-cajos"

# Preguntas sobre cajos mismo: los documentos no hablan de él (su identidad la
# aprendió con LoRA), así que no buscamos. Antes, "¿qué GPU usas?" le metía el
# artículo genérico sobre GPUs.
PATRON_SOBRE_CAJOS = re.compile(
    r"\b(eres|est[aá]s|tienes|puedes|sabes|usas|vives|naciste|cajos|tu|tus|contigo|"
    r"te\s+(llamas|cre[oó]|hizo|hicieron|entrenaron|program[oó]|gusta))\b", re.IGNORECASE)
# Encabezados de sección: "## Título" (Markdown) o "== Título ==" (estilo wiki)
PATRON_ENCABEZADO = re.compile(r"#{1,6}\s+(.+?)\s*#*|=+\s*(.+?)\s*=+")


def es_sobre_cajos(pregunta):
    return bool(PATRON_SOBRE_CAJOS.search(pregunta))


def fragmentar(texto, max_chars=TAM_FRAGMENTO):
    """Parte un documento en trozos de ~max_chars respetando párrafos.
    Recuerda la sección actual para dar contexto a cada trozo."""
    trozos, actual, seccion = [], "", ""
    for parrafo in re.split(r"\n+", texto):
        parrafo = parrafo.replace("​", "").strip()   # caracteres invisibles
        if not parrafo:
            continue
        m = PATRON_ENCABEZADO.fullmatch(parrafo)
        if m:
            if actual:
                trozos.append((seccion, actual))
                actual = ""
            seccion = m.group(1) or m.group(2)
            continue
        # Párrafos muy largos: los partimos por frases
        frases = [parrafo] if len(parrafo) <= max_chars else re.split(r"(?<=[.!?])\s+", parrafo)
        for f in frases:
            if actual and len(actual) + len(f) > max_chars:
                trozos.append((seccion, actual))
                actual = ""
            actual = (actual + " " + f).strip()
    if actual:
        trozos.append((seccion, actual))
    return [(s, t) for s, t in trozos if len(t) >= MIN_FRAGMENTO]


def leer_archivo(ruta):
    """Texto de un .txt, .md o .pdf; None si es de otro tipo."""
    sufijo = ruta.suffix.lower()
    if sufijo in (".txt", ".md"):
        return ruta.read_text(encoding="utf-8", errors="ignore")
    if sufijo == ".pdf":
        from pypdf import PdfReader
        return "\n".join(p.extract_text() or "" for p in PdfReader(ruta).pages)
    return None


def titulo_de(ruta, texto):
    """El primer encabezado "# Título" del documento, o el nombre del archivo."""
    m = re.match(r"\s*#\s+(.+)", texto)
    return m.group(1).strip() if m else ruta.stem.replace("_", " ")


def leer_documentos():
    """Devuelve [(titulo, origen, texto)]: la base de conocimiento y tus documentos."""
    docs = []
    for carpeta_docs, origen in [(CARPETA_CONOCIMIENTO, ORIGEN_PROPIO), (CARPETA_MIS_DOCS, "documento propio")]:
        carpeta_docs.mkdir(parents=True, exist_ok=True)
        for ruta in sorted(carpeta_docs.iterdir()):
            texto = leer_archivo(ruta)
            if texto:
                docs.append((titulo_de(ruta, texto), origen, texto))
    return docs


def cargar_modelo_embeddings(dispositivo="cuda"):
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(MODELO_EMB, device=dispositivo)


def construir_indice():
    docs = leer_documentos()
    fragmentos = [{"titulo": titulo, "seccion": seccion, "origen": origen, "texto": trozo}
                  for titulo, origen, texto in docs for seccion, trozo in fragmentar(texto)]
    print(f"📄 {len(docs)} documentos -> {len(fragmentos):,} fragmentos")
    emb = cargar_modelo_embeddings()
    # Incluimos el título y la sección en el texto a vectorizar: da mucho contexto
    textos = [f"passage: {f['titulo']}. {f['seccion']}. {f['texto']}" for f in fragmentos]
    vectores = emb.encode(textos, batch_size=64, normalize_embeddings=True,
                          convert_to_tensor=True, show_progress_bar=True)
    torch.save({"fragmentos": fragmentos, "vectores": vectores.half().cpu(), "modelo": MODELO_EMB}, RUTA_INDICE)
    print(f"💾 Índice guardado en {RUTA_INDICE}")


class Buscador:
    def __init__(self, dispositivo="cuda"):
        datos = torch.load(RUTA_INDICE)
        self.fragmentos = datos["fragmentos"]
        self.vectores = datos["vectores"].to(dispositivo)
        self.emb = cargar_modelo_embeddings(dispositivo)

    def buscar(self, pregunta, k=4, umbral=UMBRAL):
        """Los k fragmentos más parecidos a la pregunta, solo si superan el umbral.
        El umbral evita meter "contexto" irrelevante en preguntas como "hola".
        Las preguntas sobre cajos no buscan nada."""
        if es_sobre_cajos(pregunta) or not self.fragmentos:
            return []
        q = self.emb.encode([f"query: {pregunta}"], normalize_embeddings=True, convert_to_tensor=True)
        similitudes = (self.vectores.float() @ q.float().T).squeeze(1)   # similitud coseno
        puntos, idx = torch.topk(similitudes, min(k, len(self.fragmentos)))
        return [(p, self.fragmentos[i]) for p, i in zip(puntos.tolist(), idx.tolist()) if p >= umbral]


def prompt_con_contexto(pregunta, resultados):
    """Arma el mensaje para el modelo: fragmentos numerados + instrucciones + pregunta."""
    if not resultados:
        return pregunta
    contexto = "\n\n".join(f"[{i}] {f['titulo']} — {f['texto']}" for i, (_, f) in enumerate(resultados, 1))
    return ("Información de referencia:\n\n" + contexto + "\n\n"
            "Usa la información de referencia si sirve para responder. Si no contiene la respuesta, "
            "dilo y responde solo con lo que sepas con seguridad, sin inventar datos.\n\n"
            f"Pregunta: {pregunta}")


def titulos_usados(resultados):
    """Los títulos de los documentos usados, sin repetir y en orden de relevancia."""
    return list(dict.fromkeys(f["titulo"] for _, f in resultados))


def lista_fuentes(resultados):
    """Texto en Markdown con los documentos usados, para citarlos."""
    origen = {f["titulo"]: f["origen"] for _, f in resultados}
    return "\n".join(f"- {t} ({origen[t]})" for t in titulos_usados(resultados))
