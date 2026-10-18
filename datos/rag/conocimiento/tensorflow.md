# TensorFlow

TensorFlow es una biblioteca de código abierto para aprendizaje automático desarrollada por el equipo Google Brain y publicada en noviembre de 2015. Durante varios años fue el framework de aprendizaje profundo más usado del mundo.

## Origen

Sucedió a DistBelief, un sistema interno de Google para entrenar redes neuronales a gran escala. Su nombre se refiere a los tensores (arreglos de varias dimensiones) que "fluyen" por un grafo de operaciones. Google lo usaba internamente en productos como el buscador, Gmail, Fotos y el traductor.

## TensorFlow 1 y 2

En la versión 1, el usuario definía primero un grafo computacional estático y luego lo ejecutaba en una sesión. Era eficiente y fácil de desplegar, pero difícil de depurar y poco intuitivo. TensorFlow 2, publicado en 2019, adoptó la ejecución inmediata por defecto, como PyTorch, y convirtió Keras, una interfaz de alto nivel creada por François Chollet, en su forma principal de definir modelos.

## Ecosistema

TensorFlow Lite (hoy LiteRT) para móviles y dispositivos pequeños; TensorFlow.js para ejecutar modelos en el navegador; TensorFlow Serving y TFX para producción; TensorBoard para visualizar el entrenamiento; y soporte nativo para las TPU de Google.

## Situación actual

Desde aproximadamente 2019-2020 PyTorch lo ha superado en la investigación y en la mayoría de los nuevos proyectos, incluidos casi todos los grandes modelos de lenguaje. Dentro de Google, una parte creciente de la investigación se hace con JAX, otra biblioteca de la compañía. TensorFlow sigue usándose mucho en sistemas en producción, en dispositivos móviles y en la industria. Keras 3, lanzado en 2023, puede funcionar sobre TensorFlow, PyTorch o JAX.
