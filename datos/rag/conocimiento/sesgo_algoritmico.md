# Sesgo algorítmico

El sesgo algorítmico es un error sistemático en un sistema informático que produce resultados injustos, por ejemplo favoreciendo o perjudicando a un grupo de personas sin una razón legítima. En aprendizaje automático suele aparecer porque el modelo aprende de datos que reflejan desigualdades del mundo real.

## De dónde viene

Las causas más comunes son: datos de entrenamiento poco representativos (un reconocedor facial entrenado sobre todo con caras de piel clara falla más con pieles oscuras); datos históricos con discriminación (si en el pasado se contrató a menos mujeres para un puesto, un modelo que imite esas decisiones repetirá el patrón); variables que actúan como sustitutas de otras (el código postal puede correlacionar con el origen étnico); etiquetas mal definidas; y decisiones de diseño, como qué se optimiza y cómo se mide el éxito.

## Casos conocidos

Se han documentado herramientas de selección de personal que penalizaban currículos con palabras asociadas a mujeres, sistemas de reconocimiento facial con tasas de error muy distintas según el género y el color de piel, y algoritmos de riesgo de reincidencia criticados por tratar de forma desigual a personas de distintos grupos. Los modelos de lenguaje también pueden reproducir estereotipos presentes en los textos de internet.

## Cómo se mitiga

No existe una solución única. Se suele: revisar y equilibrar los datos; medir el rendimiento por separado en distintos grupos; usar métricas de equidad (aunque algunas son incompatibles entre sí); hacer auditorías externas; documentar los datos y modelos; mantener supervisión humana en decisiones importantes; y permitir que las personas afectadas reclamen. Eliminar una variable sensible, como el género, no basta, porque el modelo puede deducirla de otras.
