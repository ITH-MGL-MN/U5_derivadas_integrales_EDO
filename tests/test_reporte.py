"""Pruebas del paquete `lib/reporte` y del ejemplo del reporte.

El reporte del proyecto final no se califica, pero su ejemplo debe ser correcto
y reproducible: estas pruebas lo garantizan para que el PDF y el cuaderno
siempre muestren los mismos números.
"""

import re
import sys
import unittest
from pathlib import Path

import numpy as np

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "lib"))

from reporte import (ajuste, animacion, derivacion, informe, integracion,  # noqa: E402
                     interpolacion, mediciones, modelo, tablas)


class TestModelo(unittest.TestCase):
    """El modelo del seguidor y el diagnóstico de rigidez."""

    def test_el_seguidor_engancha_y_sigue_la_pista(self):
        """Arranca 20 cm afuera y a 45°: cruza la línea y se queda en ella."""
        sim = modelo.simular_seguidor(30.0)
        self.assertFalse(np.isnan(sim["t_enganche"]),
                         "el robot debe encontrar la línea")
        self.assertLess(sim["t_enganche"], 2.0)
        # Una vez enganchada, no la vuelve a perder en toda la vuelta.
        self.assertTrue(np.all(sim["linea"][sim["t"] > 2.0]))
        self.assertLess(float(np.max(np.abs(sim["e"][sim["linea"]]))), 0.03)

    def test_la_pista_es_un_estadio(self):
        x, y = modelo.pista()
        medio = modelo.ROBOT["largo_recto"] / 2.0
        radio = modelo.ROBOT["radio_pista"]
        # Los rectos están a +-radio y las curvas no salen de ahí.
        self.assertAlmostEqual(float(np.max(y)), radio, delta=1e-3)
        self.assertAlmostEqual(float(np.min(y)), -radio, delta=1e-3)
        self.assertAlmostEqual(float(np.max(x)), medio + radio, delta=1e-3)
        # El eje es cerrado y mide lo que debe: 2 rectos + 2 semicírculos.
        largo = float(np.sum(np.hypot(np.diff(x), np.diff(y))))
        self.assertAlmostEqual(largo, 2 * modelo.ROBOT["largo_recto"]
                               + 2 * np.pi * radio, delta=0.01)

    def test_el_error_de_linea_es_la_distancia_al_estadio(self):
        # 20 cm por debajo del recto inferior.
        self.assertAlmostEqual(modelo.error_de_linea(0.0, -0.45), 0.2, places=9)
        # Sobre el recto, cero.
        self.assertAlmostEqual(modelo.error_de_linea(0.3, 0.25), 0.0, places=9)
        # En el extremo: 5 mm por fuera del semicírculo derecho.
        self.assertAlmostEqual(modelo.error_de_linea(0.755, 0.0), 0.005, places=9)

    def test_el_control_corre_por_muestras_y_no_dentro_del_solver(self):
        """La orden debe quedarse constante entre dos muestras (ZOH)."""
        sim = modelo.simular_seguidor(2.0)
        Ts = modelo.CONTROL["Ts"]
        guardado = sim["t"][1] - sim["t"][0]
        # Número de cambios de orden: no puede haber más que muestras de control.
        cambios = int(np.sum(np.diff(sim["u"]) != 0))
        self.assertLessEqual(cambios, int(2.0 / Ts) + 1)
        self.assertGreater(guardado, 0.0)

    def test_con_un_lazo_rapido_el_periodo_de_muestreo_importa(self):
        """Un controlador agresivo se degrada si el muestreo es demasiado lento."""
        rapido = {"Kp": 150.0, "Kd": 25.0, "Ld": 0.4}
        fino = modelo.simular_seguidor(30.0, Ts=0.02, ganancias=rapido)
        grueso = modelo.simular_seguidor(30.0, Ts=0.2, ganancias=rapido)
        self.assertGreater(grueso["ise"], fino["ise"] * 5,
                           "con muestreo lento el error debe crecer")

    def test_la_rigidez_se_muestra_en_el_numero_de_evaluaciones(self):
        tabla = modelo.tabla_de_rigidez()
        no_rigido = tabla["A · motor con inductancia grande (no rígido)"]
        rigido = tabla["B · motor real (rígido por la inductancia)"]
        # En el no rígido RK45 es barato; en el rígido, BDF le gana por mucho.
        self.assertLess(no_rigido["RK45"], 200)
        self.assertGreater(rigido["RK45"], rigido["BDF"] * 20)

    def test_la_regresion_encuentra_el_polo_lento_del_modelo(self):
        resp = ajuste.respuesta_al_escalon()
        ident = ajuste.identificar(resp["t"], resp["omega"])
        primero = ident["primer_orden"]
        segundo = ident["segundo_orden"]
        self.assertAlmostEqual(primero["tau"], segundo["tau_lento"], delta=0.02)
        self.assertGreater(segundo["razon"], 100)


