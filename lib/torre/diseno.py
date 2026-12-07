"""Decisiones de diseño: ¿qué tan cerca puede volar el dron?

El magnetómetro del dron también sirve de brújula: mide la dirección del campo
terrestre para estimar el rumbo. Cuando el dron se acerca a la línea, el campo
de los cables se suma al terrestre y la dirección medida gira. Si el giro pasa
de unos cuantos grados, el rumbo deja de ser confiable.

La pregunta de diseño es entonces: **¿a qué distancia lateral del eje de la
línea el error de rumbo se queda por debajo del umbral?** Es una ecuación que
no tiene despeje a mano, porque en el campo total intervienen seis conductores a
alturas distintas. Se resuelve como problema de raíces con bisección, secante y
Newton, y se comparan las iteraciones de los tres.
"""

from __future__ import annotations

import numpy as np

from . import campo as campo_mod
from . import geometria


def desviacion_de_rumbo(distancia: float, z: float = None,
                        corriente_pico: float = None,
                        fases: int = 12) -> float:
    """Mayor ángulo entre el campo medido y el terrestre en un ciclo de 60 Hz.

    Args:
        distancia: separación lateral al eje de la línea, en metros. Conviene
            mantenerse fuera del semiancho de la torre (3 m).
        z: altura de vuelo en metros; por omisión, la del modelo (44 m).
        corriente_pico: amperes de pico de las fases.
        fases: cuántos instantes del ciclo se revisan.

    Returns:
        float: desviación en grados; 0 significa que el cable no se nota.
    """
    distancia = abs(float(distancia))
    if distancia < 3.0:
        raise ValueError("La distancia lateral debe ser al menos 3 m: más "
                         "cerca se estaría dentro de la torre")
    punto = np.array([distancia, geometria.DRON["y"],
                      geometria.DRON["z"] if z is None else float(z)])
    periodo = 1.0 / geometria.CABLES["frecuencia"]
    senal = np.linalg.norm(geometria.TIERRA)
    angulos = []
    for k in range(fases):
        medido = campo_mod.campo_total(punto, t=periodo * k / fases,
                                       corriente_pico=corriente_pico)
        coseno = np.dot(medido, geometria.TIERRA) / (
            np.linalg.norm(medido) * senal)
        angulos.append(np.degrees(np.arccos(np.clip(coseno, -1.0, 1.0))))
    return float(max(angulos))



def biseccion(f, a: float, b: float, tolerancia: float = 1e-6,
              maximo: int = 200) -> dict:
    """Método de bisección para una raíz en el intervalo `[a, b]`.

    Args:
        f: función continua con cambio de signo entre `a` y `b`.
        a, b: extremos del intervalo.
        tolerancia: ancho final aceptado del intervalo.
        maximo: número máximo de iteraciones.

    Returns:
        dict: con `raiz`, `iteraciones` (lista de puntos medios) e `historial`
        (ancho del intervalo en cada iteración).

    Raises:
        ValueError: si no hay cambio de signo en el intervalo.
    """
    fa, fb = f(a), f(b)
    if fa * fb > 0:
        raise ValueError("La función no cambia de signo en el intervalo")
    iteraciones, historial = [], []
    for _ in range(maximo):
        medio = 0.5 * (a + b)
        fm = f(medio)
        iteraciones.append(medio)
        historial.append(abs(b - a))
        if abs(b - a) < tolerancia or fm == 0.0:
            break
        if fa * fm < 0:
            b, fb = medio, fm
        else:
            a, fa = medio, fm
    return {"raiz": iteraciones[-1], "iteraciones": iteraciones,
            "historial": np.array(historial)}


