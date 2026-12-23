# BITÁCORA DE USO DE IA

## Qué herramienta usé y de qué forma

Usé **Claude (Anthropic) en modo chat**, desde la aplicación web, no como agente
con acceso al repositorio. El repositorio, los commits y la ejecución del código
los hice yo en mi máquina; la IA no tuvo acceso a mis archivos ni a mi cuenta de
GitHub. Por eso en la raíz no hay archivo de instrucciones tipo `AGENTS.md`: no
hubo agente que instruir. La copia de la sesión está en `ia/sesiones/`.

## Qué tareas le delegué y cómo las dividí

Dividí el reto en las partes del enunciado y fui una por una, sin pasar a la
siguiente hasta cerrar la anterior con un commit:

1. Lectura cruzada de los tres anexos y construcción de la línea de tiempo.
2. Redacción del diagnóstico, el triage y los tres mensajes.
3. Escritura del script, las pruebas y la mejora de la Parte 5.
4. Verificación de cada número contra los anexos.

La delegación fue alta en redacción y en código. Lo que no delegué fue el orden
de trabajo, la decisión de qué entra y qué no en la entrega, y la ejecución y
comprobación en mi máquina.

## Cómo verifiqué cada entrega

- **Los números, con el propio código.** No acepté ninguna cifra afirmada: el
  +100% de `bot_autorizaciones`, la exclusión del fin de semana de kardex y la
  coincidencia entre las 1030 facturas faltantes y los 1030 mensajes de la cola
  salen de calcularlas, y quedaron fijadas en pruebas automáticas.
- **El script y las pruebas, corriéndolos yo.** Las 12 pruebas pasan en mi
  máquina, con mi versión de Python y mi sistema operativo, no solo donde las
  escribió la IA.
- **Los límites del enunciado, contándolos.** Cada archivo tiene un máximo de
  líneas y los revisé uno por uno.
- **Las conclusiones, pidiendo la evidencia.** Para cada afirmación del
  diagnóstico exigí de qué línea del anexo sale. Lo que no tenía respaldo quedó
  escrito como hipótesis o como dato faltante, no como hallazgo.

## Qué me entregó mal y cómo me di cuenta

- **`MEJORA.md` llegó con 31 líneas y el enunciado pide máximo 20.** Me di
  cuenta contándolas. El texto estaba bien, pero incumplía la instrucción, y eso
  en una entrega se castiga igual. Hubo que reescribirlo.
- **Tendencia a agrupar hallazgos con más seguridad de la que da el dato.** La
  degradación de `bot_autorizaciones` se leía como parte del mismo incidente,
  pero los anexos **no dicen** en qué instancia corre ese bot. Lo bajé a
  hipótesis y lo dejé en la lista de datos que pediría, porque el enunciado
  avisa que inventar un dato cuesta más que no tenerlo.
- **La copia de la sesión traía los anexos completos.** Guardarla tal cual en un
  repositorio público habría publicado los datos de paciente. La recorté antes
  de subirla.

## Qué decidí sin consultarle

- Crear el repositorio público desde el principio, con el `.gitignore` en el
  **primer** commit, antes de copiar los anexos. El orden fue decisión mía y es
  lo que garantiza que el log con datos de paciente nunca estuvo expuesto.
- Hacer un commit por parte, con mensajes que explican qué y por qué.
- En el triage, atender la degradación de autorizaciones antes que las 3200
  facturas rechazadas, aunque esas últimas sean más: las dos primeras se
  resuelven con el mismo ticket de infraestructura.
- En el reporte de las 11:00, autorizar la radicación manual con la condición de
  registrar cada factura, y **no** responder la pregunta del descuento en la
  factura del servicio, por ser contractual y no operativa.
- Recortar los anexos de la copia de la sesión antes de publicarla.

## Qué hice con los datos de pacientes antes de darle los anexos

Lo cuento como pasó, no como me habría gustado que pasara. **Pegué los anexos
completos en el chat, con los dos registros de paciente sin enmascarar.** No los
revisé antes de enviarlos. Los datos son sintéticos, pero el enunciado pide
tratarlos como reales y, tratados como reales, eso es una fuga a un tercero.

Lo noté cuando empecé la Parte 4, que es justo la que pide enmascarar. A partir
de ahí cambié tres cosas: trabajé con las líneas enmascaradas, dejé los anexos
fuera del control de versiones antes de copiarlos a la carpeta, y escribí la
prueba de enmascaramiento **sin un solo dato real dentro**: lee los valores del
anexo en tiempo de ejecución y comprueba que no aparezcan en la salida. Si los
hubiera escrito en la prueba, el dato que quería proteger habría terminado
publicado en GitHub.

Lo que haría distinto, y es la lección que me llevo: el enmascaramiento va
**antes** de pegar, no después. Dos minutos de revisión previa habrían evitado
el único error real de esta entrega.

## Tres reglas

Para alguien que entra mañana a un equipo que usa agentes de IA para operar
sistemas en producción de clínicas:

**1. Lo que se le puede delegar: todo lo que sea reversible y verificable.**
Leer logs, cruzar tableros, proponer hipótesis, redactar borradores, escribir
código que tú vas a correr y revisar. La prueba es simple: si te entrega algo
mal y lo detectas con una prueba o con una lectura, se puede delegar.

**2. Lo que nunca: actuar sobre producción y hablar por la empresa.** Un agente
no reinicia servidores, no modifica código en vivo, no purga colas, no borra
mensajes, no envía correos al cliente y no compromete plazos, costos ni
descuentos. Y no recibe datos de paciente: lo que sale hacia una IA sale
enmascarado, siempre, aunque te digan que son datos de prueba.

**3. Lo que verificas antes de actuar sobre algo que te entregó: de dónde sale
cada número.** Para cada afirmación, qué línea del anexo o qué cálculo la
sostiene. Si no lo sabes, no es una conclusión, es una hipótesis, y así se
escribe. Una conclusión que no puedes defender frente a un cliente a las 3 de la
mañana no debería estar en tu reporte, la haya escrito una IA o la hayas escrito
tú.
