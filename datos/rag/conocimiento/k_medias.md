# K-medias

K-medias (k-means) es el algoritmo de agrupamiento más conocido del aprendizaje no supervisado. Divide un conjunto de datos en k grupos, de forma que cada punto pertenezca al grupo cuyo centro (centroide) esté más cerca.

## Cómo funciona

1. Se eligen k centros iniciales, por ejemplo k puntos al azar de los datos.
2. Asignación: cada punto se asigna al centro más cercano.
3. Actualización: cada centro se mueve a la media de los puntos que se le asignaron.
4. Se repiten los pasos 2 y 3 hasta que las asignaciones dejan de cambiar.

El algoritmo minimiza la suma de las distancias al cuadrado entre cada punto y su centro, llamada inercia. Siempre converge, pero no necesariamente a la mejor solución posible.

## Elegir k

Hay que decidir el número de grupos de antemano. Métodos habituales son el método del codo, que dibuja la inercia frente a k y busca el punto donde deja de bajar mucho, y el coeficiente de silueta, que mide lo bien separados que están los grupos.

## Inicialización

Como el resultado depende de los centros iniciales, se suele ejecutar varias veces y quedarse con la mejor solución. La inicialización k-means++ elige centros iniciales alejados entre sí y mejora mucho los resultados; es la opción por defecto en bibliotecas como scikit-learn.

## Limitaciones

Supone grupos aproximadamente redondos y de tamaño parecido; no funciona bien con formas alargadas o de densidad muy diferente, donde son mejores DBSCAN o los modelos de mezcla gaussiana. Es sensible a valores atípicos y a la escala de las variables, por lo que conviene normalizarlas.

## Usos

Segmentar clientes, comprimir imágenes reduciendo su paleta de colores, agrupar documentos parecidos y construir vocabularios visuales. Los cuantizadores vectoriales que usan algunos modelos generativos y algunas bases de datos vectoriales también se basan en ideas de k-medias.
