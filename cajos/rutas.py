"""Rutas del proyecto en un solo sitio, para que mover una carpeta no obligue a tocar cada script."""
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
DATOS = RAIZ / "datos"
MODELOS = RAIZ / "modelos"          # checkpoints (*.pt) y adaptador LoRA
RESULTADOS = RAIZ / "resultados"    # curvas de loss y logs de cada fase
IMAGENES = RAIZ / "salidas" / "imagenes"   # dibujos que genera cajos
SKILLS_INCLUIDAS = RAIZ / "cajos" / "programador" / "skills"   # skills que trae cajos programador
