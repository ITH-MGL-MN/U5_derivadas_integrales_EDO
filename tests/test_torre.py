"""Pruebas del paquete `lib/torre`, el caso de la línea de alta tensión.

El reporte V2 se apoya en estos números: si el campo, las líneas, el muestreo o
las raíces cambian, el PDF deja de coincidir con el cuaderno. Las pruebas fijan
la física contra valores que se pueden calcular a mano.
"""

import sys
import unittest
from pathlib import Path

import numpy as np

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "lib"))

from torre import (campo, diseno, geometria, lineas, magnetometro,  # noqa: E402
                   splines)


class TestCampo(unittest.TestCase):
    """Biot–Savart: cuadratura contra la fórmula del conductor infinito."""

    P1, P2 = geometria.cables_segmentos()

    def test_el_conductor_infinito_da_lo_que_dice_la_formula(self):
        bx, bz = campo.campo_de_un_cable_infinito(1.0, 0.0, 0.0, 0.0, 500.0)
        self.assertAlmostEqual(float(np.hypot(bx, bz)), 100.0, places=6)

    def test_la_cuadratura_de_simpson_coincide_con_la_formula_finita(self):
        # Conductor de 40 m de largo, punto a 4 m en el plano medio:
        # B = mu0 I / (4 pi r) * 2 sin(theta), con sin(theta) = 20/sqrt(416).
        P = np.array([-1.0, 0.0, 56.0])
        esperado = (4e-7 * np.pi * 500.0 / (4 * np.pi * 4.0)
                    * 2.0 * 20.0 / np.sqrt(416.0) * 1e6)
        B = campo.campo_de_un_cable(P, self.P1[:, 0], self.P2[:, 0], 500.0,
                                    n=200, regla="simpson")
        self.assertAlmostEqual(float(np.linalg.norm(B)), esperado, places=3)

    def test_el_campo_en_el_plano_medio_no_tiene_componente_y(self):
        P = np.array([-1.0, 0.0, 56.0])
        B = campo.campo_de_un_cable(P, self.P1[:, 0], self.P2[:, 0], 500.0,
                                    n=100, regla="trapecio")
        self.assertAlmostEqual(float(B[1]), 0.0, places=9)

    def test_simpson_converge_mas_rapido_que_el_trapecio(self):
        P = np.array([-1.0, 0.0, 56.0])
        P1, P2 = self.P1[:, 0], self.P2[:, 0]
        referencia = campo.campo_de_un_cable(P, P1, P2, 500.0, n=2000,
                                             regla="simpson")
        error = {}
        for regla in ("trapecio", "simpson"):
            B = campo.campo_de_un_cable(P, P1, P2, 500.0, n=100, regla=regla)
            error[regla] = np.linalg.norm(B - referencia)
        self.assertLess(error["simpson"], error["trapecio"])

    def test_el_error_del_trapecio_baja_al_dividir_el_paso(self):
        P = np.array([-1.0, 0.0, 56.0])
        P1, P2 = self.P1[:, 0], self.P2[:, 0]
        referencia = campo.campo_de_un_cable(P, P1, P2, 500.0, n=4000,
                                             regla="simpson")
        errores = []
        for n in (50, 100, 200):
            B = campo.campo_de_un_cable(P, P1, P2, 500.0, n=n,
                                        regla="trapecio")
            errores.append(np.linalg.norm(B - referencia))
        razones = [errores[i] / errores[i + 1] for i in range(2)]
        for razon in razones:
            self.assertGreater(razon, 2.0, "el error debe caer como h^2")

    def test_la_linea_suma_seis_cables_y_el_campo_terrestre(self):
        self.assertEqual(geometria.cables_segmentos()[0].shape, (3, 6))
        P = np.array([8.0, 0.0, 44.0])
        solo_cables = campo.campo_de_la_linea(P)
        total = campo.campo_total(P)
        self.assertTrue(np.allclose(total - solo_cables, geometria.TIERRA))
        self.assertAlmostEqual(float(np.linalg.norm(geometria.TIERRA)),
                               37.549, places=3)

    def test_simpson_exige_un_numero_par_de_intervalos(self):
        with self.assertRaises(ValueError):
            campo.campo_de_un_cable(np.zeros(3), self.P1[:, 0], self.P2[:, 0],
                                    1.0, n=11, regla="simpson")


