# Aprendizaje supervisado

El aprendizaje supervisado es el tipo de aprendizaje automático en el que el modelo aprende a partir de ejemplos etiquetados: pares de entrada y salida correcta. El objetivo es aprender una función que, dada una entrada nueva, prediga bien su salida.

## Clasificación y regresión

Si la salida es una categoría, se habla de clasificación: decidir si un correo es basura o no, qué animal aparece en una foto o qué dígito está escrito a mano. Si la salida es un número, se habla de regresión: predecir el precio de una vivienda, la temperatura de mañana o la demanda de un producto.

## Cómo se entrena

Se define una función de pérdida que mide cuánto se equivoca el modelo en cada ejemplo (por ejemplo, la entropía cruzada en clasificación o el error cuadrático medio en regresión) y se ajustan los parámetros para minimizarla en el conjunto de entrenamiento. Para saber si el modelo generaliza se evalúa en datos separados que no se usaron para entrenar.

## Métricas

En clasificación se usan la exactitud (accuracy), la precisión, la sensibilidad o exhaustividad (recall), la puntuación F1 y la matriz de confusión. En regresión, el error absoluto medio, el error cuadrático medio y el coeficiente de determinación R². La métrica debe elegirse según el problema: en un test médico puede importar más no dejar escapar enfermos que evitar falsas alarmas.

## Ventajas y limitaciones

Es el enfoque más directo y fiable cuando hay buenos datos etiquetados. Su principal limitación es que etiquetar es caro y lento, a veces requiere expertos (como radiólogos), y las etiquetas pueden contener errores o sesgos. Por eso se combina con aprendizaje autosupervisado y por transferencia: primero se preentrena un modelo con muchos datos sin etiquetar y luego se ajusta con pocos ejemplos etiquetados.
