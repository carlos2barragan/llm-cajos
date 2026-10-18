# Validación cruzada

La validación cruzada es una técnica para estimar cómo de bien funcionará un modelo con datos nuevos, aprovechando al máximo un conjunto de datos limitado.

## Validación con un conjunto separado

La forma más simple de evaluar un modelo es reservar una parte de los datos, por ejemplo el 10 o el 20 %, entrenar con el resto y medir el error en la parte reservada. El problema es que el resultado depende mucho de qué ejemplos cayeron en cada parte, sobre todo si hay pocos datos.

## Validación cruzada de k iteraciones

Se dividen los datos en k partes iguales (por ejemplo, k = 5 o k = 10). Se entrena el modelo k veces: cada vez se usa una parte distinta para evaluar y las demás para entrenar. El rendimiento final es la media de las k evaluaciones, y su dispersión indica cuánto varía el resultado. Así todos los ejemplos se usan tanto para entrenar como para evaluar.

## Variantes

Estratificada: cada parte mantiene la misma proporción de clases que el conjunto completo; es importante cuando una clase es rara. Dejar uno fuera (leave-one-out): k es igual al número de ejemplos; es muy costosa pero útil con muy pocos datos. Series temporales: los datos no se pueden mezclar al azar, así que siempre se entrena con el pasado y se evalúa con el futuro. Validación cruzada anidada: un bucle interno elige los hiperparámetros y uno externo mide el rendimiento, para no obtener estimaciones demasiado optimistas.

## Cuándo se usa

Es habitual con modelos clásicos y conjuntos de datos pequeños o medianos. En el aprendizaje profundo con muchos datos se usa menos, porque entrenar k veces un modelo grande es muy caro; ahí suele bastar un único conjunto de validación grande.