class TestLineas(unittest.TestCase):
    """Líneas de campo: la EDO se integra y el círculo se reproduce."""

    def test_rk4_reproduce_la_circunferencia_y_euler_no(self):
        error_rk4 = lineas.error_de_una_vuelta(radio=4.0, paso=0.5,
                                               metodo="rk4")
        error_euler = lineas.error_de_una_vuelta(radio=4.0, paso=0.5,
                                                 metodo="euler")
        self.assertLess(error_rk4, 1e-4, "RK4 debe cerrar el círculo")
        self.assertGreater(error_euler, 0.5, "Euler se sale del círculo")

    def test_el_error_de_euler_baja_al_reducir_el_paso(self):
        grueso = lineas.error_de_una_vuelta(radio=4.0, paso=1.0,
                                            metodo="euler")
        fino = lineas.error_de_una_vuelta(radio=4.0, paso=0.5, metodo="euler")
        self.assertLess(fino, grueso)

    def test_las_lineas_se_cortan_al_salir_de_la_ventana(self):
        trazadas = lineas.trazar_lineas(lineas.siembras(por_cable=2),
                                        largo=40.0, paso=0.5)
        self.assertEqual(len(trazadas), 12)
        self.assertTrue(np.isfinite(trazadas[0][0]).all())

    def test_la_linea_trazada_es_tangente_al_campo(self):
        trazadas = lineas.trazar_lineas(np.array([[-8.0, 50.0]]), paso=0.5,
                                        largo=5.0)
        puntos = trazadas[0]
        medio = 0.5 * (puntos[3] + puntos[4])
        ux, uz = lineas._direccion(medio[None, :], t=0.0)
        direccion = puntos[4] - puntos[3]
        direccion = direccion / np.linalg.norm(direccion)
        coseno = abs(direccion[0] * float(ux[0]) + direccion[1] * float(uz[0]))
        self.assertGreater(coseno, 0.999,
                           "el paso debe ir en la dirección del campo")

    def test_el_gif_de_lineas_se_genera(self):
        ruta = RAIZ / "datos" / "torre" / "_tmp_lineas_prueba.gif"
        destino = lineas.gif_lineas(ruta, cuadros=4, paso=0.5)
        self.assertTrue(Path(destino).exists())
        self.assertGreater(Path(destino).stat().st_size, 1000)
        Path(destino).unlink()


class TestSplines(unittest.TestCase):
    """El spline natural como sistema tridiagonal (unidad 3)."""

    def test_thomas_resuelve_lo_mismo_que_numpy(self):
        t = np.linspace(0.0, 10.0, 21)
        y = np.sin(t)
        a, b, c, d = splines.sistema(t, y)
        matriz = np.diag(b) + np.diag(a[1:], -1) + np.diag(c[:-1], 1)
        self.assertTrue(np.allclose(splines.thomas(a, b, c, d),
                                    np.linalg.solve(matriz, d)))

    def test_gauss_seidel_llega_a_la_misma_solucion(self):
        t = np.linspace(0.0, 10.0, 21)
        y = np.sin(t)
        a, b, c, d = splines.sistema(t, y)
        directo = splines.thomas(a, b, c, d)
        iterado, historial = splines.gauss_seidel(a, b, c, d)
        self.assertTrue(np.allclose(iterado, directo, atol=1e-8))
        self.assertGreater(historial.size, 5, "debe dejar historial")
        self.assertLess(historial[-1], historial[0], "debe converger")

    def test_el_spline_reproduce_un_polinomio_cubico(self):
        t = np.linspace(0.0, 5.0, 11)
        y = 2.0 * t ** 3 - t + 1.0
        consulta = np.linspace(0.5, 4.5, 9)
        self.assertTrue(np.allclose(splines.interpolar(t, y, consulta),
                                    2.0 * consulta ** 3 - consulta + 1.0,
                                    atol=1e-9))


