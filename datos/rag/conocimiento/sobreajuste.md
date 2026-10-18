# Sobreajuste

El sobreajuste (overfitting) ocurre cuando un modelo aprende demasiado bien los datos de entrenamiento, incluido su ruido y sus casualidades, y por eso funciona mal con datos nuevos. Es como un estudiante que memoriza las respuestas de los exámenes de años anteriores sin entender la materia: saca un diez en esos exámenes y suspende uno nuevo.

## Cómo se detecta

Se compara el error en los datos de entrenamiento con el error en un conjunto de validación que el modelo no ve al entrenar. Si el error de entrenamiento sigue bajando mientras el de validación se estanca o empieza a subir, el modelo se está sobreajustando. Por eso se dibujan curvas de pérdida con las dos líneas: entreno y validación.

## Causas

Un modelo con demasiados parámetros para los datos disponibles, pocos datos de entrenamiento, entrenar durante demasiadas épocas o datos con mucho ruido.

## Cómo se evita

Conseguir más datos o aumentarlos artificialmente (girar, recortar o cambiar el color de las imágenes, por ejemplo); usar un modelo más simple; aplicar regularización, que penaliza los pesos grandes (L1, L2 o decaimiento de pesos); usar dropout, que apaga neuronas al azar durante el entrenamiento; detener el entrenamiento cuando el error de validación deja de mejorar (parada temprana) y quedarse con el mejor punto; y usar validación cruzada para estimar mejor el rendimiento.

## Subajuste

El problema contrario es el subajuste (underfitting): el modelo es demasiado simple o se ha entrenado poco, y se equivoca tanto en los datos de entrenamiento como en los nuevos. El objetivo es encontrar el equilibrio, lo que se conoce como el compromiso entre sesgo y varianza: un modelo con mucho sesgo es demasiado rígido; uno con mucha varianza es demasiado sensible a los datos concretos con los que se entrenó.

## En los modelos de lenguaje

Al afinar un modelo de lenguaje con pocos ejemplos, el sobreajuste se nota en que repite frases literales de los datos, inventa detalles con el mismo estilo o pierde habilidades generales. Bajar la tasa de aprendizaje, entrenar menos épocas y mezclar ejemplos variados ayuda a evitarlo.
