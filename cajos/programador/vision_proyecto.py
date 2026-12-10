# project_overview: una sola llamada que le da al modelo la foto completa de un proyecto (stack, cómo se prueba,
# estado de git, tamaño, archivos grandes, errores de sintaxis y deudas), para que empiece a trabajar con criterio
# en vez de adivinar. Lee el código fuente del proyecto (nunca el contenido de archivos sensibles: de esos solo mira el
# nombre) y consulta git; no modifica nada. Ejecutar las pruebas lo hace Herramientas.project_overview, no este módulo.
import ast
import json
import re
import subprocess
from collections import Counter
from pathlib import Path

MANIFIESTOS = {
    "pyproject.toml": "Python", "requirements.txt": "Python", "setup.py": "Python", "Pipfile": "Python",
    "package.json": "Node/JavaScript", "tsconfig.json": "TypeScript", "Cargo.toml": "Rust", "go.mod": "Go",
    "pom.xml": "Java (Maven)", "build.gradle": "Java/Kotlin (Gradle)", "Gemfile": "Ruby", "composer.json": "PHP",
    "CMakeLists.txt": "C/C++ (CMake)", "Dockerfile": "Docker", "Makefile": "Make",
}
LENGUAJES = {
    ".py": "Python", ".js": "JavaScript", ".jsx": "JavaScript", ".mjs": "JavaScript", ".ts": "TypeScript",
    ".tsx": "TypeScript", ".java": "Java", ".kt": "Kotlin", ".go": "Go", ".rs": "Rust", ".c": "C", ".h": "C/C++",
    ".cpp": "C++", ".cs": "C#", ".php": "PHP", ".rb": "Ruby", ".sh": "Shell", ".ps1": "PowerShell",
    ".bat": "Batch", ".html": "HTML", ".css": "CSS", ".sql": "SQL",
}
DOCUMENTOS = ("README.md", "README.rst", "README.txt", "CAJOS.md", "CLAUDE.md", "CONTRIBUTING.md", "LICENSE")
DEUDA = re.compile(r"(?:#|//|/\*|<!--|--)\s*(TODO|FIXME|HACK|XXX)\b[:\s]*(.{0,70})")
MAX_ARCHIVOS_ANALIZADOS = 600
MAX_PYTHON_SINTAXIS = 400


def _git(raiz, *args):
    try:
        r = subprocess.run(["git", *args], cwd=raiz, capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=15)
        return r.stdout.strip() if r.returncode == 0 else ""
    except (OSError, subprocess.SubprocessError):
        return ""


def _usa_pytest(raiz):
    if any((raiz / n).exists() for n in ("pytest.ini", "conftest.py", "tox.ini", "tests/conftest.py", "test/conftest.py")):
        return True
    pyproject = raiz / "pyproject.toml"
    return pyproject.exists() and "pytest" in pyproject.read_text(encoding="utf-8", errors="ignore")


def detectar_pruebas(raiz, archivos):
    """Cómo se prueba el proyecto, de lo más explícito a lo más probable. Devuelve (comando, origen); comando "" si no hay."""
    raiz = Path(raiz)
    cfg = raiz / ".cajos.json"
    try:
        verificar = json.loads(cfg.read_text(encoding="utf-8")).get("verificar", "") if cfg.exists() else ""
    except (OSError, ValueError, AttributeError):
        verificar = ""
    if isinstance(verificar, str) and verificar.strip():
        return verificar.strip(), ".cajos.json"
    paquete = raiz / "package.json"
    if paquete.exists():
        try:
            if "test" in json.loads(paquete.read_text(encoding="utf-8")).get("scripts", {}):
                return "npm test", "package.json"
        except (OSError, ValueError, AttributeError):
            pass
    if (raiz / "Cargo.toml").exists():
        return "cargo test", "Cargo.toml"
    if (raiz / "go.mod").exists():
        return "go test ./...", "go.mod"
    nombres_py = [f for f in archivos if f.suffix == ".py"]
    hay_tests = any(f.name.startswith("test_") or f.name.endswith("_test.py") or "tests" in f.parts for f in nombres_py)
    if hay_tests:
        if _usa_pytest(raiz):
            return "python -m pytest", "detectado"
        # Una carpeta tests/ sin __init__.py no la encuentra un "discover" a secas: se le indica.
        return ("python -m unittest discover -s tests" if (raiz / "tests").is_dir() else "python -m unittest discover"), "detectado"
    return "", ""


# ---------------------------------------------------------------- hallazgos automáticos (Python)

