# Modelo de lenguaje de gran tamaño (LLM)

Un modelo de lenguaje de gran tamaño, o gran modelo de lenguaje (LLM, por sus siglas en inglés), es una red neuronal, casi siempre un Transformer, con miles de millones de parámetros, entrenada con enormes cantidades de texto para predecir el siguiente token. De esa tarea tan simple surgen capacidades sorprendentes: conversar, resumir, traducir, programar, explicar y razonar hasta cierto punto.

## Cómo se construye

Preentrenamiento: el modelo lee billones de tokens de libros, webs, código y otros textos, y aprende a predecir el siguiente token. Es la fase más cara: puede requerir miles de GPU durante semanas o meses. El resultado es un modelo base que continúa textos pero no sigue instrucciones bien. Ajuste con instrucciones (SFT): se entrena con ejemplos de conversaciones y respuestas de calidad. Alineamiento con preferencias: con técnicas como RLHF o DPO, el modelo aprende qué respuestas prefieren las personas: útiles, honestas e inofensivas. Algunos modelos recientes se entrenan además con aprendizaje por refuerzo para razonar paso a paso antes de responder.

## Cómo genera texto

El texto se divide en tokens (trozos de palabra). El modelo calcula una probabilidad para cada token posible, elige uno según la temperatura y otras reglas de muestreo, lo añade al texto y repite. La ventana de contexto es la cantidad máxima de tokens que puede tener en cuenta a la vez; ha pasado de unos 2.000 tokens en 2020 a cientos de miles o incluso millones en modelos recientes.

## Ejemplos

Las familias GPT de OpenAI, Claude de Anthropic, Gemini de Google, Llama de Meta, Qwen de Alibaba, Mistral, DeepSeek y muchos otros. Algunos son de pesos abiertos y pueden descargarse y ejecutarse en un ordenador propio, como Qwen2.5-1.5B-Instruct, con unos 1.500 millones de parámetros, que cabe en una GPU doméstica.

## Limitaciones

Pueden inventar datos con total seguridad (alucinaciones), su conocimiento se detiene en la fecha de corte de sus datos, reproducen sesgos de los textos de entrenamiento, cometen errores de razonamiento y cálculo, y su comportamiento es difícil de explicar. Técnicas como la generación aumentada por recuperación (RAG), el uso de herramientas y la verificación de respuestas ayudan a mitigar algunos de estos problemas.

## Adaptación

Para especializar un modelo sin reentrenarlo entero se usan el ajuste fino, a menudo con LoRA, la ingeniería de instrucciones (prompts) con ejemplos y RAG. La cuantización reduce la precisión de los pesos, por ejemplo a 4 u 8 bits, para que modelos grandes quepan en menos memoria.
