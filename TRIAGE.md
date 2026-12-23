# TRIAGE Y DECISIÓN

Turno del lunes 19 de octubre, 7:30 a. m. Criterio de prioridad: nivel de
servicio contratado (Anexo C, parte 5: Elite > Critical > Standard > Standby),
corregido por impacto real sobre el cliente y por la fecha de su cierre de
facturación.

## 1. Prioridades

| # | Hallazgo | Cliente / Nivel | Prioridad | Justificación | Orden |
|---|---|---|---|---|---|
| H1 | `bot_radicacion_eps` caído desde el 17-oct 02:31 UTC. 1030 facturas represadas, cola sin consumidores | Cliente A / **Elite** | **P1** | Nivel más alto contratado, servicio detenido por completo durante 3 días y cierre de facturación del cliente el miércoles 21. Es el único hallazgo con fecha límite externa | 1.º |
| H2 | `bot_autorizaciones` con duración +100% (22 → 44 min) y 268 mensajes represados | Cliente A / **Elite** | **P2** | Nivel Elite, pero todavía cumple (100% de éxito). Es la señal de que la instancia sigue corta de memoria: si no se atiende, se convierte en un segundo P1 | 2.º |
| H3 | 3200 facturas en `q.facturacion.electronica.dlq`, todas por `BUSINESS_RULE_INVALID_NIT`, acumuladas desde el 15-oct | Cliente B / **Critical** | **P2** | Nivel por debajo de Elite y el bot sigue corriendo, pero el daño real es grande y lleva 4 días sin que nadie lo mire. No lo resuelve DSI sola: depende de corregir el NIT ante la EPS | 3.º |
| H4 | `bot_informes_internos` fallando desde el 14-oct por `TEMPLATE_RENDER_ERROR` | DSI interno / **Standard** | **P3** | Nivel más bajo, sin cliente externo afectado y sin impacto en cartera. Lleva más días fallando que todo lo demás, y aun así va de último | 4.º |
| — | `bot_kardex_medicamentos` en 0% el 17 y 18 | Cliente C / Standard | **No es incidente** | Sábado y domingo, con 0 ejecuciones esperadas. Falso positivo del tablero | — |

**Por qué H2 va antes que H3 aunque H3 afecte más facturas.** No es solo
prioridad, es economía de acciones: H1 y H2 se resuelven con el mismo ticket de
infraestructura. Atender H2 en ese momento no cuesta tiempo adicional y evita
una segunda caída. H3 exige abrir un frente distinto, con el cliente y con el
desarrollador, y ninguna acción mía de las primeras dos horas lo resuelve.

## 2. Plan de las primeras dos horas (7:30 – 9:30)

| Hora | Qué hago | Por qué |
|---|---|---|
| 7:30 – 7:40 | Confirmar el estado **ahora**: si hay alguna ejecución en curso, consumidores en `q.radicacion.eps` y memoria actual de `ec2-prod-rpa-03` | Los anexos son de las 07:20. Antes de escalar necesito saber si el cuadro sigue igual |
| 7:40 – 7:50 | Abrir el incidente P1 con la línea de tiempo, la causa raíz y la evidencia del diagnóstico | Sin ticket no hay trazabilidad ni reloj de SLA corriendo |
| **7:50** | **Escalar a la Dirección de Operaciones de Producto**: ampliar la memoria de la instancia o moverla a una de mayor tamaño (mensaje 3a de `CLIENTE.md`) | La infraestructura se escala en coordinación con ellos. No es mi alcance y es el único camino para que el bot vuelva a correr completo |
| 7:50 – 7:55 | Abrir ticket al **RPA Developer**: procesar el lote por bloques en vez de cargar las 1842 facturas en memoria | Es la solución de fondo. La operación no modifica código: va por ticket |
| **8:00** | **Responder a la coordinadora de facturación** (mensaje 3b) y comprometer la siguiente actualización a las 11:00 | Lleva 45 minutos esperando y su equipo está parado. Un cliente informado deja de escalar |
| 8:00 – 8:30 | Verificar con el desarrollador si se puede relanzar el bot con un lote reducido **sin tocar código**, y confirmar que las 1030 facturas de la cola no se pierden ni se duplican al reanudar | Es el único alivio posible antes de que amplíen la memoria |
| 8:30 – 9:00 | H3: confirmar cuál es el NIT con el que el bot está radicando y cuál tiene registrado la EPS. Abrir caso con el Cliente B y ticket al desarrollador. Dejar la DLQ intacta | Sin saber cuál de los dos NIT está mal, cualquier reproceso genera 3200 rechazos nuevos |
| 9:00 – 9:20 | H2: documentar la degradación de autorizaciones **en el mismo ticket de infraestructura** y confirmar en qué instancia corre | Dato que me falta y que decide si es el mismo incidente |
| 9:20 – 9:30 | H4: ticket al desarrollador por la plantilla `resumen_v2`, prioridad baja | Queda registrado sin desplazar lo urgente |

