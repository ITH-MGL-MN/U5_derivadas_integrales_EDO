"""Modelo del seguidor de línea: motores, cinemática y controlador.

Aquí vive **todo el modelo físico** del ejemplo del reporte. Cada función está
documentada con lo que aporta y de dónde sale, para que el modelo se pueda
defender en la exposición: es lo que permite simular, diagnosticar la rigidez y
sintonizar el controlador.
"""

from __future__ import annotations

import numpy as np

# ---------------------------------------------------------------------------
# Parámetros. Son fijos (una sola guía para todos los equipos) y están en el
# mismo archivo que los usa, para que sea fácil cambiar uno sin romper el resto.
# ---------------------------------------------------------------------------

# Motor de corriente directa real: la inductancia chica hace que la parte
# eléctrica (tau_e = L/R = 0.2 ms) sea 1000 veces más rápida que la mecánica
# (tau_m = J/b = 0.2 s). Eso es justo la condición de rigidez.
MOTOR = {
    "R": 1.5,        # Ω, resistencia de armadura
    "L": 3.0e-4,     # H, inductancia (0.3 mH)
    "Ke": 0.03,      # V·s/rad, constante de fuerza electromotriz
    "Kt": 0.03,      # N·m/A, constante de par
    "J": 2.0e-3,     # kg·m², inercia del rotor
    "b": 0.01,       # N·m·s, fricción viscosa
    "V": 6.0,        # V, tensión nominal del escalón
    "TL": 0.01,      # N·m, par de carga
}

# Cinemática del robot y de la línea que sigue.
ROBOT = {
    "r": 0.03,           # m, radio de la rueda
    "d": 0.075,          # m, media distancia entre ruedas
    "radio_linea": 1.0,  # m, radio de la línea circular que sigue
    "v0": 0.3,           # m/s, velocidad de avance deseada
    "x0": 1.08,          # m, posición inicial (ligeramente fuera de la línea)
    "y0": 0.0,           # m
    "theta0": 1.5708,    # rad, rumbo inicial: tangente a la línea (apunta "hacia arriba")
}

# Lazo de control digital. El controlador NO corre dentro del solver: en un robot
# real corre en un microcontrolador a tasa fija y su orden se mantiene constante
# entre muestras (retenedor de orden cero, ZOH). El solver integra la planta con
# un paso más fino que el periodo de control.
CONTROL = {
    "Ts": 0.02,      # s, periodo de muestreo del controlador (20 ms)
    "dt": 2.0e-4,    # s, paso de integración de la planta (más fino que Ts)
}


def tau_electrica(motor: dict = MOTOR) -> float:
    """Constante de tiempo de la parte eléctrica, en segundos.

    Returns:
        float: `L/R`.
    """
    return motor["L"] / motor["R"]


def tau_mecanica(motor: dict = MOTOR) -> float:
    """Constante de tiempo de la parte mecánica, en segundos.

    Returns:
        float: `J/b`.
    """
    return motor["J"] / motor["b"]


def es_rigido(motor: dict = MOTOR) -> tuple[bool, float, float]:
    """Dice si el motor es rígido y con cuánta razón.

    Returns:
        tuple: `(rígido, tau_e, tau_m)`. Se considera rígido si la mecánica es
        más de 100 veces más lenta que la eléctrica.
    """
    tau_e = tau_electrica(motor)
    tau_m = tau_mecanica(motor)
    return tau_m / tau_e > 100.0, tau_e, tau_m


def motor(t, estado, parametros: dict) -> list:
    """Derivadas de un motor de CD en espacio de estados.

    Args:
        t: instante (el sistema es autónomo, no se usa).
        estado: `[i, omega]`, corriente en A y velocidad angular en rad/s.
        parametros: diccionario con las claves de `MOTOR`.

    Returns:
        list: `[di/dt, domega/dt]`.
    """
    i, omega = estado
    di_dt = (parametros["V"] - parametros["R"] * i - parametros["Ke"] * omega) / parametros["L"]
    domega_dt = (parametros["Kt"] * i - parametros["b"] * omega - parametros["TL"]) / parametros["J"]
    return [di_dt, domega_dt]


