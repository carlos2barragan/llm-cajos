# Transformador generativo preentrenado (GPT)

GPT (Generative Pre-trained Transformer, transformador generativo preentrenado) es el nombre de una familia de modelos de lenguaje de OpenAI y, por extensión, del tipo de arquitectura que usan: un Transformer de solo decodificador que se preentrena prediciendo el siguiente token y después se adapta a otras tareas.

## Qué significa cada palabra

Generativo: produce texto nuevo, token a token. Preentrenado: primero aprende de una gran cantidad de texto sin etiquetar, antes de especializarse. Transformer: la arquitectura de red neuronal basada en atención presentada en 2017.

## La familia GPT de OpenAI

GPT-1 (2018) tenía unos 117 millones de parámetros y mostró que preentrenar y luego ajustar funcionaba muy bien. GPT-2 (2019), con 1.500 millones, generaba textos tan coherentes que OpenAI retrasó la publicación del modelo completo por miedo a usos indebidos. GPT-3 (2020), con 175.000 millones, demostró el aprendizaje con pocos ejemplos: podía hacer tareas nuevas solo con ver unos ejemplos en el prompt. GPT-3.5 impulsó ChatGPT en 2022. GPT-4 (2023) añadió la comprensión de imágenes y mejoró mucho en razonamiento, y GPT-4o (2024) integró texto, imagen y audio. Después llegaron los modelos de razonamiento de la serie o y GPT-5 (2025).

## Cómo funciona por dentro

El texto se convierte en tokens, cada token en un vector y se añade información de posición. Esos vectores atraviesan una pila de bloques Transformer, cada uno con autoatención causal (cada token solo ve los anteriores) y una red feed-forward. Al final se calcula la probabilidad de cada token del vocabulario para la siguiente posición. Para generar se elige un token, se añade al texto y se repite.

## Un GPT en casa

La arquitectura es lo bastante simple como para programarla desde cero en unos cientos de líneas, como hacen proyectos educativos inspirados en nanoGPT de Andrej Karpathy. Un GPT de unos 10 millones de parámetros entrenado con un solo libro, como el Quijote, aprende a imitar su estilo letra a letra en minutos con una GPU doméstica, aunque no entiende lo que escribe.

## El término GPT hoy

Por su popularidad, "GPT" se usa a menudo como sinónimo de gran modelo de lenguaje, aunque otros modelos como Claude, Gemini, Llama o Qwen no son GPT de OpenAI, a pesar de que comparten una arquitectura muy parecida.
