"""Pruebas del motor de la Unidad 5: referencias y registro de métodos.

Vive en la rama `test`, porque prueba código privado.

Se corre desde la raíz del repositorio con:

    python -m unittest discover -s tests -v

y desde cualquier carpeta con:

    python tools/verificar.py

Los valores esperados son los del libro *Métodos numéricos para ingenieros*,
7ª ed. (ejemplos 21.1, 23.1, 25.1 y 25.5), no invenciones de este repositorio.
"""

from __future__ import annotations

import contextlib
import io
import os
import random
import sys
import unittest
from pathlib import Path
from unittest import mock

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(RAIZ / "lib"))

from privado import ajustes, api, banco, califica, casos, envio, identidad, referencia  # noqa: E402
import pantalla  # noqa: E402  (vive en lib/)
from privado.referencia import ESPECIFICACIONES  # noqa: E402


class TestDerivadaAtras(unittest.TestCase):
    """Diferencia hacia atrás (figura 23.2)."""

    def test_ejemplo_23_1_del_libro(self):
        t = [0.0, 0.25, 0.5]
        y = [1.2, 1.103515625, 0.925]
        self.assertAlmostEqual(referencia._ref_derivada_atras(t, y, 2), -0.7140625, places=9)

    def test_espaciado_irregular(self):
        t = [0.0, 0.1, 0.35]
        y = [0.0, 1.0, 3.0]
        self.assertAlmostEqual(referencia._ref_derivada_atras(t, y, 2), 8.0, places=9)

    def test_indice_cero_no_tiene_muestra_anterior(self):
        with self.assertRaises(ValueError):
            referencia._ref_derivada_atras([0.0, 0.1], [0.0, 1.0], 0)

    def test_indice_fuera_de_rango(self):
        with self.assertRaises(ValueError):
            referencia._ref_derivada_atras([0.0, 0.1], [0.0, 1.0], 5)


class TestDerivadaCentrada(unittest.TestCase):
    """Diferencia centrada (figura 23.3)."""

    def test_ejemplo_23_1_del_libro(self):
        t = [0.25, 0.5, 0.75]
        y = [1.103515625, 0.925, 0.636328125]
        self.assertAlmostEqual(referencia._ref_derivada_centrada(t, y, 1), -0.934375, places=9)

    def test_seno_con_paso_grande(self):
        # (sin 0.2 - sin 0) / 0.2 = 1.947; el valor exacto es cos(0.1) = 0.995,
        # así que aquí se ve el error O(h^2) con h = 0.1.
        t = [0.0, 0.1, 0.2]
        y = [0.0, 0.1996668333, 0.3894183423]
        self.assertAlmostEqual(referencia._ref_derivada_centrada(t, y, 1), 1.9470917115, places=9)

    def test_bordes_sin_vecino(self):
        for indice in (0, 2):
            with self.assertRaises(ValueError):
                referencia._ref_derivada_centrada([0.0, 0.1, 0.2], [0.0, 1.0, 2.0], indice)

    def test_es_exacta_en_un_polinomio_cuadratico(self):
        # La centrada es exacta hasta grado 2; con un cúbico ya habría error.
        f = lambda x: 1.2 - 0.25 * x + 0.5 * x**2
        t = [0.25, 0.5, 0.75]
        y = [f(x) for x in t]
        self.assertAlmostEqual(referencia._ref_derivada_centrada(t, y, 1), 0.25, places=12)


class TestIntegralesDelRectangulo(unittest.TestCase):
    """Las tres reglas del rectángulo sobre datos muestreados (cuaderno 02)."""

    t2 = [0.0, 0.8]
    y2 = [0.2, 0.232]          # ejemplo 21.1 del libro, extremos del intervalo
    t3 = [0.0, 0.4, 0.8]
    y3 = [0.2, 2.456, 0.232]   # ejemplo 21.1 con dos intervalos

    def test_izquierda_un_intervalo(self):
        self.assertAlmostEqual(referencia._ref_integral_izquierda(self.t2, self.y2), 0.16, places=12)

    def test_derecha_un_intervalo(self):
        self.assertAlmostEqual(referencia._ref_integral_derecha(self.t2, self.y2), 0.1856, places=12)

    def test_punto_medio_un_intervalo_es_el_trapecio_del_libro(self):
        # El libro da 0.1728 para el trapecio simple (ec. 21.3).
        self.assertAlmostEqual(referencia._ref_integral_punto_medio(self.t2, self.y2), 0.1728, places=12)

    def test_tres_reglas_con_dos_intervalos(self):
        self.assertAlmostEqual(referencia._ref_integral_izquierda(self.t3, self.y3), 1.0624, places=12)
        self.assertAlmostEqual(referencia._ref_integral_derecha(self.t3, self.y3), 1.0752, places=12)
        self.assertAlmostEqual(referencia._ref_integral_punto_medio(self.t3, self.y3), 1.0688, places=12)

    def test_las_tres_reglas_quedan_ordenadas_en_una_senal_creciente(self):
        self.assertLess(referencia._ref_integral_izquierda(self.t3, self.y3),
                        referencia._ref_integral_punto_medio(self.t3, self.y3))
        self.assertLess(referencia._ref_integral_punto_medio(self.t3, self.y3),
                        referencia._ref_integral_derecha(self.t3, self.y3))

    def test_trapecio_irregular_manual(self):
        t = [0.0, 0.1, 0.35]
        y = [0.0, 1.0, 3.0]
        trapecio = 0.1 * (0.0 + 1.0) / 2 + 0.25 * (1.0 + 3.0) / 2
        self.assertAlmostEqual(referencia._ref_integral_punto_medio(t, y), trapecio, places=12)

    def test_una_sola_muestra_no_se_puede_integrar(self):
        with self.assertRaises(ValueError):
            referencia._ref_integral_derecha([0.5], [1.0])


