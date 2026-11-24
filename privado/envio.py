"""Único lugar del motor que toca la red.

Habla con un Google Apps Script que recibe un JSON y responde otro JSON. Si no
hay credenciales, no falla: devuelve un estado que el cuaderno puede mostrar.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request

from . import ajustes, califica

TIEMPO_MAXIMO = 20  # segundos


def _llamar(cuerpo: dict) -> dict:
    """Hace el POST y devuelve la respuesta ya decodificada.

    Args:
        cuerpo: diccionario a enviar.

    Returns:
        dict: respuesta del backend, o `{"estado": "...", "detalle": "..."}`.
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
            return json.loads(respuesta.read().decode("utf-8") or "{}")
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
        return {"estado": "error", "detalle": f"{type(exc).__name__}: {exc}"}


def enviar(email: str, cuaderno: str | None = None) -> dict:
    """Manda la calificación del alumno al backend.

    Args:
        email: correo con el que se identifica el envío.
        cuaderno: identificador del cuaderno; si se omite, el del blob activo.

    Returns:
        dict: `{"estado": "ok"|"local"|"error", ...}`.
    """
    cuaderno = cuaderno or ajustes.CUADERNO
    puntos, maximo = califica.calificacion(cuaderno)
    return _llamar({
        "accion": "guardar",
        "alumno": email,
        "tarea": ajustes.TAREA_ID or cuaderno,
        "cuaderno": cuaderno,
        "puntos": puntos,
        "maximo": maximo,
        "intentos": 1,
        "detalle": {
            "preguntas": dict(califica.RESPUESTAS),
            "caso": califica.CASO.get("metodo", ""),
        },
    })


def consultar_calificacion(email: str | None = None, cuaderno: str | None = None) -> dict:
    """Pide al backend lo que tiene guardado de este alumno.

    Args:
        email: correo del alumno; si se omite, se usa el registrado.
        cuaderno: identificador del cuaderno.

    Returns:
        dict: lo que responda el backend, o el estado de error.
    """
    from .identidad import alumno_activo

    cuaderno = cuaderno or ajustes.CUADERNO
    alumno = email or alumno_activo()["email"]
    return _llamar({
        "accion": "consultar",
        "alumno": alumno,
        "tarea": ajustes.TAREA_ID or cuaderno,
        "cuaderno": cuaderno,
    })
