"""Casos de ingeniería de cada cuaderno: datos, rúbrica y referencia.

Un caso tiene tres piezas:

- `datos(rng)`: los parámetros del alumno (siempre sembrados con su número de
  control);
- `referencia(datos, metodo)`: el resultado correcto **calculado con ese mismo
  método**, para que la comparación sea justa;
- `metodos`: cuánto vale cada método y con qué tolerancia se acepta su número.

El caso del cuaderno 05 (integrador) se apoya en los cuatro anteriores.

Estado actual: **implementado el del cuaderno 01**. Los demás se agregan al
escribir su cuaderno (fases F6 y F7); `existe()` devuelve `False` mientras
tanto y `calificar()` simplemente no los cuenta.
"""

from __future__ import annotations

import random

import numpy as np

from .referencia import _ref_derivada_centrada

# Puntos del caso: mitad por elegir bien el método, mitad por los números.
PUNTOS_METODO = 20.0
PUNTOS_RESULTADO = 20.0

_VENTANA = 7          # muestras de la media móvil que el enunciado recomienda


def _datos_brazo(rng: random.Random) -> dict:
    """Genera la telemetría del brazo.

    Args:
        rng: generador sembrado con el número de control.

    Returns:
        dict: `t` (s), `theta` (rad, con ruido), `amplitud` (rad),
    `frecuencia` (Hz), `ruido` (rad, desviación estándar) y `dt_ms`.
    """
    dt = 0.001
    muestras = 2000
    amplitud = round(rng.uniform(0.4, 1.2), 3)
    frecuencia = round(rng.uniform(0.5, 2.0), 3)
    ruido = round(rng.uniform(0.001, 0.004), 5)
    t = np.arange(muestras) * dt
    limpio = amplitud * np.sin(2 * np.pi * frecuencia * t)
    medido = limpio + np.random.default_rng(rng.getrandbits(32)).normal(0.0, ruido, muestras)
    return {"t": t, "theta": medido, "amplitud": amplitud,
        "frecuencia": frecuencia, "ruido": ruido, "dt_ms": 1.0}


def _velocidad_maxima(t: np.ndarray, theta: np.ndarray, filtrar: bool) -> float:
    """Máxima velocidad angular estimada, opcionalmente tras filtrar.

    Args:
        t: tiempos.
        theta: ángulo medido.
        filtrar: si aplica la media móvil del enunciado.

    Returns:
        float: velocidad angular máxima en rad/s.
    """
    señal = theta
    if filtrar:
        señal = np.convolve(theta, np.ones(_VENTANA) / _VENTANA, mode="same")
    derivadas = [_ref_derivada_centrada(t, señal, i) for i in range(1, len(señal) - 1)]
    return float(max(abs(valor) for valor in derivadas))


def _referencia_brazo(datos: dict, metodo: str) -> dict:
    """Resultado correcto del caso del brazo con el método declarado.

    Args:
        datos: lo que devuelve `_datos_brazo()`.
        metodo: uno de los admitidos en `METODOS_BRAZO`.

    Returns:
        dict: `{"velocidad_max": float}` en rad/s.
    """
    filtra = metodo != "np.diff"
    return {"velocidad_max": _velocidad_maxima(datos["t"], datos["theta"], filtra)}


METODOS_BRAZO = {
    "derivada_centrada": {"puntos": 20.0, "tol": 0.03,
                          "nota": "Correcto: centrada sobre la señal filtrada."},
    "np.gradient": {"puntos": 18.0, "tol": 0.03,
                    "nota": "Aceptable: hace lo mismo que la centrada, con menos control."},
    "np.diff": {"puntos": 6.0, "tol": 0.10,
                "nota": "Insuficiente: deriva sin filtrar y el ruido domina."},
}

# ---------------------------------------------------------------------------
# Cuaderno 02 · Contador de carga de una batería (Coulomb counting)
# ---------------------------------------------------------------------------


