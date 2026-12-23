#!/usr/bin/env python3
"""
Resumen de turno para RPA Operations - DSI Factory.

Lee los tres anexos y entrega el resumen que necesito al abrir el turno:
niveles del log, primer error, lineas con datos de paciente enmascaradas,
bots que se estan degradando, dias con fallas y colas en riesgo.

Solo biblioteca estandar. Uso:
    python resumen_turno.py [carpeta_de_anexos]
Por defecto busca los anexos en ./anexos/
"""

import csv
import os
import re
import sys
from collections import Counter
from datetime import datetime, timedelta, timezone

# Colombia no tiene horario de verano: siempre UTC-5.
TZ_COLOMBIA = timezone(timedelta(hours=-5))
NIVELES = ["DEBUG", "INFO", "WARN", "ERROR", "FATAL"]

# Una linea del log: "2026-10-17 02:31:14 UTC ERROR [kernel] mensaje"
RE_LINEA = re.compile(
    r"^(?P<fecha>\d{4}-\d{2}-\d{2}) (?P<hora>\d{2}:\d{2}:\d{2}) UTC\s+"
    r"(?P<nivel>DEBUG|INFO|WARN|ERROR|FATAL)\s+(?P<resto>.*)$"
)
# Nota del log que avisa cuantas lineas identicas se omitieron.
RE_OMITIDAS = re.compile(r"\[\.\.\.\s*(\d+)\s+lineas identicas", re.IGNORECASE)

# Campos con datos de paciente que hay que tapar antes de imprimir nada.
RE_PACIENTE_ID = re.compile(r"(paciente_id=)(\d+)")
RE_NOMBRE = re.compile(r'(nombre=)"([^"]*)"')
RE_DX = re.compile(r"(dx=)([A-Za-z]\d+(?:\.\d+)?)")


# --------------------------------------------------------------------------
# Enmascaramiento
# --------------------------------------------------------------------------

def enmascarar(texto):
    """Tapa documento, nombre y diagnostico. Deja el numero de factura y el
    valor, que no identifican a nadie y si sirven para operar."""
    texto = RE_PACIENTE_ID.sub(r"\1[DOCUMENTO OCULTO]", texto)
    texto = RE_NOMBRE.sub(r'\1"[NOMBRE OCULTO]"', texto)
    texto = RE_DX.sub(lambda m: m.group(1) + m.group(2)[0] + "**", texto)
    return texto


def tiene_datos_paciente(texto):
    return bool(
        RE_PACIENTE_ID.search(texto)
        or RE_NOMBRE.search(texto)
        or RE_DX.search(texto)
    )


# --------------------------------------------------------------------------
# Anexo A - log
# --------------------------------------------------------------------------

def leer_log(ruta):
    with open(ruta, encoding="utf-8") as f:
        return f.read().splitlines()


def contar_niveles(lineas):
    conteo = Counter()
    for linea in lineas:
        m = RE_LINEA.match(linea)
        if m:
            conteo[m.group("nivel")] += 1
    return conteo


def lineas_omitidas(lineas):
    """El log avisa que omitio N lineas identicas. Si no lo contamos, el
    numero de errores que reportamos queda corto."""
    for linea in lineas:
        m = RE_OMITIDAS.search(linea)
        if m:
            return int(m.group(1))
    return 0


def primer_error(lineas):
    """Devuelve (momento_utc, momento_colombia, texto) del primer ERROR."""
    for linea in lineas:
        m = RE_LINEA.match(linea)
        if m and m.group("nivel") == "ERROR":
            utc = datetime.strptime(
                m.group("fecha") + " " + m.group("hora"), "%Y-%m-%d %H:%M:%S"
            ).replace(tzinfo=timezone.utc)
            return utc, utc.astimezone(TZ_COLOMBIA), m.group("resto")
    return None, None, None


def lineas_con_paciente(lineas):
    return [linea for linea in lineas if tiene_datos_paciente(linea)]


# --------------------------------------------------------------------------
# Anexo B - tablero de ejecuciones
# --------------------------------------------------------------------------