class TestMagnetometro(unittest.TestCase):
    """Muestreo a 10 Hz, derivadas y búsqueda del pico."""

    def test_la_serie_tiene_121_muestras_y_el_pico_junto_a_los_cables(self):
        med = magnetometro.muestrear()
        self.assertEqual(med["t"].size, 121)
        fino = magnetometro.serie_fina()
        x_pico = fino["x"][int(np.argmax(fino["magnitud"]))]
        self.assertAlmostEqual(x_pico, 5.64, delta=0.1)
        self.assertAlmostEqual(float(fino["magnitud"].max()), 54.59, delta=0.05)

    def test_el_cable_altera_el_campo_terrestre_de_forma_visible(self):
        med = magnetometro.muestrear()
        self.assertGreater(float(med["magnitud"].max())
                           - float(np.linalg.norm(geometria.TIERRA)), 10.0)

    def test_la_interpolacion_mejora_el_pico_al_muestrear_poco(self):
        fino = magnetometro.serie_fina()["magnitud"].max()
        med = magnetometro.muestrear(muestreo=2.0)
        errores = {}
        for metodo in ("lineal", "lagrange", "spline"):
            _, pico = magnetometro.pico_interpolado(med["t"], med["magnitud"],
                                                    metodo)
            errores[metodo] = abs(pico - fino)
        self.assertLess(errores["spline"], errores["lineal"])
        self.assertLess(errores["lagrange"], errores["lineal"])
        self.assertLess(errores["spline"], 0.1)

    def test_las_tres_derivadas_convergen_en_orden(self):
        t = np.linspace(0.0, 1.0, 101)
        y = t ** 2
        paso = t[1] - t[0]
        for metodo, exponente in (("adelante", 1.0), ("central", 2.0),
                                  ("richardson", 4.0)):
            t_num, d_num = magnetometro.derivada(t, y, metodo)
            error = np.max(np.abs(d_num - 2.0 * t_num))
            self.assertLess(error, 2.0 * paso ** exponente,
                            f"{metodo} debería ser de orden {exponente}")

    def test_la_derivada_avisa_si_el_paso_no_es_constante(self):
        with self.assertRaises(ValueError):
            magnetometro.derivada(np.array([0.0, 1.0, 3.0]),
                                  np.array([0.0, 1.0, 2.0]))


class TestDiseno(unittest.TestCase):
    """La distancia segura de vuelo como problema de raíces."""

    def test_la_desviacion_baja_al_alejarse(self):
        cerca = diseno.desviacion_de_rumbo(10.0)
        lejos = diseno.desviacion_de_rumbo(40.0)
        self.assertGreater(cerca, lejos)
        self.assertGreater(cerca, 5.0)
        self.assertLess(lejos, 1.0)

    def test_los_tres_metodos_encuentran_la_misma_distancia(self):
        resultado = diseno.distancia_segura()
        raices = [resultado[k]["raiz"]
                  for k in ("biseccion", "secante", "newton")]
        self.assertTrue(np.allclose(raices, 18.479, atol=1e-3))
        self.assertAlmostEqual(resultado["desviacion_final"], 5.0, places=4)

    def test_newton_necesita_menos_iteraciones_que_la_biseccion(self):
        resultado = diseno.distancia_segura()
        self.assertLess(len(resultado["newton"]["iteraciones"]),
                        len(resultado["biseccion"]["iteraciones"]))

    def test_la_biseccion_avisa_si_no_hay_cambio_de_signo(self):
        with self.assertRaises(ValueError):
            diseno.biseccion(lambda x: x + 1.0, 0.0, 10.0)


class TestCuadernoDeLaTorre(unittest.TestCase):
    """El cuaderno 06 corre completo, como lo correría un alumno."""

    RUTA = RAIZ / "notebooks" / "U5_06_Torre_Guia.ipynb"

    def test_todas_las_celdas_corren_y_dejan_sus_resultados(self):
        import contextlib
        import importlib.util
        import io
        from unittest import mock

        if importlib.util.find_spec("nbformat") is None:
            self.skipTest("Falta nbformat: instala el entorno del curso")
        if not self.RUTA.exists():
            self.skipTest("Falta el cuaderno: corre tools/crear_cuaderno_torre.py")

        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        import nbformat

        cuaderno = nbformat.read(str(self.RUTA), as_version=4)
        espacio = {"__name__": "__main__"}
        with mock.patch.object(plt, "show", lambda *a, **k: None), \
                contextlib.redirect_stdout(io.StringIO()):
            for celda in cuaderno.cells:
                if celda.cell_type == "code":
                    exec(compile(celda.source, "<torre>", "exec"), espacio)
        for nombre in ("medicion", "fino", "trazadas", "resultado", "ruta_gif"):
            self.assertIn(nombre, espacio)


if __name__ == "__main__":
    unittest.main()
