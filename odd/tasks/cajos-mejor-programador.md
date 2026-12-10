# cajos programador: que programe mucho mejor

Rama: `feat/cajos-programador` · Entrega: single-pr (el PR lo decide el usuario) · Pruebas: `.venv\Scripts\python.exe -m unittest discover -s tests -t .`

## Specs

- S1. "quieor que revises este proyecto quiero que mejores quiero ahacer que cajos sea un agente de ia muy bueno progrmando": el agente local resuelve mejor tareas reales de programación, medido antes y después.
- S2. "si es nesessario quiero que le enmseñes" (interpretado: enseñarle con prompt, skills y arnés; entrenar pesos solo si la medición lo justifica).
- S3. Corregir los fallos que se reproduzcan en la revisión.

## Tasks

- [x] T1 · S1 · inline · banco (`scripts/evaluar_agente.py`) y observador (`scripts/observar_agente.py`) con el modelo real
- [x] T2 · S3 · inline · salida redirigida ya no rompe las herramientas (RED: 5 errores)
- [x] T3 · S1, S3 · inline · contexto: tokens reales y compactación a mitad de turno
- [x] T4 · S1 · inline · parámetros del modelo: sin mejora medida, el valor por defecto no cambia
- [x] T5 · S1, S2 · inline · tramo parecido, respuesta cortada, verificación automática, atasco, `cd`, pytest, revisión de solo lectura, reglas en el prompt
- [ ] T6 · S1 · pendiente · `max_price or ''` en claves de caché, revisiones superficiales, lentitud

## Log

- L1 (2026-12-10, petición original): "quieor que revises este proyecto quiero que mejores quiero ahacer que cajos sea un agente de ia muy bueno progrmando si es nesessario quiero que le enmseñes"
- L2: base `08bd634`. Antes de tocar: 59 pruebas, 5 con error si stdout está redirigido (cp1252).
- L3 (2026-12-10): "pruebalo con otro proyecto o con este mira lo que hace cuanto se dem,orta que rtespuesta que hayq eu mejopra que deberia de hacer que arnes que respuestas logica tyodo eso"
- L4: banco de 6 tareas: base 6/6 (28-268 s), con cambios 6/6 (25-264 s) y 6/6 (27-1197 s). No distingue aciertos; los tiempos varían demasiado para afirmar mejora.
- L5: `ecommerce-fastapi` (copia): el filtro de precio terminó sin respuesta y con NameError; tras corregir, termina, sus pruebas pasan y toca solo 2 archivos, pero `?max_price=0` sigue mal (clave de caché). 661 s.
- L6: Riesgo: ítem 2 (permisos: `sin_cd`, revisión de solo lectura). 76 pruebas en verde.
- L7: verificador sobre e6cc1c9: FAIL (revisión de solo lectura que bloqueaba arreglos, verificación sin límite real, bucles tras compactar, secretos versionados en la copia observada). Los cuatro corregidos con prueba (RED: 9 casos), más la respuesta final cortada que se repetía; 82 pruebas en verde. Revisión nativa del rango c4cdf94..e6cc1c9 aprobada y reconocida.
- L8: avisos pendientes (informativos): skills de proyecto que sigan enlaces fuera de la carpeta; filtro de comandos del banco ampliable; `stream_options` en servidores locales que no lo admitan; `leer_memoria` recorta reglas si las notas son largas; `_tramo_parecido` lento en archivos grandes repetitivos; pruebas que leen las skills del usuario.
