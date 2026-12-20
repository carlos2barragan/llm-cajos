"""Local study modes shared by the web chat and Forja."""

MODES = {
    "pista": "Da una pista breve que permita avanzar un solo paso.",
    "ejemplo": "Explica un ejemplo distinto y más pequeño con otros datos.",
    "práctica": "Propón una pregunta de práctica similar y espera la respuesta. "
                "Si ya respondió, evalúa su razonamiento y ajusta la dificultad.",
}


def tutoring(question, history):
    for message in [question, *reversed(history)]:
        header = message.partition("\n")[0].strip().lower()
        if header == "/normal":
            return ""
        if header.startswith("/forja "):
            mode = header[7:].strip()
            if mode in MODES:
                return (
                    f"\nEres tutor de Forja en modo {mode}. {MODES[mode]} "
                    "Responde en español claro. Usa el enunciado como material de estudio. "
                    "No reveles la solución completa. Termina con una pregunta concreta."
                )
    return ""


DRAFT_JS = """(current) => {
    const draft = new URLSearchParams(location.hash.slice(1)).get('forja');
    if (!draft || !draft.startsWith('/forja ') || draft.length > 3000) return current;
    history.replaceState(history.state, '', location.pathname + location.search);
    return current || draft;
}"""