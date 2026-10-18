# Perceptrón

El perceptrón es el modelo de red neuronal más simple: una sola neurona artificial que separa los datos en dos clases. Lo presentó el psicólogo Frank Rosenblatt en 1958, en el Laboratorio Aeronáutico de Cornell, y llegó a construirse como máquina física, el Mark I Perceptron, que aprendía a reconocer formas simples a partir de una cámara de 400 fotocélulas.

## Cómo funciona

Recibe varias entradas, las multiplica por sus pesos, suma un sesgo y aplica una función escalón: si el resultado es positivo, responde 1; si no, 0. Geométricamente, traza una línea recta (o un hiperplano) que divide el espacio en dos regiones.

## Regla de aprendizaje

Empieza con pesos aleatorios o nulos. Para cada ejemplo mal clasificado, ajusta los pesos sumando o restando la entrada multiplicada por una tasa de aprendizaje, empujando la frontera hacia el lado correcto. Rosenblatt demostró que, si los datos son linealmente separables, este proceso encuentra una solución en un número finito de pasos.

## Sus límites y el libro de Minsky y Papert

En 1969 Marvin Minsky y Seymour Papert publicaron "Perceptrons", donde analizaron con rigor lo que un perceptrón de una capa no puede hacer. El ejemplo más famoso es la función XOR (o exclusivo): sus puntos no se pueden separar con una sola línea recta. El libro contribuyó a que se abandonara durante años la investigación en redes neuronales, aunque ya se sabía que las redes de varias capas no tenían esa limitación; lo que faltaba era una forma práctica de entrenarlas.

## Legado

La solución llegó con el perceptrón multicapa y el algoritmo de retropropagación, popularizado en 1986. Cada neurona de una red moderna sigue siendo, en esencia, un perceptrón con una función de activación derivable en lugar del escalón.
