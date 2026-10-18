# Generación aumentada por recuperación (RAG)

La generación aumentada por recuperación (RAG, por sus siglas en inglés) es una técnica que combina un buscador de documentos con un modelo de lenguaje. Antes de responder, el sistema busca los fragmentos más relevantes en una colección de documentos y se los pasa al modelo junto con la pregunta, para que responda "con el libro abierto". El término se popularizó con un artículo de Patrick Lewis y colaboradores de Meta en 2020.

## Para qué sirve

Reduce las alucinaciones, porque el modelo se apoya en textos concretos; permite usar información privada o reciente que el modelo no vio al entrenarse, sin necesidad de reentrenarlo; y permite citar las fuentes de cada respuesta para que el usuario pueda comprobarlas.

## Cómo funciona

Indexación, que se hace una vez: se dividen los documentos en fragmentos de unos cientos de palabras, se convierte cada fragmento en un vector con un modelo de embeddings y se guardan los vectores en un índice o base de datos vectorial. Recuperación, en cada pregunta: se convierte la pregunta en un vector con el mismo modelo y se buscan los fragmentos con vectores más parecidos, normalmente con la similitud coseno. Generación: se construye un prompt con los fragmentos encontrados, instrucciones del tipo "responde usando esta información y, si no está, dilo" y la pregunta, y el modelo genera la respuesta.

## Decisiones importantes

El tamaño de los fragmentos (muy pequeños pierden contexto; muy grandes diluyen la relevancia); el modelo de embeddings, que debe funcionar bien en el idioma de los documentos; cuántos fragmentos recuperar; y un umbral de similitud, para no meter contexto irrelevante cuando la pregunta no tiene nada que ver con los documentos, como un saludo.

## Mejoras habituales

Búsqueda híbrida, que combina vectores con búsqueda por palabras clave como BM25; reordenar los resultados con un modelo más preciso (reranker); reformular la pregunta antes de buscar; añadir el título y la sección del documento a cada fragmento; y sistemas agénticos en los que el propio modelo decide cuándo y qué buscar.

## Limitaciones

Si el buscador no encuentra el fragmento correcto, el modelo no podrá usarlo; y el modelo puede ignorar o malinterpretar el contexto. La calidad de la respuesta depende tanto de los documentos como de la búsqueda.
