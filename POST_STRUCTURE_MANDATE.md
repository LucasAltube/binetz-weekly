# POST WEEKLY — ESTRUCTURA MANDATORIA DE 4 SECCIONES

**Última revisión:** 13/04/2026  
**Referencia:** IB POST 06/04 + IB PREVIA 13/04 (ejemplo de excelencia)

---

## ✅ ESTRUCTURA OBLIGATORIA — NO NEGOCIABLE

Cada POST WEEKLY **DEBE** tener exactamente **4 secciones en este orden**. No menos, no más. Sin excepciones.

### SECCIÓN 1️⃣ — Estado de accionables de la reunión anterior

**Formato:**
```html
<h3>1. Estado de accionables de la reunión anterior</h3>

<ul>
  <li>✅ [accionable 1] — Cerrado</li>
  <li>⏳ [accionable 2] — Pendiente</li>
  <li>🔴 [accionable 3] — Vencido (fecha pasada)</li>
  ...
</ul>
```

**Contenido:**
- Para CADA accionable del último POST anterior, indicar su estado actual
- Siempre usar emojis: ✅ (hecho), ⏳ (pendiente), 🔴 (vencido)
- Si no hay POST anterior: escribir explícitamente *"Sin posts anteriores detectados en este hilo"*
- NUNCA omitir esta sección

---

### SECCIÓN 2️⃣ — Temas tratados hoy y nuevos accionables

**Formato:**
```html
<h3>2. Temas tratados hoy y nuevos accionables</h3>

<p><b>Temas tratados:</b></p>
<ul>
  <li>[tema 1 de la reunión]</li>
  <li>[tema 2 de la reunión]</li>
  ...
</ul>

<p><b>Nuevos accionables:</b></p>
<ul>
  <li>📌 [accionable] — @[responsable] — [fecha]</li>
  <li>📌 [accionable] — @[responsable] — [fecha]</li>
  ...
</ul>
```

**Contenido:**
- Listar temas principales discutidos en la reunión de hoy
- Para cada accionable nuevo, incluir: descripción + responsable + fecha (si aplica)
- Si la transcripción está truncada: escribir explícitamente `⚠️ Transcripción parcial (~X min de ~Y min totales). Los temas pueden estar incompletos.`
- Si no hay transcripción disponible: escribir `ℹ️ Transcripción no disponible. Los accionables deben ser cargados manualmente.`
- NUNCA inventar temas que no estén en la reunión

---

### SECCIÓN 3️⃣ — Modificaciones en OpenProject a realizar

**Formato:**
```html
<h3>3. Modificaciones en OpenProject a realizar</h3>

<ul>
  <li>[ ] Cerrar WP #12345 — "Título del ticket"</li>
  <li>[ ] Crear WP — "Nueva tarea para X"</li>
  <li>[ ] Actualizar WP #67890 — responsable o fecha</li>
  ...
</ul>
```

**Contenido:**
- Listar acciones concretas derivadas de la reunión
- Formato: `[ ] Acción — "descripción o ID"` (permitir copiar/pegar directo en OP)
- Incluir WP nuevos creados en OP durante la semana (si corresponde)
- NUNCA dejar esta sección vacía: si no hay cambios pendientes, escribir `Ninguno detectado en esta reunión`

---

### SECCIÓN 4️⃣ — Sugerencias adicionales sobre OpenProject

**Formato:**
```html
<h3>4. Sugerencias adicionales sobre OpenProject</h3>

<p><b>Estado actual (fecha):</b></p>
<ul>
  <li><b>New:</b> X</li>
  <li><b>In Progress:</b> X</li>
  <li><b>In Testing:</b> X</li>
  <li><b>Backlog:</b> X</li>
  <li><b>On Hold:</b> X</li>
  <li><b>Total activos:</b> X</li>
</ul>

<p><b>Horas semana (rango de fechas):</b></p>
<ul>
  <li>[Usuario A]: X.X hs — [tema]</li>
  <li>[Usuario B]: X.X hs — [tema]</li>
</ul>

<p><b>Alertas / Observaciones:</b></p>
<ul>
  <li>Tickets con más de 30 días sin movimiento</li>
  <li>Desequilibrios de horas por miembro</li>
  <li>WP sin responsable asignado</li>
  ...
</ul>
```

