# Regresión lineal

La regresión lineal es uno de los modelos más simples y antiguos de la estadística y el aprendizaje automático. Sirve para predecir un número a partir de una o varias variables, suponiendo que la relación entre ellas es aproximadamente una línea recta (o un plano, si hay varias variables).

## El modelo

Con una variable, la predicción es y = w · x + b, donde w es la pendiente y b el punto de corte con el eje. Con varias variables, y = w1·x1 + w2·x2 + ... + b. Por ejemplo, el precio de una vivienda podría estimarse a partir de sus metros cuadrados, su número de habitaciones y su antigüedad, y cada peso indica cuánto influye cada variable.

## Cómo se ajusta

El método clásico es el de mínimos cuadrados: se eligen los pesos que hacen mínima la suma de los errores al cuadrado entre las predicciones y los valores reales. Tiene una solución exacta con álgebra lineal (las ecuaciones normales), aunque con muchísimos datos se suele usar descenso del gradiente. El método se remonta a Legendre y Gauss a principios del siglo XIX.

## Evaluación

Se usan el error cuadrático medio y el coeficiente de determinación R², que indica qué proporción de la variación de los datos explica el modelo: 1 es un ajuste perfecto y 0 equivale a predecir siempre la media.

## Supuestos y limitaciones

Supone una relación lineal, errores independientes y con varianza parecida, y poca correlación entre las variables de entrada. Es sensible a valores atípicos. Para capturar curvas se pueden añadir variables transformadas, como x², lo que se llama regresión polinómica. Para evitar el sobreajuste con muchas variables se usan versiones regularizadas: Ridge (penalización L2), Lasso (L1, que puede anular variables) y Elastic Net.

## Relación con las redes neuronales

Una neurona artificial sin función de activación es exactamente una regresión lineal. Las redes neuronales pueden verse como muchas regresiones lineales apiladas con funciones no lineales entre ellas.
