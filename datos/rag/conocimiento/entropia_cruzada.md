# Entropía cruzada

La entropía cruzada es una medida de la teoría de la información que compara dos distribuciones de probabilidad. En aprendizaje automático se usa como función de pérdida en problemas de clasificación y en el entrenamiento de modelos de lenguaje.

## Intuición

Supón que un modelo debe adivinar la siguiente letra de un texto y la respuesta correcta es "u". Si el modelo le daba un 90 % de probabilidad a la "u", se equivocó poco; si le daba un 1 %, se equivocó mucho. La entropía cruzada mide exactamente eso: es menos el logaritmo de la probabilidad asignada a la respuesta correcta. Con un 90 % la pérdida es unos 0,1; con un 1 %, unos 4,6. Asignar probabilidad casi cero a la respuesta correcta se castiga muchísimo.

## Definición

Para una distribución verdadera p y una predicha q, la entropía cruzada es H(p, q) = −Σ p(x) · log q(x). En clasificación, la distribución verdadera pone toda la probabilidad en la clase correcta, así que la suma se reduce a −log q(clase correcta). Se promedia sobre todos los ejemplos del lote.

## Relación con otras ideas

La entropía H(p) mide la incertidumbre propia de una distribución, y la divergencia de Kullback-Leibler mide cuánto se aleja q de p. Se cumple que la entropía cruzada es igual a la entropía más la divergencia KL, así que minimizar la entropía cruzada equivale a acercar las predicciones del modelo a la distribución real. Minimizarla también equivale a maximizar la verosimilitud de los datos.

## Uso con softmax

Las redes de clasificación producen puntuaciones sin normalizar (logits) que se convierten en probabilidades con la función softmax. En la práctica, bibliotecas como PyTorch combinan softmax y entropía cruzada en una sola operación (F.cross_entropy) porque es más estable numéricamente.

## Perplejidad

En modelos de lenguaje se suele informar la perplejidad, que es e elevado a la entropía cruzada media. Una perplejidad de 10 significa que el modelo está, de media, tan indeciso como si eligiera entre 10 opciones igual de probables.
