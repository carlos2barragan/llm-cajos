# Función de pérdida

La función de pérdida (loss) es una fórmula que mide cuánto se equivoca un modelo en sus predicciones. Devuelve un número: cuanto más bajo, mejor. Entrenar un modelo consiste en ajustar sus parámetros para que ese número sea lo más pequeño posible.

## Para qué sirve

La pérdida traduce el objetivo del problema a algo que un ordenador puede optimizar. El descenso del gradiente necesita que la pérdida sea derivable, para saber en qué dirección mover cada parámetro. A veces la métrica que realmente nos importa, como el porcentaje de aciertos, no es derivable, y se usa una pérdida sustituta que sí lo es.

## Pérdidas comunes en regresión

Error cuadrático medio (MSE): la media de los errores al cuadrado; castiga mucho los errores grandes. Error absoluto medio (MAE): la media de los errores en valor absoluto; es más robusto frente a valores atípicos. Pérdida de Huber: se comporta como el MSE con errores pequeños y como el MAE con errores grandes.

## Pérdidas comunes en clasificación

Entropía cruzada: la más usada; compara las probabilidades que da el modelo con la clase correcta y castiga mucho estar seguro y equivocado. Entropía cruzada binaria: para problemas de sí o no. Pérdida bisagra (hinge): la usan las máquinas de vectores de soporte.

## En los modelos de lenguaje

Los modelos de lenguaje se entrenan con entropía cruzada sobre el siguiente token: en cada posición del texto, el modelo da una probabilidad a cada token del vocabulario y la pérdida es menos el logaritmo de la probabilidad que dio al token correcto. Una medida relacionada es la perplejidad, que es la exponencial de esa pérdida y se interpreta como entre cuántos tokens duda el modelo de media. Un modelo que reparte la probabilidad por igual entre un vocabulario de 92 caracteres tendría una pérdida inicial de ln(92), unos 4,5.

## Pérdida de entrenamiento y de validación

Se vigilan las dos: la de entrenamiento indica si el modelo está aprendiendo; la de validación, calculada con datos que no ve al entrenar, indica si generaliza. Si la primera baja y la segunda sube, hay sobreajuste.