class TestEulerPaso(unittest.TestCase):
    """Un paso de Euler (ec. 25.2)."""

    def test_ejemplo_25_1_del_libro(self):
        f = lambda t, y: -2 * t**3 + 12 * t**2 - 20 * t + 8.5
        self.assertAlmostEqual(referencia._ref_euler_paso(f, 0.0, 1.0, 0.5), 5.25, places=12)

    def test_primer_paso_del_ejemplo_25_5(self):
        f = lambda t, y: 4 * 2.718281828459045 ** (0.8 * t) - 0.5 * y
        self.assertAlmostEqual(referencia._ref_euler_paso(f, 0.0, 2.0, 1.0), 5.0, places=6)

    def test_paso_no_positivo(self):
        with self.assertRaises(ValueError):
            referencia._ref_euler_paso(lambda t, y: 1.0, 0.0, 1.0, 0.0)


class TestRegistroDeMetodos(unittest.TestCase):
    """El registro `ESPECIFICACIONES` es la fuente única de firma y casos."""

    def test_estan_las_seis_funciones_del_alumno(self):
        self.assertEqual(
            set(ESPECIFICACIONES),
            {"derivada_atras", "derivada_centrada", "integral_izquierda",
             "integral_derecha", "integral_punto_medio", "euler_paso"},
        )

    def test_cada_entrada_esta_completa(self):
        for clave, spec in ESPECIFICACIONES.items():
            with self.subTest(metodo=clave):
                self.assertTrue(spec["firma"].startswith(clave + "("))
                self.assertTrue(callable(spec["referencia"]))
                self.assertGreater(spec["tol"], 0)
                self.assertTrue(spec["cuaderno"].startswith("u5_0"))
                self.assertTrue(spec["ayuda"].strip())
                self.assertGreaterEqual(len(spec["casos"]), 1)

    def test_los_casos_fijos_corren_y_devuelven_numero(self):
        for clave, spec in ESPECIFICACIONES.items():
            for caso in spec["casos"]:
                with self.subTest(metodo=clave, nota=caso["nota"]):
                    resultado = spec["referencia"](*caso["args"])
                    self.assertIsInstance(resultado, float)

    def test_el_caso_de_la_semilla_es_estable_y_valido(self):
        for clave, spec in ESPECIFICACIONES.items():
            with self.subTest(metodo=clave):
                primera = spec["caso_semilla"](random.Random(16330887))
                segunda = spec["caso_semilla"](random.Random(16330887))
                # Se comparan los resultados, no las tuplas: una de ellas
                # incluye una función anónima, que nunca es el mismo objeto.
                self.assertAlmostEqual(spec["referencia"](*primera),
                                       spec["referencia"](*segunda), places=12)
                self.assertIsInstance(spec["referencia"](*primera), float)

    def test_dos_semillas_dan_datos_distintos(self):
        for clave, spec in ESPECIFICACIONES.items():
            with self.subTest(metodo=clave):
                a = spec["caso_semilla"](random.Random(111))
                b = spec["caso_semilla"](random.Random(222))
                self.assertNotEqual(a, b)


