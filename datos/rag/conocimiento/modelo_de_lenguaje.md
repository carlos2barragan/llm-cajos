# Modelo de lenguaje

Un modelo de lenguaje es un modelo que asigna probabilidades a secuencias de palabras o, de forma equivalente, que predice qué palabra (o token) es probable que venga a continuación dado un texto previo. Es la base de los teclados predictivos, el reconocimiento de voz, la traducción automática y los asistentes conversacionales.

## Modelos de n-gramas

Los primeros modelos de lenguaje eran estadísticos: contaban con qué frecuencia aparece cada palabra después de las n−1 anteriores en un gran corpus. Un modelo de bigramas solo mira la palabra (o letra) anterior; uno de trigramas, las dos anteriores. Son rápidos y simples, pero no pueden capturar dependencias largas y sufren con combinaciones que nunca aparecieron en los datos, que hay que tratar con técnicas de suavizado. Claude Shannon ya experimentó con este tipo de modelos para generar texto en 1948.

## Modelos neuronales

En 2003 Yoshua Bengio y colaboradores propusieron un modelo de lenguaje con red neuronal que aprendía a la vez representaciones vectoriales de las palabras (embeddings). Después llegaron los modelos con redes recurrentes y LSTM, capaces de tener en cuenta contextos más largos, y desde 2018 los basados en Transformers, como GPT y BERT.

## Tipos

Los modelos autorregresivos o causales, como GPT, predicen el siguiente token a partir de los anteriores y sirven para generar texto. Los modelos enmascarados, como BERT, predicen palabras ocultas en medio de una frase usando el contexto de ambos lados y sirven sobre todo para comprender y clasificar texto.

## Evaluación

La medida clásica es la perplejidad: cuanto más baja, mejor predice el modelo un texto que no ha visto. Para los modelos grandes se usan además pruebas de tareas concretas, como responder preguntas, resolver problemas de matemáticas o escribir código.

## De letras a tokens

Un modelo puede trabajar con caracteres, con palabras o con subpalabras. Los modelos de caracteres tienen un vocabulario pequeño pero necesitan secuencias muy largas; los de palabras no pueden manejar palabras nuevas. Los modelos actuales usan subpalabras obtenidas con algoritmos como BPE, un término medio que permite representar cualquier texto con un vocabulario de decenas de miles de tokens.