**Cuándo escalo y a quién.** A la Dirección de Operaciones de Producto a las
7:50, por el canal del incidente. Si a las **9:30** no tengo respuesta, subo al
líder técnico por teléfono, no por escrito: el cierre del cliente es el
miércoles y cada hora perdida son facturas que no entran a la EPS. Si a las
11:00 sigue sin resolverse, el reporte proactivo al cliente deja de ser una
cortesía y pasa a ser obligatorio.

## 3. Qué NO voy a hacer

- **No reinicio ni redimensiono la instancia por mi cuenta.** La
  infraestructura se coordina con la Dirección de Operaciones de Producto. Creer
  que sé cuál es el cambio no me da la autorización para hacerlo.
- **No modifico el código del bot.** El equipo de operación no modifica
  código; eso lo ejecuta el RPA Developer previo ticket.
- **No reproceso ni purgo los 3200 mensajes de la DLQ.** Todos fallan por la
  misma regla de negocio: reencolarlos sin corregir el NIT produce 3200 rechazos
  nuevos y borra la evidencia de cuándo y por qué empezó.
- **No vacío `q.radicacion.eps`.** Esos 1030 mensajes *son* las facturas
  pendientes del cliente. La cola represada no es basura: es lo único que
  garantiza que no se pierda el trabajo.
- **No reinicio el bot en bucle a ver si pega.** El supervisor ya hizo 5
  reintentos por ejecución durante tres días. Repetir lo que ya falló 15 veces
  solo gasta la mañana.
- **No le prometo a la coordinadora una hora de solución.** No depende de mí:
  depende de un cambio de infraestructura que todavía no tiene fecha. Prometer
  una hora y fallarla cuesta más que decir "le confirmo a las 11:00".
- **No me pongo a radicar manualmente en el portal de la EPS.** No tengo
  autorización para operar con las credenciales del cliente ni para manipular
  datos de pacientes fuera del proceso automatizado.
- **No persigo primero el bot de informes internos** aunque lleve más días
  fallando. Es interno, es Standard y nadie depende de él para facturar.

## 4. La llamada que nadie contesta

Son las 3 de la mañana, el bot Elite sigue caído, el workaround del runbook no
sirve y llevo 40 minutos sin respuesta del desarrollador, el líder técnico y la
dirección de operaciones.

**Qué hago.** Dejo de intentar resolverlo y paso a contener. Verifico que la
cola conserva los mensajes y que no se está perdiendo trabajo, que es lo único
irreversible que hay en juego. Detengo los reintentos automáticos si están
generando ruido sin resultado. Sigo el árbol de escalamiento hasta agotarlo:
segundo intento por un canal distinto al primero (si la matriz de guardia tiene
teléfono personal o un contacto de respaldo, lo uso; si hay soporte 24/7 del
proveedor de infraestructura, abro caso ahí). Y dejo todo listo para que quien
llegue a primera hora resuelva en minutos y no en horas: ticket con la línea de
tiempo, la causa raíz, lo que ya probé y el cambio exacto que hace falta.
Al cliente no lo llamo a las 3 a. m., pero le dejo escrito el estado y la
decisión para que lo encuentre al abrir, porque su cierre es en dos días y no
puede enterarse a las 10 de la mañana.

**Qué no hago bajo ninguna circunstancia.** No toco código ni configuración de
producción sin autorización, aunque esté convencida de cuál es el arreglo. No
reinicio ni redimensiono la instancia por mi cuenta. No purgo colas para
"limpiar". No uso credenciales que no son mías ni accesos que no me
corresponden. No le prometo al cliente una hora de solución que no puedo
sostener. Y no dejo de registrar lo que hice por estar apurada.

**Qué dejo registrado.** La hora, el canal y la persona de cada intento de
contacto. Qué apliqué del runbook y qué resultado dio. Qué decidí **no** hacer y
por qué, que es lo que va a revisar quien audite el incidente. El estado de las
colas al cerrar mi turno. Y qué necesito, de quién y para cuándo.

**Dónde pongo el límite.** Me muevo con libertad en todo lo reversible y dentro
de mi rol: diagnosticar, contener, escalar, informar, documentar. No cruzo a lo
que requiere la autorización de otro rol, aunque eso cueste horas, porque en
sistemas de clínicas un arreglo no autorizado a las 3 de la mañana puede
convertir una caída en pérdida de datos. Lo que sí hago es que esas horas no
salgan gratis: quedan escritas, con nombre y hora, para que la próxima vez el
árbol de escalamiento tenga un eslabón más.
