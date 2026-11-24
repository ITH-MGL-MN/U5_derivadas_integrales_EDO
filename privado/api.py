"""Las funciones que el cuaderno llama. Nada más que esto es público.

Todas son cortas: recogen argumentos, delegan en un módulo y traducen el
resultado a un mensaje que el alumno pueda leer. La lógica vive en
`referencia.py`, `banco.py`, `casos.py`, `califica.py` y `envio.py`.

Numeración del cuaderno a la que corresponde cada una:

===================== ==========================
Función               Numeral
===================== ==========================
`identificacion`      1.2
`mano_enunciado`      3.2
`mano_comprueba`      3.2
`practica`            3.3
`pregunta`            2.2, 3.5, k.4
`caso`                n-1.1
`caso_revisar`        n-1.1
`ver_preguntas`       —
`calificar`           n.1
`enviar`              n.2
`consultar_calificacion` n.3
===================== ==========================
"""

from __future__ import annotations

import math
import re

from . import ajustes, banco, califica, casos, identidad, envio
from .referencia import ESPECIFICACIONES

__all__ = [
    "identificacion",
    "mano_enunciado",
    "mano_comprueba",
    "practica",
    "pregunta",
    "caso",
    "caso_revisar",
    "ver_preguntas",
    "calificar",
    "enviar",
    "consultar_calificacion",
]

_SEPARADOR = "─" * 62


def _titulo(texto: str) -> None:
    """Imprime una línea de sección."""
    print(f"\n{_SEPARADOR}\n{texto}\n{_SEPARADOR}")


def _spec(metodo: str) -> dict:
    """Devuelve la especificación de un método o explica cuáles hay."""
    if metodo not in ESPECIFICACIONES:
        raise KeyError(
            f"{metodo!r} no es un método de esta unidad. "
            f"Los válidos son: {', '.join(sorted(ESPECIFICACIONES))}."
        )
    return ESPECIFICACIONES[metodo]


def _nombres_de_argumentos(firma: str) -> list[str]:
    """Saca los nombres de los parámetros de una firma escrita a mano.

    Args:
        firma: por ejemplo `"derivada_atras(t, y, i)"`.

    Returns:
        list[str]: `["t", "y", "i"]`.
    """
    dentro = firma[firma.index("(") + 1: firma.rindex(")")]
    return [parte.split("=")[0].strip() for parte in dentro.split(",") if parte.strip()]


def _registrar_con_reintentos(candidatos, nombre: str = "", intentos: int = 3) -> dict:
    """Prueba las cuentas candidatas y, si ninguna sirve, pregunta por teclado.

    Args:
        candidatos: diccionarios `{"email", "nombre"}` a probar, en orden; los
            que traen correo vacío se saltan.
        nombre: nombre con prioridad sobre el que traiga la cuenta.
        intentos: cuántas veces se pregunta por teclado.

    Returns:
        dict: el alumno registrado.

    Raises:
        RuntimeError: si se agotan los intentos sin un correo válido.
    """
    for cuenta in candidatos:
        correo = str((cuenta or {}).get("email", "")).strip()
        if not correo:
            continue
        try:
            return identidad.registrar(correo, nombre or (cuenta or {}).get("nombre", ""))
        except ValueError as error:
            print(f"⚠️ {error}")
    for _ in range(intentos):
        texto = input(f"Correo institucional (@{ajustes.dominio_correo()}): ")
        try:
            return identidad.registrar(texto, nombre)
        except ValueError as error:
            print(f"⚠️ {error}")
    raise RuntimeError(
        "No se pudo identificar la cuenta. Usa tu correo institucional con tu "
        "número de control y vuelve a ejecutar la celda."
    )


def identificacion(email: str | None = None, nombre: str = "") -> dict:
    """Numeral 1.2 · Registra al alumno y siembra sus datos.

    Solo acepta el correo **institucional con número de control**: es lo que
    impide que alguien entregue con la cuenta de otra persona. La cuenta se toma
    de la sesión: en local es la de `config/privado.yaml` y en Colab la de
    Google con la que se abrió el cuaderno. Solo si ninguna sirve se pide por
    teclado.

    Args:
        email: correo a usar; normalmente se deja vacío.
        nombre: nombre para el reporte (opcional).

    Returns:
        dict: `{"email", "nombre", "nc", "semilla"}`.

    Raises:
        RuntimeError: si después de tres intentos no se dio un correo válido.
    """
    cuenta = identidad.cuenta_por_defecto()
    candidatos = [{"email": (email or "").strip(), "nombre": nombre}, cuenta]
    alumno = _registrar_con_reintentos(candidatos, nombre)
    califica.reiniciar()
    identidad.ALUMNO.update(alumno)
    print(f"Listo, {alumno['nombre']} · NC {alumno['nc']} · semilla {alumno['semilla']}")
    print(f"Cuaderno: {ajustes.CUADERNO}")
    return alumno


