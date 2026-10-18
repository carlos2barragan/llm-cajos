# Autocodificador

Un autocodificador (autoencoder) es una red neuronal que aprende a comprimir sus datos de entrada en una representación pequeña y luego a reconstruirlos a partir de ella. Se entrena sin etiquetas: la respuesta correcta es la propia entrada.

## Estructura

Tiene dos partes. El codificador transforma la entrada, por ejemplo una imagen, en un vector de pocas dimensiones llamado código o representación latente. El decodificador intenta recrear la entrada original a partir de ese código. Como el código es mucho más pequeño que la entrada, la red se ve obligada a quedarse solo con lo esencial. La pérdida mide la diferencia entre la entrada y la reconstrucción.

## Variantes

Autocodificador de eliminación de ruido: recibe una entrada estropeada y aprende a reconstruir la versión limpia. Autocodificador disperso: obliga a que pocas neuronas del código estén activas. Autocodificador variacional (VAE, Kingma y Welling, 2013): en lugar de un único vector aprende una distribución de probabilidad en el espacio latente, lo que permite generar datos nuevos tomando puntos al azar de ese espacio. VQ-VAE: usa un código formado por elementos de un diccionario discreto.

## Usos

Reducción de dimensionalidad y visualización, eliminación de ruido en imágenes, detección de anomalías (los datos raros se reconstruyen mal), compresión y aprendizaje de representaciones útiles para otras tareas.

## Papel en los modelos de difusión

Stable Diffusion y modelos parecidos usan un autocodificador variacional para trabajar en un espacio latente comprimido: el codificador reduce una imagen de 512×512 píxeles a una cuadrícula de 64×64 con 4 canales, el proceso de difusión ocurre en ese espacio pequeño, mucho más barato, y al final el decodificador convierte el resultado de nuevo en una imagen de tamaño completo. Por eso se les llama modelos de difusión latente.
