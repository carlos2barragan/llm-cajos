# ReLU (rectificador)

ReLU, siglas en inglés de unidad lineal rectificada, es la función de activación f(x) = max(0, x): deja pasar los valores positivos sin cambios y convierte los negativos en cero. Es una de las piezas que hicieron posible entrenar redes neuronales profundas.

## Por qué es tan útil

Su derivada es 1 para valores positivos y 0 para negativos. Eso significa que, en la parte activa, el gradiente atraviesa las capas sin encogerse, a diferencia de la sigmoide o la tangente hiperbólica, cuyas derivadas son pequeñas y se multiplican capa a capa hasta desvanecerse. Además es muy barata de calcular y produce activaciones dispersas: muchas neuronas valen exactamente cero, lo que puede hacer las representaciones más eficientes.

## Historia

Se había usado antes en distintos contextos, pero se popularizó hacia 2010-2011 con trabajos de Vinod Nair y Geoffrey Hinton y de Xavier Glorot, Antoine Bordes y Yoshua Bengio. En 2012 la red AlexNet la usó y mostró que entrenaba varias veces más rápido que con tanh.

## El problema de las neuronas muertas

Si una neurona recibe siempre entradas negativas, su salida y su gradiente son siempre cero y deja de aprender. Puede ocurrir, por ejemplo, con una tasa de aprendizaje demasiado alta. Para evitarlo se crearon variantes: Leaky ReLU, que usa una pendiente pequeña, como 0,01, para los negativos; PReLU, que aprende esa pendiente; ELU, con una curva suave para los negativos; y GELU y SiLU, versiones suaves muy usadas en Transformers.

## Inicialización

Con ReLU se recomienda la inicialización de He (Kaiming He y otros, 2015), que escala los pesos iniciales según el número de entradas de cada neurona para que la señal no crezca ni se apague al atravesar muchas capas.
