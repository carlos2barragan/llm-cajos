# Dropout (abandono)

El dropout es una técnica de regularización para redes neuronales que consiste en "apagar" al azar una parte de las neuronas en cada paso del entrenamiento. Fue propuesta por Geoffrey Hinton y su equipo en 2012 y descrita en detalle por Nitish Srivastava y otros en 2014.

## Cómo funciona

Durante el entrenamiento, cada neurona de una capa se pone a cero con una probabilidad p, por ejemplo 0,1 o 0,5, distinta en cada paso. Las neuronas que quedan se multiplican por 1/(1−p) para que la suma esperada de la señal no cambie. Durante la inferencia no se apaga nada: se usan todas las neuronas.

## Por qué ayuda

Al no poder contar con ninguna neurona concreta, la red no puede depender de combinaciones frágiles de unas pocas neuronas que se coordinan para memorizar los datos. Cada neurona tiene que aprender rasgos útiles por sí misma. Otra forma de verlo: es como entrenar a la vez un enorme conjunto de subredes distintas que comparten pesos y promediarlas al final, y los promedios de modelos suelen generalizar mejor.

## Dónde se aplica

En las capas totalmente conectadas, en los pesos de atención y en las conexiones residuales de los Transformers. En PyTorch, nn.Dropout solo actúa cuando el modelo está en modo entrenamiento (model.train()) y se desactiva con model.eval(); olvidar llamar a eval() al generar es un error frecuente que produce resultados más ruidosos.

## Cuándo no hace falta

Con conjuntos de datos enormes en relación con el tamaño del modelo, el riesgo de memorizar es bajo y muchos modelos grandes de lenguaje se preentrenan con dropout cero o muy pequeño. En cambio, con pocos datos, como al entrenar un modelo pequeño con un solo libro, un dropout de 0,2 o más ayuda claramente a que la pérdida de validación no empiece a subir.
