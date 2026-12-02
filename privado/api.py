"""Las funciones que el cuaderno llama. Nada más que esto es público.

Todas son cortas: recogen argumentos, delegan en un módulo y presentan el
resultado. La lógica vive en `referencia.py`, `banco.py`, `casos/`,
`califica.py` y `envio.py`; la presentación (markdown y botones) en
`lib/pantalla.py`.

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

import pantalla

from . import ajustes, banco, califica, casos, identidad, envio
from .referencia import ESPECIFICACIONES

__all__ = [
    "identificacion",
    "mano_enunciado",
    "mano_comprueba",
    "practica",
    "pregunta",
    "caso",
    "proyecto_paso",
    "caso_revisar",
    "ver_preguntas",
    "calificar",
    "enviar",
    "consultar_calificacion",
]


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
            pantalla.mostrar(f"⚠️ {error}")
    for _ in range(intentos):
        texto = input(f"Correo institucional (@{ajustes.dominio_correo()}): ")
        try:
            return identidad.registrar(texto, nombre)
        except ValueError as error:
            pantalla.mostrar(f"⚠️ {error}")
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
    pantalla.mostrar(
        f"👤 **{alumno['nombre']}** · número de control **{alumno['nc']}** · "
        f"semilla `{alumno['semilla']}`\n\n"
        f"Cuaderno: `{ajustes.CUADERNO}`"
    )
    return alumno


def _valor_legible(valor) -> str:
    """Convierte un argumento del ejercicio a algo que se pueda leer.

    Una función impresa como objeto (`&lt;function ...&gt;`) no dice nada. Si la
    función trae el atributo `texto`, se muestra esa fórmula; si no, se dice que
    es una función de `t` e `y`.

    Args:
        valor: el argumento recibido por la función del alumno.

    Returns:
        str: la representación para la tabla del enunciado.
    """
    if callable(valor):
        texto = getattr(valor, "texto", None)
        return f"`{texto}`" if texto else "una función de `t` e `y`"
    if isinstance(valor, (list, tuple)):
        return "[" + ", ".join(_valor_legible(item) for item in valor) + "]"
    return f"{valor}"


def mano_enunciado(metodo: str) -> dict:
    """Numeral 3.2 · Plantea el ejercicio a mano con los datos del alumno.

    Args:
        metodo: clave del método en `ESPECIFICACIONES`.

    Returns:
        dict: `{"metodo", "argumentos", "firma"}`.
    """
    spec = _spec(metodo)
    argumentos = spec["caso_semilla"](identidad.rng_de(identidad.alumno_activo()["email"], sal=2))
    filas = "\n".join(
        f"| `{nombre}` | {_valor_legible(valor)} |"
        for nombre, valor in zip(_nombres_de_argumentos(spec["firma"]), argumentos)
    )
    pantalla.titulo(f"✍️ A mano · {metodo}")
    pantalla.mostrar(
        f"Calcula `{spec['firma']}` con estos datos y reporta el resultado con "
        f"**4 decimales**. No hace falta programar nada todavía.\n\n"
        f"| Dato | Valor |\n|---|---|\n{filas}\n\n"
        f"**Unidades del resultado:** {spec['unidades']}"
    )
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
        pantalla.mostrar(f"✅ Coincide con el valor esperado ({esperado:.4f}). Bien.")
    else:
        pantalla.mostrar(
            "❌ Todavía no. Vuelve al procedimiento de la sección 3.1.\n\n"
            f"**Pista:** {spec['ayuda']}"
        )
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
    filas = []
    for fila in reporte["filas"]:
        marca = "✅" if fila["acierto"] else "❌"
        obtenido = f"{fila['obtenido']:.10g}"
        if "excepcion" in fila:
            obtenido = f"error: {fila['excepcion']}"
        filas.append(f"| {marca} | {fila['nota']} | {fila['esperado']:.10g} | {obtenido} |")

    cierre = ("**Coincide con la referencia en todos los casos.**" if reporte["acierto"]
              else f"**Pista:** {reporte['ayuda']}")
    pantalla.titulo(f"▶️ Práctica · {reporte['metodo']}")
    pantalla.mostrar(
        "| | Caso | Esperado | Obtuviste |\n|---|---|---|---|\n" + "\n".join(filas)
        + f"\n\n{cierre}"
    )
    return reporte["acierto"]


def pregunta(numero: int, respuesta=None) -> bool | None:
    """Numerales 2.2, 3.5 y k.4 · Muestra una pregunta y la califica.

    En el cuaderno las opciones aparecen como botones: se elige el número y se
    pulsa **Responder**, y ahí se califica. Fuera de un cuaderno (o si se pasa
    `respuesta`) se califica en el acto.

    Args:
        numero: posición de la pregunta en el cuaderno (1-based).
        respuesta: número de opción ya elegido. Lo usan las pruebas y los
            scripts; en el cuaderno se deja vacío.

    Returns:
        bool | None: si acertó, o `None` cuando la respuesta se recogerá con los
        botones (el resultado aparece en pantalla).
    """
    entrada = banco.entrada(numero, ajustes.CUADERNO)
    texto = banco.con_variables(entrada, identidad.alumno_activo()["semilla"])
    texto = re.sub(r"^#\s.*$", "", texto, count=1, flags=re.MULTILINE)
    enunciado = re.sub(r"^\s*-\s*\[[ xX]\].*$", "", texto, flags=re.MULTILINE).strip()
    opciones = "\n".join(
        f"{indice}. {opcion}" for indice, opcion in enumerate(entrada["opciones"], start=1)
    )

    pantalla.titulo(f"🧪 Pregunta {numero} · {entrada['titulo']} ({entrada['peso']:.0f} pts)")
    pantalla.mostrar(f"{enunciado}\n\n{opciones}\n")

    def _responder(elegida) -> None:
        resultado = califica.revisar_pregunta(ajustes.CUADERNO, numero, elegida)
        pantalla.mostrar(
            ("✅ " if resultado["acierto"] else "❌ ") + resultado["explicacion"]
        )

    if respuesta is not None:
        _responder(respuesta)
        return bool(califica.RESPUESTAS.get(entrada["nombre"]))

    if pantalla.elegir(len(entrada["opciones"]), _responder):
        return None

    _responder(input("Tu respuesta (número): "))
    return bool(califica.RESPUESTAS.get(entrada["nombre"]))


def caso() -> dict:
    """Numeral n-1.1 · Plantea el caso de ingeniería personalizado.

    El enunciado vive en su propio `.md` dentro de `privado/casos/<cuaderno>/`;
    aquí sólo se rellenan sus huecos con los datos del alumno y se añade la tabla
    de métodos admitidos.

    Returns:
        dict: `{"titulo", "texto", "metodos", "claves", "datos"}`. `datos` trae
        los parámetros y las muestras del alumno (por ejemplo `t` y `theta`),
        para que pueda calcular sin volver a pedirlos.
    """
    if not casos.existe(ajustes.CUADERNO):
        raise RuntimeError(f"El cuaderno {ajustes.CUADERNO!r} todavía no tiene caso publicado.")
    entrada = casos.cargar(ajustes.CUADERNO)
    datos = entrada["datos"](identidad.rng_de(identidad.alumno_activo()["email"], sal=5))
    valores = {clave: valor for clave, valor in datos.items()
               if not hasattr(valor, "__len__") or isinstance(valor, str)}
    valores["muestras"] = len(datos.get("t", []))
    enunciado = casos.texto(entrada, valores)
    filas = "\n".join(
        f"| `{nombre}` | {regla['puntos']:.0f} | {regla['nota']} |"
        for nombre, regla in entrada["metodos"].items()
    )
    pantalla.titulo(f"🏭 Caso de ingeniería · {entrada['titulo']}")
    pantalla.mostrar(
        f"{enunciado}\n\n"
        "**Métodos admitidos y lo que vale cada uno**\n\n"
        f"| Método | Puntos | Comentario |\n|---|---|---|\n{filas}\n\n"
        "Entrega con `caso_revisar(metodo='...', resultados={...})`, usando las "
        f"claves {entrada['claves']}."
    )
    return {"titulo": entrada["titulo"], "texto": enunciado,
            "metodos": list(entrada["metodos"]), "claves": list(entrada["claves"]),
            "datos": datos}


def proyecto_paso(paso: str, valor) -> dict:
    """Numeral 3.x · Comprueba un paso del proyecto integrador.

    Es la versión formativa de `caso_revisar`: no da puntos, no dice el resultado
    y sirve para avanzar con confianza. Cada paso pide lo suyo: los datos del
    motor (diccionario), la ecuación (`pendiente`), el paso de Euler, el lazo
    (`corriente` y `omega`), los dos indicadores o el integrador.

    Args:
        paso: `"datos"`, `"pendiente"`, `"euler_paso"`, `"lazo"`,
            `"indicadores"` o `"solver"`.
        valor: lo que produjo el alumno en ese paso.

    Returns:
        dict: `{"paso", "titulo", "ok", "detalle", "ayuda"}`.

    Raises:
        RuntimeError: si el cuaderno no tiene proyecto por pasos.
        KeyError: si el paso no existe.
    """
    if not casos.existe(ajustes.CUADERNO):
        raise RuntimeError(f"El cuaderno {ajustes.CUADERNO!r} no tiene proyecto por pasos.")
    datos = casos.datos(ajustes.CUADERNO, identidad.rng_de(identidad.alumno_activo()["email"], sal=5))
    revisar = getattr(casos.modulo(ajustes.CUADERNO), "revisar_paso", None)
    if revisar is None:
        raise RuntimeError(f"El caso de {ajustes.CUADERNO!r} no trae revisión por pasos.")

    resultado = revisar(paso, valor, datos)
    filas = "\n".join(
        f"| {'✅' if acierto else '❌'} | {etiqueta} | {nota} |"
        for etiqueta, acierto, nota in resultado["detalle"]
    )
    pantalla.titulo(
        f"{'✅' if resultado['ok'] else '❌'} Paso · {resultado['titulo']}")

    if not resultado["detalle"]:
        pantalla.mostrar(f"**{resultado['ayuda']}**")
        return resultado

    pantalla.mostrar(
        "| | Qué se revisó | Nota |\n|---|---|---|\n" + filas
        + ("" if resultado["ok"] else f"\n\n**Pista:** {resultado['ayuda']}")
        + ("" if not resultado["ok"] else "\n\nPuedes seguir con el paso siguiente.")
    )
    return resultado


def caso_revisar(metodo: str, resultados: dict) -> dict:
    """Numeral n-1.1 · Califica el caso: método elegido y números.

    Args:
        metodo: método declarado por el alumno.
        resultados: diccionario con las claves del enunciado.

    Returns:
        dict: el veredicto de `casos.verificar()`.
    """
    veredicto = califica.registrar_caso(metodo, resultados)
    filas = []
    for clave, fila in veredicto["detalle"].items():
        marca = "✅" if fila["acierto"] else "❌"
        obtenido = "—" if fila["obtenido"] is None else f"{fila['obtenido']:.10g}"
        filas.append(f"| {marca} | `{clave}` | {fila['esperado']:.10g} | {obtenido} |")
    notas = "\n".join(
        fila["nota"] for fila in veredicto["detalle"].values() if fila["nota"]
    )
    pantalla.titulo(f"✅ Caso · método declarado: `{metodo}`")
    pantalla.mostrar(
        f"**Sobre tu método:** {veredicto['nota_metodo']}\n\n"
        "| | Resultado | Esperado | Obtuviste |\n|---|---|---|---|\n" + "\n".join(filas)
        + (f"\n\n{notas}" if notas else "")
        + f"\n\n**Puntos del caso:** {veredicto['puntos']:.0f} / {veredicto['maximo']:.0f}"
    )
    return veredicto


def ver_preguntas() -> None:
    """Lista las preguntas del cuaderno, su peso y si ya se contestaron."""
    preguntas = banco.cargar_todas(ajustes.CUADERNO)
    filas = []
    for posicion, entrada in enumerate(preguntas, start=1):
        estado = {True: "✅", False: "❌"}.get(califica.RESPUESTAS.get(entrada["nombre"]), "·")
        filas.append(f"| {estado} | {posicion} | {entrada['titulo']} | {entrada['peso']:.0f} |")
    pantalla.titulo(f"🧪 Preguntas del cuaderno `{ajustes.CUADERNO}`")
    pantalla.mostrar("| | # | Pregunta | Puntos |\n|---|---|---|---|\n" + "\n".join(filas))


def calificar() -> tuple[int, int]:
    """Numeral n.1 · Puntaje de la sesión, normalizado a 100.

    Returns:
        tuple[int, int]: `(puntos, 100)`.
    """
    preguntas = banco.cargar_todas(ajustes.CUADERNO)
    acertadas = sum(1 for p in preguntas if califica.RESPUESTAS.get(p["nombre"]))
    puntos, maximo = califica.puntaje(ajustes.CUADERNO)
    nota, tope = califica.calificacion(ajustes.CUADERNO)

    filas = [f"| Preguntas contestadas bien | {acertadas} de {len(preguntas)} |"]
    if casos.existe(ajustes.CUADERNO):
        etiqueta = (f"caso con `{califica.CASO['metodo']}`" if califica.CASO["metodo"]
                    else "caso sin entregar")
        filas.append(f"| Caso de ingeniería | {califica.CASO['puntos']:.0f} pts ({etiqueta}) |")
    filas.append(f"| Puntos crudos | {puntos:.0f} de {maximo:.0f} |")

    pantalla.titulo("🧮 Calificación de la sesión")
    pantalla.mostrar(
        "| Concepto | Valor |\n|---|---|\n" + "\n".join(filas)
        + f"\n\n### Calificación: {nota} / {tope}"
    )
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
    estado = respuesta.get("estado")
    pantalla.titulo("📤 Envío")
    if estado == "local":
        pantalla.mostrar(
            "ℹ️ **Modo local:** no hay backend configurado, así que no se envió nada."
        )
    elif estado == "error":
        pantalla.mostrar(f"⛔ No se pudo enviar: {respuesta.get('detalle', 'error desconocido')}")
    else:
        pantalla.mostrar(
            f"✅ **Enviado.** Intento {respuesta.get('intento', '?')} · "
            f"total {respuesta.get('total', 0)}/100"
        )
    return respuesta


def consultar_calificacion(email: str | None = None) -> dict:
    """Numeral n.3 · Consulta lo que el backend tiene guardado.

    Args:
        email: correo del alumno; si se omite, se usa el registrado.

    Returns:
        dict: la respuesta del backend.
    """
    respuesta = envio.consultar_calificacion(email)
    estado = respuesta.get("estado")
    pantalla.titulo("🔎 Consulta de la calificación guardada")
    if estado == "local":
        pantalla.mostrar(
            "ℹ️ **Modo local:** no hay backend configurado, no hay nada que consultar."
        )
    elif estado == "error":
        pantalla.mostrar(f"⛔ No se pudo consultar: {respuesta.get('detalle', 'error desconocido')}")
    elif not respuesta.get("intento"):
        pantalla.mostrar("Todavía no hay envíos registrados con esta cuenta.")
    else:
        pantalla.mostrar(
            f"Intentos usados: **{respuesta.get('intento')}** · "
            f"total guardado: **{respuesta.get('total', 0)}/100**"
        )
    return respuesta
