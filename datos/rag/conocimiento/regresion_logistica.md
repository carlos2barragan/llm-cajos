# Regresión logística

A pesar de su nombre, la regresión logística es un modelo de clasificación. Estima la probabilidad de que un ejemplo pertenezca a una clase, por ejemplo la probabilidad de que un correo sea basura o de que un paciente tenga una enfermedad.

## El modelo

Calcula primero una combinación lineal de las variables de entrada, z = w1·x1 + w2·x2 + ... + b, como en la regresión lineal, y luego la pasa por la función sigmoide, 1 / (1 + e^(−z)), que la convierte en un número entre 0 y 1 interpretable como probabilidad. Si la probabilidad supera un umbral, normalmente 0,5, se predice la clase positiva. La frontera de decisión resultante es una línea recta, o un hiperplano con más variables.

## Cómo se entrena

Se buscan los pesos que maximizan la verosimilitud de los datos, lo que equivale a minimizar la entropía cruzada binaria. No hay una fórmula cerrada como en la regresión lineal, así que se usan métodos iterativos, como el descenso del gradiente o el método de Newton.

## Interpretación

Cada peso indica cómo cambia el logaritmo de las probabilidades a favor (log-odds) cuando la variable aumenta una unidad. Elevando e al peso se obtiene la razón de probabilidades (odds ratio), muy usada en medicina y ciencias sociales para explicar el efecto de cada factor.

## Más de dos clases

La regresión logística multinomial, también llamada regresión softmax, generaliza el modelo a varias clases usando la función softmax en lugar de la sigmoide. La última capa de una red neuronal que clasifica es exactamente una regresión logística multinomial sobre las características que han aprendido las capas anteriores.

## Ventajas y límites

Es rápida, fácil de interpretar y da probabilidades bien calibradas, por lo que es un buen punto de partida para cualquier problema de clasificación. Su limitación es que solo separa clases con fronteras lineales, salvo que se añadan variables transformadas.
