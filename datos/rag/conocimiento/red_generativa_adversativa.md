# Red generativa adversativa (GAN)

Una red generativa adversativa, también llamada red generativa antagónica (GAN, por sus siglas en inglés), es un método para generar datos nuevos, como imágenes realistas, enfrentando a dos redes neuronales. La propusieron Ian Goodfellow y sus colaboradores en 2014.

## Cómo funciona

El generador recibe ruido aleatorio y produce una muestra, por ejemplo una imagen. El discriminador recibe imágenes reales y generadas e intenta distinguir cuáles son falsas. Se entrenan a la vez como en un juego: el generador aprende a engañar al discriminador y el discriminador aprende a no dejarse engañar. Una analogía clásica es la del falsificador de billetes frente al policía: ambos mejoran hasta que las falsificaciones son indistinguibles de los billetes reales.

## Logros

Las GAN produjeron las primeras caras de personas inexistentes casi indistinguibles de fotografías, con StyleGAN, de NVIDIA (2018-2020). También se usaron para convertir imágenes de un estilo a otro (pix2pix, CycleGAN, que transforma caballos en cebras o fotos en cuadros), aumentar la resolución de imágenes, generar datos sintéticos de entrenamiento y crear deepfakes.

## Dificultades

Su entrenamiento es inestable: si una de las dos redes aprende mucho más rápido que la otra, el proceso se rompe. Otro problema típico es el colapso de modos: el generador descubre unas pocas salidas que engañan al discriminador y produce solo esas, perdiendo variedad. Se idearon muchas mejoras, como la Wasserstein GAN y la normalización espectral, pero siguen siendo delicadas de ajustar.

## Situación actual

Desde aproximadamente 2021, los modelos de difusión han sustituido a las GAN en la mayoría de tareas de generación de imágenes, porque son más estables de entrenar y producen más diversidad. Aun así, la idea adversativa sigue usándose, por ejemplo en la destilación de modelos de difusión para que generen imágenes en uno o pocos pasos, como hace SD-Turbo.
