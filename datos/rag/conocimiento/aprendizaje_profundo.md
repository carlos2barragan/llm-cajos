# Aprendizaje profundo

El aprendizaje profundo (deep learning) es la parte del aprendizaje automático que usa redes neuronales con muchas capas. Cada capa transforma la información de la anterior, de modo que la red aprende representaciones cada vez más abstractas: en una imagen, las primeras capas detectan bordes, las siguientes formas y las últimas objetos completos.

## Por qué funciona ahora

Las redes neuronales existen desde los años 50, pero el aprendizaje profundo despegó hacia 2012 por tres factores: grandes conjuntos de datos (como ImageNet e internet en general), GPU capaces de hacer millones de operaciones en paralelo, y mejoras en los algoritmos (la función de activación ReLU, el dropout, mejores inicializaciones, la normalización por lotes, las conexiones residuales y optimizadores como Adam).

## Arquitecturas principales

Las redes convolucionales (CNN) dominaron la visión por ordenador. Las redes recurrentes (RNN y LSTM) se usaron para secuencias como texto y voz. Los Transformers, presentados en 2017, se basan en el mecanismo de atención y hoy son la arquitectura dominante en lenguaje, y cada vez más en imágenes, audio y vídeo. Para generar contenido se usan redes generativas adversativas, autocodificadores variacionales y modelos de difusión.

## Leyes de escala

Desde 2020 se ha observado que el rendimiento de los modelos mejora de forma predecible al aumentar a la vez el número de parámetros, la cantidad de datos y el cálculo usado para entrenar. Esta observación impulsó la carrera por entrenar modelos cada vez más grandes.

## Limitaciones

Necesita muchos datos y energía, sus decisiones son difíciles de interpretar (efecto caja negra), puede fallar de forma inesperada con datos distintos a los de entrenamiento y es vulnerable a ejemplos adversarios, pequeñas modificaciones imperceptibles que confunden al modelo.

## Reconocimiento

En 2018 Geoffrey Hinton, Yann LeCun y Yoshua Bengio recibieron el premio Turing por sus contribuciones al aprendizaje profundo, y en 2024 Hinton compartió el Nobel de Física con John Hopfield por descubrimientos fundamentales sobre redes neuronales artificiales.
