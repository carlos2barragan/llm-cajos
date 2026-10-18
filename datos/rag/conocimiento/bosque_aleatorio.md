# Bosque aleatorio (random forest)

Un bosque aleatorio es un método de aprendizaje automático que combina muchos árboles de decisión para obtener predicciones más precisas y estables que las de un solo árbol. Fue formalizado por Leo Breiman en 2001, a partir de trabajos previos de Tin Kam Ho.

## Cómo funciona

Cada árbol del bosque se entrena con una muestra aleatoria de los datos tomada con reemplazo (técnica llamada bagging o agregación bootstrap). Además, en cada nodo el árbol solo puede elegir la mejor pregunta entre un subconjunto aleatorio de las variables. Así los árboles son distintos entre sí. Para predecir, en clasificación cada árbol vota y gana la clase más votada; en regresión se promedian sus predicciones.

## Por qué funciona

Un árbol individual profundo se sobreajusta y cambia mucho con pequeñas variaciones en los datos. Pero si se promedian muchos árboles cuyos errores son poco parecidos entre sí, los errores tienden a cancelarse. La aleatoriedad en los datos y en las variables sirve precisamente para que los árboles no se equivoquen todos de la misma manera.

## Ventajas

Funciona bien sin apenas ajustar hiperparámetros, maneja muchas variables, es robusto frente a valores atípicos y al ruido, y ofrece una estimación del error gratis con los ejemplos que no entraron en la muestra de cada árbol (error fuera de bolsa). También permite medir la importancia de cada variable.

## Desventajas

Es menos interpretable que un solo árbol, ocupa más memoria y es más lento al predecir cuando hay cientos de árboles. En muchos problemas con datos tabulares, el potenciado del gradiente (XGBoost, LightGBM) consigue algo más de precisión, aunque requiere ajustar más cuidadosamente.

## Hiperparámetros principales

El número de árboles, la profundidad máxima, el número de variables consideradas en cada división y el número mínimo de ejemplos por hoja.