class TestSensorDeLinea(unittest.TestCase):
    """El sensor de 8 fototransistores lee un byte y de él saca el error."""

    def test_el_error_del_byte_tiene_el_signo_del_error_real(self):
        import numpy as np
        from reporte import sensores

        # Robot por fuera del recto inferior: error real y leído, positivos.
        lectura = sensores.leer(0.0, -0.26, 0.0)
        self.assertGreater(lectura["e"], 0.0)
        # Por dentro (hacia el centro de la pista): ambos negativos.
        lectura = sensores.leer(0.0, -0.24, 0.0)
        self.assertLess(lectura["e"], 0.0)

    def test_el_error_esta_cuantizado_por_la_separacion_de_sensores(self):
        import numpy as np
        from reporte import sensores

        # Un solo sensor encendido en el índice 3: centroide = 3, error = -2 mm.
        bits = np.zeros(8, dtype=int)
        bits[3] = 1
        error = sensores.error_desde_bits(bits)
        self.assertAlmostEqual(error, -0.002, places=9)

    def test_sin_linea_el_sensor_devuelve_none(self):
        from reporte import sensores

        self.assertIsNone(sensores.error_desde_bits(np.zeros(8, dtype=int)))


class TestComponentes(unittest.TestCase):
    """Los esquemas se dibujan con los parámetros del modelo.

    Hay dos implementaciones: TikZ (la del reporte) y matplotlib (la del
    cuaderno, porque Colab no compila LaTeX). Las dos tienen que decir lo mismo
    que `modelo.ROBOT`.
    """

    FIGURAS = RAIZ / "reporte" / "figuras"

    def _leer_def(self, archivo: str) -> dict:
        """Extrae los `\\def` numéricos de un archivo TikZ."""
        texto = (self.FIGURAS / archivo).read_text(encoding="utf-8")
        pares = re.findall(r"\\def\\(\w+)\{([-\d.]+)\}", texto)
        return {clave: float(valor) for clave, valor in pares}

    def test_el_tikz_usa_los_parametros_del_modelo(self):
        esperado = {
            "RuedaRadio": modelo.ROBOT["r"] * 1e3,
            "MediaDistancia": modelo.ROBOT["d"] * 1e3,
            "SensorPaso": modelo.ROBOT["sep_sensor"] * 1e3,
            "SensorFrente": modelo.ROBOT["sensor_front"] * 1e3,
            "AnchoLinea": modelo.ROBOT["ancho_linea"] * 1e3,
            "NumSensores": modelo.ROBOT["n_sensores"],
        }
        robot = self._leer_def("robot_componentes.tex")
        for clave, valor in esperado.items():
            self.assertIn(clave, robot, f"falta \\def\\{clave}")
            self.assertAlmostEqual(robot[clave], valor, places=6, msg=clave)

        sensor = self._leer_def("sensor_detalle.tex")
        for clave in ("SensorPaso", "AnchoLinea", "NumSensores"):
            self.assertAlmostEqual(sensor[clave], esperado[clave], places=6,
                                   msg=clave)

    def test_las_dos_figuras_de_matplotlib_se_construyen(self):
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        from matplotlib.figure import Figure
        from reporte import componentes

        figuras = {"mapa": componentes.mapa_del_robot(),
                   "sensor": componentes.detalle_del_sensor()}
        for nombre, figura in figuras.items():
            self.assertIsInstance(figura, Figure, nombre)
            self.assertGreaterEqual(len(figura.axes), 2, nombre)
            plt.close(figura)

    def test_el_dibujo_del_robot_coincide_con_el_modelo(self):
        """Chasis, ruedas y tira se dibujan con las medidas del modelo."""
        theta = 0.0
        chasis = modelo.chasis_del_robot(0.0, 0.0, theta)
        ancho = max(p[1] for p in chasis) - min(p[1] for p in chasis)
        self.assertAlmostEqual(ancho, modelo.ROBOT["ancho_chasis"], places=9)
        largo = max(p[0] for p in chasis) - min(p[0] for p in chasis)
        self.assertAlmostEqual(
            largo, modelo.ROBOT["chasis_frente"] - modelo.ROBOT["chasis_fondo"],
            places=9)

        ruedas = modelo.ruedas_del_robot(0.0, 0.0, theta)
        centros = sorted(float(np.mean([p[1] for p in r])) for r in ruedas)
        self.assertAlmostEqual(centros[0], -modelo.ROBOT["d"], places=9)
        self.assertAlmostEqual(centros[1], modelo.ROBOT["d"], places=9)

        tira = modelo.tira_del_robot(0.0, 0.0, theta)
        self.assertAlmostEqual(float(np.mean([p[0] for p in tira])),
                               modelo.ROBOT["sensor_front"], places=9)

    def test_la_leyenda_nombra_las_nueve_piezas(self):
        from reporte import componentes

        numeros = [numero for numero, _ in componentes.LEYENDA]
        self.assertEqual(numeros, list(range(1, 10)))
        self.assertTrue(all(texto for _, texto in componentes.LEYENDA))

    def test_la_tira_cubre_la_linea_del_modelo(self):
        """Ocho sensores a 4 mm deben cubrir la línea de 12 mm con margen."""
        hueco = (modelo.ROBOT["n_sensores"] - 1) * modelo.ROBOT["sep_sensor"]
        self.assertGreater(hueco, modelo.ROBOT["ancho_linea"])


