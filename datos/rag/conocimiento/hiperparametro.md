# Hiperparámetro (aprendizaje automático)

Un hiperparámetro es un ajuste que se fija antes de entrenar un modelo y que controla cómo aprende, a diferencia de los parámetros (como los pesos de una red neuronal), que el modelo aprende por sí mismo durante el entrenamiento.

## Ejemplos

En redes neuronales: la tasa de aprendizaje (cuánto se mueven los pesos en cada paso), el tamaño de lote (cuántos ejemplos se procesan a la vez), el número de épocas o pasos de entrenamiento, el número de capas y neuronas, la probabilidad de dropout, el decaimiento de pesos y el programa de la tasa de aprendizaje (por ejemplo, calentamiento seguido de decaimiento en coseno). En otros algoritmos: la profundidad máxima de un árbol de decisión, el número de árboles de un bosque aleatorio, el número de grupos k en k-medias o el parámetro C de una máquina de vectores de soporte. En el ajuste fino con LoRA, el rango r y el factor alfa.

## Cómo se eligen

Búsqueda en rejilla: se prueban todas las combinaciones de una lista de valores. Búsqueda aleatoria: se prueban combinaciones al azar; suele ser más eficiente que la rejilla. Optimización bayesiana: se construye un modelo de qué combinaciones prometen más y se prueba primero lo más prometedor. También se usan reglas prácticas y valores que funcionaron en trabajos parecidos.

## Validación

Los hiperparámetros se eligen mirando el rendimiento en un conjunto de validación, nunca en el de prueba. Si se ajustaran mirando el conjunto de prueba, el resultado final sería demasiado optimista, porque se habría "aprendido" ese conjunto indirectamente.

## El más importante

En el entrenamiento de redes neuronales, la tasa de aprendizaje suele ser el hiperparámetro que más influye: si es demasiado alta, el entrenamiento se vuelve inestable y la pérdida puede dispararse; si es demasiado baja, el modelo aprende muy despacio o se queda estancado.
