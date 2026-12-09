"""Lanzador de cajos-code que no depende del directorio actual (lo usan los .bat de la raíz)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from cajos.programador.cli import main  # noqa: E402

main()
