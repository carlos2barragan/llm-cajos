---
name: crear-skill
description: Crea una skill nueva de cajos (SKILL.md) para repetir una tarea o una forma de trabajar.
---
Crea una skill nueva. Petición del usuario: $ARGUMENTS

1. Si la petición está vacía o no se entiende para qué es la skill, pregunta en una frase y espera la respuesta.
2. Elige un nombre corto en minúsculas con guiones (ej. revisar-sql). No uses el nombre de un comando de cajos.
3. Si la skill depende de este proyecto, mira primero el código para escribir pasos reales, no genéricos.
4. Guárdala con write_file en `.cajos/skills/<nombre>/SKILL.md` con este formato:

---
name: <nombre>
description: <una línea: qué hace y cuándo usarla>
---
<pasos numerados y concretos. Escribe $ARGUMENTS donde vaya lo que el usuario añada tras /<nombre>>

5. Mantenla corta (menos de 60 líneas): el contexto es pequeño.
6. Di al usuario que ya puede lanzarla con /<nombre> y que `/nuevo` la añade a tu lista.
   Para tenerla en todos sus proyectos, debe copiar la carpeta a `~/.cajos/skills/`.