LLAMADAS_PROCESO = {"run", "Popen", "call", "check_call", "check_output"}
RUTA_FIJA = re.compile(r"^[A-Za-z]:[\\/](?:Users|Documents and Settings)[\\/]")
FUNCION_LARGA = 80


def _hallazgos_python(texto_por_archivo, raiz):
    """Problemas reales y baratos de detectar con el AST, con archivo:línea. Devuelve [(peso, texto)], el peso ordena la gravedad."""
    encontrados = []
    for f, texto in texto_por_archivo.items():
        if f.suffix != ".py":
            continue
        try:
            arbol = ast.parse(texto)
        except SyntaxError:
            continue
        rel = f.relative_to(raiz).as_posix()
        for n in ast.walk(arbol):
            donde = f"{rel}:{getattr(n, 'lineno', 0)}"
            if isinstance(n, ast.Call):
                nombre = n.func.attr if isinstance(n.func, ast.Attribute) else getattr(n.func, "id", "")
                if nombre in LLAMADAS_PROCESO and any(
                        k.arg == "shell" and isinstance(k.value, ast.Constant) and k.value.value is True for k in n.keywords):
                    encontrados.append((5, f"{donde} subprocess con shell=True (riesgo de inyección si lleva datos externos)"))
            elif isinstance(n, ast.ExceptHandler):
                if n.type is None:
                    encontrados.append((4, f"{donde} 'except:' sin tipo: captura hasta Ctrl+C y oculta bugs"))
                elif len(n.body) == 1 and isinstance(n.body[0], ast.Pass):
                    encontrados.append((3, f"{donde} excepción silenciada (except ...: pass): los fallos desaparecen sin rastro"))
            elif isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
                for d in n.args.defaults + [x for x in n.args.kw_defaults if x is not None]:
                    if isinstance(d, (ast.List, ast.Dict, ast.Set)):
                        encontrados.append((4, f"{donde} {n.name}(): argumento por defecto mutable (se comparte entre llamadas)"))
                largo = (getattr(n, "end_lineno", n.lineno) or n.lineno) - n.lineno + 1
                if largo > FUNCION_LARGA:
                    encontrados.append((1, f"{donde} {n.name}() tiene {largo} líneas: difícil de probar y mantener"))
            elif isinstance(n, ast.Constant) and isinstance(n.value, str) and RUTA_FIJA.match(n.value):
                encontrados.append((2, f"{donde} ruta absoluta fija '{n.value[:40]}': no funcionará en otro equipo"))
    return sorted(encontrados, key=lambda x: -x[0])


def _sensibles_expuestos(raiz, sensibles):
    """Separa los archivos sensibles que git ya versionó (están en el historial) de los que git NO ignora (se subirían
    con el próximo `git add`). Devuelve (versionados, sin_ignorar), o None si no es un repositorio git."""
    if not (raiz / ".git").exists():
        return None
    versionados, sin_ignorar = [], []
    for rel in sensibles:
        if _git(raiz, "ls-files", "--", rel):
            versionados.append(rel)
            continue
        try:
            r = subprocess.run(["git", "check-ignore", "-q", "--", rel], cwd=raiz, capture_output=True, timeout=15)
        except (OSError, subprocess.SubprocessError):
            continue
        if r.returncode == 1:   # 0 = ignorado, 1 = no ignorado, 128 = error
            sin_ignorar.append(rel)
    return versionados, sin_ignorar


