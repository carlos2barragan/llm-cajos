# Hugging Face

Hugging Face es una empresa franco-estadounidense que gestiona la mayor plataforma abierta para compartir modelos, conjuntos de datos y aplicaciones de inteligencia artificial, y que desarrolla algunas de las bibliotecas de código abierto más usadas en el campo. Su nombre y su logotipo vienen del emoji de la cara que abraza.

## Historia

Fue fundada en 2016 en Nueva York por los emprendedores franceses Clément Delangue, Julien Chaumond y Thomas Wolf. Empezó como una aplicación de chatbot para adolescentes, pero en 2018 publicó en código abierto una implementación en PyTorch de BERT que se hizo muy popular y la empresa se reorientó hacia las herramientas para desarrolladores de IA.

## El Hub

El Hugging Face Hub es un repositorio en línea, parecido a GitHub pero para IA, donde se alojan cientos de miles de modelos (de lenguaje, imagen, audio y más), conjuntos de datos y demostraciones interactivas llamadas Spaces, a menudo creadas con Gradio. Empresas como Meta, Google, Microsoft, Alibaba, Mistral o Stability AI publican allí sus modelos abiertos. Cuando un programa descarga, por ejemplo, Qwen/Qwen2.5-1.5B-Instruct o stabilityai/sd-turbo, lo obtiene del Hub y lo guarda en una caché local.

## Bibliotecas

Transformers: carga y usa miles de modelos preentrenados con unas pocas líneas de código. Diffusers: modelos de difusión para imágenes, audio y vídeo. Datasets: carga y procesa conjuntos de datos. Tokenizers: tokenizadores rápidos escritos en Rust, que permiten entrenar un tokenizador BPE propio. PEFT: ajuste fino eficiente, incluido LoRA. Accelerate y TRL: entrenamiento distribuido y con aprendizaje por refuerzo. Safetensors: un formato seguro para guardar pesos. También mantiene Gradio, la biblioteca para crear interfaces web de modelos en Python.

## Papel en la comunidad

Es un actor clave del movimiento de IA abierta: organiza tablas de clasificación de modelos, participó en el proyecto colaborativo BLOOM, un modelo de lenguaje multilingüe abierto, y facilita que cualquiera pueda descargar, ajustar y compartir modelos.
