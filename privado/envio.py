"""Único lugar del motor que toca la red.

Habla con el Google Apps Script del curso (`App Script/doPost.gs`), que espera
exactamente este JSON:

    {"accion": "guardar", "token": "...", "NC": "16330887",
     "tarea": "U5_01_Derivacion_Numerica",
     "respuestas": [20, 20, 0, 35], "pesos": [20, 20, 20, 40], "maxPuntos": 1}

y contesta `{"status": "ok", "data": {...}}`. Las respuestas van en **puntos**,
no en 0/1, para que el caso de ingeniería conserve su calificación parcial.

Si no hay credenciales, no falla: devuelve un estado que el cuaderno muestra.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request

from . import ajustes, califica, identidad

TIEMPO_MAXIMO = 30          # segundos; el Apps Script puede tardar en arrancar


def _post(cuerpo: dict) -> dict:
    """Manda un JSON al backend y devuelve su `data`.

    Args:
        cuerpo: diccionario con las claves que espera `doPost`.

    Returns:
        dict: `{"estado": "ok", ...}` con lo que devolvió el servidor, o
        `{"estado": "local"|"error", "detalle": "..."}`.
    """
    credenciales = ajustes.credenciales()
    if not credenciales["url"]:
        return {"estado": "local",
                "detalle": "No hay backend configurado: no se envió nada."}

    datos = dict(cuerpo, token=credenciales["token"])
    peticion = urllib.request.Request(
        credenciales["url"],
        data=json.dumps(datos).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(peticion, timeout=TIEMPO_MAXIMO) as respuesta:
            sobre = json.loads(respuesta.read().decode("utf-8") or "{}")
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
        return {"estado": "error", "detalle": f"{type(exc).__name__}: {exc}"}

    if str(sobre.get("status", "")).lower() != "ok":
        return {"estado": "error", "detalle": str(sobre.get("message", "Error del backend"))}
    return {"estado": "ok", **dict(sobre.get("data") or {})}


def enviar(email: str = "", cuaderno: str | None = None) -> dict:
    """Manda la calificación del alumno al backend.

    Args:
        email: correo del alumno; se usa solo si todavía no hay sesión abierta.
        cuaderno: identificador del cuaderno; si se omite, el del cuaderno activo.

    Returns:
        dict: `{"estado": "ok"|"local"|"error", ...}`.
    """
    cuaderno = cuaderno or ajustes.CUADERNO
    try:
        alumno = identidad.alumno_activo()
    except RuntimeError:
        if not email:
            return {"estado": "error", "detalle": "Falta identificarte (celda 1.2)."}
        alumno = identidad.registrar(email)

    puntos, pesos = califica.puntos_por_item(cuaderno)
    return _post({
        "accion": "guardar",
        "NC": str(alumno["nc"] or alumno["email"]),
        "tarea": ajustes.TAREA_ID or cuaderno,
        "respuestas": [round(valor, 2) for valor in puntos],
        "pesos": [round(valor, 2) for valor in pesos],
        "maxPuntos": 1,
    })


def consultar_calificacion(email: str | None = None, cuaderno: str | None = None) -> dict:
    """Pide al backend lo que tiene guardado de este alumno.

    Args:
        email: correo del alumno; si se omite, se usa el de la sesión.
        cuaderno: identificador del cuaderno.

    Returns:
        dict: `{"estado": "ok", "intento": n, "total": x, ...}` o el estado de
        error.
    """
    cuaderno = cuaderno or ajustes.CUADERNO
    alumno = identidad.alumno_activo()
    return _post({
        "accion": "intento",
        "NC": str(alumno["nc"] or alumno["email"]),
        "tarea": ajustes.TAREA_ID or cuaderno,
    })


def probar_conexion() -> dict:
    """Comprueba que el backend responde, sin enviar calificación.

    Usa la acción `version`, que el servidor atiende sin token.

    Returns:
        dict: `{"estado": "ok", "version": "..."}` o el estado de error.
    """
    return _post({"accion": "version"})
