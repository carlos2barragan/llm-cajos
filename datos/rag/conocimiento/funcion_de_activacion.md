# Función de activación

Una función de activación es la operación no lineal que aplica cada neurona artificial a la suma ponderada de sus entradas. Sin ella, una red neuronal de muchas capas sería equivalente a una sola capa lineal, porque la composición de funciones lineales sigue siendo lineal, y no podría aprender relaciones complejas.

## Funciones clásicas

Escalón: devuelve 1 si la entrada supera un umbral y 0 si no; la usaba el perceptrón original, pero no es derivable y no sirve para el descenso del gradiente. Sigmoide: comprime cualquier número al intervalo entre 0 y 1; se usó mucho, pero en valores extremos su derivada es casi cero y provoca el desvanecimiento del gradiente. Tangente hiperbólica (tanh): parecida a la sigmoide pero entre −1 y 1 y centrada en cero; fue habitual en redes recurrentes.

## Funciones modernas

ReLU (unidad lineal rectificada): devuelve la entrada si es positiva y 0 si es negativa. Es simple, rápida y evita el desvanecimiento del gradiente en la parte positiva; se convirtió en la opción por defecto hacia 2012. Leaky ReLU: deja pasar una pequeña pendiente para valores negativos y evita neuronas "muertas". GELU: una versión suave de ReLU que pondera la entrada por la probabilidad de que sea positiva; la usan GPT y BERT. SiLU o Swish: x multiplicado por su sigmoide; y SwiGLU, una variante con compuerta muy usada en los modelos de lenguaje actuales como Llama y Qwen.

## Funciones de salida

En la última capa la activación depende del problema: softmax para elegir entre varias clases, sigmoide para probabilidades de sí o no independientes, y ninguna (lineal) para predecir números en regresión.

## Cómo elegir

En capas ocultas, ReLU o GELU son elecciones seguras. La elección influye en la estabilidad del entrenamiento, en la velocidad y en cómo debe inicializarse la red.
