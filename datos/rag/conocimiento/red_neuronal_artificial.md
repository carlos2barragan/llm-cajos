# Red neuronal artificial

Una red neuronal artificial es un modelo de aprendizaje automático formado por muchas unidades simples, llamadas neuronas, conectadas entre sí y organizadas en capas. Se inspira de forma muy libre en el cerebro, pero en la práctica es una función matemática con muchos parámetros que se ajustan a partir de datos.

## La neurona artificial

Cada neurona recibe varios números de entrada, multiplica cada uno por un peso, los suma junto con un sesgo y aplica una función de activación no lineal, como ReLU. Los pesos indican cuánta importancia da la neurona a cada entrada. Aprender consiste en ajustar esos pesos.

## Capas

La capa de entrada recibe los datos (por ejemplo, los píxeles de una imagen o los vectores de unas palabras). Las capas ocultas transforman la información paso a paso. La capa de salida produce el resultado: una clase, un número o una distribución de probabilidad sobre el siguiente token. Una red con muchas capas ocultas se llama red profunda.

## Cómo aprende

Se le muestran ejemplos, se mide el error con una función de pérdida, se calcula con retropropagación cómo influye cada peso en el error y se ajustan los pesos con descenso del gradiente. Este ciclo se repite miles o millones de veces.

## Por qué son tan potentes

El teorema de aproximación universal dice que una red con al menos una capa oculta suficientemente ancha puede aproximar cualquier función continua. En la práctica, las redes profundas aprenden representaciones jerárquicas: rasgos simples en las primeras capas y conceptos cada vez más abstractos en las siguientes.

## Tipos principales

Perceptrón multicapa o red densa, para datos generales. Redes convolucionales, para imágenes. Redes recurrentes y LSTM, para secuencias. Transformers, basados en atención, que hoy dominan el lenguaje y muchas otras áreas. Autocodificadores, redes generativas adversativas y modelos de difusión, para generar o comprimir datos.

## Tamaño

El tamaño de una red se mide por su número de parámetros. Un modelo de juguete puede tener unos miles; un GPT pequeño entrenado en casa, decenas de millones; y los grandes modelos de lenguaje, desde mil millones hasta billones de parámetros.