def secante(f, x0: float, x1: float, tolerancia: float = 1e-6,
            maximo: int = 200) -> dict:
    """Método de la secante (no necesita derivada).

    Args:
        f: función escalar.
        x0, x1: dos puntos de arranque distintos.
        tolerancia: cambio relativo aceptado entre iteraciones.
        maximo: número máximo de iteraciones.

    Returns:
        dict: con `raiz`, `iteraciones` e `historial` (error relativo).

    Raises:
        RuntimeError: si no converge en `maximo` iteraciones.
    """
    f0, f1 = f(x0), f(x1)
    iteraciones, historial = [x0, x1], []
    for _ in range(maximo):
        if abs(f1) < tolerancia:
            return {"raiz": x1, "iteraciones": iteraciones,
                    "historial": np.array(historial)}
        if f1 == f0:
            break
        x2 = x1 - f1 * (x1 - x0) / (f1 - f0)
        cambio = abs(x2 - x1) / max(abs(x2), 1e-30)
        iteraciones.append(x2)
        historial.append(cambio)
        if cambio < tolerancia:
            return {"raiz": x2, "iteraciones": iteraciones,
                    "historial": np.array(historial)}
        x0, f0 = x1, f1
        x1, f1 = x2, f(x2)
    raise RuntimeError(f"La secante no convergió en {maximo} iteraciones")


def newton(f, df, x0: float, tolerancia: float = 1e-6,
           maximo: int = 200) -> dict:
    """Método de Newton–Raphson.

    Args:
        f: función escalar.
        df: derivada de `f` (puede ser una diferencia finita, ver
            `derivada_central`).
        x0: punto de arranque.
        tolerancia: cambio relativo aceptado entre iteraciones.
        maximo: número máximo de iteraciones.

    Returns:
        dict: con `raiz`, `iteraciones` e `historial` (error relativo).

    Raises:
        RuntimeError: si la derivada se anula o no converge.
    """
    x = float(x0)
    iteraciones, historial = [x], []
    for _ in range(maximo):
        pendiente = df(x)
        if pendiente == 0.0:
            raise RuntimeError("Derivada nula: Newton no puede continuar")
        nuevo = x - f(x) / pendiente
        cambio = abs(nuevo - x) / max(abs(nuevo), 1e-30)
        iteraciones.append(nuevo)
        historial.append(cambio)
        x = nuevo
        if cambio < tolerancia:
            return {"raiz": x, "iteraciones": iteraciones,
                    "historial": np.array(historial)}
    raise RuntimeError(f"Newton no convergió en {maximo} iteraciones")


def derivada_central(f, x: float, paso: float = 1e-3) -> float:
    """Derivada por diferencia central, para alimentar a Newton.

    Args:
        f: función escalar.
        x: punto donde se evalúa.
        paso: incremento en las mismas unidades que `x`.

    Returns:
        float: la derivada aproximada.
    """
    return (f(x + paso) - f(x - paso)) / (2.0 * paso)


def distancia_segura(umbral_grados: float = 5.0, z: float = None,
                     cerca: float = 9.0, lejos: float = 60.0,
                     corriente_pico: float = None,
                     tolerancia: float = 1e-4) -> dict:
    """Distancia lateral mínima para que el rumbo no se desvíe más del umbral.

    Args:
        umbral_grados: desviación máxima aceptable, en grados.
        z: altura de vuelo en metros.
        cerca, lejos: intervalo donde se busca la raíz, en metros. En `cerca`
            la desviación debe superar el umbral y en `lejos` debe quedarse por
            debajo; si no, se avisa con un error.
        corriente_pico: amperes de pico de las fases.
        tolerancia: tolerancia de los tres métodos.

    Returns:
        dict: con la `raiz` de cada método (`biseccion`, `secante`, `newton`),
        sus tablas de iteraciones y la desviación que queda en la raíz.
    """

    def exceso(distancia):
        return desviacion_de_rumbo(distancia, z, corriente_pico) - umbral_grados

    resultado = {
        "biseccion": biseccion(exceso, cerca, lejos, tolerancia),
        "secante": secante(exceso, cerca, 0.5 * (cerca + lejos), tolerancia),
        "newton": newton(exceso, lambda d: derivada_central(exceso, d),
                         cerca, tolerancia),
    }
    resultado["desviacion_final"] = desviacion_de_rumbo(
        resultado["biseccion"]["raiz"], z, corriente_pico)
    return resultado