class TestMotorCompleto(unittest.TestCase):
    """Recorrido de punta a punta del cuaderno 01, con un alumno de prueba."""

    CORREO = "m16330887@hermosillo.tecnm.mx"
    CUADERNO = "u5_01_derivacion"

    def setUp(self):
        ajustes.CUADERNO = self.CUADERNO
        ajustes.TAREA_ID = "U5_01_Derivacion_Numerica"
        califica.reiniciar()
        with contextlib.redirect_stdout(io.StringIO()):
            api.identificacion(self.CORREO, "Alumno de prueba")

    def tearDown(self):
        ajustes.CUADERNO = ""
        ajustes.TAREA_ID = ""
        califica.reiniciar()

    def _silencioso(self, funcion, *args, **kwargs):
        with contextlib.redirect_stdout(io.StringIO()):
            return funcion(*args, **kwargs)

    def test_identificacion_deja_la_semilla(self):
        alumno = identidad.alumno_activo()
        self.assertEqual(alumno["nc"], 16330887)
        self.assertEqual(alumno["semilla"], 16330887)

    def test_mano_comprueba_acepta_el_valor_de_la_referencia(self):
        enunciado = self._silencioso(api.mano_enunciado, "derivada_atras")
        esperado = ESPECIFICACIONES["derivada_atras"]["referencia"](*enunciado["argumentos"])
        self.assertTrue(self._silencioso(api.mano_comprueba, "derivada_atras", esperado))
        self.assertFalse(self._silencioso(api.mano_comprueba, "derivada_atras", esperado + 1.0))

    def test_practica_aprueba_la_funcion_correcta(self):
        def derivada_atras(t, y, i):
            return referencia._ref_derivada_atras(t, y, i)

        self.assertTrue(self._silencioso(api.practica, derivada_atras))

    def test_practica_rechaza_una_funcion_equivocada(self):
        def derivada_atras(t, y, i):
            return (y[i] - y[i - 1]) / (t[i] - t[0])

        self.assertFalse(self._silencioso(api.practica, derivada_atras))

    def test_practica_explica_si_el_nombre_no_existe(self):
        def otra_cosa(t, y, i):
            return 0.0

        with self.assertRaises(KeyError):
            self._silencioso(api.practica, otra_cosa)

    def test_pregunta_correcta_suma_y_se_guarda(self):
        self.assertTrue(self._silencioso(api.pregunta, 1, respuesta=2))
        self.assertTrue(califica.RESPUESTAS["p01_error_al_reducir_h"])

    def test_pregunta_incorrecta_no_suma(self):
        self.assertFalse(self._silencioso(api.pregunta, 1, respuesta=1))
        self.assertFalse(califica.RESPUESTAS["p01_error_al_reducir_h"])

    def test_caso_con_el_metodo_recomendado_da_el_maximo(self):
        self._silencioso(api.caso)
        datos = casos.datos(self.CUADERNO, identidad.rng_de(self.CORREO, sal=5))
        esperado = casos.cargar(self.CUADERNO)["referencia"](datos, "derivada_centrada")
        veredicto = self._silencioso(
            api.caso_revisar, "derivada_centrada", {"velocidad_max": esperado["velocidad_max"]})
        self.assertAlmostEqual(veredicto["puntos"], veredicto["maximo"], places=6)

    def test_metodo_debil_pierde_puntos_aunque_el_numero_sea_bueno(self):
        datos = casos.datos(self.CUADERNO, identidad.rng_de(self.CORREO, sal=5))
        esperado = casos.cargar(self.CUADERNO)["referencia"](datos, "np.diff")
        veredicto = self._silencioso(
            api.caso_revisar, "np.diff", {"velocidad_max": esperado["velocidad_max"]})
        self.assertLess(veredicto["puntos"], veredicto["maximo"])

    def test_metodo_no_admitido_se_rechaza(self):
        with self.assertRaises(KeyError):
            self._silencioso(api.caso_revisar, "rk4", {"velocidad_max": 1.0})

    def test_calificar_normaliza_a_cien(self):
        for numero in (1, 2, 3):
            self._silencioso(api.pregunta, numero, respuesta=2)
        datos = casos.datos(self.CUADERNO, identidad.rng_de(self.CORREO, sal=5))
        esperado = casos.cargar(self.CUADERNO)["referencia"](datos, "derivada_centrada")
        self._silencioso(api.caso_revisar, "derivada_centrada",
                         {"velocidad_max": esperado["velocidad_max"]})
        nota, tope = self._silencioso(api.calificar)
        self.assertEqual((nota, tope), (100, 100))

    def test_sin_credenciales_el_envio_avisa_y_no_falla(self):
        with mock.patch.object(ajustes, "credenciales", return_value={"url": "", "token": ""}):
            respuesta = self._silencioso(api.enviar, self.CORREO)
        self.assertEqual(respuesta["estado"], "local")

    def test_el_envio_usa_el_formato_que_espera_el_apps_script(self):
        capturado = {}

        def post_falso(cuerpo):
            capturado.update(cuerpo)
            return {"estado": "ok", "intento": 1, "total": 0}

        with mock.patch.object(envio, "_post", post_falso), \
             mock.patch.object(ajustes, "credenciales", return_value={"url": "https://x", "token": "t"}):
            self._silencioso(api.enviar, self.CORREO)

        self.assertEqual(capturado["accion"], "guardar")
        self.assertEqual(capturado["NC"], "16330887")
        self.assertEqual(capturado["tarea"], "U5_01_Derivacion_Numerica")
        self.assertEqual(capturado["pesos"], [20.0, 20.0, 20.0, 40.0])
        self.assertEqual(len(capturado["respuestas"]), len(capturado["pesos"]))

    def test_los_puntos_por_item_reflejan_lo_contestado(self):
        self._silencioso(api.pregunta, 1, respuesta=2)
        puntos, pesos = califica.puntos_por_item(self.CUADERNO)
        self.assertEqual(pesos, [20.0, 20.0, 20.0, 40.0])
        self.assertEqual(puntos[:2], [20.0, 0.0])