def motor_ideal(t, omega, parametros: dict) -> list:
    """Motor con la inductancia despreciada (L → 0): un solo estado.

    Cuando `L` tiende a cero, la corriente deja de ser un estado y se despeja de
    la ecuación eléctrica. Queda una ecuación de primer orden para la velocidad.
    Es el "escenario no rígido" del reporte.

    Args:
        t: instante (no se usa).
        omega: velocidad angular en rad/s.
        parametros: diccionario con las claves de `MOTOR`.

    Returns:
        list: `[domega/dt]`.
    """
    p = parametros
    corriente = (p["V"] - p["Ke"] * omega) / p["R"]
    domega_dt = (p["Kt"] * corriente - p["b"] * omega - p["TL"]) / p["J"]
    return [domega_dt]


def voltaje_de_avance(omega_ref: float, parametros: dict = MOTOR) -> float:
    """Voltaje que sostiene una velocidad angular dada, calculado con el modelo.

    Es el inverso del modelo en régimen permanente: la corriente que equilibra la
    fricción y la carga, más la fuerza electromotriz. Sirve para que el
    controlador no "adivine" el voltaje: lo saca del modelo.

    Args:
        omega_ref: velocidad angular deseada, en rad/s.
        parametros: diccionario con las claves de `MOTOR`.

    Returns:
        float: voltaje en V.
    """
    p = parametros
    corriente = (p["b"] * omega_ref + p["TL"]) / p["Kt"]
    return p["R"] * corriente + p["Ke"] * omega_ref


def ganancias_del_modelo(robot: dict = ROBOT) -> dict:
    """Ganancias del controlador sintonizadas con el modelo cinemático.

    Se usa una búsqueda pura (pure pursuit): la curvatura necesaria para cerrar el
    error lateral `e` a velocidad `v0` mirando un punto `Ld` adelante es
    `2 v0 e / Ld²`. A eso se le suma una amortiguación proporcional al error de
    rumbo, para que no oscile. El controlador sale del modelo: la cinemática del
    robot y su velocidad de avance.

    Returns:
        dict: `{"Kp", "Kd", "Ki", "Ld"}`; `Ki` es cero porque aquí no hay deriva.
    """
    v0 = robot["v0"]
    mirada = 0.4                        # m, distancia de búsqueda pura
    return {"Kp": 2.0 * v0 / mirada ** 2, "Kd": 2.0, "Ki": 0.0, "Ld": mirada}


def error_de_linea(x: float, y: float, robot: dict = ROBOT):
    """Error lateral contra la línea circular (positivo si va por fuera).

    Args:
        x, y: posición del robot en metros.
        robot: diccionario con `radio_linea`.

    Returns:
        distancia a la línea menos el radio, en metros.
    """
    return np.hypot(x, y) - robot["radio_linea"]


def error_de_rumbo(theta: float, x: float, y: float) -> float:
    """Diferencia entre el rumbo del robot y la tangente a la línea.

    La tangente a una circunferencia centrada en el origen, en el punto
    `(x, y)`, apunta en la dirección `atan2(y, x) + π/2` (sentido antihorario).
    Para esta demostración el robot arranca cerca de la línea y no da la vuelta
    completa, así que la diferencia se deja sin envolver: pequeña y continua.

    Args:
        theta: rumbo del robot, en radianes.
        x, y: posición del robot.

    Returns:
        float: ángulo de error, en radianes.
    """
    tangente = np.arctan2(y, x) + np.pi / 2.0
    return float(theta - tangente)


def curvatura_de_la_linea(robot: dict = ROBOT) -> float:
    """Curvatura que hay que mantener para seguir la línea circular.

    Para una circunferencia de radio `R` recorrida a velocidad `v0`, el rumbo
    debe girar a razón `v0 / R` (en rad/s). Ese término va al controlador como
    alimentación directa: estando ya sobre la línea, es lo que evita salirse.

    Returns:
        float: `v0 / radio_linea`, en rad/s.
    """
    return robot["v0"] / robot["radio_linea"]


def controlador(e: float, delta: float, ganancias: dict, curvatura: float) -> float:
    """Corrección de rumbo: curvatura de la línea + búsqueda pura + amortiguación.

    El término `curvatura` sale del modelo (la línea que se sigue y la velocidad);
    los otros dos corrigen el error lateral y de rumbo. Por eso se dice que el
    controlador se calibró con el modelo.

    Args:
        e: error lateral (m).
        delta: error de rumbo (rad).
        ganancias: diccionario de `ganancias_del_modelo`.
        curvatura: `v0 / radio_linea`, en rad/s.

    Returns:
        float: velocidad angular de corrección, en rad/s.
    """
    return curvatura + ganancias["Kp"] * e - ganancias["Kd"] * delta


