"""Quién es el alumno y de dónde salen sus datos.

Un solo identificador —su correo institucional o su número de control— fija
todo lo demás: la semilla, los datos del ejercicio a mano, los parámetros de su
caso de ingeniería y la versión de cada pregunta.

Este archivo no calcula nada de la materia: solo deriva números de una cadena.
"""

from __future__ import annotations

import random
import re
import zlib

# El alumno de la sesión. Lo llena `registrar()` y lo consulta todo el motor.
ALUMNO = {"email": "", "nombre": "", "nc": 0, "semilla": 0}

_PATRON_CORREO = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def extraer_nc(identificador) -> int:
    """Saca el número de control de un correo o de un número.

    Args:
        identificador: correo institucional (`m16330887@hermosillo.tecnm.mx`)
            o el número de control tal cual.

    Returns:
        int: el número de control (al menos seis dígitos).

    Raises:
        ValueError: si no hay ningún grupo de seis dígitos o más.

    Ejemplo:
        >>> extraer_nc("m16330887@hermosillo.tecnm.mx")
        16330887
    """
    encontrado = re.search(r"\d{6,}", str(identificador))
    if not encontrado:
        raise ValueError(
            "No encuentro un número de control de 6 dígitos en "
            f"{identificador!r}. Usa tu correo institucional."
        )
    return int(encontrado.group())


def semilla_de(identificador) -> int:
    """Semilla estable para un identificador cualquiera.

    Si el identificador trae número de control, la semilla es ese número (así
    el alumno puede reproducir sus datos sin el correo). Si no, se usa un CRC
    del texto.

    Args:
        identificador: correo, número de control o cualquier cadena.

    Returns:
        int: semilla no negativa.

    Ejemplo:
        >>> semilla_de("m16330887@hermosillo.tecnm.mx")
        16330887
        >>> semilla_de("alumno@ejemplo.mx") == semilla_de("ALUMNO@ejemplo.mx")
        True
    """
    try:
        return extraer_nc(identificador)
    except ValueError:
        return zlib.crc32(str(identificador).strip().lower().encode("utf-8"))


def rng_de(identificador, sal: int = 0) -> random.Random:
    """Generador sembrado, con una sal para pedir tandas distintas de datos.

    Args:
        identificador: correo, número de control o cadena.
        sal: entero que separa conjuntos de datos del mismo alumno (por
            ejemplo, 1 para el ejercicio a mano y 2 para el caso).

    Returns:
        random.Random: generador reproducible.
    """
    return random.Random(semilla_de(identificador) + 1000 * sal)


def registrar(email: str, nombre: str = "") -> dict:
    """Acepta al alumno y deja su semilla lista para el cuaderno.

    Args:
        email: correo institucional (o número de control).
        nombre: nombre para el reporte; puede quedar vacío.

    Returns:
        dict: `{"email", "nombre", "nc", "semilla"}`.

    Raises:
        ValueError: si el correo no tiene forma de correo ni trae número de
        control.
    """
    texto = str(email).strip()
    if "@" in texto and not _PATRON_CORREO.match(texto):
        raise ValueError(f"{email!r} no parece un correo válido.")
    nc = extraer_nc(texto)
    ALUMNO.update({
        "email": texto,
        "nombre": str(nombre).strip() or texto.split("@")[0],
        "nc": nc,
        "semilla": semilla_de(texto),
    })
    return dict(ALUMNO)


def alumno_activo() -> dict:
    """Devuelve el alumno registrado en esta sesión.

    Returns:
        dict: las claves de `ALUMNO`.

    Raises:
        RuntimeError: si todavía nadie llamó a `identificacion()`.
    """
    if not ALUMNO["semilla"]:
        raise RuntimeError(
            "Primero ejecuta la celda 1.2: identificacion() -> pone tu correo "
            "y siembra tus datos."
        )
    return dict(ALUMNO)