class TestSensores(unittest.TestCase):
    """Las mediciones se generan de forma reproducible."""

    def test_el_encoder_es_irregular_y_ruidoso(self):
        med = mediciones.generar()
        pasos = np.diff(med["t"])
        self.assertGreater(med["t"].size, 100)
        self.assertGreater(np.std(pasos), 0.0,
                           "el muestreo debe ser irregular, no uniforme")

    def test_derivar_sin_filtrar_es_peor_que_filtrar(self):
        med = mediciones.generar()
        comp = derivacion.comparar_derivadas(med["t"], med["cuentas_izq"], med["w_exacta"])
        self.assertLess(comp["errores"]["media_movil"], comp["errores"]["sin_filtro"] / 2)

    def test_las_mediciones_son_reproducibles(self):
        a = mediciones.generar()
        b = mediciones.generar()
        np.testing.assert_array_equal(a["t"], b["t"])
        np.testing.assert_array_equal(a["cuentas_izq"], b["cuentas_izq"])


class TestMetodos(unittest.TestCase):
    """Los métodos numéricos del reporte dan resultados coherentes."""

    def setUp(self):
        self.sim = modelo.simular_seguidor(30.0)
        self.med = mediciones.generar()

    def test_las_cuatro_reglas_de_integracion_coinciden(self):
        """Sobre la ventana de seguimiento, las cuatro reglas dan casi lo mismo."""
        en_linea = self.sim["linea"]
        t = self.sim["t"][en_linea]
        error2 = (self.sim["e"][en_linea]) ** 2
        integrales = integracion.comparar_integrales(t, error2, t[0], t[0] + 2.0)
        valores = list(integrales.values())
        referencia = max(abs(v) for v in valores)
        self.assertLess(max(valores) - min(valores), 0.05 * referencia,
                        "las cuatro reglas deben dar casi la misma área")

    def test_la_interpolacion_recupera_la_senal(self):
        t_consulta = np.linspace(self.med["t"][0], self.med["t"][-1], 200)
        verdad = np.interp(t_consulta, self.sim["t"], self.sim["e"])
        errores = interpolacion.error_de_interpolacion(self.med["t"], self.med["e"],
                                                       t_consulta, verdad)
        self.assertLess(errores["lineal"], 0.02)

    def test_la_animacion_genera_un_gif(self):
        ruta = RAIZ / "datos" / "seguidor_linea" / "_tmp_prueba.gif"
        destino = animacion.guardar_gif(self.sim, ruta, cada=200)
        self.assertTrue(Path(destino).exists())
        self.assertGreater(Path(destino).stat().st_size, 1000)
        Path(destino).unlink()

    def test_mostrar_gif_devuelve_la_ruta_sin_abrir_nada(self):
        ruta = RAIZ / "datos" / "seguidor_linea" / "_tmp_prueba.gif"
        destino = animacion.guardar_gif(self.sim, ruta, cada=400)
        try:
            markdown = animacion.mostrar_gif(destino, abrir=False)
        finally:
            Path(destino).unlink()
        self.assertIn(Path(destino).name, markdown)
        self.assertTrue(markdown.startswith("`"), "la ruta va en formato de código")

    def test_mostrar_gif_avisa_si_el_archivo_no_existe(self):
        with self.assertRaises(FileNotFoundError):
            animacion.mostrar_gif(RAIZ / "datos" / "seguidor_linea" / "_no_existe.gif",
                                  abrir=False)


