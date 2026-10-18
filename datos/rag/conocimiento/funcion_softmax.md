# Función softmax

La función softmax convierte una lista de números cualesquiera, llamados logits o puntuaciones, en una distribución de probabilidad: números entre 0 y 1 que suman 1. Es la última capa habitual de las redes neuronales que clasifican y de los modelos de lenguaje, que la usan para decidir la probabilidad de cada posible token siguiente.

## Fórmula

Para cada puntuación z_i, softmax calcula e^(z_i) dividido entre la suma de e^(z_j) para todas las puntuaciones. La exponencial hace que todos los valores sean positivos y exagera las diferencias: la puntuación más alta se lleva una parte grande de la probabilidad, pero las demás conservan algo. Por ejemplo, las puntuaciones 2, 1 y 0 se convierten aproximadamente en 0,67, 0,24 y 0,09.

## Temperatura

Al generar texto se suelen dividir los logits entre una temperatura antes de aplicar softmax. Con temperatura menor que 1 la distribución se vuelve más puntiaguda y el modelo elige casi siempre lo más probable: respuestas más predecibles. Con temperatura mayor que 1 la distribución se aplana y aparecen opciones más raras: más creatividad, pero también más errores. Con temperatura tendiendo a cero se obtiene el máximo puro (decodificación voraz).

## Muestreo top-k y top-p

Tras softmax, en vez de muestrear entre todos los tokens se suele limitar la elección: top-k se queda con los k más probables; top-p (o muestreo de núcleo) se queda con el grupo más pequeño de tokens cuya probabilidad acumulada supera p, por ejemplo 0,9.

## Softmax en la atención

Los Transformers también usan softmax dentro del mecanismo de atención: convierten las puntuaciones de afinidad entre tokens en pesos que suman 1, de modo que cada token reparte su atención entre los demás.

## Detalles prácticos

Para evitar desbordamientos numéricos, se resta el valor máximo a todas las puntuaciones antes de calcular las exponenciales, lo que no cambia el resultado. Para dos clases, softmax equivale a la función sigmoide.
