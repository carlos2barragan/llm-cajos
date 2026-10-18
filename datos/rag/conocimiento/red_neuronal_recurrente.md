# Red neuronal recurrente

Una red neuronal recurrente (RNN, por sus siglas en inglés) es una red diseñada para procesar secuencias, como texto, voz o series temporales. Su característica es que tiene memoria: procesa los elementos uno a uno y mantiene un estado oculto que resume lo visto hasta el momento.

## Cómo funciona

En cada paso, la red recibe el elemento actual de la secuencia (por ejemplo, una palabra) y su propio estado oculto del paso anterior, y produce un nuevo estado y, si hace falta, una salida. Los mismos pesos se reutilizan en todos los pasos, de modo que la red puede manejar secuencias de cualquier longitud. Para entrenarla se "desenrolla" en el tiempo y se aplica retropropagación a través del tiempo.

## El problema de la memoria a largo plazo

Al retropropagar a lo largo de muchos pasos, los gradientes se multiplican una y otra vez y tienden a desvanecerse o a explotar. En la práctica, una RNN simple olvida lo que vio hace más de unas decenas de pasos. Para resolverlo se crearon las redes LSTM (1997) y GRU (2014), que usan compuertas para decidir qué recordar y qué olvidar.

## Usos históricos

Entre 2014 y 2017 las RNN, sobre todo las LSTM, dominaron el procesamiento del lenguaje: traducción automática con arquitecturas codificador-decodificador (seq2seq), reconocimiento del habla, generación de texto y subtítulos de imágenes. El mecanismo de atención nació en 2014 precisamente para mejorar estas redes en traducción.

## Por qué las sustituyeron los Transformers

Las RNN procesan la secuencia paso a paso, lo que impide aprovechar bien el paralelismo de las GPU durante el entrenamiento, y les cuesta conectar elementos lejanos. Los Transformers (2017) procesan todos los elementos a la vez y conectan directamente cualquier par de posiciones mediante atención. Aun así, las ideas recurrentes han vuelto en arquitecturas modernas como RWKV y los modelos de espacio de estados (Mamba), que buscan la eficiencia de las RNN al generar sin perder la capacidad de entrenarse en paralelo.