def mano_enunciado(metodo: str) -> dict:
    """Numeral 3.2 · Plantea el ejercicio a mano con los datos del alumno.

    Args:
        metodo: clave del método en `ESPECIFICACIONES`.

    Returns:
        dict: `{"metodo", "argumentos", "firma"}`.
    """
    spec = _spec(metodo)
    argumentos = spec["caso_semilla"](identidad.rng_de(identidad.alumno_activo()["email"], sal=2))
    _titulo(f"A mano · {metodo}")
    print(f"Calcula {spec['firma']} con estos datos y reporta el resultado con")
    print("4 decimales. No hace falta programar nada todavía.\n")
    for nombre, valor in zip(_nombres_de_argumentos(spec["firma"]), argumentos):
        print(f"  {nombre} = {valor}")
    print(f"\nUnidades del resultado: {spec['unidades']}")
    return {"metodo": metodo, "argumentos": argumentos, "firma": spec["firma"]}


def mano_comprueba(metodo: str, valor) -> bool:
    """Numeral 3.2 · Revisa el resultado a mano, sin revelar la respuesta.

    Args:
        metodo: clave del método.
        valor: lo que calculó el alumno.

    Returns:
        bool: si está dentro de la tolerancia configurada.
    """
    spec = _spec(metodo)
    argumentos = spec["caso_semilla"](identidad.rng_de(identidad.alumno_activo()["email"], sal=2))
    esperado = float(spec["referencia"](*argumentos))
    tolerancia = ajustes.tolerancia("tolerancia_mano")
    acierto = math.isclose(float(valor), esperado, rel_tol=tolerancia, abs_tol=tolerancia)
    if acierto:
        print(f"✔ Coincide ({esperado:.4f}). Bien.")
    else:
        print("✘ Todavía no. Vuelve al procedimiento de la sección 3.1.")
        print(f"  Pista: {spec['ayuda']}")
    return acierto


def practica(funcion) -> bool:
    """Numeral 3.3 · Compara la función del alumno contra la referencia.

    Args:
        funcion: la función que escribió el alumno (se pasa el objeto, no el
            nombre).

    Returns:
        bool: si pasa todos los casos.
    """
    reporte = califica.comparar_funcion(funcion)
    _titulo(f"Práctica · {reporte['metodo']}")
    for fila in reporte["filas"]:
        marca = "✔" if fila["acierto"] else "✘"
        print(f"  {marca} {fila['nota']}")
        print(f"      esperado {fila['esperado']:.10g}   obtuviste {fila['obtenido']:.10g}")
        if "excepcion" in fila:
            print(f"      tu función lanzó: {fila['excepcion']}")
    if reporte["acierto"]:
        print("\nCoincide con la referencia en todos los casos.")
    else:
        print(f"\nPista: {reporte['ayuda']}")
    return reporte["acierto"]


def pregunta(numero: int) -> bool:
    """Numerales 2.2, 3.5 y k.4 · Muestra una pregunta y la califica.

    Args:
        numero: posición de la pregunta en el cuaderno (1-based).

    Returns:
        bool: si la respuesta fue correcta.
    """
    entrada = banco.entrada(numero, ajustes.CUADERNO)
    texto = banco.con_variables(entrada, identidad.alumno_activo()["semilla"])
    texto = re.sub(r"^#\s.*$", "", texto, count=1, flags=re.MULTILINE)   # el título ya lo pone el recuadro
    enunciado = re.sub(r"^\s*-\s*\[[ xX]\].*$", "", texto, flags=re.MULTILINE).strip()

    _titulo(f"Pregunta {numero} · {entrada['titulo']}  ({entrada['peso']:.0f} pts)")
    print(enunciado, "\n")
    for indice, opcion in enumerate(entrada["opciones"], start=1):
        print(f"  {indice}) {opcion}")

    respuesta = input("\nTu respuesta (número): ")
    resultado = califica.revisar_pregunta(ajustes.CUADERNO, numero, respuesta)
    print(("✔ " if resultado["acierto"] else "✘ ") + resultado["explicacion"])
    return resultado["acierto"]


def caso() -> dict:
    """Numeral n-1.1 · Plantea el caso de ingeniería personalizado.

    Returns:
        dict: `{"titulo", "enunciado", "metodos", "claves", "datos"}`. `datos`
        trae las muestras del alumno (por ejemplo `t` y `theta`), para que
        pueda calcular sin volver a pedirlas.
    """
    if not casos.existe(ajustes.CUADERNO):
        raise RuntimeError(f"El cuaderno {ajustes.CUADERNO!r} todavía no tiene caso publicado.")
    datos = casos.datos(ajustes.CUADERNO, identidad.rng_de(identidad.alumno_activo()["email"], sal=5))
    caso_actual = casos.CASOS[ajustes.CUADERNO]
    enunciado = caso_actual["enunciado"].format(
        muestras=len(datos["t"]), dt=f"{1000 * (datos['t'][1] - datos['t'][0]):g}",
        **{k: v for k, v in datos.items() if k not in ("t", "theta")},
    )

    _titulo(f"Caso de ingeniería · {caso_actual['titulo']}")
    print(enunciado + "\n")
    print("Métodos admitidos y lo que vale cada uno:")
    for nombre, regla in caso_actual["metodos"].items():
        print(f"  · {nombre:22s} {regla['puntos']:4.0f} pts   {regla['nota']}")
    print(f"\nEntrega: caso_revisar(metodo='...', resultados={{...}}) "
          f"con las claves {list(caso_actual['claves'])}.")
    return {"titulo": caso_actual["titulo"], "enunciado": enunciado,
            "metodos": list(caso_actual["metodos"]), "claves": list(caso_actual["claves"]),
            "datos": datos}