def _datos_bateria(rng: random.Random) -> dict:
    """Genera la telemetría de corriente de un paquete de baterías.

    Args:
        rng: generador sembrado con el número de control.

    Returns:
        dict: `t` (s, con separación irregular como en un bus CAN),
        `corriente` (A, positiva al descargar), `capacidad` (Ah),
        `soc_inicial` (%), `dt_min` y `dt_max` (s), `i_max` (A).
    """
    capacidad = round(rng.uniform(2.0, 8.0), 2)
    soc_inicial = round(rng.uniform(60.0, 95.0), 1)
    muestras = 400
    base = round(rng.uniform(1.5, 2.5), 3)
    amplitud = round(rng.uniform(2.0, 3.5), 2)
    periodo = round(rng.uniform(10.0, 16.0), 1)

    pasos = [float(rng.choice([0.5, 1.0, 2.0, 3.0, 5.0])) for _ in range(muestras - 1)]
    t = np.concatenate(([0.0], np.cumsum(pasos)))
    # Descarga con una ondulación rápida y dos picos, como el arranque de un motor.
    corriente = base + amplitud * np.sin(2 * np.pi * t / periodo)
    for centro in (t[muestras // 4], t[3 * muestras // 4]):
        corriente = corriente + 3.0 * np.exp(-((t - centro) ** 2) / (2 * 4.0**2))
    corriente = np.round(corriente, 4)

    return {"t": t, "corriente": corriente, "capacidad": capacidad,
            "soc_inicial": soc_inicial, "dt_min": float(min(pasos)),
            "dt_max": float(max(pasos)), "i_max": float(corriente.max()),
            "periodo": periodo}


def _referencia_bateria(datos: dict, metodo: str) -> dict:
    """Estado de carga final con el método declarado.

    Args:
        datos: lo que devuelve `_datos_bateria()`.
        metodo: uno de los admitidos en `METODOS_BATERIA`.

    Returns:
        dict: `{"soc_final": float}` en porcentaje.
    """
    t, corriente = datos["t"], datos["corriente"]
    anchos = np.diff(t)
    if metodo == "integral_derecha":
        carga = float(np.sum(corriente[1:] * anchos))
    elif metodo == "simpson":
        # Simpson sobre tiempos desiguales: se aplica sobre una malla uniforme
        # ficticia, que es justo el error que este método castiga.
        uniforme = np.linspace(t[0], t[-1], len(t))
        carga = float(np.trapezoid(np.interp(uniforme, t, corriente), uniforme))
    else:                      # trapecio irregular y punto medio con datos
        carga = float(np.sum(0.5 * (corriente[:-1] + corriente[1:]) * anchos))
    soc = datos["soc_inicial"] - carga / 3600.0 / datos["capacidad"] * 100.0
    return {"soc_final": soc}


METODOS_BATERIA = {
    "trapecio_irregular": {"puntos": 20.0, "tol": 0.002,
                           "nota": "Correcto: trapecio con el ancho de cada intervalo."},
    "integral_punto_medio": {"puntos": 18.0, "tol": 0.002,
                             "nota": "Da el mismo número con muestras, pero no se justifica: "
                                     "el punto medio necesita el valor del centro."},
    "simpson": {"puntos": 10.0, "tol": 0.005,
                "nota": "Inadecuado: Simpson exige separación uniforme."},
    "integral_derecha": {"puntos": 6.0, "tol": 0.01,
                         "nota": "Insuficiente: usa solo la muestra nueva y acumula sesgo."},
}

CASOS = {
    "u5_01_derivacion": {
        "titulo": "Aceleración de un brazo robótico con encoder ruidoso",
        "claves": ["velocidad_max"],
        "unidades": {"velocidad_max": "rad/s"},
        "datos": _datos_brazo,
        "referencia": _referencia_brazo,
        "metodos": METODOS_BRAZO,
        "enunciado": (
            "El encoder de un brazo entrega {muestras} muestras cada {dt_ms} ms, "
            "con ruido gaussiano de {ruido} rad. La amplitud del movimiento es "
            "{amplitud} rad y su frecuencia {frecuencia} Hz.\n"
            "Reporta la velocidad angular máxima en rad/s."
        ),
    },
    "u5_02_integracion": {
        "titulo": "Estado de carga de una batería por conteo de coulombs",
        "claves": ["soc_final"],
        "unidades": {"soc_final": "%"},
        "datos": _datos_bateria,
        "referencia": _referencia_bateria,
        "metodos": METODOS_BATERIA,
        "enunciado": (
            "Un paquete de baterías de {capacidad} Ah arranca con {soc_inicial} % de "
            "carga. El bus CAN entrega {muestras} muestras de corriente, con "
            "separación irregular entre {dt_min} s y {dt_max} s, y picos de hasta "
            "{i_max} A.\n"
            "Reporta el estado de carga final en porcentaje."
        ),
    },
}


def existe(cuaderno: str) -> bool:
    """Dice si ese cuaderno ya tiene su caso implementado.

    Args:
        cuaderno: identificador del cuaderno.

    Returns:
        bool: `True` si hay caso.
    """
    return cuaderno in CASOS


def datos(cuaderno: str, rng: random.Random) -> dict:
    """Parámetros del caso para este alumno.

    Args:
        cuaderno: identificador del cuaderno.
        rng: generador sembrado.

    Returns:
        dict: los datos del caso.

    Raises:
        KeyError: si el cuaderno todavía no tiene caso.
    """
    if cuaderno not in CASOS:
        raise KeyError(f"El cuaderno {cuaderno!r} todavía no tiene caso de ingeniería.")
    return CASOS[cuaderno]["datos"](rng)


def verificar(cuaderno: str, metodo: str, resultados: dict, rng: random.Random) -> dict:
    """Califica el caso: método elegido y números entregados.

    Args:
        cuaderno: identificador del cuaderno.
        metodo: método declarado por el alumno.
        resultados: diccionario con las claves del caso.
        rng: generador sembrado con la semilla del alumno.

    Returns:
        dict: `{"puntos", "maximo", "detalle"}`; `detalle` trae, por clave,
        el valor esperado, el obtenido, el error y si acierta.

    Raises:
        KeyError: si el cuaderno no tiene caso o el método no está admitido.
    """
    if cuaderno not in CASOS:
        raise KeyError(f"El cuaderno {cuaderno!r} todavía no tiene caso de ingeniería.")
    caso = CASOS[cuaderno]
    if metodo not in caso["metodos"]:
        raise KeyError(
            f"{metodo!r} no es un método admitido aquí. "
            f"Elige entre: {', '.join(caso['metodos'])}."
        )

    regla = caso["metodos"][metodo]
    esperado = caso["referencia"](caso["datos"](rng), metodo)
    detalle, aciertos = {}, 0
    for clave in caso["claves"]:
        valor_esperado = float(esperado[clave])
        try:
            valor_obtenido = float(resultados[clave])
        except (KeyError, TypeError, ValueError):
            detalle[clave] = {"esperado": valor_esperado, "obtenido": None,
                              "error": None, "acierto": False,
                              "nota": f"Falta la clave {clave!r} en tu diccionario."}
            continue
        error = abs(valor_obtenido - valor_esperado)
        acierto = error <= regla["tol"] * max(abs(valor_esperado), 1e-12)
        aciertos += int(acierto)
        detalle[clave] = {"esperado": valor_esperado, "obtenido": valor_obtenido,
                          "error": error, "acierto": acierto, "nota": ""}

    puntos = regla["puntos"]
    if caso["claves"]:
        puntos += PUNTOS_RESULTADO * aciertos / len(caso["claves"])
    return {
        "puntos": puntos,
        "maximo": PUNTOS_METODO + PUNTOS_RESULTADO,
        "nota_metodo": regla["nota"],
        "detalle": detalle,
    }
