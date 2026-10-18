# DALL-E

DALL-E es una familia de modelos de OpenAI que generan imágenes a partir de descripciones en lenguaje natural. Su nombre combina el del pintor Salvador Dalí y el del robot WALL-E de la película de Pixar.

## DALL-E (2021)

La primera versión, presentada en enero de 2021, era una variante de GPT-3 con unos 12.000 millones de parámetros que generaba imágenes como secuencias de tokens, igual que un modelo de lenguaje genera texto. Se hizo famosa por ejemplos como "un sillón con forma de aguacate", que mostraban su capacidad de combinar conceptos que nunca había visto juntos. Junto a ella, OpenAI presentó CLIP, un modelo que relaciona imágenes y textos y que después se usaría en muchos generadores, incluido Stable Diffusion.

## DALL-E 2 (2022)

Cambió a un enfoque basado en difusión: un modelo convertía el texto en un embedding de imagen de CLIP y un decodificador de difusión generaba la imagen a partir de él (OpenAI lo llamó unCLIP). Producía imágenes de mayor resolución y realismo y permitía editar zonas de una imagen (inpainting) y extenderla más allá de sus bordes (outpainting).

## DALL-E 3 (2023)

Mejoró mucho la fidelidad a prompts largos y detallados, en parte gracias a entrenar con descripciones de imágenes más precisas generadas automáticamente. Se integró en ChatGPT, que reescribe y amplía las peticiones del usuario antes de enviarlas al generador. En 2025 OpenAI pasó a generar imágenes directamente con GPT-4o, un modelo multimodal.

## Seguridad y polémicas

OpenAI aplicó filtros para rechazar imágenes violentas o sexuales, de personas reales con nombre propio y en el estilo de artistas vivos, y añadió metadatos de procedencia (C2PA) para identificar las imágenes generadas. Como otros generadores, DALL-E ha suscitado debates sobre derechos de autor, el trabajo de ilustradores y los deepfakes.