class TestTablas(unittest.TestCase):
    """Las tablas salen en markdown y listas para pegar."""

    def test_tabla_rigidez_tiene_todas_las_columnas(self):
        tabla = tablas.tabla_rigidez(modelo.tabla_de_rigidez())
        for columna in ("RK45", "BDF", "Radau", "LSODA"):
            self.assertIn(columna, tabla)


class TestActuador(unittest.TestCase):
    """Suponer la rueda instantánea no es gratis: la sección 4.10 lo mide."""

    ARRANQUE = (0.0, -0.25, 0.0)

    @property
    def tau(self) -> float:
        """Constante de tiempo del polo lento del motor."""
        return modelo.MOTOR["J"] / modelo.MOTOR["b"]

    def test_el_retardo_suaviza_la_rueda_y_empeora_el_seguimiento(self):
        ideal = modelo.simular_seguidor(6.0, estado_inicial=self.ARRANQUE)
        real = modelo.simular_seguidor(6.0, estado_inicial=self.ARRANQUE,
                                       tau_rueda=self.tau)
        salto_ideal = np.abs(np.diff(ideal["wL"])).max()
        salto_real = np.abs(np.diff(real["wL"])).max()
        self.assertLess(salto_real, salto_ideal / 10,
                        "con retardo la rueda no puede saltar como en el modelo ideal")
        self.assertGreater(real["ise"], 10 * ideal["ise"],
                           "el retardo tiene que costar algo en el ISE")

    def test_el_avance_medio_no_cambia_porque_la_correccion_es_simetrica(self):
        real = modelo.simular_seguidor(6.0, estado_inicial=self.ARRANQUE,
                                       tau_rueda=self.tau)
        self.assertAlmostEqual(float(real["v"].mean()), modelo.ROBOT["v0"],
                               places=3)

    def test_sin_retardo_el_avance_es_la_velocidad_de_diseno(self):
        ideal = modelo.simular_seguidor(3.0, estado_inicial=self.ARRANQUE)
        self.assertTrue(np.allclose(ideal["v"], modelo.ROBOT["v0"]))


class TestInforme(unittest.TestCase):
    """Lo que el cuaderno pinta como markdown, para que no salga texto plano."""

    def test_datos_arma_una_tabla_de_dos_columnas_en_orden(self):
        texto = informe.datos({"uno": 1, "dos": 2})
        self.assertEqual(texto.splitlines()[0], "| Concepto | Valor |")
        self.assertEqual(texto.splitlines()[2], "| uno | 1 |")
        self.assertEqual(texto.splitlines()[3], "| dos | 2 |")

    def test_seccion_usa_el_nivel_de_encabezado(self):
        self.assertEqual(informe.seccion("Prueba"), "#### Prueba")
        self.assertEqual(informe.seccion("Prueba", nivel=2), "## Prueba")

    def test_ecuacion_y_nota_llevan_su_marca(self):
        self.assertEqual(informe.ecuacion("e = 1"), "$$e = 1$$")
        self.assertEqual(informe.nota("ojo"), "> ojo")

    def test_mostrar_devuelve_el_texto_que_pinta(self):
        self.assertEqual(informe.mostrar("**hola**"), "**hola**")


if __name__ == "__main__":
    unittest.main(verbosity=2)
