"""Quién es el alumno y de dónde salen sus datos.

Un solo identificador —su correo institucional o su número de control— fija
todo lo demás: la semilla, los datos del ejercicio a mano, los parámetros de su
caso de ingeniería y la versión de cada pregunta.

Este archivo no calcula nada de la materia: solo deriva números de una cadena.
"""

from __future__ import annotations

import json
import os
import random
import re
import urllib.request
import zlib

from . import ajustes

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


def validar_correo(correo) -> str:
    """Comprueba que sea un correo institucional y lo normaliza.

    Se exigen las dos cosas a propósito: el dominio institucional para que nadie
    entregue con una cuenta ajena, y el número de control dentro del correo para
    que la identidad no se pueda cambiar escribiendo otro.

    Args:
        correo: lo que escribió el alumno o lo que devolvió su cuenta de Google.

    Returns:
        str: el correo en minúsculas y sin espacios.

    Raises:
        ValueError: si no es un correo, si no es del dominio del curso o si no
        trae el número de control.
    """
    texto = str(correo or "").strip().lower()
    dominio = ajustes.dominio_correo()
    if not _PATRON_CORREO.match(texto):
        raise ValueError(f"{correo!r} no parece un correo.")
    if not texto.endswith("@" + dominio):
        raise ValueError(
            f"Necesito tu correo institucional @{dominio}, no {texto}. "
            "Con otra cuenta no se puede registrar la calificación."
        )
    if not re.search(r"\d{6,}", texto.split("@")[0]):
        raise ValueError(
            f"Tu correo debe traer tu número de control: m00000000@{dominio}."
        )
    return texto


def registrar(email: str, nombre: str = "") -> dict:
    """Acepta al alumno y deja su semilla lista para el cuaderno.

    Args:
        email: correo institucional (o número de control, que se convierte en
            el correo de ejemplo).
        nombre: nombre para el reporte; puede quedar vacío.

    Returns:
        dict: `{"email", "nombre", "nc", "semilla"}`.

    Raises:
        ValueError: si el correo no es institucional o no trae número de
        control. El mensaje dice qué hacer.
    """
    texto = validar_correo(email)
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


def _cuenta_de_colab() -> dict:
    """Correo y nombre de la cuenta de Google con la que se abrió el cuaderno.

    Son **dos permisos distintos**, por eso se piden en dos celdas:
    `drive.mount()` (celda 1.1) da acceso al Drive y `auth.authenticate_user()`
    (aquí, desde la celda 1.2) da la identidad. El correo se lee del servicio
    `about` del Drive, que ya quedó autorizado, así que no aparece una pantalla
    de permisos extra.

    Returns:
        dict: `{"email": str, "nombre": str}`. En local, `google.colab` no
        existe y devuelve vacíos; cualquier fallo de red o de permisos también.
    """
    try:
        from google.colab import auth      # solo existe dentro de Colab
    except ImportError:
        return {"email": "", "nombre": ""}
    try:
        auth.authenticate_user()
        import google.auth                                    # lo trae Colab
        import google.auth.transport.requests

        credenciales, _ = google.auth.default()
        credenciales.refresh(google.auth.transport.requests.Request())
        peticion = urllib.request.Request(
            "https://www.googleapis.com/drive/v3/about?fields=user",
            headers={"Authorization": "Bearer " + str(credenciales.token)},
        )
        with urllib.request.urlopen(peticion, timeout=20) as respuesta:
            cuenta = json.loads(respuesta.read().decode("utf-8")).get("user", {})
        return {
            "email": str(cuenta.get("emailAddress", "")).strip().lower(),
            "nombre": str(cuenta.get("displayName", "")).strip(),
        }
    except Exception:  # noqa: BLE001 - si algo falla, no hay cuenta automática
        return {"email": "", "nombre": ""}


def cuenta_por_defecto() -> dict:
    """Cuenta que se usa cuando el cuaderno no recibe una.

    En local es tu correo (el de `config/privado.yaml`); en Colab, la cuenta de
    Google con la que abriste el cuaderno. Nadie tiene que escribirlo.

    Orden: variables de entorno `MN_CORREO` y `MN_NOMBRE`, luego
    `correo_profesor` de `config/privado.yaml`, luego la sesión de Colab.

    Returns:
        dict: `{"email": str, "nombre": str}`; el correo puede venir vacío.
    """
    correo = os.environ.get("MN_CORREO", "").strip() or ajustes.correo_local()
    if correo:
        return {"email": correo, "nombre": os.environ.get("MN_NOMBRE", "").strip()}
    return _cuenta_de_colab()
