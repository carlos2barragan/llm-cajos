# Atención (aprendizaje automático)

El mecanismo de atención permite a una red neuronal decidir, para cada elemento que procesa, en qué otras partes de la entrada debe fijarse y cuánto. Es la pieza fundamental de los Transformers y de los grandes modelos de lenguaje.

## Origen

Se introdujo en 2014, en un trabajo de Dzmitry Bahdanau, Kyunghyun Cho y Yoshua Bengio, para mejorar la traducción automática con redes recurrentes: en vez de resumir toda la frase original en un solo vector, el traductor podía mirar en cada paso las palabras relevantes de la frase de origen. En 2017, el Transformer mostró que se podía construir un modelo entero solo con atención.

## Consultas, claves y valores

Cada token se transforma en tres vectores mediante matrices aprendidas. La consulta (query) representa "qué estoy buscando"; la clave (key), "qué ofrezco"; y el valor (value), "la información que paso si me eligen". Para un token, se compara su consulta con las claves de todos los demás mediante el producto escalar; esas puntuaciones se dividen entre la raíz cuadrada de la dimensión, para que no crezcan demasiado, y se pasan por softmax, que las convierte en pesos que suman 1. El resultado es la suma de los valores ponderada por esos pesos. En fórmula: Atención(Q, K, V) = softmax(Q·Kᵀ / √d) · V.

## Autoatención y máscara causal

En la autoatención, consultas, claves y valores salen del mismo texto, así que cada palabra puede relacionarse con todas las demás; por ejemplo, un pronombre puede atender al sustantivo al que se refiere. En los modelos que generan texto se aplica una máscara causal triangular para que cada token solo pueda ver los anteriores, porque al generar el futuro aún no existe.

## Atención multicabeza

Se ejecutan varias atenciones en paralelo con distintas matrices, llamadas cabezas, y se combinan sus resultados. Cada cabeza puede especializarse en un tipo de relación: sintaxis, posición cercana, correferencia, etc.

## Coste y optimizaciones

Comparar todos los tokens con todos cuesta un tiempo y una memoria proporcionales al cuadrado de la longitud. FlashAttention calcula lo mismo por bloques sin guardar la matriz completa, lo que ahorra mucha memoria; en PyTorch está disponible a través de scaled_dot_product_attention. Al generar texto, la caché de claves y valores evita recalcular la atención de los tokens anteriores.
