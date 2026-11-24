"""Constantes del motor y lectura de credenciales.

Este archivo sabe **dónde** están las cosas y **con qué** se envía la
calificación. No calcula nada de la materia.

Las credenciales se resuelven en este orden y se detiene en la primera que
encuentre:

1. variables de entorno `MN_APPS_URL` y `MN_TOKEN`;
2. `config/privado.yaml` (existe solo en la rama `test`);
3. el valor empaquetado en el blob de `grader/`.

Si no hay ninguna, el motor funciona igual y `enviar()` avisa que no envió.
"""

from __future__ import annotations

import os
from pathlib import Path

import yaml

# Raíz del repositorio. En modo blob no existe como archivo, pero las funciones
# que la usan (leer_config, credenciales) no se llaman en ese modo.
RAIZ = Path(__file__).resolve().parent.parent

CONFIG_PUBLICA = RAIZ / "config" / "config.yaml"
CONFIG_PRIVADA = RAIZ / "config" / "privado.yaml"

# El empaquetador reescribe estas dos al construir el blob de cada cuaderno.
CUADERNO = ""
TAREA_ID = ""

# Configuración y credenciales empaquetadas: el empaquetador las define en el
# espacio de nombres compartido del blob. En modo local valen None y se leen
# del disco.
CONFIG_EMPAQUETADA: dict | None = None
CREDENCIALES_EMPAQUETADAS: dict | None = None


def leer_config() -> dict:
    """Devuelve la configuración pública de la unidad.

    En modo blob viene empaquetada; en modo local se lee de
    `config/config.yaml`.

    Returns:
        dict: el contenido del YAML (claves `unidad`, `cuadernos`,
        `evaluacion` y `datos`).

    Raises:
        FileNotFoundError: en modo local, si no existe `config/config.yaml`.
    """
    if CONFIG_EMPAQUETADA is not None:
        return dict(CONFIG_EMPAQUETADA)
    with open(CONFIG_PUBLICA, encoding="utf-8") as archivo:
        return yaml.safe_load(archivo)


def credenciales() -> dict:
    """Devuelve la URL del backend y el token, si existen.

    Returns:
        dict: `{"url": str, "token": str}`. Los valores que no se encuentren
        quedan como cadena vacía; nunca lanza excepción, porque el cuaderno
        debe seguir funcionando sin backend.
    """
    url = os.environ.get("MN_APPS_URL", "").strip()
    token = os.environ.get("MN_TOKEN", "").strip()
    if url and token:
        return {"url": url, "token": token}

    if CREDENCIALES_EMPAQUETADAS:
        url = url or str(CREDENCIALES_EMPAQUETADAS.get("url", "")).strip()
        token = token or str(CREDENCIALES_EMPAQUETADAS.get("token", "")).strip()

    if (not url or not token) and CONFIG_PRIVADA.exists():
        with open(CONFIG_PRIVADA, encoding="utf-8") as archivo:
            privada = yaml.safe_load(archivo) or {}
        url = url or str(privada.get("apps_script_url", "")).strip()
        token = token or str(privada.get("webhook_token", "")).strip()

    return {"url": url, "token": token}


def tolerancia(nombre: str = "tolerancia_funcion") -> float:
    """Tolerancia declarada en `config/config.yaml`.

    Args:
        nombre: `"tolerancia_funcion"` (funciones del alumno) o
            `"tolerancia_mano"` (actividades a mano).

    Returns:
        float: el valor configurado, o 1e-6 si la clave no existe.
    """
    return float(leer_config().get("evaluacion", {}).get(nombre, 1e-6))


def dominio_correo() -> str:
    """Dominio institucional que deben usar los correos de los alumnos.

    Sale de `evaluacion.dominio_correo` en `config/config.yaml`, sin arroba y en
    minúsculas.

    Returns:
        str: por ejemplo `"hermosillo.tecnm.mx"`.
    """
    valor = leer_config().get("evaluacion", {}).get("dominio_correo", "hermosillo.tecnm.mx")
    return str(valor).strip().lstrip("@").lower()


def correo_local() -> str:
    """Correo del profesor para trabajar en local, si está configurado.

    Se lee de `config/privado.yaml`, en la clave `correo_profesor`. Ese archivo
    no se publica: es tuyo. En el paquete del alumno no existe, así que este
    camino nunca se usa en Colab.

    Returns:
        str: el correo configurado, o cadena vacía.
    """
    if CREDENCIALES_EMPAQUETADAS is not None or not CONFIG_PRIVADA.exists():
        return ""
    with open(CONFIG_PRIVADA, encoding="utf-8") as archivo:
        privada = yaml.safe_load(archivo) or {}
    return str(privada.get("correo_profesor", "")).strip()
