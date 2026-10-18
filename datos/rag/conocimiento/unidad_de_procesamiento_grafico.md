# Unidad de procesamiento gráfico (GPU)

Una unidad de procesamiento gráfico (GPU, por sus siglas en inglés), también llamada tarjeta gráfica, es un procesador diseñado para hacer muchísimos cálculos sencillos en paralelo. Nació para dibujar gráficos en 3D en videojuegos y hoy es el motor principal del entrenamiento y la ejecución de la inteligencia artificial.

## CPU frente a GPU

Una CPU tiene unos pocos núcleos muy potentes y versátiles, ideales para tareas secuenciales y complejas. Una GPU tiene miles de núcleos más simples que ejecutan la misma operación sobre muchos datos a la vez. Una red neuronal es, en el fondo, una enorme cantidad de multiplicaciones de matrices, una tarea perfecta para ese paralelismo: multiplicar dos matrices grandes puede ser decenas o cientos de veces más rápido en una GPU que en una CPU.

## Historia en la IA

NVIDIA popularizó el término GPU en 1999 con la GeForce 256. En 2007 lanzó CUDA, que permitió programar sus tarjetas para cálculos generales. Hacia 2009 los investigadores empezaron a usar GPU para entrenar redes neuronales y en 2012 AlexNet se entrenó con dos tarjetas GeForce GTX 580, un momento clave del aprendizaje profundo. Desde entonces NVIDIA ha creado GPU específicas para centros de datos (como las series V100, A100, H100 y Blackwell), con núcleos tensoriales especializados en multiplicar matrices en baja precisión, y se ha convertido en una de las empresas más valiosas del mundo. AMD e Intel también fabrican GPU para IA.

## Qué importa para la IA

La memoria de vídeo (VRAM), que limita el tamaño del modelo y de los lotes que caben; el ancho de banda de esa memoria, que limita sobre todo la velocidad al generar texto; la potencia en operaciones por segundo; y el soporte de formatos de baja precisión como bf16, fp8 o fp4, que aceleran los cálculos y reducen la memoria.

## GPU domésticas

Las tarjetas de consumo, como las GeForce RTX, permiten entrenar modelos pequeños desde cero, ajustar con LoRA modelos de miles de millones de parámetros y ejecutar localmente modelos de lenguaje y de imagen. Con unos 16 GB de VRAM se puede, por ejemplo, ejecutar un modelo de lenguaje de 1.500 millones de parámetros en bf16 y un generador de imágenes como SD-Turbo a la vez.