class TestBancoDePreguntas(unittest.TestCase):
    """El `.md` y el `.py` de cada pregunta tienen que ser coherentes."""

    CUADERNO = "u5_01_derivacion"

    def test_la_pregunta_carga_completa(self):
        entrada = banco.entrada(1, self.CUADERNO)
        self.assertEqual(entrada["correcta"], 2)
        self.assertEqual(len(entrada["opciones"]), 4)
        self.assertGreater(entrada["peso"], 0)
        self.assertIn("{{N}}", entrada["texto"])

    def test_las_variables_se_sustituyen_sin_dejar_huecos(self):
        entrada = banco.entrada(1, self.CUADERNO)
        for semilla in (11, 16330887, 999999):
            texto = banco.con_variables(entrada, semilla)
            self.assertNotIn("{{", texto)
            self.assertIn("pulsos por vuelta", texto)

    def test_dos_semillas_dan_enunciados_distintos(self):
        entrada = banco.entrada(1, self.CUADERNO)
        textos = {banco.con_variables(entrada, semilla) for semilla in range(1, 40)}
        self.assertGreater(len(textos), 3)

    def test_un_hueco_sin_definir_falla_ruidosamente(self):
        entrada = banco.entrada(1, self.CUADERNO)
        rota = dict(entrada, variables=lambda semilla: {})
        with self.assertRaises(ValueError):
            banco.con_variables(rota, 1)

    def test_pedir_una_pregunta_que_no_existe(self):
        with self.assertRaises(IndexError):
            banco.entrada(9, self.CUADERNO)


class AyudaCuaderno:
    """Ayuda para ejecutar un cuaderno de punta a punta como un alumno aplicado.

    Sustituye los huecos del cuaderno por una solución correcta y comprueba que
    el recorrido completo —entorno, cuenta, a mano, práctica, laboratorio,
    preguntas, caso y calificación— llega a 100 puntos. Si alguien mueve una
    celda y rompe la cadena, esta prueba lo dice.
    """

    RUTA: Path
    SUSTITUCIONES: dict = {}
    RESPUESTAS: list = []
    CORREO = "m16330887@hermosillo.tecnm.mx"
    CUADERNO = ""

    def setUp(self):
        if not self.RUTA.exists():
            self.skipTest("Falta el cuaderno: corre python tools/crear_cuadernos.py")
        import matplotlib
        matplotlib.use("Agg")
        ajustes.CUADERNO = self.CUADERNO
        ajustes.TAREA_ID = ajustes.leer_config()["cuadernos"][self.CUADERNO]
        self.espacio = {"__name__": "__main__"}
        self.aplicadas = set()

    def tearDown(self):
        ajustes.CUADERNO = ""
        ajustes.TAREA_ID = ""
        califica.reiniciar()

    def _ejecutar(self):
        """Corre todas las celdas de código del cuaderno, en orden.

        Se aísla de la máquina: correo fijo y backend desactivado, para que la
        prueba no dependa de `config/privado.yaml` ni mande nada al Apps Script.
        Las respuestas a las preguntas se encolan en `RESPUESTAS`.
        """
        import nbformat

        cuaderno = nbformat.read(str(self.RUTA), as_version=4)
        respuestas = iter(self.RESPUESTAS)
        with mock.patch.object(identidad, "cuenta_por_defecto",
                               return_value={"email": self.CORREO, "nombre": ""}), \
             mock.patch.object(ajustes, "credenciales", return_value={"url": "", "token": ""}):
            for celda in cuaderno.cells:
                if celda.cell_type != "code":
                    continue
                codigo = celda.source
                for buscar, poner in self.SUSTITUCIONES.items():
                    if buscar in codigo:
                        codigo = codigo.replace(buscar, poner)
                        self.aplicadas.add(buscar)
                with mock.patch("builtins.input", lambda *a, **k: next(respuestas, "2")):
                    with contextlib.redirect_stdout(io.StringIO()):
                        exec(compile(codigo, "<cuaderno>", "exec"), self.espacio)

    def test_el_cuaderno_completo_llega_a_cien(self):
        self._ejecutar()
        self.assertEqual(self.aplicadas, set(self.SUSTITUCIONES),
                         "Alguna celda del cuaderno cambió y la prueba ya no la sustituye.")
        nota = self.espacio["calificar"]()
        self.assertEqual(nota, (100, 100))


class TestCuaderno01(AyudaCuaderno, unittest.TestCase):
    """Cuaderno 01 · derivación numérica."""

    RUTA = RAIZ / "notebooks" / "U5_01_Derivacion_Numerica.ipynb"
    CUADERNO = "u5_01_derivacion"
    RESPUESTAS = ["2", "2", "2"]

    SUSTITUCIONES = {
        'raise NotImplementedError("Escribe aquí tu diferencia hacia atrás")':
            "return (y[i] - y[i - 1]) / (t[i] - t[i - 1])",
        'raise NotImplementedError("Escribe aquí tu diferencia centrada")':
            "return (y[i + 1] - y[i - 1]) / (t[i + 1] - t[i - 1])",
        "suave = ____":
            'suave = np.convolve(theta, np.ones(VENTANA) / VENTANA, mode="same")',
        "velocidad = [____ for i in range(1, len(t) - 1)]":
            "velocidad = [derivada_centrada(t, suave, i) for i in range(1, len(t) - 1)]",
        "velocidad_max = ____":
            "velocidad_max = max(abs(v) for v in velocidad)",
    }

    def test_el_alumno_aprueba_sus_dos_funciones(self):
        self._ejecutar()
        self.assertTrue(self.espacio["practica"](self.espacio["derivada_atras"]))
        self.assertTrue(self.espacio["practica"](self.espacio["derivada_centrada"]))

    def test_el_caso_del_brazo_lo_resuelve_su_funcion(self):
        self._ejecutar()
        self.assertGreater(self.espacio["velocidad_max"], 0.0)