def leer_tablero(ruta):
    with open(ruta, encoding="utf-8") as f:
        filas = list(csv.DictReader(f))
    for fila in filas:
        fila["ejecuciones_esperadas"] = int(fila["ejecuciones_esperadas"])
        fila["duracion_promedio_min"] = float(fila["duracion_promedio_min"])
        fila["tasa_exito_num"] = float(fila["tasa_exito"].replace("%", ""))
    return filas


def bots_que_se_degradan(filas, umbral_pct=50.0):
    """Bots cuya duracion del ultimo dia supera en mas del umbral al promedio
    de sus tres primeros dias."""
    por_bot = {}
    for fila in filas:
        por_bot.setdefault(fila["bot"], []).append(fila)

    resultado = []
    for bot, dias in sorted(por_bot.items()):
        dias.sort(key=lambda f: f["fecha"])
        if len(dias) < 4:
            continue
        base = sum(d["duracion_promedio_min"] for d in dias[:3]) / 3
        ultimo = dias[-1]["duracion_promedio_min"]
        if base == 0:
            continue
        variacion = (ultimo - base) / base * 100
        if variacion > umbral_pct:
            resultado.append({
                "bot": bot,
                "nivel_servicio": dias[0]["nivel_servicio"],
                "promedio_3_dias": round(base, 1),
                "ultimo_dia": ultimo,
                "variacion_pct": round(variacion, 1),
            })
    return resultado


def dias_con_fallas(filas):
    """Dias con tasa de exito bajo 100%, sin contar los dias en que no se
    esperaba ninguna ejecucion (fines de semana de los bots L-V)."""
    return [
        {
            "fecha": f["fecha"],
            "bot": f["bot"],
            "cliente": f["cliente"],
            "nivel_servicio": f["nivel_servicio"],
            "tasa_exito": f["tasa_exito"],
        }
        for f in filas
        if f["ejecuciones_esperadas"] > 0 and f["tasa_exito_num"] < 100
    ]


# --------------------------------------------------------------------------
# Anexo C - estado de colas
# --------------------------------------------------------------------------

def leer_colas(ruta):
    """Lee la tabla de colas de la PARTE 1 del anexo C."""
    colas = []
    dentro = False
    with open(ruta, encoding="utf-8") as f:
        for linea in f:
            if "PARTE 1" in linea:
                dentro = True
                continue
            if dentro and "PARTE 2" in linea:
                break
            if not dentro:
                continue
            partes = linea.split()
            if len(partes) < 4 or not partes[0].startswith("q."):
                continue
            colas.append({
                "cola": partes[0],
                "mensajes_listos": int(partes[1]),
                "sin_confirmar": int(partes[2]),
                "consumidores": int(partes[3]),
                "edad_mensaje_mas_antiguo": " ".join(partes[4:]) or "-",
            })
    return colas


def colas_en_riesgo(colas, umbral_dlq=100):
    """Colas de trabajo con mensajes esperando y nadie que los consuma, y
    colas dead-letter por encima del umbral."""
    sin_consumidor = [
        c for c in colas
        if not c["cola"].endswith(".dlq")
        and c["mensajes_listos"] > 0
        and c["consumidores"] == 0
    ]
    dlq_grandes = [
        c for c in colas
        if c["cola"].endswith(".dlq") and c["mensajes_listos"] > umbral_dlq
    ]
    return sin_consumidor, dlq_grandes


# --------------------------------------------------------------------------
# Salida
# --------------------------------------------------------------------------

def imprimir(texto=""):
    # Todo lo que sale por pantalla pasa por el enmascarador, aunque ya venga
    # limpio. Es mas barato tapar dos veces que filtrar una.
    print(enmascarar(str(texto)))


