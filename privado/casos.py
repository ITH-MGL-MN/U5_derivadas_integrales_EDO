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

# ---------------------------------------------------------------------------
# Cuaderno 03 · Masa-resorte-amortiguador
# ---------------------------------------------------------------------------


def _datos_masa(rng: random.Random) -> dict:
    """Parámetros del sistema masa-resorte-amortiguador del alumno.

    Args:
        rng: generador sembrado con el número de control.

    Returns:
        dict: `m` (kg), `c` (N·s/m), `k` (N/m), `F` (N), `t_final` (s),
        `frecuencia` (rad/s, la natural) y `dt_recomendado` (s).
    """
    masa = round(rng.uniform(0.8, 2.5), 2)
    rigidez = round(rng.uniform(45.0, 130.0), 1)
    amortiguamiento = round(rng.uniform(2.0, 9.0), 2)
    fuerza = round(rng.uniform(6.0, 20.0), 2)
    frecuencia = float(np.sqrt(rigidez / masa))
    # Paso fijo de 10 ms: es el que se usa en un lazo de control real y el que
    # se le pide al alumno si elige Euler.
    dt = 0.01
    return {"m": masa, "c": amortiguamiento, "k": rigidez, "F": fuerza,
            "t_final": 3.0, "frecuencia": round(frecuencia, 3), "dt_recomendado": dt}


def _estado_masa(t, estado, datos: dict) -> list:
    """Derivadas del sistema en forma de dos ecuaciones de primer orden.

    Args:
        t: instante (no se usa, el sistema es autónomo).
        estado: `[x, v]`.
        datos: parámetros del sistema.

    Returns:
        list: `[v, (F - c v - k x) / m]`.
    """
    posicion, velocidad = estado
    aceleracion = (datos["F"] - datos["c"] * velocidad - datos["k"] * posicion) / datos["m"]
    return [velocidad, aceleracion]


def _referencia_masa(datos: dict, metodo: str) -> dict:
    """Desplazamiento máximo del sistema con el método declarado.

    Args:
        datos: lo que devuelve `_datos_masa()`.
        metodo: uno de los admitidos en `METODOS_MASA`.

    Returns:
        dict: `{"x_max": float}` en metros.
    """
    from scipy.integrate import solve_ivp

    if metodo == "Euler":
        paso = datos["dt_recomendado"]
        malla = np.arange(0.0, datos["t_final"] + 1e-12, paso)
        estado = np.array([0.0, 0.0])
        posiciones = [0.0]
        for indice in range(malla.size - 1):
            derivadas = _estado_masa(malla[indice], estado, datos)
            estado = estado + np.array(derivadas) * paso
            posiciones.append(float(estado[0]))
        return {"x_max": float(np.max(np.abs(posiciones)))}

    solucion = solve_ivp(_estado_masa, [0.0, datos["t_final"]], [0.0, 0.0],
                         args=(datos,), method=metodo, rtol=1e-8, atol=1e-10,
                         dense_output=True)
    malla = np.linspace(0.0, datos["t_final"], 6000)
    return {"x_max": float(np.max(np.abs(solucion.sol(malla)[0])))}


METODOS_MASA = {
    "RK45": {"puntos": 20.0, "tol": 0.01,
             "nota": "Correcto: el integrador por defecto para un sistema no rígido."},
    "RK23": {"puntos": 18.0, "tol": 0.01,
             "nota": "Aceptable: menos orden y más evaluaciones que RK45."},
    "BDF": {"puntos": 14.0, "tol": 0.01,
            "nota": "Funciona, pero es implícito: aquí no hay rigidez que lo justifique."},
    "Euler": {"puntos": 10.0, "tol": 0.02,
              "nota": "Suficiente con el paso recomendado, pero caro en pasos y frágil si "
                      "el sistema fuera más rápido."},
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
    "u5_03_edo_un_paso": {
        "titulo": "Suspensión de un robot: masa, resorte y amortiguador",
        "claves": ["x_max"],
        "unidades": {"x_max": "m"},
        "datos": _datos_masa,
        "referencia": _referencia_masa,
        "metodos": METODOS_MASA,
        "ecuacion": (
            "$$ m\\,\\frac{\\mathrm{d}^2x}{\\mathrm{d}t^2} = "
            "F - c\\,\\frac{\\mathrm{d}x}{\\mathrm{d}t} - k\\,x, "
            "\\qquad x(0) = 0,\\; v(0) = 0 $$"
        ),
        "enunciado": (
            "La suspensión de un robot es una masa de {m} kg sobre un resorte de "
            "{k} N/m con un amortiguador de {c} N*s/m. Se aplica una fuerza "
            "constante de {F} N y el sistema arranca en reposo. Su frecuencia "
            "natural es {frecuencia} rad/s.\n"
            "En la ecuación, $m$ es la masa, $c$ el amortiguamiento, $k$ la "
            "rigidez y $F$ la fuerza aplicada: esos son tus valores."
        ),
        "tarea": (
            "Simula hasta {t_final} s y reporta el desplazamiento máximo en metros. "
            "Para un lazo de paso fijo, usa un paso de {dt_recomendado} s."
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
