# Tokenización

La tokenización es el proceso de dividir un texto en unidades más pequeñas, llamadas tokens, y convertir cada una en un número. Es el primer paso de cualquier modelo de lenguaje: la red neuronal no ve letras ni palabras, sino secuencias de números de token.

## Niveles de tokenización

Por caracteres: cada letra, signo o espacio es un token. El vocabulario es pequeño (un libro en español puede tener menos de cien caracteres distintos), pero los textos se convierten en secuencias muy largas y el modelo tiene que aprender a formar palabras desde cero. Por palabras: cada palabra es un token. Las secuencias son cortas, pero el vocabulario es enorme y cualquier palabra nueva o mal escrita queda fuera. Por subpalabras: el término medio que usan los modelos actuales. Las palabras frecuentes son un solo token y las raras se parten en trozos, de modo que cualquier texto se puede representar.

## BPE (codificación por pares de bytes)

Es el algoritmo de subpalabras más usado, por ejemplo en GPT, Llama y Qwen. Empieza con un vocabulario de caracteres o bytes, cuenta qué pareja de símbolos consecutivos aparece más en el corpus y la fusiona en un símbolo nuevo; repite hasta alcanzar el tamaño de vocabulario deseado. Así aparecen tokens como "th", luego "the" y luego " the" con el espacio delante. La versión a nivel de bytes garantiza que cualquier texto, incluidos emojis o idiomas raros, pueda codificarse. Otros algoritmos son WordPiece, usado por BERT, y Unigram, disponible en SentencePiece.

## Tamaño del vocabulario

Los modelos pequeños pueden usar unos pocos miles de tokens; GPT-2 usaba unos 50.000; los modelos multilingües actuales usan entre 100.000 y más de 150.000. Un vocabulario mayor representa los textos con menos tokens pero necesita una tabla de embeddings más grande.

## Consecuencias prácticas

En inglés, un token equivale de media a unas tres cuartas partes de una palabra; en español y otros idiomas suele hacer falta algo más de tokens por palabra. Los precios y límites de contexto de los modelos se miden en tokens. La tokenización explica algunos fallos curiosos de los modelos, como contar mal las letras de una palabra: el modelo ve el token entero, no sus letras.

## Tokens especiales

Además de los trozos de texto, los vocabularios incluyen tokens especiales que marcan el final de un documento (como <|endoftext|>), el inicio y fin de cada mensaje en una conversación o el relleno en los lotes.
