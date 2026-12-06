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

# Cinemática del robot y de la pista que sigue. La pista es un **estadio**: un
# rectángulo de `largo_recto` por `2*radio_pista` cerrado con dos semicírculos.
ROBOT = {
    "r": 0.03,           # m, radio de la rueda
    "d": 0.075,          # m, media distancia entre ruedas
    "largo_recto": 1.0,  # m, largo del tramo recto de la pista
    "radio_pista": 0.25, # m, radio de los semicírculos de los extremos
    "v0": 0.3,           # m/s, velocidad de avance deseada

    # Arranque: 20 cm fuera de la línea, apuntando 45° hacia el tramo recto.
    # Mientras no vea la línea el robot va derecho, así que la cruza y se engancha.
    "x0": 0.0,           # m
    "y0": -0.45,         # m, 20 cm por debajo del recto inferior (y = -0.25)
    "theta0": 0.7854,    # rad, 45° (arriba y a la derecha)
    "omega_max": 4.0,    # rad/s, tope físico de giro del robot
    "omega_busqueda": 2.0,  # rad/s, giro al perder la línea ya enganchada

    # Medidas para dibujar el robot a escala. NO entran en las ecuaciones: la
    # cinemática es de tracción diferencial y solo depende de `d` (dónde están
    # las ruedas), de `s_f` (dónde va la tira) y de la geometría de la tira.
    # Sirven para que el dibujo, el esquema de componentes y el modelo coincidan.
    "ancho_chasis": 0.12,   # m, ancho del chasis (perpendicular al rumbo)
    "chasis_frente": 0.02,  # m, hasta dónde llega el chasis por delante del eje
    "chasis_fondo": -0.04,  # m, hasta dónde llega por detrás del eje
    "largo_rueda": 0.052,   # m, largo de la huella de la rueda
    "grosor_rueda": 0.008,  # m, grosor de la rueda
    "ancho_placa_tira": 0.036,  # m, placa de la tira de sensores

    # Sensor de línea: 8 fototransistores en una tira perpendicular al rumbo.
    "n_sensores": 8,     # número de sensores (dan el byte de 8 bits)
    "sep_sensor": 0.004, # m, separación entre sensores (4 mm)
    "sensor_front": 0.02,  # m, la tira va 2 cm delante del centro
    "ancho_linea": 0.012,  # m, ancho de la línea (12 mm)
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


def pista(n: int = 60) -> tuple:
    """Puntos del eje de la pista (estadio), para dibujarla.

    La pista es un rectángulo de `largo_recto` por `2*radio_pista` cerrado con
    dos semicírculos. Se devuelve recorrida en sentido antihorario, que es el
    que sigue el robot.

    Args:
        n: puntos por semicírculo.

    Returns:
        tuple: `(x, y)` del eje, con el primer punto repetido al final para que
        la curva cierre.
    """
    medio = ROBOT["largo_recto"] / 2.0
    radio = ROBOT["radio_pista"]
    angulo = np.linspace(-np.pi / 2.0, np.pi / 2.0, n)
    derecha_x = medio + radio * np.cos(angulo)
    derecha_y = radio * np.sin(angulo)
    izquierda_x = -medio + radio * np.cos(angulo + np.pi)
    izquierda_y = radio * np.sin(angulo + np.pi)
    x = np.concatenate([derecha_x, izquierda_x, [derecha_x[0]]])
    y = np.concatenate([derecha_y, izquierda_y, [derecha_y[0]]])
    return x, y


def ruedas_del_robot(x: float, y: float, theta: float,
                     robot: dict = ROBOT) -> list:
    """Las cuatro esquinas de cada rueda, en coordenadas del mundo.

    Sirve para dibujar el robot a escala: dos rectángulos rojos donde van las
    llantas, uno a cada lado del chasis y perpendiculares al rumbo.

    Args:
        x, y, theta: pose del robot.
        robot: diccionario con `d`, `largo_rueda` y `grosor_rueda`.

    Returns:
        list: dos listas de cuatro `(x, y)`, una por rueda.
    """
    largo = robot["largo_rueda"] / 2.0
    grosor = robot["grosor_rueda"] / 2.0
    cos_t, sin_t = np.cos(theta), np.sin(theta)
    ruedas = []
    for lado in (-1.0, 1.0):
        centro_x = x + lado * robot["d"] * -sin_t
        centro_y = y + lado * robot["d"] * cos_t
        esquinas = []
        for avance, lateral in ((+largo, +grosor), (+largo, -grosor),
                                (-largo, -grosor), (-largo, +grosor)):
            esquinas.append((centro_x + avance * cos_t + lateral * -sin_t,
                             centro_y + avance * sin_t + lateral * cos_t))
        ruedas.append(esquinas)
    return ruedas


def _rectangulo(x: float, y: float, theta: float, frente: float, fondo: float,
                ancho: float) -> list:
    """Cuatro esquinas de un rectángulo solidario al robot.

    Args:
        x, y, theta: pose del robot.
        frente, fondo: alcance longitudinal (a favor y en contra del rumbo).
        ancho: ancho total, perpendicular al rumbo.

    Returns:
        list: cuatro `(x, y)` en el mundo.
    """
    cos_t, sin_t = np.cos(theta), np.sin(theta)
    medio = ancho / 2.0
    esquinas = []
    for avance, lateral in ((frente, +medio), (frente, -medio),
                            (fondo, -medio), (fondo, +medio)):
        esquinas.append((x + avance * cos_t + lateral * -sin_t,
                         y + avance * sin_t + lateral * cos_t))
    return esquinas


def chasis_del_robot(x: float, y: float, theta: float,
                     robot: dict = ROBOT) -> list:
    """Las cuatro esquinas del chasis, a escala.

    El chasis es un rectángulo de `ancho_chasis` por `frente - fondo`, más largo
    hacia atrás porque ahí van la batería y la electrónica. **No** interviene en
    las ecuaciones: la cinemática solo sabe de las dos ruedas.

    Returns:
        list: cuatro `(x, y)` en el mundo.
    """
    return _rectangulo(x, y, theta, robot["chasis_frente"],
                       robot["chasis_fondo"], robot["ancho_chasis"])


def tira_del_robot(x: float, y: float, theta: float,
                   robot: dict = ROBOT) -> list:
    """Las cuatro esquinas de la placa de la tira de sensores, a escala.

    Va `sensor_front` delante del eje, perpendicular al rumbo, con el ancho de
    la placa. Es el mismo rectángulo que dibuja el esquema de componentes.

    Returns:
        list: cuatro `(x, y)` en el mundo.
    """
    centro = robot["sensor_front"]
    alto = robot["ancho_placa_tira"] / 6.0
    return _rectangulo(x, y, theta, centro + alto / 2.0, centro - alto / 2.0,
                       robot["ancho_placa_tira"])


def ganancias_del_modelo(robot: dict = ROBOT) -> dict:
    """Ganancias del controlador, sintonizadas con el modelo cinemático.

    `Kp` sale de la búsqueda pura: la curvatura que cierra el error lateral `e`
    a velocidad `v0` mirando un punto `Ld` adelante es `2 v0 e / Ld²`. La mirada
    es corta (8 cm, media eslora del robot) porque la pista dobla con radios de
    25 cm y hay que reaccionar rápido.

    `Kd` sale de pedir amortiguamiento `ζ` en la dinámica del error. Con
    `u = Kp e + Kd ė` y `d²e/dt² ≈ -v0 u`, el error cumple
    `ë + v0 Kd ė + v0 Kp e = 0`, de donde `Kd = 2 ζ √(v0 Kp) / v0`.

    El robot solo necesita el byte del sensor: `Kp` y `Kd` se aplican al error
    leído, no al rumbo (que un robot real no conoce).

    Returns:
        dict: `{"Kp", "Kd", "Ld", "zeta"}`.
    """
    v0 = robot["v0"]
    mirada = 0.08                       # m, distancia de búsqueda pura
    zeta = 0.5                          # amortiguamiento del lazo de error
    kp = 2.0 * v0 / mirada ** 2
    kd = 2.0 * zeta * np.sqrt(v0 * kp) / v0
    return {"Kp": kp, "Kd": kd, "Ld": mirada, "zeta": zeta}


def error_de_linea(x: float, y: float, robot: dict = ROBOT):
    """Error lateral **real** contra la línea (positivo si va por fuera).

    Es la verdad de la simulación: sirve para medir el desempeño. El robot
    **no** tiene acceso a esto; solo ve el byte del sensor.

    La pista es un estadio, así que la distancia se calcula por partes: en el
    tramo recto es la distancia vertical menos `radio_pista`; en los extremos es
    la distancia al centro del semicírculo menos `radio_pista`.

    Args:
        x, y: posición del robot en metros.
        robot: diccionario con `largo_recto` y `radio_pista`.

    Returns:
        float o ndarray: distancia con signo a la línea, en metros.
    """
    medio = robot["largo_recto"] / 2.0
    radio = robot["radio_pista"]
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    en_recto = np.abs(x) <= medio
    distancia = np.where(en_recto,
                         np.abs(y) - radio,
                         np.hypot(np.abs(x) - medio, y) - radio)
    return float(distancia) if np.ndim(distancia) == 0 else distancia


def curvatura_de_la_linea(x: float, y: float, robot: dict = ROBOT) -> float:
    """Curvatura preprogramada del trazado, en rad/s.

    El robot va programado con la forma de la pista: en los tramos rectos no
    gira y en los extremos gira a razón `v0 / radio_pista`. Ese término de
    alimentación directa lo mantiene sobre la línea sin esperar a que el error
    crezca. Es el único dato de la pista que el robot conoce de antemano.

    Args:
        x, y: posición del robot, en metros.
        robot: diccionario con `largo_recto`, `radio_pista` y `v0`.

    Returns:
        float: `0` en el recto y `v0 / radio_pista` en los extremos, en rad/s.
    """
    if abs(x) <= robot["largo_recto"] / 2.0:
        return 0.0
    return robot["v0"] / robot["radio_pista"]


def controlador(e: float, edot: float, ganancias: dict, curvatura: float,
                omega_max: float = None) -> float:
    """Corrección de rumbo a partir del error del sensor y de su derivada.

    $$u = \\text{curvatura} + K_p\\,e + K_d\\,\\dot e$$

    Todo se calcula con la lectura del sensor: `e` es el centroide del byte y
    `edot` su cambio entre dos muestras. Así el controlador es lo que de verdad
    corre en un microcontrolador: no conoce la posición ni el rumbo. La orden se
    recorta en `omega_max` porque un motor no gira a cualquier velocidad: al
    enganchar la línea de refilón el robot gira todo lo que puede.

    Args:
        e: error lateral leído del sensor (m).
        edot: derivada del error, entre dos lecturas (m/s).
        ganancias: diccionario de `ganancias_del_modelo`.
        curvatura: alimentación directa del trazado, en rad/s.
        omega_max: tope de la orden; si se omite, el de `ROBOT`.

    Returns:
        float: velocidad angular de corrección, en rad/s.
    """
    omega_max = ROBOT["omega_max"] if omega_max is None else omega_max
    orden = curvatura + ganancias["Kp"] * e + ganancias["Kd"] * edot
    return float(np.clip(orden, -omega_max, omega_max))


def simular_seguidor(t_final: float = 8.0, dt: float = None,
                     Ts: float = None, guardar_cada: float = 1e-3,
                     ganancias: dict = None, p_flip: float = 0.0,
                     semilla: int = 0, estado_inicial: tuple = None,
                     tau_rueda: float = None) -> dict:
    """Simula el seguidor con **control digital por sensor de 8 bits**.

    El lazo es el real: cada `Ts` el controlador lee el byte del sensor, calcula
    el error (centroide) y su derivada, y actualiza la orden. Entre muestra y
    muestra la orden queda congelada (retenedor de orden cero). La planta se
    integra con RK4 a paso fino `dt`.

    Args:
        t_final: duración en segundos.
        dt: paso de integración; si se omite, el de `CONTROL`.
        Ts: periodo de muestreo del controlador; si se omite, el de `CONTROL`.
        guardar_cada: cada cuánto se guarda un punto de salida.
        ganancias: si se omite, las que salen del modelo.
        p_flip: probabilidad de que un bit del sensor se lea al revés (ruido).
        semilla: semilla del ruido de los bits.
        estado_inicial: `(x, y, theta)` de arranque. Si se omite se usa el de
            `ROBOT`, que empieza 20 cm afuera de la pista. Para estudiar el
            seguimiento conviene arrancar ya sobre la línea
            (`(0.0, -radio_pista, 0.0)`).
        tau_rueda: constante de tiempo de cada rueda, en segundos. Si se omite,
            la rueda obedece a la orden en el acto (actuador ideal, que es el
            modelo de diseño del reporte). Con un valor, la velocidad de cada
            rueda es un estado más que persigue a su referencia como un primer
            orden; sirve para medir lo que cuesta suponer el actuador ideal.

    Returns:
        dict: `t`, `x`, `y`, `theta`, `e` (verdad), `e_sensor` (lo que ve el
        robot), `u`, `v`, `wL`, `wR`, `linea` (si ya veía la línea), `t_enganche`
        (cuándo la encontró), `ise` (error acumulado mientras la seguía) e
        `ise_total` (incluido el tramo de búsqueda).
    """
    from . import sensores

    robot = ROBOT
    dt = CONTROL["dt"] if dt is None else dt
    Ts = CONTROL["Ts"] if Ts is None else Ts
    ganancias = ganancias_del_modelo() if ganancias is None else ganancias
    rng = np.random.default_rng(semilla)
    pasos = int(round(t_final / dt))
    n_guardar = max(1, int(round(guardar_cada / dt)))

    if estado_inicial is None:
        x, y, theta = robot["x0"], robot["y0"], robot["theta0"]
    else:
        x, y, theta = estado_inicial

    lectura = sensores.leer(x, y, theta)
    e_sensor = lectura["e"] if lectura["e"] is not None else 0.0
    e_anterior = e_sensor
    u = 0.0
    siguiente_muestra = 0.0

    t_guardado, x_guardado, y_guardado = [], [], []
    theta_guardado, u_guardado, e_guardado = [], [], []
    wL_guardado, wR_guardado = [], []
    linea_guardada = []
    e_cuadrado = 0.0
    buscando = True
    lado = 1.0
    t_enganche = float("nan")

    def planta(estado, orden, referencia):
        """Derivadas del estado: cinemática y, si hay retardo, las ruedas."""
        if tau_rueda is not None:
            xi, yi, thi, wli, wri = estado
            wl_ref, wr_ref = referencia
            avance = 0.5 * robot["r"] * (wli + wri)
            giro = 0.5 * robot["r"] * (wri - wli) / robot["d"]
            return np.array([avance * np.cos(thi), avance * np.sin(thi), giro,
                             (wl_ref - wli) / tau_rueda,
                             (wr_ref - wri) / tau_rueda])
        xi, yi, thi = estado
        return np.array([robot["v0"] * np.cos(thi),
                         robot["v0"] * np.sin(thi), orden])

    if tau_rueda is not None:
        wL_actual, wR_actual = robot["v0"] / robot["r"], robot["v0"] / robot["r"]

    for k in range(pasos):
        t_actual = k * dt

        if t_actual >= siguiente_muestra - 1e-12:
            lectura = sensores.leer(x, y, theta, p_flip, rng)
            if lectura["e"] is None:
                if buscando:
                    # Nunca ha visto la línea: va derecho, como haría cualquiera.
                    # Así arranca 20 cm afuera y cruza el trazado de refilón.
                    u = 0.0
                else:
                    # La perdió estando encima: gira hacia el lado donde la vio
                    # por última vez, que es lo que hace un robot real.
                    u = lado * robot["omega_busqueda"]
                e_sensor = 0.0
            else:
                if buscando:
                    buscando = False
                    t_enganche = t_actual
                e_sensor = lectura["e"]
                if e_sensor != 0.0:
                    lado = float(np.sign(e_sensor))
                edot = (e_sensor - e_anterior) / Ts
                u = controlador(e_sensor, edot, ganancias,
                                curvatura_de_la_linea(x, y, robot))
            e_anterior = e_sensor
            siguiente_muestra += Ts

        referencia = ((robot["v0"] - u * robot["d"]) / robot["r"],
                      (robot["v0"] + u * robot["d"]) / robot["r"])
        estado = (np.array([x, y, theta]) if tau_rueda is None
                  else np.array([x, y, theta, wL_actual, wR_actual]))
        k1 = planta(estado, u, referencia)
        k2 = planta(estado + 0.5 * dt * k1, u, referencia)
        k3 = planta(estado + 0.5 * dt * k2, u, referencia)
        k4 = planta(estado + dt * k3, u, referencia)
        nuevo = estado + (dt / 6.0) * (k1 + 2 * k2 + 2 * k3 + k4)
        if tau_rueda is None:
            x, y, theta = nuevo
        else:
            x, y, theta, wL_actual, wR_actual = nuevo

        if k % n_guardar == 0:
            t_guardado.append(t_actual)
            x_guardado.append(x)
            y_guardado.append(y)
            theta_guardado.append(theta)
            u_guardado.append(u)
            e_guardado.append(e_sensor)
            linea_guardada.append(not buscando)
            if tau_rueda is not None:
                wL_guardado.append(wL_actual)
                wR_guardado.append(wR_actual)
            if not buscando:
                e_cuadrado += error_de_linea(x, y, robot) ** 2 * guardar_cada

    t = np.array(t_guardado)
    x, y = np.array(x_guardado), np.array(y_guardado)
    theta, u = np.array(theta_guardado), np.array(u_guardado)
    e_sensor_guardado = np.array(e_guardado)
    e = error_de_linea(x, y, robot)
    ise_total = float(np.sum(e ** 2) * guardar_cada)
    if tau_rueda is None:
        wL = (robot["v0"] - u * robot["d"]) / robot["r"]
        wR = (robot["v0"] + u * robot["d"]) / robot["r"]
        v = np.full_like(t, robot["v0"])
    else:
        wL, wR = np.array(wL_guardado), np.array(wR_guardado)
        v = 0.5 * robot["r"] * (wL + wR)
    return {"t": t, "x": x, "y": y, "theta": theta, "e": e,
            "e_sensor": e_sensor_guardado, "wL": wL, "wR": wR, "v": v,
            "u": u, "ise": float(e_cuadrado), "ise_total": ise_total,
            "linea": np.array(linea_guardada), "t_enganche": t_enganche}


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
        en_linea = sim["linea"]
        error = np.abs(sim["e"][en_linea]) if np.any(en_linea) else np.array([np.nan])
        resultado[Ts] = {"ise": sim["ise"], "e_max": float(np.max(error))}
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