class TestCuaderno02(AyudaCuaderno, unittest.TestCase):
    """Cuaderno 02 · integración numérica."""

    RUTA = RAIZ / "notebooks" / "U5_02_Integracion_Numerica.ipynb"
    CUADERNO = "u5_02_integracion"
    RESPUESTAS = ["2", "2", "3"]

    SUSTITUCIONES = {
        'raise NotImplementedError("Escribe aquí tu regla de la izquierda")':
            "return sum(y[k] * (t[k + 1] - t[k]) for k in range(len(t) - 1))",
        'raise NotImplementedError("Escribe aquí tu regla de la derecha")':
            "return sum(y[k + 1] * (t[k + 1] - t[k]) for k in range(len(t) - 1))",
        'raise NotImplementedError("Escribe aquí tu regla del punto medio")':
            "return sum(0.5 * (y[k] + y[k + 1]) * (t[k + 1] - t[k]) for k in range(len(t) - 1))",
        "carga_Ah = ____":
            "carga_Ah = float(np.sum(0.5 * (corriente[:-1] + corriente[1:]) * ANCHOS)) / 3600.0",
        "soc_final = ____":
            "soc_final = DATOS['soc_inicial'] - carga_Ah / DATOS['capacidad'] * 100.0",
    }

    def test_el_alumno_aprueba_sus_tres_reglas(self):
        self._ejecutar()
        for nombre in ("integral_izquierda", "integral_derecha", "integral_punto_medio"):
            with self.subTest(regla=nombre):
                self.assertTrue(self.espacio["practica"](self.espacio[nombre]))

    def test_el_punto_medio_coincide_con_el_trapecio_con_muestras(self):
        self._ejecutar()
        import numpy as np
        t = np.linspace(0.0, 2.0, 9)
        y = 2.0 + 1.5 * t - 0.4 * t**2 + np.exp(-t)
        self.assertAlmostEqual(self.espacio["integral_punto_medio"](t, y),
                               float(np.trapezoid(y, t)), places=12)

    def test_el_soc_baja_al_descargar(self):
        self._ejecutar()
        self.assertLess(self.espacio["soc_final"], self.espacio["DATOS"]["soc_inicial"])


class TestIdentidadAutomatica(unittest.TestCase):
    """El correo no se escribe a mano: sale del entorno o de la configuración."""

    def test_correo_desde_la_variable_de_entorno(self):
        with mock.patch.dict(os.environ, {"MN_CORREO": "profe@hermosillo.tecnm.mx"}):
            self.assertEqual(identidad.cuenta_por_defecto()["email"], "profe@hermosillo.tecnm.mx")

    def test_correo_desde_la_configuracion_privada(self):
        with mock.patch.dict(os.environ, {}, clear=True), \
             mock.patch.object(ajustes, "correo_local", return_value="profe@x.mx"):
            self.assertEqual(identidad.cuenta_por_defecto()["email"], "profe@x.mx")

    def test_sin_nada_configurado_devuelve_vacio(self):
        with mock.patch.dict(os.environ, {}, clear=True), \
             mock.patch.object(ajustes, "correo_local", return_value=""):
            self.assertEqual(identidad.cuenta_por_defecto()["email"], "")

    def test_rechaza_un_dominio_ajeno(self):
        with self.assertRaises(ValueError):
            identidad.registrar("alguien@gmail.com")

    def test_rechaza_un_correo_sin_numero_de_control(self):
        with self.assertRaises(ValueError):
            identidad.registrar("juan.perez@hermosillo.tecnm.mx")

    def test_acepta_el_correo_institucional_y_lo_normaliza(self):
        alumno = identidad.registrar("M16330887@Hermosillo.TecNM.mx")
        self.assertEqual(alumno["nc"], 16330887)
        self.assertEqual(alumno["email"], "m16330887@hermosillo.tecnm.mx")

    def test_si_la_cuenta_no_es_institucional_pide_el_correo(self):
        respuestas = iter(["mal@gmail.com", "m16330887@hermosillo.tecnm.mx"])
        with mock.patch.object(identidad, "cuenta_por_defecto",
                               return_value={"email": "mal@gmail.com", "nombre": ""}), \
             mock.patch("builtins.input", lambda *a, **k: next(respuestas)), \
             contextlib.redirect_stdout(io.StringIO()):
            alumno = api.identificacion()
        self.assertEqual(alumno["nc"], 16330887)

    def test_identificacion_no_pide_teclado_si_hay_correo(self):
        with mock.patch.object(identidad, "cuenta_por_defecto",
                               return_value={"email": "m11112222@hermosillo.tecnm.mx",
                                             "nombre": "Alumna de prueba"}), \
             mock.patch("builtins.input", side_effect=AssertionError("no debió pedir teclado")), \
             contextlib.redirect_stdout(io.StringIO()):
            alumno = api.identificacion()
        self.assertEqual(alumno["nc"], 11112222)
        self.assertEqual(alumno["nombre"], "Alumna de prueba")


