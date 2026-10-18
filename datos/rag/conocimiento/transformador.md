# Transformador (Transformer)

El Transformer, o transformador, es una arquitectura de red neuronal basada en el mecanismo de atención. Se presentó en 2017 en el artículo "Attention Is All You Need", de Ashish Vaswani y otros investigadores de Google, para traducción automática, y se convirtió en la base de casi todos los grandes modelos de lenguaje (GPT, BERT, Llama, Claude, Gemini, Qwen) y de muchos modelos de imagen, audio y vídeo.

## La idea central

Las redes recurrentes leían el texto palabra a palabra. El Transformer procesa todos los tokens a la vez y permite que cada uno "mire" directamente a todos los demás mediante autoatención (self-attention), decidiendo cuánto le importa cada uno. Así captura relaciones lejanas en el texto y, sobre todo, se entrena muy bien en paralelo en GPU, lo que permitió escalar a modelos enormes.

## Componentes

Primero, cada token se convierte en un vector (embedding) y se le añade información sobre su posición, porque la atención por sí sola no sabe el orden; hoy es común usar codificación posicional rotatoria (RoPE). Después se apilan muchos bloques iguales, y cada bloque tiene dos partes: una capa de atención multicabeza, donde los tokens intercambian información, y una pequeña red feed-forward que procesa cada token por separado. Cada parte va acompañada de una conexión residual (se suma la entrada a la salida) y de normalización de capa. Al final, una capa lineal y softmax dan la probabilidad de cada token del vocabulario.

## Variantes

El artículo original tenía un codificador y un decodificador. BERT usa solo el codificador, que ve el texto en ambas direcciones y es bueno para comprender y clasificar. GPT y casi todos los modelos de chat usan solo el decodificador, con una máscara causal que impide que cada token vea los siguientes, para generar texto de izquierda a derecha. T5 usa ambos. Los Vision Transformers aplican la misma idea a trozos de imagen.

## Limitaciones y mejoras

El coste de la atención crece con el cuadrado de la longitud del texto. Por eso se han desarrollado mejoras como FlashAttention, que reorganiza los cálculos para usar menos memoria, la caché de claves y valores para generar más rápido, la atención con consultas agrupadas (GQA) y las mezclas de expertos, en las que cada token solo activa una parte de la red.
