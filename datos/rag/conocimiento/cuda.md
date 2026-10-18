# CUDA

CUDA (Compute Unified Device Architecture) es la plataforma de computación paralela y el modelo de programación creados por NVIDIA para usar sus tarjetas gráficas en cálculos de propósito general, no solo para dibujar gráficos. Se lanzó en 2007.

## Qué permite

Antes de CUDA, usar una GPU para cálculos científicos obligaba a disfrazar los problemas como si fueran operaciones gráficas. CUDA permitió escribir programas en una extensión del lenguaje C/C++ en los que el programador define funciones llamadas kernels que se ejecutan a la vez en miles de hilos de la GPU. Los hilos se organizan en bloques y rejillas, y comparten distintos niveles de memoria.

## El ecosistema

Alrededor de CUDA, NVIDIA ha creado bibliotecas optimizadas: cuBLAS para álgebra lineal, cuDNN para redes neuronales profundas, NCCL para comunicar varias GPU, TensorRT para acelerar la inferencia y muchas más. Los frameworks de aprendizaje profundo, como PyTorch, TensorFlow y JAX, las usan por debajo, de modo que el usuario normalmente no escribe código CUDA: le basta con mover sus tensores a la GPU, por ejemplo con .to("cuda") en PyTorch.

## Importancia en la IA

CUDA es una de las grandes razones del dominio de NVIDIA en el hardware de IA. Lleva casi dos décadas de desarrollo, documentación, herramientas y una enorme comunidad, y la mayoría del software de IA se ha optimizado primero para él. Las alternativas, como ROCm de AMD, oneAPI de Intel o lenguajes como Triton, que permite escribir kernels eficientes en Python, intentan reducir esa dependencia.

## Versiones y compatibilidad

Cada generación de GPU de NVIDIA tiene una "capacidad de cómputo" y requiere una versión mínima de CUDA. Por eso, al instalar PyTorch hay que elegir una compilación compatible con la tarjeta y el controlador, por ejemplo una compilada para CUDA 12.8 en las tarjetas más recientes de la arquitectura Blackwell.