def sistema_seguidor(t, estado) -> list:
    """Modelo cinemático del seguidor de línea.

    Para dibujar la trayectoria basta la cinemática: la velocidad de avance es
    la que pide el controlador y el rumbo cambia con la corrección `u`. Las
    ruedas y su dinámica eléctrica se analizan por separado, en la tabla de
    rigidez, donde sí importa la inductancia.

    Estado `[x, y, theta]`. El controlador (búsqueda pura) sale de la
    cinemática: qué tan cerrada es la curva que hay que tomar para volver a la
    línea.

    Args:
        t: instante en segundos.
        estado: lista `[x, y, theta]`.

    Returns:
        list: `[dx/dt, dy/dt, dtheta/dt]`.
    """
    x, y, theta = estado
    robot, ganancias = ROBOT, ganancias_del_modelo()
    e = float(error_de_linea(x, y, robot))
    delta = error_de_rumbo(theta, x, y)
    u = controlador(e, delta, ganancias, curvatura_de_la_linea(robot))
    v = robot["v0"]
    return [v * np.cos(theta), v * np.sin(theta), u]


def simular_seguidor(t_final: float = 8.0, dt: float = None,
                     Ts: float = None, guardar_cada: float = 1e-3,
                     ganancias: dict = None) -> dict:
    """Simula el seguidor con **control digital**: el controlador corre a `Ts`.

    La planta se integra con un paso fino `dt` (RK4), pero el controlador solo se
    evalúa cada `Ts` y su orden se mantiene constante entre muestras. Eso es un
    retenedor de orden cero (ZOH), que es como funciona un lazo real: el
    microcontrolador no ve lo que pasa entre dos muestras.

    Args:
        t_final: duración en segundos.
        dt: paso de integración; si se omite, el de `CONTROL`.
        Ts: periodo de muestreo del controlador; si se omite, el de `CONTROL`.
        guardar_cada: cada cuánto se guarda un punto de salida.
        ganancias: si se omite, las que salen del modelo.

    Returns:
        dict: `t`, `x`, `y`, `theta`, `e`, `wL`, `wR`, `ise` y `u` (la orden,
        escalonada por el ZOH).
    """
    robot = ROBOT
    dt = CONTROL["dt"] if dt is None else dt
    Ts = CONTROL["Ts"] if Ts is None else Ts
    ganancias = ganancias_del_modelo() if ganancias is None else ganancias
    pasos = int(round(t_final / dt))
    n_guardar = max(1, int(round(guardar_cada / dt)))

    x, y, theta = robot["x0"], robot["y0"], robot["theta0"]
    curvatura = curvatura_de_la_linea(robot)

    t_guardado, x_guardado, y_guardado = [], [], []
    theta_guardado, u_guardado = [], []
    u = 0.0
    siguiente_muestra = 0.0
    error_cuadratico = 0.0

    def planta(estado, orden):
        """Derivadas de la planta con la orden congelada (ZOH)."""
        xi, yi, thi = estado
        return np.array([robot["v0"] * np.cos(thi),
                         robot["v0"] * np.sin(thi), orden])

    for k in range(pasos):
        t_actual = k * dt

        # El controlador solo actúa cuando llega su muestra; si no, la orden se
        # mantiene (retenedor de orden cero).
        if t_actual >= siguiente_muestra - 1e-12:
            e = float(error_de_linea(x, y, robot))
            delta = error_de_rumbo(theta, x, y)
            u = controlador(e, delta, ganancias, curvatura)
            siguiente_muestra += Ts

        estado = np.array([x, y, theta])
        k1 = planta(estado, u)
        k2 = planta(estado + 0.5 * dt * k1, u)
        k3 = planta(estado + 0.5 * dt * k2, u)
        k4 = planta(estado + dt * k3, u)
        x, y, theta = estado + (dt / 6.0) * (k1 + 2 * k2 + 2 * k3 + k4)

        if k % n_guardar == 0:
            t_guardado.append(t_actual)
            x_guardado.append(x)
            y_guardado.append(y)
            theta_guardado.append(theta)
            u_guardado.append(u)

    t = np.array(t_guardado)
    x, y = np.array(x_guardado), np.array(y_guardado)
    theta, u = np.array(theta_guardado), np.array(u_guardado)
    e = error_de_linea(x, y, robot)
    ise = float(np.sum(e ** 2) * guardar_cada)
    wL = (robot["v0"] - u * robot["d"]) / robot["r"]
    wR = (robot["v0"] + u * robot["d"]) / robot["r"]
    return {"t": t, "x": x, "y": y, "theta": theta, "e": e,
            "wL": wL, "wR": wR, "u": u, "ise": ise}


