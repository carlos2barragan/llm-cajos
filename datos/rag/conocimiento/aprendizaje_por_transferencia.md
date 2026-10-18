# Aprendizaje por transferencia

El aprendizaje por transferencia consiste en reutilizar lo que un modelo aprendió en una tarea para resolver otra distinta pero relacionada. En vez de entrenar desde cero, se parte de un modelo ya entrenado y se adapta.

## Por qué funciona

Un modelo entrenado con millones de imágenes ya sabe reconocer bordes, texturas y formas, conocimientos útiles para casi cualquier tarea de visión. Un modelo de lenguaje entrenado con mucho texto ya conoce la gramática, el vocabulario y muchos datos del mundo. Aprovechar ese conocimiento permite obtener buenos resultados con pocos datos y poco cálculo.

## Formas de aplicarlo

Extracción de características: se congela el modelo preentrenado y solo se entrena una capa final nueva para la tarea concreta. Ajuste fino (fine-tuning): se continúa entrenando todo el modelo, o parte de él, con los datos nuevos y una tasa de aprendizaje pequeña. Ajuste fino eficiente en parámetros: se congelan los pesos originales y se entrenan solo unos pocos parámetros añadidos; la técnica más popular es LoRA, que añade pequeñas matrices de bajo rango junto a las capas del modelo.

## El paradigma preentrenar y ajustar

Desde 2018, con modelos como BERT y GPT, el procesamiento del lenguaje adoptó este esquema: preentrenar un modelo grande una vez con enormes cantidades de texto, de forma autosupervisada, y luego ajustarlo para tareas concretas o para seguir instrucciones. A estos modelos de base reutilizables también se les llama modelos fundacionales.

## Riesgos

Si la tarea nueva es muy distinta de la original, la transferencia puede ayudar poco o incluso empeorar el resultado (transferencia negativa). Al ajustar con pocos datos, el modelo puede olvidar parte de lo que sabía, un fenómeno llamado olvido catastrófico; una forma de reducirlo es mezclar en el entrenamiento ejemplos del tipo de tareas que ya sabía hacer.
