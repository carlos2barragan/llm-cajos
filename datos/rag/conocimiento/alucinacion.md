# Alucinación (inteligencia artificial)

En inteligencia artificial, se llama alucinación a una respuesta generada por un modelo que suena convincente pero es falsa o no se apoya en ningún dato real. Por ejemplo, un modelo de lenguaje puede inventar la fecha de nacimiento de una persona, citar un libro que no existe o atribuir una frase a alguien que nunca la dijo.

## Por qué ocurre

Un modelo de lenguaje está entrenado para producir texto probable y fluido, no para comprobar si es verdad. Cuando no sabe algo, no tiene un mecanismo natural para callar: genera lo que "suena bien" según los patrones que aprendió. Influyen también los errores en los datos de entrenamiento, la falta de información sobre temas poco frecuentes o recientes, las preguntas con premisas falsas y el muestreo con temperatura alta. Además, algunos procesos de entrenamiento premian respuestas seguras y completas, lo que puede incentivar a adivinar en lugar de reconocer la duda.

## Tipos

Errores de hechos (datos, fechas, cifras o nombres incorrectos); fuentes inventadas (referencias bibliográficas, enlaces o sentencias judiciales que no existen); infidelidad al contexto (el modelo contradice o adorna el documento que se le dio para resumir); y, en modelos de imagen, objetos o detalles que no corresponden a la petición.

## Cómo se reducen

Generación aumentada por recuperación (RAG): dar al modelo fragmentos de documentos fiables y pedirle que responda basándose en ellos y cite las fuentes. Entrenar al modelo para que reconozca cuando no sabe algo y lo diga. Bajar la temperatura en preguntas factuales. Pedir razonamiento paso a paso y verificación. Usar herramientas, como calculadoras o buscadores. Y revisar con personas las respuestas importantes.

## Un riesgo real

Ha habido casos de abogados sancionados por presentar escritos con sentencias inventadas por un chatbot. Por eso nunca hay que tomar como cierta una cifra, una cita o una referencia generada por una IA sin comprobarla en una fuente fiable.
