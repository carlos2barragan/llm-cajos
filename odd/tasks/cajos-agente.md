# cajos como agente: skills, tareas, memoria y subagentes

Rama: `feat/cajos-programador` · Entrega: single-pr (el PR lo decide el usuario) · Pruebas: `.venv\Scripts\python.exe -m unittest discover -s tests -t .`

## Specs

- S1. "quieor que esto se convierta een un aagente": cajos gana las extensiones propias de un agente.
- S2. "tipo ayuda como skills": skills en `SKILL.md` (nombre + descripción + instrucciones) incluidas, del usuario (`~/.cajos/skills`) y del proyecto (`.cajos/skills`). El modelo las ve en su prompt y las carga con una herramienta; el usuario las lanza con `/nombre`; se pueden crear nuevas.
- S3. "y mas cosa" (supuesto, elegido por el asistente): lista de tareas visible, memoria que el agente puede guardar (con permiso) y subagente de solo lectura con contexto limpio.
- S4. "revisa el proyecto completo que hacemos apra mejorar": corregir los fallos ya reproducidos en la revisión (pruebas sin `python` en PATH; `git_sync` borra del repo archivos sensibles versionados y publica sin preguntar; `&`, `git branch -D` y `git diff --output` sin permiso; `.cajos.json` editable y ejecutable sin pregunta propia; copias de seguridad pisadas; diff sin ocultar claves hacia la nube).
- S5. README, `/ayuda` y la barra de comandos documentan lo nuevo.

Fuera de alcance: MCP, hooks, servidor HF sin control de Origin, compactación a mitad de turno.

## Tasks

- [x] T1 · S4 · inline · fallos de la revisión · c4cdf94 + 37d87d1
- [x] T2 · S2, S5 · inline · skills · d51451a
- [x] T3 · S3, S5 · inline · tareas y memoria · 73e9142
- [x] T4 · S3, S5 · inline · subagente · 27fcaa1

## Log

- L1 (2026-12-10, petición original): "revisa el proyecto completo que hacemos apra  mejorar quieor que esto se convierta een un aagente quieor que como tu puedes crear tipo ayuda como skills y mas cosa quiero que el agregues esos ´plis"
- L2: base `5e7fe07`. Antes de tocar: 34 pruebas, 2 fallan (`"python" no se reconoce`).
- L3: RED observado antes de cada tarea; 52/52 pruebas en verde tras T4.
- L4: revisión nativa de c4cdf94 (risk, reliability) aprobada y reconocida; sus avisos de copias y flujos NTFS corregidos en 37d87d1. Pendientes informativos: nombres 8.3, prueba de PATH dependiente de venv, cobertura del ocultado de claves.
- L5: prueba real con cajos-coder en carpeta temporal: creó una skill, delegó, anotó plan y memoria.