def main(carpeta="anexos"):
    ruta_a = os.path.join(carpeta, "anexo_a.log")
    ruta_b = os.path.join(carpeta, "anexo_b.csv")
    ruta_c = os.path.join(carpeta, "anexo_c.txt")

    for ruta in (ruta_a, ruta_b, ruta_c):
        if not os.path.exists(ruta):
            print("No encuentro " + ruta)
            print("Pasa la carpeta como argumento: python resumen_turno.py <carpeta>")
            return 1

    lineas = leer_log(ruta_a)

    imprimir("=" * 70)
    imprimir("RESUMEN DE TURNO - bot_radicacion_eps y tablero general")
    imprimir("=" * 70)

    # 1. Niveles del log y primer error
    imprimir()
    imprimir("1. ANEXO A - LINEAS POR NIVEL")
    conteo = contar_niveles(lineas)
    for nivel in NIVELES:
        imprimir("   {:<6} {:>4}".format(nivel, conteo.get(nivel, 0)))
    omitidas = lineas_omitidas(lineas)
    if omitidas:
        imprimir("   Nota: el log declara {} lineas ERROR identicas omitidas.".format(omitidas))
        imprimir("   Total real estimado de ERROR: {}".format(conteo.get("ERROR", 0) + omitidas))

    utc, col, texto = primer_error(lineas)
    imprimir()
    imprimir("   Primer ERROR")
    if utc:
        imprimir("   UTC      : " + utc.strftime("%Y-%m-%d %H:%M:%S"))
        imprimir("   Colombia : " + col.strftime("%Y-%m-%d %H:%M:%S") + "  (UTC-5)")
        imprimir("   Detalle  : " + texto)
    else:
        imprimir("   No hay lineas ERROR en el log.")

    # 2. Datos de paciente enmascarados
    imprimir()
    imprimir("2. ANEXO A - LINEAS CON DATOS DE PACIENTE (ENMASCARADAS)")
    sensibles = lineas_con_paciente(lineas)
    imprimir("   Encontradas: {}".format(len(sensibles)))
    for linea in sensibles:
        imprimir("   " + linea)

    # 3. Bots que se degradan
    imprimir()
    imprimir("3. ANEXO B - BOTS CON DURACION AL ALZA (>50% vs. sus 3 primeros dias)")
    degradados = bots_que_se_degradan(leer_tablero(ruta_b))
    if not degradados:
        imprimir("   Ninguno.")
    for d in degradados:
        imprimir("   {:<28} {:<9} {:>5} min -> {:>5} min  ({:+.1f}%)".format(
            d["bot"], d["nivel_servicio"], d["promedio_3_dias"],
            d["ultimo_dia"], d["variacion_pct"]))

    # 4. Dias con fallas
    imprimir()
    imprimir("4. ANEXO B - DIAS CON TASA DE EXITO BAJO 100%")
    imprimir("   (se excluyen los dias sin ejecuciones esperadas)")
    fallas = dias_con_fallas(leer_tablero(ruta_b))
    if not fallas:
        imprimir("   Ninguno.")
    for f in sorted(fallas, key=lambda x: (x["fecha"], x["bot"])):
        imprimir("   {}  {:<28} {:<11} {:<9} {}".format(
            f["fecha"], f["bot"], f["cliente"], f["nivel_servicio"], f["tasa_exito"]))

    # 5. Colas en riesgo
    imprimir()
    imprimir("5. ANEXO C - COLAS EN RIESGO")
    colas = leer_colas(ruta_c)
    sin_consumidor, dlq_grandes = colas_en_riesgo(colas)

    imprimir("   Colas de trabajo con mensajes esperando y 0 consumidores:")
    if not sin_consumidor:
        imprimir("      Ninguna.")
    for c in sin_consumidor:
        imprimir("      {:<30} {:>6} mensajes   mas antiguo: {}".format(
            c["cola"], c["mensajes_listos"], c["edad_mensaje_mas_antiguo"]))

    imprimir("   Colas dead-letter con mas de 100 mensajes:")
    if not dlq_grandes:
        imprimir("      Ninguna.")
    for c in dlq_grandes:
        imprimir("      {:<30} {:>6} mensajes   mas antiguo: {}".format(
            c["cola"], c["mensajes_listos"], c["edad_mensaje_mas_antiguo"]))

    imprimir()
    imprimir("=" * 70)
    return 0


if __name__ == "__main__":
    carpeta = sys.argv[1] if len(sys.argv) > 1 else "anexos"
    sys.exit(main(carpeta))
