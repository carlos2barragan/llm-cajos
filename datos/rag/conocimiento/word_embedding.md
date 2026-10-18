# Word embedding (incrustación de palabras)

Un word embedding, o incrustación de palabras, es una representación de cada palabra como un vector de números, de forma que palabras con significados parecidos tengan vectores parecidos. Es la manera en que las redes neuronales "entienden" las palabras.

## Por qué hacen falta

Un ordenador no puede operar directamente con palabras. La forma más ingenua de representarlas es la codificación one-hot: un vector tan largo como el vocabulario con un 1 en la posición de la palabra y ceros en el resto. Pero así todas las palabras están igual de lejos entre sí: "perro" no se parece más a "gato" que a "avión". Los embeddings son vectores densos de unos cientos de dimensiones que sí capturan similitudes.

## La hipótesis distribucional

Se basan en la idea de que una palabra se conoce por las compañías que frecuenta: las palabras que aparecen en contextos parecidos suelen tener significados parecidos. Si "café" y "té" aparecen junto a "taza", "beber" y "caliente", sus vectores acabarán cerca.

## word2vec y sucesores

word2vec, presentado por Tomas Mikolov y otros en Google en 2013, aprendía los vectores prediciendo las palabras vecinas de cada palabra (skip-gram) o la palabra central a partir de sus vecinas (CBOW). Se hizo famoso por las analogías aritméticas: el vector de "rey" menos "hombre" más "mujer" queda cerca del de "reina". Después llegaron GloVe (Stanford, 2014) y fastText (Facebook, 2016), que usa trozos de palabra y maneja mejor palabras raras.

## Embeddings contextuales

En word2vec cada palabra tiene un único vector, así que "banco" (de sentarse) y "banco" (de dinero) se representan igual. Los modelos como ELMo, BERT y GPT producen embeddings contextuales: el vector de cada palabra depende de la frase en la que aparece. En un Transformer, la primera capa es una tabla de embeddings de tokens, y las siguientes capas los van ajustando al contexto.

## Embeddings de frases y búsqueda semántica

También se pueden obtener vectores para frases o párrafos enteros. Comparándolos con la similitud coseno se pueden buscar textos por significado y no por palabras exactas. Es la base de la búsqueda semántica y de los sistemas de generación aumentada por recuperación (RAG), que usan modelos como multilingual-e5-small para convertir preguntas y documentos en vectores de 384 dimensiones.
