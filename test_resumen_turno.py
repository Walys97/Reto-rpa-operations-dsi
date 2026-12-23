#!/usr/bin/env python3
"""
Pruebas de resumen_turno.py. Solo biblioteca estandar (unittest).

    python -m unittest -v test_resumen_turno.py

Nota importante sobre la prueba de enmascaramiento: este archivo NO contiene
ningun dato real de los anexos. Los valores sensibles se leen del anexo en
tiempo de ejecucion y se usan solo para comprobar que NO aparecen en la salida.
Si los escribiera aqui, el dato que quiero proteger terminaria publicado en el
repositorio, que es justo lo que estoy evitando.
"""

import io
import os
import re
import unittest
from contextlib import redirect_stdout

import resumen_turno as rt

CARPETA = os.environ.get("ANEXOS", "anexos")
RUTA_A = os.path.join(CARPETA, "anexo_a.log")
RUTA_B = os.path.join(CARPETA, "anexo_b.csv")
RUTA_C = os.path.join(CARPETA, "anexo_c.txt")

# Linea inventada por mi, con datos falsos, para probar el enmascarador sin
# depender de los anexos.
LINEA_SINTETICA = (
    '2026-10-17 02:09:31 UTC DEBUG [worker-1] payload=FE-00001 '
    'paciente_id=1234567890 nombre="NOMBRE DE PRUEBA INVENTADO" '
    'dx=J45.9 valor=100000'
)


def hay_anexos():
    return all(os.path.exists(r) for r in (RUTA_A, RUTA_B, RUTA_C))


class PruebaEnmascaramiento(unittest.TestCase):
    """La prueba que exige el enunciado: que no se escape ningun nombre,
    documento ni diagnostico."""

    def test_enmascara_linea_sintetica(self):
        salida = rt.enmascarar(LINEA_SINTETICA)
        self.assertNotIn("1234567890", salida)
        self.assertNotIn("NOMBRE DE PRUEBA INVENTADO", salida)
        self.assertNotIn("J45.9", salida)
        # Lo que si debe conservar, porque no identifica a nadie y sirve:
        self.assertIn("FE-00001", salida)
        self.assertIn("100000", salida)

    @unittest.skipUnless(hay_anexos(), "faltan los anexos en " + CARPETA)
    def test_salida_completa_no_filtra_datos_de_paciente(self):
        """Corre el script entero, captura todo lo que imprime y comprueba
        que ningun valor sensible del anexo aparece ahi."""
        lineas = rt.leer_log(RUTA_A)

        documentos, nombres, diagnosticos = [], [], []
        for linea in lineas:
            for m in rt.RE_PACIENTE_ID.finditer(linea):
                documentos.append(m.group(2))
            for m in rt.RE_NOMBRE.finditer(linea):
                nombres.append(m.group(2))
            for m in rt.RE_DX.finditer(linea):
                diagnosticos.append(m.group(2))

        self.assertTrue(documentos, "el anexo deberia traer datos de paciente")

        buffer = io.StringIO()
        with redirect_stdout(buffer):
            rt.main(CARPETA)
        salida = buffer.getvalue()

        for doc in documentos:
            self.assertNotIn(doc, salida, "se filtro un documento")
        for nombre in nombres:
            self.assertNotIn(nombre, salida, "se filtro un nombre")
            for palabra in nombre.split():
                self.assertNotIn(palabra, salida, "se filtro parte de un nombre")
        for dx in diagnosticos:
            self.assertNotIn(dx, salida, "se filtro un diagnostico completo")

        # Y que ningun numero largo suelto quede en la salida del bloque 2.
        bloque = salida.split("2. ANEXO A")[1].split("3. ANEXO B")[0]
        self.assertFalse(
            re.search(r"paciente_id=\d", bloque),
            "quedo un paciente_id con digitos",
        )


class PruebaLog(unittest.TestCase):

    @unittest.skipUnless(hay_anexos(), "faltan los anexos en " + CARPETA)
    def test_conteo_por_nivel_y_omitidas(self):
        lineas = rt.leer_log(RUTA_A)
        conteo = rt.contar_niveles(lineas)
        self.assertEqual(sum(conteo.values()), 39)
        self.assertEqual(conteo["FATAL"], 1)
        self.assertEqual(conteo["ERROR"], 12)
        # El log declara lineas omitidas: si no las contamos, subreportamos.
        self.assertEqual(rt.lineas_omitidas(lineas), 187)

    @unittest.skipUnless(hay_anexos(), "faltan los anexos en " + CARPETA)
    def test_primer_error_se_convierte_bien_a_hora_colombia(self):
        utc, col, texto = rt.primer_error(rt.leer_log(RUTA_A))
        self.assertEqual(utc.strftime("%Y-%m-%d %H:%M:%S"), "2026-10-17 02:31:14")
        # UTC-5: cae el dia anterior en Colombia. Esa es la trampa del anexo.
        self.assertEqual(col.strftime("%Y-%m-%d %H:%M:%S"), "2026-10-16 21:31:14")
        self.assertIn("Out of memory", texto)


class PruebaTablero(unittest.TestCase):

    @unittest.skipUnless(hay_anexos(), "faltan los anexos en " + CARPETA)
    def test_detecta_solo_el_bot_que_se_degrada(self):
        degradados = rt.bots_que_se_degradan(rt.leer_tablero(RUTA_B))
        nombres = [d["bot"] for d in degradados]
        self.assertEqual(nombres, ["bot_autorizaciones"])
        self.assertEqual(degradados[0]["variacion_pct"], 100.0)

    @unittest.skipUnless(hay_anexos(), "faltan los anexos en " + CARPETA)
    def test_excluye_dias_sin_ejecuciones_esperadas(self):
        """El 17 y 18 de octubre son sabado y domingo: kardex no corre esos
        dias y su 0% no es una falla."""
        fallas = rt.dias_con_fallas(rt.leer_tablero(RUTA_B))
        kardex = [f for f in fallas if f["bot"] == "bot_kardex_medicamentos"]
        self.assertEqual(kardex, [])
        self.assertEqual(len(fallas), 13)


class PruebaColas(unittest.TestCase):

    @unittest.skipUnless(hay_anexos(), "faltan los anexos en " + CARPETA)
    def test_colas_en_riesgo(self):
        colas = rt.leer_colas(RUTA_C)
        self.assertEqual(len(colas), 6)
        sin_consumidor, dlq = rt.colas_en_riesgo(colas)
        self.assertEqual([c["cola"] for c in sin_consumidor], ["q.radicacion.eps"])
        # q.informes.internos.dlq tiene 18 mensajes: por debajo del umbral.
        self.assertEqual([c["cola"] for c in dlq], ["q.facturacion.electronica.dlq"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
