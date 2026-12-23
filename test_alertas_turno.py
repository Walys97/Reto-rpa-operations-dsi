#!/usr/bin/env python3
"""Pruebas de alertas_turno.py (Parte 5). Solo biblioteca estandar."""

import io
import os
import unittest
from contextlib import redirect_stdout

import alertas_turno as al

CARPETA = os.environ.get("ANEXOS", "anexos")


def hay_anexos():
    return all(
        os.path.exists(os.path.join(CARPETA, n))
        for n in ("anexo_b.csv", "anexo_c.txt")
    )


@unittest.skipUnless(hay_anexos(), "faltan los anexos en " + CARPETA)
class PruebaAlertas(unittest.TestCase):

    def setUp(self):
        self.alertas = al.evaluar(CARPETA)

    def test_la_cola_huerfana_se_detecta_como_p1(self):
        """La regla que el tablero no tiene: mensajes esperando y nadie que
        los consuma. Habria avisado la misma noche de la caida."""
        cola = [a for a in self.alertas if a["regla"] == "cola_sin_consumidor"]
        self.assertEqual(len(cola), 1)
        self.assertEqual(cola[0]["objeto"], "q.radicacion.eps")
        self.assertEqual(cola[0]["prioridad"], "P1")

    def test_no_alerta_por_el_fin_de_semana_de_kardex(self):
        """El falso positivo que hay que matar: kardex no corre sabado ni
        domingo, asi que su 0% no es una falla."""
        objetos = [a["objeto"] for a in self.alertas]
        self.assertNotIn("bot_kardex_medicamentos", objetos)

    def test_prioridad_sigue_el_nivel_de_servicio_contratado(self):
        por_objeto = {a["objeto"]: a for a in self.alertas
                      if a["regla"] == "tasa_exito_baja"}
        self.assertEqual(por_objeto["bot_radicacion_eps"]["prioridad"], "P1")
        self.assertEqual(por_objeto["bot_facturacion_electronica"]["prioridad"], "P2")
        self.assertEqual(por_objeto["bot_informes_internos"]["prioridad"], "P3")

    def test_codigo_de_salida_1_cuando_hay_p1(self):
        """Es lo que permite engancharlo a un programador de tareas."""
        with redirect_stdout(io.StringIO()):
            codigo = al.main(CARPETA)
        self.assertEqual(codigo, 1)

    def test_los_umbrales_se_cambian_sin_tocar_codigo(self):
        reglas = al.cargar_reglas()
        reglas["dlq_acumulada"]["mensajes_minimos"] = 5000
        objetos = [a["objeto"] for a in al.evaluar(CARPETA, reglas)]
        self.assertNotIn("q.facturacion.electronica.dlq", objetos)


if __name__ == "__main__":
    unittest.main(verbosity=2)
