# Limpia el Quijote descargado de Gutenberg: quita la cabecera y el pie en inglés
from pathlib import Path

carpeta = Path(__file__).parent / "datos"
crudo = (carpeta / "quijote_raw.txt").read_text(encoding="utf-8")

inicio = crudo.index("*** START OF THE PROJECT GUTENBERG EBOOK")
inicio = crudo.index("\n", inicio) + 1
fin = crudo.index("*** END OF THE PROJECT GUTENBERG EBOOK")
texto = crudo[inicio:fin].strip()

# Normalizamos saltos de línea de Windows
texto = texto.replace("\r\n", "\n")

(carpeta / "quijote.txt").write_text(texto, encoding="utf-8")
print(f"✅ Texto limpio guardado: {len(texto):,} caracteres")
print("Primeros 300 caracteres:\n")
print(texto[:300])
