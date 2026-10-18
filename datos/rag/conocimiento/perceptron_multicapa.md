# Perceptrón multicapa

El perceptrón multicapa (MLP, por sus siglas en inglés) es una red neuronal formada por una capa de entrada, una o más capas ocultas y una capa de salida, en la que cada neurona de una capa está conectada con todas las de la siguiente. También se le llama red densa o red totalmente conectada, y la información fluye solo hacia delante, sin ciclos.

## Por qué supera al perceptrón simple

Gracias a las capas ocultas y a las funciones de activación no lineales, puede aprender fronteras de decisión curvas y complejas. Por ejemplo, resuelve la función XOR, imposible para un perceptrón de una capa: la capa oculta transforma los datos en una representación donde sí son separables con una línea.

## Entrenamiento

Se entrena con retropropagación y descenso del gradiente. Para que esto funcione, la activación debe ser derivable: por eso el escalón del perceptrón original se sustituyó por la sigmoide, la tangente hiperbólica y, más tarde, ReLU y GELU.

## Usos

Es el modelo de red neuronal de propósito general: clasificación y regresión con datos tabulares, la parte final de muchas redes de visión y, de forma destacada, un componente de cada bloque Transformer. En los Transformers, después de la capa de atención cada token pasa por un pequeño MLP (a menudo llamado feed-forward) que suele expandir la dimensión a cuatro veces su tamaño y volver a reducirla. En los grandes modelos de lenguaje, estas capas contienen la mayor parte de los parámetros y se cree que almacenan buena parte del conocimiento factual.

## Limitaciones

No aprovecha la estructura de los datos: trata una imagen como una lista plana de píxeles, sin saber que los píxeles cercanos están relacionados, y no maneja bien secuencias de longitud variable. Por eso para imágenes, texto y audio se usan arquitecturas especializadas como las redes convolucionales, recurrentes o los Transformers, que incorporan MLP como pieza interna.
