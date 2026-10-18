# Retropropagación

La retropropagación (backpropagation) es el algoritmo que calcula de forma eficiente cuánto contribuye cada peso de una red neuronal al error final. Con esa información, el descenso del gradiente sabe hacia dónde mover cada peso para reducir el error.

## Cómo funciona

El entrenamiento de una red alterna dos pasadas. En la pasada hacia delante, la entrada atraviesa las capas, se obtiene una predicción y se calcula la pérdida comparándola con la respuesta correcta. En la pasada hacia atrás, se aplica la regla de la cadena del cálculo diferencial desde la última capa hasta la primera: el error se reparte capa a capa y se obtiene el gradiente de la pérdida respecto a cada peso. Después el optimizador actualiza los pesos.

## La regla de la cadena

Si la pérdida depende de la salida de una capa, y esa salida depende de los pesos de la capa, la derivada de la pérdida respecto a esos pesos es el producto de las derivadas intermedias. La retropropagación reutiliza los resultados calculados para las capas posteriores, de modo que obtener todos los gradientes cuesta aproximadamente lo mismo que dos o tres pasadas hacia delante, en lugar de una por cada peso.

## Historia

Las ideas matemáticas, conocidas como diferenciación automática en modo inverso, aparecieron en los años 60 y 70; Seppo Linnainmaa la describió en 1970 y Paul Werbos propuso aplicarla a redes neuronales en 1974. Se hizo famosa en 1986 con el artículo de David Rumelhart, Geoffrey Hinton y Ronald Williams, que mostró que permitía a redes de varias capas aprender representaciones internas útiles.

## En la práctica

Hoy nadie la programa a mano: bibliotecas como PyTorch, TensorFlow y JAX registran las operaciones de la pasada hacia delante y calculan los gradientes automáticamente. En PyTorch basta con llamar a loss.backward().

## Problemas asociados

En redes muy profundas o recurrentes, los gradientes pueden hacerse diminutos al multiplicarse capa a capa (desvanecimiento del gradiente) o enormes (explosión del gradiente). Las funciones de activación ReLU, las conexiones residuales, la normalización y el recorte de gradientes ayudan a evitarlo.
