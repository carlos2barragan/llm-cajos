# Reconocimiento del habla

El reconocimiento automático del habla (ASR, por sus siglas en inglés), también llamado voz a texto, es la tecnología que convierte la voz humana en texto escrito. Es la base de los asistentes de voz, los subtítulos automáticos y el dictado.

## Cómo funciona

El audio se convierte primero en una representación numérica, normalmente un espectrograma que muestra la energía de cada frecuencia a lo largo del tiempo (por ejemplo, en la escala mel). Un modelo acústico relaciona esos sonidos con unidades del lenguaje, y un modelo de lenguaje ayuda a elegir las secuencias de palabras más probables: así se distingue entre frases que suenan parecido.

## Evolución

En 1952 los Laboratorios Bell crearon Audrey, que reconocía dígitos hablados por una sola persona. Durante los años 80 y 90 dominaron los modelos ocultos de Márkov combinados con modelos de mezclas gaussianas, y aparecieron productos de dictado como Dragon. Hacia 2010-2012, las redes neuronales profundas redujeron mucho los errores, con trabajos de Geoffrey Hinton y equipos de Microsoft y Google. Después llegaron los modelos de extremo a extremo, que van directamente del audio al texto, con técnicas como CTC y arquitecturas recurrentes y Transformer. En 2022 OpenAI publicó Whisper, un modelo abierto entrenado con unas 680.000 horas de audio en muchos idiomas que transcribe y traduce con gran robustez.

## Medida de calidad

Se usa la tasa de error de palabras (WER): el porcentaje de palabras sustituidas, eliminadas o añadidas respecto a una transcripción correcta.

## Dificultades

Ruido de fondo, varias personas hablando a la vez, acentos y dialectos, vocabulario técnico o nombres propios, habla espontánea con dudas y repeticiones, y lenguas con pocos datos de entrenamiento.

## Tecnologías relacionadas

La síntesis de voz (texto a voz) hace el camino contrario; la identificación del hablante reconoce quién habla; y la diarización separa quién habla en cada momento de una grabación. Los modelos multimodales recientes procesan voz directamente y permiten conversaciones en tiempo real.