def comparar_periodos_de_control(t_final: float = 8.0,
                                 ganancias: dict = None) -> dict:
    """Corre el seguidor con varios periodos de muestreo del controlador.

    Con las ganancias que salen del modelo el lazo es lento (banda de ~0.5 rad/s)
    frente al muestreo, así que el ISE apenas cambia: esa es la conclusión
    correcta y el motivo del periodo elegido. Si se pasan ganancias más
    agresivas, el lazo se acelera y entonces sí hay un `Ts` a partir del cual el
    retenedor se nota.

    Args:
        t_final: duración de cada corrida.
        ganancias: si se omiten, las del modelo.

    Returns:
        dict: `{Ts: {"ise", "e_max"}}`.
    """
    resultado = {}
    for Ts in (0.005, 0.01, 0.02, 0.05, 0.1, 0.2):
        sim = simular_seguidor(t_final=t_final, Ts=Ts, ganancias=ganancias)
        resultado[Ts] = {"ise": sim["ise"],
                         "e_max": float(np.max(np.abs(sim["e"])))}
    return resultado


def motor_con_control(t, estado, parametros: dict) -> list:
    """Motor real con un controlador proporcional de velocidad.

    El controlador compara la velocidad con una referencia y sube el voltaje si
    se queda corta. La ganancia alta agrega un polo rápido al lazo, así que el
    sistema sigue rígido pero ahora por el control, no solo por la inductancia.

    Args:
        t: instante (no se usa).
        estado: `[i, omega]`.
        parametros: diccionario con las claves de `MOTOR`.

    Returns:
        list: `[di/dt, domega/dt]`.
    """
    p = parametros
    i, omega = estado
    w_ref = 50.0                          # rad/s de referencia
    k_ganancia = 40.0                     # ganancia alta del controlador
    voltaje = k_ganancia * (w_ref - omega) + p["Ke"] * omega
    di_dt = (voltaje - p["R"] * i - p["Ke"] * omega) / p["L"]
    domega_dt = (p["Kt"] * i - p["b"] * omega - p["TL"]) / p["J"]
    return [di_dt, domega_dt]


def tabla_de_rigidez() -> dict:
    """Corre el mismo motor en tres condiciones y cuenta el costo.

    La rigidez no es una propiedad fija del sistema: aparece cuando la parte
    eléctrica es mucho más rápida que la mecánica. Por eso se compara:

    - A: el motor con una inductancia grande (eléctrica y mecánica del mismo
      ritmo) → no rígido, RK45 es barato.
    - B: el motor real (inductancia chica) → rígido, RK45 dispara sus pasos.
    - C: el motor real con un controlador de velocidad de ganancia alta → rígido
      y encima con un polo rápido del lazo.

    Devuelve `nfev` de cada integrador, que es la evidencia cuantitativa.

    Returns:
        dict: por escenario, un dict `{método: nfev}`.
    """
    from scipy.integrate import solve_ivp

    lento = dict(MOTOR, L=0.3)              # eléctrica ≈ mecánica: no rígido
    escenarios = {
        "A · motor con inductancia grande (no rígido)": (motor, [0.0, 1.0], [0.0, 0.0], lento),
        "B · motor real (rígido por la inductancia)": (motor, [0.0, 1.0], [0.0, 0.0], MOTOR),
        "C · motor real con control de velocidad (rígido)": (motor_con_control, [0.0, 1.0],
                                                             [0.0, 0.0], MOTOR),
    }
    metodos = ("RK45", "BDF", "Radau", "LSODA")
    resultado = {}
    for nombre, (funcion, tramo, y0, args) in escenarios.items():
        fila = {}
        for metodo in metodos:
            sol = solve_ivp(funcion, tramo, y0, args=(args,),
                            method=metodo, rtol=1e-3, atol=1e-6)
            fila[metodo] = int(sol.nfev)
        resultado[nombre] = fila
    return resultado
