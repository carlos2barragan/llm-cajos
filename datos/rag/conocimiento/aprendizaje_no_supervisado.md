# Aprendizaje no supervisado

El aprendizaje no supervisado es el tipo de aprendizaje automático que trabaja con datos sin etiquetas. Nadie le dice al modelo cuál es la respuesta correcta: debe descubrir por sí mismo patrones, grupos o estructuras en los datos.

## Agrupamiento (clustering)

Consiste en reunir los datos en grupos de elementos parecidos. El algoritmo más conocido es k-medias, que divide los datos en k grupos alrededor de centros. Otros son el agrupamiento jerárquico, que construye un árbol de grupos, y DBSCAN, que encuentra grupos de forma arbitraria según la densidad de puntos. Se usa para segmentar clientes, organizar documentos o agrupar genes con comportamiento similar.

## Reducción de dimensionalidad

Muchos datos tienen cientos o miles de variables. Las técnicas de reducción de dimensionalidad los resumen en pocas dimensiones conservando la información importante. El análisis de componentes principales (PCA) busca las direcciones de mayor variación; t-SNE y UMAP son populares para visualizar datos complejos en dos o tres dimensiones. Los autocodificadores hacen algo parecido con redes neuronales.

## Detección de anomalías

Aprendiendo cómo son los datos normales se pueden detectar los raros: transacciones fraudulentas, fallos en máquinas o intrusiones en una red informática.

## Relación con el aprendizaje autosupervisado

Los grandes modelos de lenguaje se entrenan con textos sin etiquetar, por lo que a veces se les describe como no supervisados. Más precisamente usan aprendizaje autosupervisado: crean sus propias etiquetas a partir de los datos, como predecir la siguiente palabra. Esta idea permitió aprovechar cantidades gigantescas de texto e imágenes de internet.

## Dificultades

Evaluar los resultados es más difícil que en el aprendizaje supervisado, porque no hay una respuesta correcta con la que comparar, y a menudo hay que decidir de antemano parámetros como el número de grupos.