def caso_revisar(metodo: str, resultados: dict) -> dict:
    """Numeral n-1.1 · Califica el caso: método elegido y números.

    Args:
        metodo: método declarado por el alumno.
        resultados: diccionario con las claves del enunciado.

    Returns:
        dict: el veredicto de `casos.verificar()`.
    """
    veredicto = califica.registrar_caso(metodo, resultados)
    _titulo(f"Caso · método declarado: {metodo}")
    print(f"Método: {veredicto['nota_metodo']}")
    for clave, fila in veredicto["detalle"].items():
        marca = "✔" if fila["acierto"] else "✘"
        obtenido = "—" if fila["obtenido"] is None else f"{fila['obtenido']:.10g}"
        print(f"  {marca} {clave}: esperado {fila['esperado']:.10g}, obtuviste {obtenido}")
        if fila["nota"]:
            print(f"      {fila['nota']}")
    print(f"\nPuntos del caso: {veredicto['puntos']:.0f} / {veredicto['maximo']:.0f}")
    return veredicto


def ver_preguntas() -> None:
    """Lista las preguntas del cuaderno, su peso y si ya se contestaron."""
    preguntas = banco.cargar_todas(ajustes.CUADERNO)
    _titulo(f"Preguntas del cuaderno {ajustes.CUADERNO}")
    for posicion, entrada in enumerate(preguntas, start=1):
        estado = {True: "✔", False: "✘"}.get(califica.RESPUESTAS.get(entrada["nombre"]), "·")
        print(f"  {estado} {posicion}) {entrada['titulo']}  ({entrada['peso']:.0f} pts)")


def calificar() -> tuple[int, int]:
    """Numeral n.1 · Puntaje de la sesión, normalizado a 100.

    Returns:
        tuple[int, int]: `(puntos, 100)`.
    """
    preguntas = banco.cargar_todas(ajustes.CUADERNO)
    acertadas = sum(1 for p in preguntas if califica.RESPUESTAS.get(p["nombre"]))
    puntos, maximo = califica.puntaje(ajustes.CUADERNO)
    nota, tope = califica.calificacion(ajustes.CUADERNO)

    _titulo("Calificación de la sesión")
    print(f"  Preguntas contestadas bien: {acertadas} de {len(preguntas)}")
    if casos.existe(ajustes.CUADERNO):
        print(f"  Caso de ingeniería: {califica.CASO['puntos']:.0f} pts"
              + (f" (método {califica.CASO['metodo']})" if califica.CASO["metodo"] else ""))
    print(f"  Crudo: {puntos:.0f} de {maximo:.0f}")
    print(f"\n  Calificación: {nota} / {tope}")
    return nota, tope


def enviar(email: str | None = None) -> dict:
    """Numeral n.2 · Manda la calificación al backend.

    Args:
        email: correo del alumno; si se omite, se usa el registrado.

    Returns:
        dict: la respuesta del backend.
    """
    alumno = email or identidad.alumno_activo()["email"]
    respuesta = envio.enviar(alumno)
    _titulo("Envío")
    estado = respuesta.get("estado")
    if estado == "local":
        print("Modo local: no hay backend configurado, no se envió nada.")
    elif estado == "error":
        print("⛔ No se pudo enviar:", respuesta.get("detalle", "error desconocido"))
    else:
        print(f"✅ Enviado. Intento {respuesta.get('intento', '?')} · "
              f"total {respuesta.get('total', 0)}/100")
    return respuesta


def consultar_calificacion(email: str | None = None) -> dict:
    """Numeral n.3 · Consulta lo que el backend tiene guardado.

    Args:
        email: correo del alumno; si se omite, se usa el registrado.

    Returns:
        dict: la respuesta del backend.
    """
    respuesta = envio.consultar_calificacion(email)
    _titulo("Consulta de la calificación guardada")
    estado = respuesta.get("estado")
    if estado == "local":
        print("Modo local: no hay backend configurado, no hay nada que consultar.")
    elif estado == "error":
        print("⛔ No se pudo consultar:", respuesta.get("detalle", "error desconocido"))
    elif not respuesta.get("intento"):
        print("Todavía no hay envíos registrados con esta cuenta.")
    else:
        print(f"Intentos usados: {respuesta.get('intento')} · "
              f"total guardado: {respuesta.get('total', 0)}/100")
    return respuesta