**Contenido OBLIGATORIO:**
- Distribución de tickets activos por status
- Horas registradas en OP para el período (por persona)
- Alertas sobre: tickets antiguos (>30 días), desequilibrios, WP sin owner
- NUNCA dejar esta sección vacía: incluir al menos resumen de tickets + horas

---

## 🚨 CHECKLIST ANTES DE PUBLICAR

Para cada POST, verificar:

- [ ] **Tiene 4 secciones** (ni más, ni menos)
- [ ] **Sección 1:** Estados de accionables previos (✅/⏳/🔴)
- [ ] **Sección 2:** Temas + nuevos accionables (con 📌 + @responsable + fecha)
- [ ] **Sección 3:** Acciones en OP (con [ ] checkboxes)
- [ ] **Sección 4:** Estado OP + horas + alertas
- [ ] Usa emojis correctos (✅ ⏳ 🔴 📌 🔧 💡)
- [ ] Enlaza WP con #ID (ej: #12345)
- [ ] Menciona responsables con @ (ej: @Felipe Julianes)
- [ ] Si transcript truncado, lo indica explícitamente
- [ ] No inventa información de la transcripción

---

## 📊 MÉTRICAS DE CALIDAD

Un POST "de excelencia" tiene:

✅ **Sección 1 completa:** Todos los accionables anteriores con estado actualizado  
✅ **Sección 2 detallada:** Temas concretos + accionables nuevos específicos  
✅ **Sección 3 accionable:** Acciones para ejecutar inmediatamente  
✅ **Sección 4 analítica:** Distribución de trabajo + alertas tempranas  

---

## 📌 ANTI-PATRONES (NUNCA HACER)

❌ Omitir la Sección 1 "porque no hay accionables previos"  
❌ Dejar la Sección 3 vacía sin justificación  
❌ Poner "sin datos" en la Sección 4  
❌ Inventar temas que no estaban en la transcripción  
❌ No mencionar si el transcript está truncado  
❌ Simplificar a 3 secciones "para ahorrar tiempo"  
❌ Copiar-pegar estructura de previas en posts  

---

## 🔄 FLUJO DE VALIDACIÓN AUTOMÁTICA

Antes de publicar cualquier POST, el agente DEBE:

1. Contar las secciones (debe ser = 4)
2. Verificar que Sección 1 tiene estados (✅/⏳/🔴)
3. Verificar que Sección 2 tiene temas + accionables con 📌
4. Verificar que Sección 3 tiene [ ] checkboxes
5. Verificar que Sección 4 tiene distribución + horas
6. Si algo falla → REHACER el POST antes de publicar

---

## 📝 PLANTILLA HTML LISTA PARA COPIAR

```html
<h2>📋 Post Weekly — [CLIENTE]</h2>
<p><b>Reunión:</b> [FECHA] | <b>Participantes:</b> [NOMBRES]</p>
<hr>

<h3>1. Estado de accionables de la reunión anterior</h3>
<ul>
<li>✅ [accionable] — Cerrado</li>
<li>⏳ [accionable] — Pendiente</li>
</ul>
<hr>

<h3>2. Temas tratados hoy y nuevos accionables</h3>
<p><b>Temas:</b></p>
<ul>
<li>[tema 1]</li>
<li>[tema 2]</li>
</ul>
<p><b>Nuevos accionables:</b></p>
<ul>
<li>📌 [tarea] — @[responsable] — [fecha]</li>
</ul>
<hr>

<h3>3. Modificaciones en OpenProject a realizar</h3>
<ul>
<li>[ ] [acción]</li>
</ul>
<hr>

<h3>4. Sugerencias adicionales sobre OpenProject</h3>
<p><b>Estado actual:</b></p>
<ul>
<li>New: X | In Progress: X | Total: X</li>
</ul>
<p><b>Horas:</b></p>
<ul>
<li>[Usuario]: X hs</li>
</ul>
<hr>
<p><i>Post generado automáticamente — 4 secciones</i></p>
```

---

## ⚠️ EXCEPCIÓN: CAB (sin proyecto en OP)

CAB no tiene proyecto en OpenProject. La Sección 4 debe indicar explícitamente:

```html
<h3>4. Sugerencias adicionales sobre OpenProject</h3>
<p><i>CAB no tiene proyecto asociado en OpenProject. 
Esta sección se omite por falta de datos.</i></p>
```

Para el resto de secciones, seguir formato normal.

---

**Este documento es la fuente de verdad para validar posts de weeklys.**  
**Si un post no cumple estas 4 secciones, no publicar — rehacer antes.**