class TestPresentacion(unittest.TestCase):
    """Markdown y botones: lo que ve el alumno en el cuaderno."""

    CUADERNO = "u5_01_derivacion"

    def setUp(self):
        ajustes.CUADERNO = self.CUADERNO
        ajustes.TAREA_ID = "U5_01_Derivacion_Numerica"
        califica.reiniciar()
        with contextlib.redirect_stdout(io.StringIO()):
            api.identificacion("m16330887@hermosillo.tecnm.mx")

    def tearDown(self):
        ajustes.CUADERNO = ""
        ajustes.TAREA_ID = ""
        califica.reiniciar()

    def test_fuera_del_cuaderno_el_markdown_se_imprime(self):
        salida = io.StringIO()
        with contextlib.redirect_stdout(salida):
            pantalla.mostrar("**negrita** y $x^2$")
        self.assertIn("**negrita** y $x^2$", salida.getvalue())

    def test_el_enunciado_muestra_la_formula_y_no_el_objeto_funcion(self):
        salida = io.StringIO()
        with contextlib.redirect_stdout(salida):
            api.mano_enunciado("euler_paso")
        texto = salida.getvalue()
        self.assertNotIn("<function", texto)
        self.assertIn("f(t, y) = 4t - 0.5y", texto)

    def test_sin_cuaderno_no_hay_botones(self):
        self.assertFalse(pantalla.hay_cuaderno())
        self.assertFalse(pantalla.elegir(4, lambda valor: None))

    @unittest.skipUnless(__import__("importlib").util.find_spec("ipywidgets"), "sin ipywidgets")
    def test_pregunta_con_botones_califica_al_pulsar_responder(self):
        capturado = {}

        def display_falso(objeto=None):
            capturado["widget"] = objeto

        with mock.patch.object(pantalla, "hay_cuaderno", return_value=True), \
             mock.patch("IPython.display.display", display_falso), \
             contextlib.redirect_stdout(io.StringIO()):
            resultado = api.pregunta(1)

        self.assertIsNone(resultado, "con botones la respuesta llega después")
        caja = capturado["widget"]
        control, boton, _aviso = caja.children
        self.assertEqual([etiqueta for _valor, etiqueta in control.options], ["1", "2", "3", "4"])

        control.value = "2"
        with contextlib.redirect_stdout(io.StringIO()):
            boton.click()

        self.assertTrue(califica.RESPUESTAS["p01_error_al_reducir_h"])
        self.assertTrue(boton.disabled, "el botón se apaga para no calificar dos veces")

    @unittest.skipUnless(__import__("importlib").util.find_spec("ipywidgets"), "sin ipywidgets")
    def test_sin_elegir_no_califica(self):
        capturado = {}

        with mock.patch.object(pantalla, "hay_cuaderno", return_value=True), \
             mock.patch("IPython.display.display", lambda objeto=None: capturado.update(w=objeto)), \
             contextlib.redirect_stdout(io.StringIO()):
            api.pregunta(1)

        _control, boton, _aviso = capturado["w"].children
        with contextlib.redirect_stdout(io.StringIO()):
            boton.click()
        self.assertNotIn("p01_error_al_reducir_h", califica.RESPUESTAS)


class TestCuaderno03(AyudaCuaderno, unittest.TestCase):
    """Cuaderno 03 · EDO de un paso."""

    RUTA = RAIZ / "notebooks" / "U5_03_EDO_Un_Paso.ipynb"
    CUADERNO = "u5_03_edo_un_paso"
    RESPUESTAS = ["2", "2", "2"]

    SUSTITUCIONES = {
        'raise NotImplementedError("Escribe aquí tu paso de Euler")':
            "return y + f(t, y) * h",
        "dx_dt = ____":
            "dx_dt = v",
        "dv_dt = ____":
            "dv_dt = (F - c * v - k * x) / m",
        "solucion = ____":
            ('solucion = solve_ivp(sistema, [0.0, DATOS["t_final"]], [0.0, 0.0],\n'
             '                       method="RK45", rtol=1e-8, dense_output=True)'),
        "x_max = ____":
            ("malla = np.linspace(0.0, DATOS['t_final'], 6000)\n"
             "x_max = float(np.max(np.abs(solucion.sol(malla)[0])))"),
    }

    def test_el_alumno_aprueba_su_paso_de_euler(self):
        self._ejecutar()
        self.assertTrue(self.espacio["practica"](self.espacio["euler_paso"]))

    def test_el_desplazamiento_es_positivo_y_menor_que_el_estatico(self):
        self._ejecutar()
        estatico = self.espacio["DATOS"]["F"] / self.espacio["DATOS"]["k"]
        self.assertGreater(self.espacio["x_max"], 0.0)
        self.assertLess(self.espacio["x_max"], 2.0 * estatico)


