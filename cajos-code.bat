@echo off
rem cajos programador: asistente de codigo en la terminal sobre la carpeta actual.
rem Uso:  cajos-code              (proyecto = carpeta actual)
rem       cajos-code C:\ruta      (otro proyecto)
rem       cajos-code --modelo cajos   (tu LoRA en vez de Qwen2.5-Coder-3B)
rem Anade la carpeta de llm-cajos al PATH para lanzarlo desde cualquier sitio.
chcp 65001 >nul
set PYTHONUTF8=1
"%~dp0.venv\Scripts\python.exe" "%~dp0scripts\cajos_code.py" %*
