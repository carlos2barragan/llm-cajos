# Red neuronal convolucional

Una red neuronal convolucional (CNN, por sus siglas en inglés) es un tipo de red neuronal diseñada para procesar datos con estructura de cuadrícula, sobre todo imágenes. Fue la arquitectura que impulsó la revolución del aprendizaje profundo en visión por ordenador.

## La convolución

En lugar de conectar cada neurona con todos los píxeles, una capa convolucional desliza pequeños filtros, por ejemplo de 3×3 píxeles, por toda la imagen. Cada filtro detecta un patrón concreto, como un borde vertical o una textura, allí donde aparezca. El resultado es un mapa de características que indica dónde se encontró el patrón. Como el mismo filtro se reutiliza en todas las posiciones, la red necesita muchos menos parámetros y reconoce un objeto aunque cambie de lugar.

## Arquitectura típica

Se apilan capas convolucionales con activación ReLU, intercaladas con capas de agrupamiento (pooling) que reducen el tamaño de los mapas quedándose, por ejemplo, con el valor máximo de cada zona. Al avanzar por la red, los mapas se hacen más pequeños pero más numerosos, y los rasgos más abstractos: bordes, luego formas, luego partes de objetos, luego objetos completos. Al final, capas densas producen la clasificación.

## Historia

Se inspiran en los estudios de Hubel y Wiesel sobre la corteza visual y en el neocognitrón de Kunihiko Fukushima (1980). Yann LeCun desarrolló LeNet a finales de los años 80 y en los 90, que se usó para leer códigos postales y cheques. En 2012, AlexNet, de Alex Krizhevsky, Ilya Sutskever y Geoffrey Hinton, ganó ImageNet por un gran margen usando GPU. Después llegaron VGG, GoogLeNet y ResNet (2015), cuyas conexiones residuales permitieron entrenar redes de más de cien capas.

## Usos

Clasificación de imágenes, detección de objetos (YOLO), segmentación (U-Net, muy usada en imagen médica y dentro de los modelos de difusión), reconocimiento facial, conducción autónoma y también análisis de audio y señales. Desde 2020 los Vision Transformers compiten con ellas, pero las CNN siguen siendo muy usadas por su eficiencia.