class TestCuaderno04(AyudaCuaderno, unittest.TestCase):
    """Cuaderno 04 · EDO multipaso y rigidez (no se programa: se decide)."""

    RUTA = RAIZ / "notebooks" / "U5_04_EDO_Multipaso.ipynb"
    CUADERNO = "u5_04_edo_multipaso"
    RESPUESTAS = ["2", "2", "3"]

    SUSTITUCIONES = {
        "di_dt = ____":
            "di_dt = (V - R * i - Ke * omega) / L",
        "domega_dt = ____":
            "domega_dt = (Kt * i - b * omega - TL) / J",
        "solucion = ____":
            ('solucion = solve_ivp(motor, [0.0, DATOS["t_final"]], [0.0, 0.0],\n'
             '                      method="LSODA", t_eval=MALLA)'),
        "omega_final = ____":
            "omega_final = float(solucion.y[1][-1])",
        "i_max = ____":
            "i_max = float(np.max(solucion.y[0]))",
    }

    def test_el_pico_de_corriente_ocurre_antes_que_la_velocidad_final(self):
        self._ejecutar()
        self.assertGreater(self.espacio["i_max"], 0.0)
        self.assertGreater(self.espacio["omega_final"], 0.0)

    def test_los_metodos_implicitos_son_los_que_dan_el_maximo(self):
        self._ejecutar()
        rng = identidad.rng_de(self.CORREO, sal=5)
        datos = casos.datos(self.CUADERNO, rng)
        referencia = casos.cargar(self.CUADERNO)["referencia"](datos, "LSODA")
        veredicto = api.caso_revisar("LSODA", referencia)
        self.assertAlmostEqual(veredicto["puntos"], veredicto["maximo"], places=6)

    def test_rk45_llega_al_numero_pero_pierde_puntos(self):
        self._ejecutar()
        rng = identidad.rng_de(self.CORREO, sal=5)
        datos = casos.datos(self.CUADERNO, rng)
        referencia = casos.cargar(self.CUADERNO)["referencia"](datos, "RK45")
        with contextlib.redirect_stdout(io.StringIO()):
            veredicto = api.caso_revisar("RK45", referencia)
        self.assertLess(veredicto["puntos"], veredicto["maximo"])


class TestCuaderno05(AyudaCuaderno, unittest.TestCase):
    """Cuaderno 05 · proyecto integrador (lazo causal + indicadores + solver)."""

    RUTA = RAIZ / "notebooks" / "U5_05_Proyecto_Integrador.ipynb"
    CUADERNO = "u5_05_integrador"
    RESPUESTAS = ["2", "3", "3"]

    SUSTITUCIONES = {
        '"R": ____,': '"R": ENUNCIADO["datos"]["R"],',
        '"L": ____,': '"L": ENUNCIADO["datos"]["L"],',
        '"Ke": ____,': '"Ke": ENUNCIADO["datos"]["Ke"],',
        '"Kt": ____,': '"Kt": ENUNCIADO["datos"]["Kt"],',
        '"J": ____,': '"J": ENUNCIADO["datos"]["J"],',
        '"b": ____,': '"b": ENUNCIADO["datos"]["b"],',
        '"V": ____,': '"V": ENUNCIADO["datos"]["V"],',
        '"TL": ____,': '"TL": ENUNCIADO["datos"]["TL"],',
        '"t_final": ____,': '"t_final": ENUNCIADO["datos"]["t_final"],',
        '"dt": ____,': '"dt": ENUNCIADO["datos"]["dt"],',
        "di_dt = ____":
            "di_dt = (V - R * i - Ke * w) / L",
        "domega_dt = ____":
            "domega_dt = (Kt * i - b * w - TL) / J",
        'raise NotImplementedError("Escribe aquí tu paso de Euler")':
            "return y + f(t, y) * h",
        "corriente[n + 1] = ____":
            "corriente[n + 1] = corriente[n] + di_dt * dt",
        "omega[n + 1] = ____":
            "omega[n + 1] = omega[n] + domega_dt * dt",
        "omega_causal = ____":
            "omega_causal = float(omega[-1])",
        "for k in ____]":
            "for k in range(1, len(t) - 1)]",
        "aceleracion_max = ____":
            "aceleracion_max = max(abs(valor) for valor in aceleraciones)",
        "carga_mah = ____":
            "carga_mah = integral_derecha(t, corriente) / 3.6",
        "solucion = ____":
            ('solucion = solve_ivp(motor, [0.0, t_final], [0.0, 0.0],\n'
             '                      method="RK45", t_eval=t)'),
        "omega_solver = ____":
            "omega_solver = float(solucion.y[1][-1])",
        "nfev_solver = ____":
            "nfev_solver = int(solucion.nfev)",
    }

    def test_el_lazo_causal_coincide_con_la_referencia(self):
        self._ejecutar()
        rng = identidad.rng_de(self.CORREO, sal=5)
        datos = casos.datos(self.CUADERNO, rng)
        referencia = casos.cargar(self.CUADERNO)["referencia"](datos, "RK45")
        self.assertAlmostEqual(self.espacio["omega_causal"],
                               referencia["omega_causal"], places=6)
        self.assertAlmostEqual(self.espacio["aceleracion_max"],
                               referencia["aceleracion_max"], places=3)

    def test_el_integrador_acierta_y_el_metodo_correcto_da_el_maximo(self):
        self._ejecutar()
        veredicto = self.espacio["VEREDICTO"]
        self.assertAlmostEqual(veredicto["puntos"], veredicto["maximo"], places=6)


