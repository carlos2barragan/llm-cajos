# Compatibilidad con el servidor de Hugging Face (transformers): cargar el modelo en la GPU y gestionar el servidor local.
from .proveedores import PROVEEDORES_POR_DEFECTO, ProveedorCajosHF

MODELO_POR_DEFECTO = "Qwen/Qwen2.5-Coder-7B-Instruct"   # solo para el servidor HF (transformers)


def cargar_modelo(nombre):
    """Carga un modelo de Hugging Face en la GPU (4-bit si es grande y la VRAM es corta)."""
    import torch
    dispositivo = "cuda" if torch.cuda.is_available() else "cpu"
    if nombre == "cajos":
        from ..chat.nucleo import cargar_cajos
        return cargar_cajos(dispositivo)
    from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig
    tok = AutoTokenizer.from_pretrained(nombre)

    usar_4bit = False
    if dispositivo == "cuda" and any(t in nombre.lower() for t in ("7b", "8b", "9b", "12b", "14b", "15b", "16b")):
        vram_gb = torch.cuda.get_device_properties(0).total_memory / (1024 ** 3)
        usar_4bit = vram_gb <= 10.5

    if usar_4bit:
        bnb_config = BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_quant_type="nf4",
            bnb_4bit_compute_dtype=torch.float16,
            bnb_4bit_use_double_quant=True,
        )
        modelo = AutoModelForCausalLM.from_pretrained(
            nombre,
            quantization_config=bnb_config,
            attn_implementation="eager",
            device_map="auto",
        )
    else:
        modelo = AutoModelForCausalLM.from_pretrained(
            nombre,
            dtype=torch.float16,
            attn_implementation="eager",
            device_map=dispositivo,
        )
    modelo.eval()
    return modelo, tok


def _proveedor_hf():
    return ProveedorCajosHF("hf", dict(PROVEEDORES_POR_DEFECTO["hf"]))


def servidor_activo():
    s = _proveedor_hf().salud()
    return s.get("info") if s["ok"] else None


def iniciar_servidor_segundo_plano(modelo):
    p = _proveedor_hf()
    p.cfg["modelo"] = modelo
    return p.iniciar() or False


def cambiar_modelo_servidor(nuevo_modelo):
    return _proveedor_hf().cambiar_modelo(nuevo_modelo)


def apagar_servidor():
    return _proveedor_hf().apagar()

