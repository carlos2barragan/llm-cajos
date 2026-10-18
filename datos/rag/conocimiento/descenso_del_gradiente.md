# Descenso del gradiente

El descenso del gradiente es el método de optimización con el que se entrenan casi todas las redes neuronales. Sirve para encontrar los parámetros que hacen mínima una función, normalmente la función de pérdida que mide cuánto se equivoca el modelo.

## La idea

Imagina que estás en una montaña con niebla y quieres bajar al valle. No ves el camino, pero puedes notar la pendiente bajo tus pies. Si das un paso en la dirección en que el terreno baja más, y repites, acabarás en un punto bajo. El gradiente es un vector que indica la dirección en que la función sube más rápido; para bajar, se avanza en la dirección contraria.

## La fórmula

En cada paso, cada parámetro se actualiza así: parámetro nuevo = parámetro − tasa de aprendizaje × gradiente. La tasa de aprendizaje decide el tamaño del paso: si es muy grande, se salta el valle y el entrenamiento oscila o diverge; si es muy pequeña, el avance es lentísimo.

## Variantes

Descenso del gradiente por lotes completos: calcula el gradiente con todos los datos en cada paso; es preciso pero lento. Descenso estocástico (SGD): usa un solo ejemplo cada vez; es rápido pero ruidoso. Por minilotes: usa grupos de, por ejemplo, 32 o 256 ejemplos; es el estándar actual y aprovecha bien las GPU.

## Mejoras

El momento acumula la dirección de los pasos anteriores, como una bola que rueda, y ayuda a atravesar zonas planas. RMSProp y Adam adaptan la tasa de aprendizaje de cada parámetro según la historia de sus gradientes; Adam y su variante AdamW, que separa el decaimiento de pesos, son los optimizadores más usados para entrenar Transformers. También se suelen usar programas de tasa de aprendizaje, como un calentamiento inicial seguido de un descenso en forma de coseno, y el recorte de gradientes para evitar saltos bruscos.

## Mínimos locales

La función de pérdida de una red neuronal tiene muchísimas dimensiones y no es convexa, así que el método no garantiza encontrar el mínimo global. En la práctica, en redes grandes los mínimos que se alcanzan suelen ser lo bastante buenos, y los puntos de silla, zonas planas en unas direcciones y con pendiente en otras, son un problema más frecuente que los mínimos locales.

## Cómo se calcula el gradiente

En una red neuronal el gradiente de millones de parámetros se calcula de forma eficiente con el algoritmo de retropropagación, que aplica la regla de la cadena desde la salida hacia la entrada.
