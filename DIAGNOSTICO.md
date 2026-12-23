# DIAGNÓSTICO

Turno del lunes 19 de octubre de 2026, 7:30 a. m. (hora Colombia).

**Nota sobre zonas horarias.** El Anexo A está en UTC y el Anexo B fecha las
ejecuciones también en UTC (el Anexo C lo confirma: corte `2026-10-19 12:20 UTC
= 07:20 hora Bogotá`). Colombia es UTC−5. Por eso lo que el tablero llama
"17 de octubre" ocurrió la noche del **16** de octubre en Colombia. Los tres
días en 0% del tablero (17, 18 y 19 UTC) son las noches del 16, 17 y 18 en
Colombia, que es exactamente lo que ve la coordinadora cuando dice "tres días
sin movimiento".

## 1. ¿Qué pasó?

| UTC | Hora Colombia | Hecho |
|---|---|---|
| 2026-10-17 01:50:02 | 2026-10-16 20:50 | Arranca `run_id=8841`. Lote de 1842 facturas pendientes |
| 02:06:55 | 21:06 | 620 radicadas, ritmo 36/min (normal) |
| 02:14:08 | 21:14 | WARN memoria en `ec2-prod-rpa-03`: 91% |
| 02:22:40 | 21:22 | WARN memoria: 96% |
| 02:24:17 | 21:24 | WARN portal EPS degradado: 8.4 s (p50 habitual 1.2 s) |
| 02:26:03 | 21:26 | El ritmo cae a 11/min |
| 02:29:58 | 21:29 | WARN memoria: 99% (15.9 GB / 16 GB) |
| **02:31:14** | **21:31** | **Primer ERROR: el kernel mata el proceso python3 por falta de memoria** (OOM, 15.5 GB RSS). Última factura confirmada: FE-89013 |
| 02:31:15 – 03:02:19 | 21:31 – 22:02 | 5 reintentos del supervisor; ~199 errores idénticos de timeout contra `rpa-prod-db:5432` |
| 03:02:49 | 22:02 | FATAL: máximo de reintentos. Estado FAILED. **812 de 1842 radicadas** |
| 18 y 19 oct (UTC) | 17 y 18 oct | Mismo patrón. El bot no vuelve a completar una ejecución |
| 19 oct, 07:15 | — | Correo de la coordinadora de facturación |
| 19 oct 12:20 UTC | 07:20 | Corte del Anexo C: `q.radicacion.eps` con 1030 listos y **0 consumidores** |

## 2. Causa raíz (una sola)

**El bot de radicación agota la memoria de la instancia `ec2-prod-rpa-03`
(16 GB) y el kernel lo mata (OOM).** Carga el lote completo de 1842 facturas y
la memoria crece de forma sostenida —91%, 96%, 99%— hasta que el sistema
operativo termina el proceso.

Por qué lo demás es consecuencia y no causa:

- **Los ~199 timeouts contra la base de datos.** Son el 95% de los ERROR del
  log y parecen una caída de la base, pero durante los 41 minutos anteriores el
  bot radicó 812 facturas contra esa misma base sin un solo error. El primer
  timeout aparece 8 segundos después del OOM y todos los demás vienen siempre
  después de un reinicio del worker. Es el worker reiniciándose en una máquina
  sin memoria, no la base caída.
- **Los reinicios y el FATAL.** Son la política del supervisor (5 intentos),
  no un problema en sí.
- **La degradación del portal EPS (8.4 s).** Es anterior en el log al OOM por
  solo 7 minutos, pero posterior al inicio del problema de memoria: a las 02:14
  ya había 91% y a las 02:22, 96%; la alerta del portal es de las 02:24. Agrava
  la causa raíz (cada factura tarda más y se acumula más en memoria), pero no la
  precede. Además es externo: no lo controla DSI.
- **La caída del ritmo de 38/min a 11/min.** Síntoma del sistema sin memoria.
- **Los 1030 mensajes represados sin consumidor.** El consumidor
  (`consumer_tag=ctag-8841`) murió con el proceso y nunca volvió a suscribirse.

## 3. Agrupación de hallazgos

**Incidente 1 — Radicación caída (Cliente A, Elite).** Mismo incidente:
OOM + timeouts de base + FATAL + 3 días en 0% + `q.radicacion.eps` con 1030
listos y 0 consumidores. Justificación: una sola cadena causal y una sola hora
de inicio.

**Incidente 1b — Degradación de `bot_autorizaciones` (Cliente A, Elite).**
Probablemente el mismo incidente. Su duración promedio pasa de 22 min (promedio
de los tres primeros días) a 44 min el último: **+100%**, y el salto empieza
justo el 17 de octubre, el mismo día del OOM. `q.autorizaciones` tiene 268
mensajes represados con 1 h 12 min de antigüedad. La hipótesis es contención de
recursos en la misma instancia. *Dato que me falta:* los anexos no dicen en qué
instancia corre `bot_autorizaciones`. Se lo preguntaría a la Dirección de
Operaciones de Producto antes de afirmarlo; si corre en otra máquina, es un
incidente independiente.

