# Aprendizaje automático

El aprendizaje automático (machine learning) es la rama de la inteligencia artificial en la que los ordenadores aprenden a hacer una tarea a partir de datos, en lugar de seguir reglas escritas a mano. Arthur Samuel lo describió en 1959 como dar a los ordenadores la capacidad de aprender sin ser programados explícitamente.

## Idea básica

Se elige un modelo con parámetros ajustables (por ejemplo, los pesos de una red neuronal), se le muestran muchos ejemplos y se ajustan los parámetros para que sus predicciones se equivoquen lo menos posible según una función de pérdida. Ese ajuste se llama entrenamiento y suele hacerse con métodos de optimización como el descenso del gradiente. Después, el modelo se usa con datos nuevos (inferencia).

## Tipos de aprendizaje

En el aprendizaje supervisado cada ejemplo viene con la respuesta correcta (una foto con su etiqueta "gato"). En el no supervisado no hay respuestas y el modelo busca estructura por su cuenta, como grupos de clientes parecidos. En el aprendizaje por refuerzo un agente aprende probando acciones y recibiendo recompensas. El aprendizaje autosupervisado, clave en los modelos de lenguaje, fabrica las respuestas a partir de los propios datos: por ejemplo, ocultar la palabra siguiente de un texto y pedir al modelo que la adivine.

## Flujo de trabajo típico

Recoger y limpiar datos; dividirlos en entrenamiento, validación y prueba; elegir un modelo; entrenarlo; ajustar hiperparámetros con el conjunto de validación; medir el resultado final en el conjunto de prueba, que el modelo nunca ha visto; y vigilarlo una vez en uso, porque los datos del mundo cambian con el tiempo.

## Algoritmos comunes

Regresión lineal y logística, árboles de decisión, bosques aleatorios, máquinas de vectores de soporte, k-vecinos más cercanos, k-medias y redes neuronales. El aprendizaje profundo, con redes de muchas capas, es el subcampo que ha impulsado la mayoría de avances recientes.

## Problemas clásicos

El sobreajuste (memorizar en vez de generalizar), el subajuste (modelo demasiado simple), los datos insuficientes o sesgados y la fuga de datos, que ocurre cuando información del conjunto de prueba se cuela en el entrenamiento y hace que los resultados parezcan mejores de lo que son.
