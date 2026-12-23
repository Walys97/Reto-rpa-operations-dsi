#!/usr/bin/env python3
"""
Alertas de turno - DSI Factory.

El tablero actual solo vigila la tasa de exito. Por eso tres problemas reales
pasaron dias sin que nadie los viera, y a cambio genera un falso positivo cada
fin de semana. Este chequeo agrega las reglas que faltan y calla las que
sobran.

Devuelve codigo de salida 1 si hay alguna alerta P1, para poder engancharlo a
un programador de tareas al abrir cada turno y que avise solo.

    python alertas_turno.py [carpeta_de_anexos]

Solo biblioteca estandar. Los umbrales estan en reglas_alertas.json.
"""

import json
import os
import re
import sys

import resumen_turno as rt

ARCHIVO_REGLAS = "reglas_alertas.json"
ORDEN = {"P1": 0, "P2": 1, "P3": 2}

# El anexo C trae la antiguedad como texto: "2 dias 9 horas", "3 minutos".
RE_EDAD = re.compile(r"(\d+)\s*(dias?|horas?|minutos?)")


def edad_en_horas(texto):
    """Convierte la antiguedad del anexo C a horas. Devuelve None si la cola
    no trae dato (el anexo pone un guion cuando esta vacia)."""
    total = 0.0
    encontrado = False
    for cantidad, unidad in RE_EDAD.findall(texto):
        cantidad = int(cantidad)
        encontrado = True
        if unidad.startswith("dia"):
            total += cantidad * 24
        elif unidad.startswith("hora"):
            total += cantidad
        else:
            total += cantidad / 60
    return total if encontrado else None


def cargar_reglas(ruta=ARCHIVO_REGLAS):
    with open(ruta, encoding="utf-8") as f:
        return json.load(f)


def evaluar(carpeta="anexos", reglas=None):
    """Devuelve la lista de alertas. Cada alerta es un diccionario con
    prioridad, regla, objeto y detalle."""
    reglas = reglas or cargar_reglas()
    alertas = []

    filas = rt.leer_tablero(os.path.join(carpeta, "anexo_b.csv"))
    colas = rt.leer_colas(os.path.join(carpeta, "anexo_c.txt"))
    nivel_de = {f["bot"]: f["nivel_servicio"] for f in filas}
    prioridad_de = reglas["prioridad_por_nivel_servicio"]

    # Regla 1. Cola de trabajo con mensajes y sin nadie que los consuma.
    # Es la que habria detectado la caida de radicacion esa misma noche:
    # el consumidor muere con el proceso y la cola queda huerfana.
    r = reglas["cola_sin_consumidor"]
    if r["activa"]:
        for c in colas:
            if (not c["cola"].endswith(".dlq")
                    and c["mensajes_listos"] >= r["mensajes_minimos"]
                    and c["consumidores"] == 0):
                alertas.append({
                    "prioridad": r["prioridad"],
                    "regla": "cola_sin_consumidor",
                    "objeto": c["cola"],
                    "detalle": "{} mensajes esperando, 0 consumidores, el mas antiguo lleva {}".format(
                        c["mensajes_listos"], c["edad_mensaje_mas_antiguo"]),
                })

    # Regla 2. Dead-letter que crece sin que nadie la revise.
    r = reglas["dlq_acumulada"]
    if r["activa"]:
        for c in colas:
            if c["cola"].endswith(".dlq") and c["mensajes_listos"] >= r["mensajes_minimos"]:
                alertas.append({
                    "prioridad": r["prioridad"],
                    "regla": "dlq_acumulada",
                    "objeto": c["cola"],
                    "detalle": "{} mensajes descartados, el mas antiguo lleva {}".format(
                        c["mensajes_listos"], c["edad_mensaje_mas_antiguo"]),
                })

    # Regla 3. Duracion al alza aunque la tasa de exito siga en 100%.
    # Es la unica senal temprana que existe hoy.
    r = reglas["duracion_al_alza"]
    if r["activa"]:
        for d in rt.bots_que_se_degradan(filas, r["umbral_pct"]):
            alertas.append({
                "prioridad": r["prioridad"],
                "regla": "duracion_al_alza",
                "objeto": d["bot"],
                "detalle": "{} min -> {} min ({:+.1f}%) con 100% de exito".format(
                    d["promedio_3_dias"], d["ultimo_dia"], d["variacion_pct"]),
            })

    # Regla 4. Tasa de exito baja, agrupada por bot y con la prioridad del
    # nivel de servicio contratado. Ignora los dias sin ejecuciones
    # esperadas: ahi esta el falso positivo del fin de semana.
    r = reglas["tasa_exito_baja"]
    if r["activa"]:
        por_bot = {}
        for f in rt.dias_con_fallas(filas):
            por_bot.setdefault(f["bot"], []).append(f["fecha"])
        for bot, fechas in sorted(por_bot.items()):
            alertas.append({
                "prioridad": prioridad_de.get(nivel_de.get(bot, ""), "P3"),
                "regla": "tasa_exito_baja",
                "objeto": bot,
                "detalle": "{} dias bajo 100% ({} a {}), nivel {}".format(
                    len(fechas), min(fechas), max(fechas), nivel_de.get(bot, "?")),
            })

    # Regla 5. Cola que se esta atrasando aunque tenga consumidores.
    # Las reglas anteriores solo ven una cola cuando se queda sin consumidor.
    # q.autorizaciones tiene dos y aun asi acumula 268 mensajes: entra mas
    # trabajo del que alcanza a salir. Ninguna otra regla la ve.
    r = reglas.get("cola_atrasada", {})
    if r.get("activa"):
        for c in colas:
            if c["cola"].endswith(".dlq") or c["consumidores"] == 0:
                continue  # esos casos ya los cubren las reglas 1 y 2
            if c["mensajes_listos"] == 0:
                continue
            horas = edad_en_horas(c["edad_mensaje_mas_antiguo"])
            if horas is not None and horas > r["horas_maximas"]:
                alertas.append({
                    "prioridad": r["prioridad"],
                    "regla": "cola_atrasada",
                    "objeto": c["cola"],
                    "detalle": "{} mensajes con {} de atraso pese a tener {} consumidor(es)".format(
                        c["mensajes_listos"], c["edad_mensaje_mas_antiguo"],
                        c["consumidores"]),
                })

    alertas.sort(key=lambda a: (ORDEN.get(a["prioridad"], 9), a["objeto"]))
    return alertas


def main(carpeta="anexos"):
    for nombre in ("anexo_b.csv", "anexo_c.txt"):
        if not os.path.exists(os.path.join(carpeta, nombre)):
            print("No encuentro " + os.path.join(carpeta, nombre))
            return 2

    alertas = evaluar(carpeta)
    print("ALERTAS DE TURNO - {} alerta(s)".format(len(alertas)))
    print("-" * 70)
    if not alertas:
        print("Sin alertas.")
    for a in alertas:
        print("{}  {:<22} {}".format(a["prioridad"], a["regla"], a["objeto"]))
        print("    {}".format(a["detalle"]))
    print("-" * 70)

    hay_p1 = any(a["prioridad"] == "P1" for a in alertas)
    print("Codigo de salida: {}".format(1 if hay_p1 else 0))
    return 1 if hay_p1 else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "anexos"))
