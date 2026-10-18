# Árbol de decisión

Un árbol de decisión es un modelo de aprendizaje automático que toma decisiones haciendo una serie de preguntas sencillas sobre los datos, como en el juego de adivinar un personaje. Sirve tanto para clasificación como para regresión.

## Estructura

Cada nodo interno hace una pregunta sobre una variable ("¿la edad es mayor de 30?", "¿el correo contiene la palabra gratis?"); cada rama corresponde a una respuesta; y cada hoja da la predicción final: una clase o un número. Para clasificar un ejemplo se empieza en la raíz y se siguen las ramas hasta llegar a una hoja.

## Cómo se construye

Se construye de arriba abajo: en cada nodo se elige la pregunta que mejor separa los datos, es decir, la que deja grupos más homogéneos. Para medir la homogeneidad se usan la impureza de Gini o la ganancia de información, basada en la entropía; en regresión, la reducción de la varianza. Algoritmos conocidos son ID3 y C4.5, de Ross Quinlan, y CART, de Breiman y otros.

## Ventajas

Son fáciles de entender y de explicar, porque se pueden dibujar como un diagrama de reglas. Aceptan variables numéricas y categóricas, apenas necesitan preparar los datos y capturan relaciones no lineales e interacciones entre variables.

## Desventajas

Un árbol que crece sin límite se sobreajusta: acaba con una hoja por cada ejemplo. Por eso se limita la profundidad o el número mínimo de ejemplos por hoja, o se poda el árbol después de construirlo. Además son inestables: pequeños cambios en los datos pueden producir un árbol muy distinto.

## Conjuntos de árboles

Combinar muchos árboles resuelve gran parte de estos problemas. Los bosques aleatorios promedian árboles entrenados con muestras y variables al azar. El potenciado del gradiente (gradient boosting), con bibliotecas como XGBoost, LightGBM y CatBoost, entrena árboles en secuencia, cada uno corrigiendo los errores de los anteriores; sigue siendo uno de los métodos más eficaces con datos tabulares.
