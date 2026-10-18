# Ajuste fino y LoRA

El ajuste fino (fine-tuning) consiste en tomar un modelo ya entrenado y seguir entrenándolo con un conjunto de datos más pequeño y específico para adaptarlo a una tarea, un estilo o una personalidad. LoRA es la técnica más popular para hacerlo de forma barata.

## Ajuste fino completo

En el ajuste fino completo se actualizan todos los parámetros del modelo. Da buenos resultados, pero con modelos de miles de millones de parámetros requiere mucha memoria de GPU, porque además de los pesos hay que guardar sus gradientes y el estado del optimizador, y cada versión ajustada ocupa tanto como el modelo original.

## LoRA

LoRA (Low-Rank Adaptation, adaptación de bajo rango) fue presentada en 2021 por Edward Hu y colaboradores de Microsoft. Congela todos los pesos originales y, junto a algunas capas (normalmente las proyecciones de la atención y de la red feed-forward), añade dos matrices pequeñas, A y B, cuyo producto tiene la misma forma que la matriz original. La salida de la capa pasa a ser W·x + (B·A)·x, donde W está congelada y solo se entrenan A y B. Como el rango r es pequeño, por ejemplo 8 o 16, el número de parámetros entrenables suele ser de alrededor del 1 % del total.

## Hiperparámetros de LoRA

El rango r controla el tamaño de las matrices y la capacidad de adaptación. El factor alfa escala la contribución de LoRA (se suele usar alfa igual al doble de r). También se eligen las capas a las que se aplica, el dropout de LoRA y, como en cualquier entrenamiento, la tasa de aprendizaje y el número de épocas.

## Ventajas

Necesita mucha menos memoria, lo que permite ajustar modelos de miles de millones de parámetros en una GPU doméstica; el adaptador resultante ocupa unos pocos megabytes en lugar de varios gigabytes; y se pueden tener muchos adaptadores para un mismo modelo base. Tras el entrenamiento, las matrices de LoRA pueden fusionarse con los pesos originales, de modo que la inferencia es igual de rápida que con el modelo original. QLoRA (2023) combina LoRA con un modelo base cuantizado a 4 bits para ahorrar todavía más memoria.

## Buenas prácticas

Calcular la pérdida solo sobre las respuestas, no sobre las preguntas; usar datos variados y de calidad; evitar demasiadas épocas o tasas de aprendizaje altas, que provocan sobreajuste; y mezclar ejemplos de tareas generales (repaso o replay) para que el modelo no olvide lo que ya sabía hacer.
