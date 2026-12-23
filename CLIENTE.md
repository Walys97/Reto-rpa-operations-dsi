# EL CLIENTE Y LA OPERACIÓN

## 3a. Escalamiento de las 7:50

**Para:** Dirección de Operaciones de Producto
**Asunto:** P1 Elite · Ampliar memoria de `ec2-prod-rpa-03` hoy · Cliente A

Necesito que amplíen la memoria de `ec2-prod-rpa-03` (hoy 16 GB) o muevan el bot a una instancia mayor, **hoy antes de las 2:00 p. m.**

Es un P1 de cliente Elite: `bot_radicacion_eps` lleva tres noches muriendo a mitad de ejecución, hay **1030 facturas sin radicar** y el Cliente A cierra facturación el **miércoles 21**.

Evidencia: la memoria sube a 91%, 96% y 99%, y a las 02:31 UTC el kernel mata el proceso con 15.5 GB de RSS sobre 16 GB. Los ~199 timeouts de base de datos posteriores son consecuencia de los reinicios, no la causa: antes del OOM el bot radicó 812 facturas contra esa misma base sin un error.

`bot_autorizaciones` (mismo cliente, Elite) ya duplicó su duración, de 22 a 44 minutos. **¿Corre en esa misma instancia?** Si es así, el mismo cambio cubre los dos y evitamos una segunda caída esta noche.

En paralelo abrí ticket al RPA Developer para que el bot procese el lote por bloques en vez de cargarlo completo, pero esa corrección no llega hoy.

Si ampliar hoy no es viable, díganme qué ventana tienen y con eso ajusto lo que le comprometo al cliente a las 11:00.

Walys Vera · Operaciones RPA

---

## 3b. Respuesta de las 8:00 a la coordinadora de facturación

**Para:** coordinacion.facturacion@[cliente-a].example
**Asunto:** RE: URGENTE - cuentas sin radicar

Buenos días,

Tiene toda la razón y le confirmo lo que ve: desde la noche del viernes el proceso automático de radicación se detiene a mitad de camino, y hay **1030 facturas pendientes** de radicar ante la EPS.

Ya sabemos por qué pasa. El servidor donde corre el proceso se queda sin memoria y el sistema lo detiene antes de que termine. No es un problema del portal de la EPS ni de la información que ustedes nos envían.

Lo más importante: **ninguna factura se perdió.** Todas están en espera y se radican en orden apenas el proceso vuelva a correr completo.

A las 7:50 escalé la ampliación del servidor al área que la ejecuta y dejé solicitado el ajuste de fondo con el equipo de desarrollo.

Todavía no tengo una hora confirmada de solución, y prefiero no darle una fecha que no pueda cumplir.

Le escribo de nuevo **hoy a las 11:00** con el estado, haya o no novedad, y con el plan para que ustedes alcancen el cierre del miércoles.

Quedo pendiente,
Walys Vera · Operaciones RPA · DSI Factory

---

## 3c. El reporte de las 11:00

**Para:** Coordinadora de facturación (chat)

Le cuento cómo vamos, como quedé de hacerlo.

La Dirección de Operaciones de Producto confirmó que **hoy** amplían la memoria del servidor. Todavía no me dan la hora exacta; apenas la tenga se la paso.

**Sobre poner a sus dos personas a radicar a mano: sí, hágalo, con una condición.** Que anoten en un archivo compartido el número de cada factura que radiquen manualmente.

El motivo es concreto: cuando el proceso automático se reanude, va a tomar las 1030 facturas que tiene en espera y las va a radicar todas. Si no sé cuáles hicieron ustedes a mano, la EPS recibe esas facturas dos veces, y desmontar una radicación duplicada cuesta más tiempo del que ganamos hoy.

Con esa lista yo las retiro de la cola antes de reanudar y no se duplica nada.

Les sugiero empezar por las facturas más antiguas y las de mayor valor, que son las que más pesan en el cierre del miércoles.

**Sobre el descuento en la factura del servicio: esa decisión no es mía y no quiero improvisarle una respuesta.** Ya la pasé a mi líder y al área comercial, que son quienes manejan el contrato y los acuerdos de nivel de servicio.

Lo que sí le dejo desde ya es el registro del incidente con horas, duración y causa, que es el soporte de cualquier revisión que ustedes pidan. Hoy mismo le confirmo quién la contacta y cuándo.

Mi próxima actualización es a las **2:00 p. m.**, o antes si me confirman la ampliación del servidor.

Walys Vera · Operaciones RPA · DSI Factory

---

### Qué decidí yo y qué consulté

**Qué decidí sola:** autorizar la radicación manual condicionada al registro de facturas, el criterio para priorizarlas (las más antiguas y las de mayor valor) y la hora de la próxima actualización.

**Qué consulté y con quién:** al RPA Developer, si al reanudar el bot reprocesa la cola completa; de esa respuesta sale la condición del registro. A mi líder y al área comercial, la pregunta del descuento en la factura.

**Por qué:** lo operativo es mi responsabilidad y lo resuelvo en el momento, porque hacerla esperar le cuesta el cierre. Lo contractual no lo es: una respuesta improvisada sobre si se cobra o no un servicio compromete a la empresa y no la puedo dar yo.
