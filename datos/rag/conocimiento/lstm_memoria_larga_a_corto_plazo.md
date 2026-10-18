# Memoria larga a corto plazo (LSTM)

La LSTM (Long Short-Term Memory, memoria larga a corto plazo) es un tipo de red neuronal recurrente diseñada para recordar información durante muchos pasos de una secuencia. La propusieron Sepp Hochreiter y Jürgen Schmidhuber en 1997 para resolver el problema del desvanecimiento del gradiente de las redes recurrentes simples.

## La celda de memoria

Además del estado oculto, cada unidad LSTM mantiene una celda de memoria, una especie de cinta transportadora por la que la información puede fluir de un paso a otro con pocos cambios. Como la celda se actualiza sumando en lugar de multiplicando repetidamente, los gradientes pueden recorrer muchos pasos sin desvanecerse.

## Las compuertas

Tres compuertas, cada una una pequeña red con activación sigmoide que produce valores entre 0 y 1, controlan la celda. La compuerta de olvido decide qué parte de la memoria anterior se borra. La compuerta de entrada decide qué información nueva se escribe. La compuerta de salida decide qué parte de la memoria se usa para producir el estado oculto en ese paso. La compuerta de olvido se añadió en 2000, en un trabajo de Felix Gers y colaboradores.

## Variantes

La GRU (Gated Recurrent Unit, 2014) es una versión simplificada con dos compuertas y sin celda separada; tiene menos parámetros y a menudo funciona igual de bien. Las LSTM bidireccionales leen la secuencia en ambos sentidos y las apiladas usan varias capas.

## Usos

Durante la década de 2010 fueron la arquitectura estándar para secuencias: reconocimiento de voz en teléfonos móviles, el sistema de traducción neuronal de Google en 2016, teclados predictivos, generación de texto y música y predicción de series temporales. Hoy los Transformers las han sustituido en la mayoría de tareas de lenguaje, aunque siguen siendo útiles en dispositivos con pocos recursos y en series temporales. En 2024 Hochreiter presentó xLSTM, una versión modernizada.