def resumen_proyecto(raiz, archivos, max_chars=5500, resultado_pruebas=None):
    """`archivos`: iterable de Path del proyecto (ya sin carpetas ignoradas). Devuelve texto listo para el modelo."""
    raiz = Path(raiz)
    archivos = sorted(archivos)[:MAX_ARCHIVOS_ANALIZADOS * 4]
    secciones = [f"PROYECTO: {raiz.name}  ({raiz})"]

    # --- stack y documentación
    manifiestos = [f"{n} ({MANIFIESTOS[n]})" for n in MANIFIESTOS if (raiz / n).exists()]
    docs = [n for n in DOCUMENTOS if (raiz / n).exists()]
    por_lenguaje = Counter(LENGUAJES[f.suffix.lower()] for f in archivos if f.suffix.lower() in LENGUAJES)
    secciones.append("STACK: " + (", ".join(f"{l} ({n} archivos)" for l, n in por_lenguaje.most_common(5)) or "sin código reconocido"))
    secciones.append("MANIFIESTOS: " + (", ".join(manifiestos) or "ninguno"))
    secciones.append("DOCUMENTACIÓN: " + (", ".join(docs) or "ninguna (no hay README)"))
    comando, origen = detectar_pruebas(raiz, archivos)
    secciones.append("PRUEBAS: " + (f"{comando}  ({'autodetectado' if origen == 'detectado' else 'de ' + origen})" if comando else "no se detectó ninguna prueba: es un riesgo"))
    if resultado_pruebas:
        secciones.append("RESULTADO DE LAS PRUEBAS: " + resultado_pruebas)

    # --- git
    if (raiz / ".git").exists():
        rama = _git(raiz, "branch", "--show-current") or "(sin rama)"
        sucios = [l for l in _git(raiz, "status", "--porcelain").splitlines() if l.strip()]
        commits = _git(raiz, "log", "-5", "--pretty=%h %s")
        secciones.append(f"GIT: rama {rama} · {len(sucios)} archivos con cambios sin confirmar")
        if commits:
            secciones.append("ÚLTIMOS COMMITS:\n  " + commits.replace("\n", "\n  "))
    else:
        secciones.append("GIT: no es un repositorio (sin control de versiones)")

    # --- tamaño y archivos grandes
    codigo = [f for f in archivos if f.suffix.lower() in LENGUAJES]
    tamanos = []
    lineas_total = 0
    texto_por_archivo = {}
    for f in codigo[:MAX_ARCHIVOS_ANALIZADOS]:
        try:
            texto = f.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        n = texto.count("\n") + 1
        lineas_total += n
        tamanos.append((n, f))
        texto_por_archivo[f] = texto
    secciones.append(f"TAMAÑO: {len(codigo)} archivos de código · {lineas_total:,} líneas")
    grandes = sorted(tamanos, key=lambda t: -t[0])[:5]
    if grandes:
        secciones.append("ARCHIVOS MÁS GRANDES (candidatos a dividir): " +
                         ", ".join(f"{f.relative_to(raiz).as_posix()} ({n})" for n, f in grandes))

    # --- salud: sintaxis de Python y deudas anotadas
    rotos = []
    for f in [f for f in texto_por_archivo if f.suffix == ".py"][:MAX_PYTHON_SINTAXIS]:
        try:
            ast.parse(texto_por_archivo[f])
        except SyntaxError as e:
            rotos.append(f"{f.relative_to(raiz).as_posix()}:{e.lineno} {e.msg}")
    secciones.append("SINTAXIS PYTHON: " + ("todo compila" if not rotos else "ERRORES → " + "; ".join(rotos[:5])))
    deudas = []
    for f, texto in texto_por_archivo.items():
        for i, linea in enumerate(texto.splitlines(), 1):
            m = DEUDA.search(linea)
            # Un "# TODO" dentro de un texto entre comillas (datos de pruebas, ejemplos) no es una deuda real.
            if m and linea[:m.start()].count('"') % 2 == 0 and linea[:m.start()].count("'") % 2 == 0:
                deudas.append(f"{f.relative_to(raiz).as_posix()}:{i} {m.group(1)} {m.group(2).strip()}")
    hallazgos = _hallazgos_python(texto_por_archivo, raiz)
    if hallazgos:
        secciones.append(f"HALLAZGOS AUTOMÁTICOS ({len(hallazgos)}; léelos en el código y confirma cuáles importan):\n  "
                         + "\n  ".join(h for _, h in hallazgos[:10]))
    secciones.append(f"DEUDAS (TODO/FIXME/HACK): {len(deudas)}" + ("\n  " + "\n  ".join(deudas[:5]) if deudas else ""))

    # --- seguridad básica: solo nombres de archivo, nunca contenido
    sensibles = [f.relative_to(raiz).as_posix() for f in archivos
                 if re.match(r"^(\.env(\..+)?|id_(rsa|ed25519)|.+\.(pem|key|pfx)|credentials(\.json)?)$", f.name)
                 and not re.search(r"\.(example|sample|template)$", f.name)]
    if sensibles:
        linea = "⚠ ARCHIVOS SENSIBLES: " + ", ".join(sensibles[:5])
        expuestos = _sensibles_expuestos(raiz, sensibles[:20])
        if expuestos is None:
            linea += "  (no es un repo git: no se puede comprobar si se subirían)"
        else:
            versionados, sin_ignorar = expuestos
            if versionados:
                linea += "\n  ¡YA ESTÁN EN GIT (en el historial)!: " + ", ".join(versionados[:5])
            if sin_ignorar:
                linea += "\n  git NO los ignora (se subirían con el próximo add): " + ", ".join(sin_ignorar[:5])
            if not versionados and not sin_ignorar:
                linea += "  (git los ignora: bien)"
        secciones.append(linea)

    texto = "\n".join(secciones)
    return texto if len(texto) <= max_chars else texto[:max_chars] + "\n… (resumen recortado)"
