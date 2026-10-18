# Stable Diffusion

Stable Diffusion es un modelo de generación de imágenes a partir de texto publicado en agosto de 2022 por Stability AI, en colaboración con el grupo CompVis de la Universidad LMU de Múnich y Runway. Su gran novedad fue que sus pesos se publicaron abiertamente y podía ejecutarse en una tarjeta gráfica doméstica, lo que generó una enorme comunidad de usuarios y herramientas.

## Cómo funciona

Es un modelo de difusión latente con tres piezas. Un codificador de texto (CLIP en las primeras versiones) convierte el prompt en vectores. Una red de eliminación de ruido, una U-Net en las versiones 1.x, 2.x y XL, parte de ruido aleatorio en un espacio latente comprimido y lo va limpiando paso a paso, guiada por el texto mediante atención cruzada. Y un autocodificador variacional (VAE) decodifica el resultado final en una imagen de píxeles. Trabajar en el espacio latente, unas 48 veces más pequeño que la imagen, es lo que lo hace eficiente.

## Versiones

Stable Diffusion 1.4 y 1.5 (2022), a 512×512 píxeles; 2.0 y 2.1 (finales de 2022); SDXL (2023), a 1024×1024 y con más calidad; SD-Turbo y SDXL-Turbo (2023), destilados para generar en uno a cuatro pasos; Stable Diffusion 3 (2024), basado en un Transformer de difusión con una técnica llamada flujo rectificado; y la serie 3.5.

## SD-Turbo

SD-Turbo es una versión destilada de Stable Diffusion 2.1 mediante destilación adversativa de difusión (ADD). Aprendió a hacer en uno o dos pasos lo que el modelo original hacía en veinte o cincuenta, por lo que genera una imagen de 512×512 en una fracción de segundo en una GPU moderna. No usa guía sin clasificador (se ejecuta con guidance_scale = 0) y entiende mejor los prompts en inglés con descripciones del sujeto, el estilo, la iluminación y los detalles.

## Ecosistema

Al ser abierto, surgieron interfaces como AUTOMATIC1111 y ComfyUI, bibliotecas como diffusers de Hugging Face, miles de modelos ajustados por la comunidad, adaptadores LoRA para estilos o personajes y ControlNet para controlar la pose, los bordes o la profundidad de la imagen.

## Polémicas

Se entrenó con imágenes de internet del conjunto LAION, lo que provocó demandas de artistas y agencias de imágenes por derechos de autor, y debates sobre la imitación de estilos de artistas vivos y la creación de imágenes falsas. La licencia de los modelos más recientes de Stability AI permite el uso gratuito personal y por pequeñas empresas, con condiciones para usos comerciales grandes.