**Incidente 2 — NIT rechazado (Cliente B, Critical). Independiente.**
`q.facturacion.electronica.dlq` con **3200 mensajes, todos con
`BUSINESS_RULE_INVALID_NIT`**, desde el 2026-10-15 10:04 UTC. Es una regla de
negocio (el NIT del prestador no coincide con el registrado ante la EPS), no
infraestructura: otra causa, otro cliente, otra fecha de inicio y ningún error
de memoria asociado.

**Incidente 3 — Informes internos (DSI interno, Standard). Independiente.**
`TEMPLATE_RENDER_ERROR: plantilla 'resumen_v2' no encontrada`, desde el 14 de
octubre. Falla intermitente (el 15 sí corrió), lo que apunta a un despliegue
parcial: la plantilla existe en unos workers y en otros no.

## 4. Qué parece un problema y no lo es / qué no lo parece y sí lo es

**Parece y no es:**

- **`bot_kardex_medicamentos` con 0% de éxito el 17 y el 18.** Esos dos días
  son sábado y domingo (verificado con código) y su schedule es lunes a viernes:
  `ejecuciones_esperadas = 0`. El 0% es un defecto del tablero, que debería
  mostrar "no aplica". El lunes 19 corrió normal.
- **La avalancha de timeouts de base de datos.** Explicado en el punto 2.

**No parece y sí es:**

- **`bot_facturacion_electronica` con 92%.** Un 92% se lee como "aceptable",
  pero el tablero cuenta *ejecuciones*, no facturas: detrás hay **3200 facturas
  rechazadas** de un cliente Critical, acumuladas durante 4 días, en una cola
  dead-letter con **0 consumidores**. Nadie las está mirando. En impacto real
  sobre la cartera del cliente, esto pesa más que el 8% de ejecuciones fallidas.
- **`bot_autorizaciones` con 100% de éxito.** Cumple, pero tarda el doble. Es
  la única señal temprana que hay de que la instancia sigue corta de memoria, y
  el tablero no la muestra porque solo vigila la tasa de éxito.
- **La duración promedio de radicación.** Sigue en ~71 min los días fallidos
  (71, 72, 71), igual que los días buenos (71, 69, 74). Por duración el bot "se
  ve normal" aunque no radique nada: muere siempre cerca del minuto 72.

## 5. Cómo lo comprobé

| Hipótesis | Cómo la puse a prueba | Resultado |
|---|---|---|
| **La causa raíz es el OOM y no la base de datos** | Si la base fuera la causa, habría timeouts *antes* del OOM. Conté los ERROR del log por tipo y los ordené en el tiempo con el script | 0 errores de base antes de las 02:31:14; todos después. El OOM reporta 15.5 GB de RSS sobre 16 GB de RAM. **Confirmada** |
| **La cola represada es el mismo incidente** | Comparé el faltante de la ejecución con el tamaño de la cola: 1842 − 812 | **= 1030, exactamente los mensajes listos** de `q.radicacion.eps`. Además, la antigüedad del mensaje más viejo (2 d 9 h desde el corte de las 12:20 UTC) da 2026-10-17 03:20 UTC, a minutos del FATAL de las 03:02. **Confirmada** |
| **El 0% de kardex no es una falla** | Calculé el día de la semana del 17 y 18 de octubre de 2026 con código y los crucé con `ejecuciones_esperadas` | Sábado y domingo, con 0 ejecuciones esperadas. **Falso positivo del tablero** |
| **Autorizaciones se está degradando** | Calculé el promedio de los tres primeros días contra el último para cada bot | Solo `bot_autorizaciones` supera el umbral: 22,0 → 44 min = **+100%**. Los demás quedan entre −40% y +20%. **Confirmada** |

## Datos que me faltan y a quién se los pediría

1. **En qué instancia corre `bot_autorizaciones`** → Dirección de Operaciones
   de Producto. Define si el incidente 1b es el mismo incidente o uno aparte.
2. **Si el `diario 02:00` del tablero está en UTC o en hora de Colombia**: el
   scheduler dispara a las 01:50 UTC → quien administre el scheduler / RPA
   Developer. Importa para saber a qué hora exacta se le promete al cliente la
   radicación.
3. **Si el NIT del prestador del Cliente B cambió el 15 de octubre o nunca
   estuvo registrado ante la EPS** → Cliente B y RPA Developer.
4. **Si la plantilla `resumen_v2` se renombró o se borró en un despliegue** →
   RPA Developer.
