# PyTorch

PyTorch es una biblioteca de código abierto para aprendizaje automático y aprendizaje profundo en Python. Fue creada por el laboratorio de investigación en IA de Facebook (hoy Meta) y publicada en 2016-2017. Desde 2022 la gestiona la PyTorch Foundation, dentro de la Linux Foundation. Es el framework más usado en investigación y en el desarrollo de grandes modelos de lenguaje.

## Conceptos básicos

Tensores: arreglos de números de varias dimensiones, parecidos a los de NumPy, que pueden vivir en la CPU o en la GPU (con .to("cuda")). Autograd: PyTorch registra las operaciones que se hacen con los tensores y calcula automáticamente los gradientes con loss.backward(), aplicando retropropagación. Módulos: las redes se definen como clases que heredan de nn.Module, con sus capas en el constructor y el cálculo en el método forward. Optimizadores: torch.optim incluye SGD, Adam, AdamW y otros para actualizar los pesos.

## El bucle de entrenamiento típico

Obtener un lote de datos, calcular la predicción y la pérdida, poner a cero los gradientes anteriores, llamar a backward() para calcular los nuevos y llamar a step() del optimizador para actualizar los pesos. Se repite miles de veces. Con model.train() y model.eval() se activan o desactivan comportamientos como el dropout, y torch.no_grad() evita guardar gradientes cuando solo se quiere predecir.

## Por qué se hizo tan popular

Usa ejecución inmediata (eager): el código se ejecuta línea a línea como Python normal, lo que lo hace fácil de entender y depurar. TensorFlow, en sus primeras versiones, obligaba a definir primero un grafo estático, lo que resultaba menos intuitivo. Esa facilidad conquistó a los investigadores y, con ellos, a la industria.

## Funciones avanzadas

Precisión mixta con torch.autocast (por ejemplo en bf16), compilación con torch.compile para acelerar los modelos, scaled_dot_product_attention con implementaciones eficientes como FlashAttention, entrenamiento distribuido en muchas GPU y exportación de modelos para producción.

## Ecosistema

Sobre PyTorch se construyen bibliotecas como Hugging Face Transformers, Diffusers y PEFT (para LoRA), torchvision y torchaudio, PyTorch Lightning y sentence-transformers, entre muchas otras.
