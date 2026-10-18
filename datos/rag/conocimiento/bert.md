# BERT

BERT (Bidirectional Encoder Representations from Transformers) es un modelo de lenguaje presentado por Google en 2018, en un trabajo de Jacob Devlin y colaboradores. Revolucionó el procesamiento del lenguaje natural al mostrar que un único modelo preentrenado podía ajustarse para batir el estado del arte en muchas tareas de comprensión de texto.

## Arquitectura

Usa solo la parte codificadora del Transformer. A diferencia de GPT, que lee de izquierda a derecha, BERT es bidireccional: cada palabra atiende a todas las demás de la frase, tanto anteriores como posteriores. Se publicaron dos tamaños: BERT-base, con unos 110 millones de parámetros, y BERT-large, con unos 340 millones.

## Preentrenamiento

Se entrenó con la Wikipedia en inglés y una colección de libros mediante dos tareas. Modelo de lenguaje enmascarado: se oculta al azar alrededor del 15 % de los tokens y el modelo debe adivinarlos usando el contexto de ambos lados. Predicción de la siguiente oración: dadas dos frases, decidir si la segunda sigue realmente a la primera; trabajos posteriores mostraron que esta tarea aportaba poco.

## Uso

Tras el preentrenamiento, se añade una capa pequeña y se ajusta el modelo con pocos datos para tareas como clasificación de textos, análisis de sentimiento, reconocimiento de entidades o respuesta a preguntas extrayendo el fragmento correcto. En 2019 Google empezó a usar BERT en su buscador para entender mejor las consultas.

## Descendientes

RoBERTa (Meta) lo entrenó más tiempo y con más datos; DistilBERT y ALBERT lo hicieron más ligero; mBERT y XLM-R son versiones multilingües; y existen modelos para el español, como BETO. Los modelos de embeddings que se usan hoy en búsqueda semántica y en sistemas RAG, como la familia E5, suelen ser codificadores derivados de esta idea.

## BERT frente a GPT

BERT es mejor para comprender y representar textos; GPT, para generarlos. Con el crecimiento de los modelos generativos, estos han asumido muchas tareas de BERT, pero los codificadores tipo BERT siguen siendo muy usados por ser pequeños, rápidos y baratos.