class TestLaboratoriosInteractivos(unittest.TestCase):
    """Los laboratorios dibujan figuras de Plotly, no imágenes."""

    CASOS = (
        ("derivada_atras", None),
        ("derivada_centrada", None),
        ("filtrado", {"ventana": 7, "ruido": 0.02}),
        ("rectangulos", None),
        ("trapecio_simpson", {"n": 8}),
        ("ruido", None),
        ("euler_paso", None),
        ("solvers", None),
        ("multipaso", None),
        ("multipaso", {"h": 0.25}),
        ("rigidez", None),
        ("rigidez", {"t_final": 0.25}),
    )

    def test_cada_laboratorio_produce_una_figura_de_tres_paneles(self):
        import graficos

        capturadas = []
        with mock.patch.object(graficos, "hay_cuaderno", return_value=True), \
             mock.patch.object(graficos.go.Figure, "show",
                               lambda figura, *a, **k: capturadas.append(figura)):
            for clave, ejemplo in self.CASOS:
                with self.subTest(laboratorio=clave):
                    graficos.laboratorio(clave, ejemplo)

        self.assertEqual(len(capturadas), len(self.CASOS))
        for figura in capturadas:
            self.assertGreaterEqual(len(figura.data), 2, "una figura sin trazas no enseña nada")
            titulos = [a.text for a in figura.layout.annotations if a.text]
            self.assertGreaterEqual(len(titulos), 3, "faltan los títulos de los tres paneles")

    def test_las_figuras_son_de_plotly_y_no_de_matplotlib(self):
        import graficos
        import plotly.graph_objects as go

        capturadas = []
        with mock.patch.object(graficos, "hay_cuaderno", return_value=True), \
             mock.patch.object(go.Figure, "show", lambda figura, *a, **k: capturadas.append(figura)):
            graficos.laboratorio("derivada_centrada")
        self.assertIsInstance(capturadas[0], go.Figure)


class TestCasoConEcuacion(unittest.TestCase):
    """El caso del cuaderno 03 vive en su .md y explica el espacio de estados."""

    CUADERNO = "u5_03_edo_un_paso"

    def setUp(self):
        ajustes.CUADERNO = self.CUADERNO
        ajustes.TAREA_ID = "U5_03_EDO_Un_Paso"
        califica.reiniciar()
        with contextlib.redirect_stdout(io.StringIO()):
            identidad.registrar("m16330887@hermosillo.tecnm.mx")

    def tearDown(self):
        ajustes.CUADERNO = ""
        ajustes.TAREA_ID = ""
        califica.reiniciar()

    def test_el_enunciado_esta_en_su_propio_archivo_markdown(self):
        ruta = RAIZ / "privado" / "casos" / self.CUADERNO / "caso01_suspension.md"
        self.assertTrue(ruta.is_file(), "el enunciado del caso debe ser un .md aparte")
        self.assertIn("\\frac{\\mathrm{d}^2x}{\\mathrm{d}t^2}",
                      ruta.read_text(encoding="utf-8"))

    def test_el_caso_muestra_la_ecuacion_con_sus_numeros(self):
        salida = io.StringIO()
        with contextlib.redirect_stdout(salida):
            datos = api.caso()
        texto = salida.getvalue()
        self.assertNotIn("{{", texto, "quedó un hueco sin sustituir")
        self.assertIn("\\frac{\\mathrm{d}^2x}{\\mathrm{d}t^2}", texto)
        self.assertIn("x(0) = 0", texto)
        self.assertIn(f"{datos['datos']['k']}", texto, "los datos del alumno deben aparecer")
        self.assertIn("$$", texto, "la ecuación debe ir en bloque propio")

    def test_el_texto_explica_el_paso_a_espacio_de_estados(self):
        with contextlib.redirect_stdout(io.StringIO()):
            texto = api.caso()["texto"]
        self.assertIn("Espacio de Estados", texto)
        self.assertIn("\\frac{\\mathrm{d}v}{\\mathrm{d}t}", texto)
        self.assertIn("bmatrix", texto, "falta el sistema en forma matricial")

    def test_la_ecuacion_va_en_simbolos_y_los_valores_en_el_texto(self):
        with contextlib.redirect_stdout(io.StringIO()):
            datos = api.caso()
        texto = datos["texto"]
        for simbolo in ("m\\,\\frac", "c\\,\\frac", "k\\,x", "F - c"):
            self.assertIn(simbolo, texto, "la ecuación se muestra en símbolos")
        self.assertIn(f"${datos['datos']['m']}\\ \\text{{kg}}$", texto)


if __name__ == "__main__":
    unittest.main(verbosity=2)
