# Modelo de difusión

Un modelo de difusión es un tipo de modelo generativo que crea datos, sobre todo imágenes, partiendo de ruido aleatorio y eliminándolo poco a poco hasta obtener un resultado nítido. Es la tecnología detrás de Stable Diffusion, DALL-E 2 y 3, Midjourney, Imagen y muchos generadores de vídeo y audio.

## La idea

Imagina que tomas una foto y le vas añadiendo un poco de ruido, paso a paso, hasta que solo queda estática, como la de un televisor sin señal. Ese es el proceso directo, y es fácil. Un modelo de difusión aprende el proceso inverso: dada una imagen con cierto nivel de ruido, predecir qué ruido se le añadió para poder quitarlo. Si se repite ese pequeño paso de limpieza muchas veces empezando desde ruido puro, aparece una imagen nueva que nunca existió.

## Entrenamiento

Se toman imágenes reales, se les añade una cantidad aleatoria de ruido gaussiano y se entrena una red neuronal, tradicionalmente una U-Net y cada vez más un Transformer de difusión (DiT), para predecir ese ruido. La pérdida es simplemente el error cuadrático entre el ruido real y el predicho. Las bases teóricas vienen de un trabajo de Jascha Sohl-Dickstein y otros (2015), y el método se volvió práctico con los DDPM de Jonathan Ho y colaboradores en 2020.

## Guiado por texto

Para generar imágenes a partir de una descripción, la red recibe también la representación del texto, obtenida con un codificador como CLIP o T5, y la usa mediante atención cruzada. La guía sin clasificador (classifier-free guidance) refuerza la influencia del texto comparando la predicción con y sin la descripción; una escala de guía alta hace que la imagen se ajuste más al prompt, a costa de variedad.

## Difusión latente

Trabajar directamente con millones de píxeles es muy caro. Los modelos de difusión latente, como Stable Diffusion, usan un autocodificador para comprimir la imagen a un espacio más pequeño, hacen la difusión allí y al final decodifican el resultado.

## Velocidad

Los primeros modelos necesitaban cientos de pasos de eliminación de ruido. Mejores métodos de muestreo, como DDIM o DPM-Solver, lo redujeron a 20 o 50 pasos. Las técnicas de destilación, como la destilación adversativa de SD-Turbo y SDXL-Turbo, o los modelos de consistencia, permiten generar imágenes en uno a cuatro pasos, casi en tiempo real en una GPU doméstica.

## Comparación con las GAN

Los modelos de difusión son más estables de entrenar y producen imágenes más variadas que las redes generativas adversativas, aunque tradicionalmente eran más lentos al generar.
