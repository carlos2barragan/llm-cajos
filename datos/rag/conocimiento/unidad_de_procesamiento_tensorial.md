# Unidad de procesamiento tensorial (TPU)

Una unidad de procesamiento tensorial (TPU, por sus siglas en inglés) es un chip diseñado por Google específicamente para acelerar los cálculos de las redes neuronales. Es un circuito integrado de aplicación específica (ASIC): a diferencia de una CPU o una GPU, no sirve para tareas generales, pero hace muy bien su trabajo concreto.

## Historia

Google empezó a usar TPU en sus centros de datos en 2015, para acelerar servicios como el buscador, el traductor y las fotos, y las anunció públicamente en 2016. La primera generación solo servía para inferencia; a partir de la segunda (2017) también pueden entrenar modelos. Desde entonces ha presentado nuevas generaciones cada pocos años, cada vez más potentes y eficientes, como las v4, v5 y Trillium, y en 2025 la generación Ironwood, orientada a la inferencia a gran escala.

## Cómo funciona

Su núcleo es una gran matriz sistólica: una cuadrícula de unidades de multiplicación y suma por la que los datos fluyen de forma rítmica, de modo que cada número se reutiliza muchas veces sin volver a leerse de memoria. Esto hace muy eficientes las multiplicaciones de matrices que dominan el aprendizaje profundo. Usan formatos de baja precisión, y Google creó para ellas el formato bfloat16 (bf16), que hoy también usan las GPU. Las TPU se conectan en grandes grupos llamados pods, de miles de chips, para entrenar modelos enormes.

## Uso

Google las usa para entrenar y servir sus propios modelos, como Gemini, y las alquila a otras empresas a través de Google Cloud; algunas empresas de IA, como Anthropic, las usan para entrenar sus modelos. Se programan principalmente con JAX y TensorFlow, y también con PyTorch mediante una capa de compatibilidad. Google también fabrica versiones pequeñas, las Edge TPU, para dispositivos.

## Comparación con las GPU

Las TPU pueden ser más eficientes en coste y energía para cargas de trabajo de aprendizaje profundo a gran escala, pero solo están disponibles en la nube de Google, mientras que las GPU de NVIDIA se pueden comprar e instalar en cualquier lugar y tienen un ecosistema de software más amplio.
