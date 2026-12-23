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


class PruebaEdad(unittest.TestCase):
    """La antiguedad viene como texto en el anexo C y hay que compararla
    contra un umbral en horas."""

    def test_convierte_la_antiguedad_a_horas(self):
        self.assertEqual(al.edad_en_horas("2 dias 9 horas"), 57.0)
        self.assertEqual(al.edad_en_horas("1 hora 12 minutos"), 1.2)
        self.assertAlmostEqual(al.edad_en_horas("3 minutos"), 0.05)
        # Cuando la cola esta vacia el anexo pone un guion: no hay dato.
        self.assertIsNone(al.edad_en_horas("-"))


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

    def test_detecta_la_cola_atrasada_aunque_tenga_consumidores(self):
        """q.autorizaciones tiene 2 consumidores, asi que la regla de cola
        huerfana no la ve, pero acumula 268 mensajes con 1h12 de atraso."""
        atrasadas = [a for a in self.alertas if a["regla"] == "cola_atrasada"]
        self.assertEqual([a["objeto"] for a in atrasadas], ["q.autorizaciones"])
        # q.facturacion.electronica tiene 3 minutos de atraso: va al dia.
        self.assertNotIn("q.facturacion.electronica",
                         [a["objeto"] for a in atrasadas])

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
