"""Empaqueta el motor privado en `grader/<cuaderno>.txt`.

El alumno abre el cuaderno en Colab y no tiene la rama `test`, así que el motor
viaja con el cuaderno: un zip con `privado/` y `config/`, codificado en base64,
en una sola línea de texto.

Uso:

    python tools/build_grader.py                 # todos los cuadernos
    python tools/build_grader.py --cuaderno u5_01_derivacion
    python tools/build_grader.py --sin-verificar

La verificación es la parte importante: extrae el paquete en una carpeta
temporal, resuelve el cuaderno como un alumno perfecto (todas las preguntas
bien y el caso con su método recomendado) y exige 100/100. Si no da 100, no
escribe nada.
"""

from __future__ import annotations

import argparse
import base64
import io
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
DESTINO = RAIZ / "grader"

# Material que viaja en el paquete. `config/privado.yaml` lleva el token del
# backend: el alumno no puede enviar sin él, y el Apps Script solo escribe en la
# hoja. Quien abra el zip lo puede leer; es el mismo trato que hace U4.
INCLUIR_SIEMPRE = (
    "config/config.yaml",
)

# `config/privado.yaml` no se copia tal cual: se copia sin el correo del
# profesor (ver `_config_privada_limpia`).
CONFIG_PRIVADA = "config/privado.yaml"

LEEME = """Paquete del motor de la Unidad 5 (Métodos Numéricos).

Este archivo es un zip en base64 con el código del motor y el banco de
preguntas del cuaderno. El cuaderno lo descomprime en una carpeta temporal y lo
importa como cualquier módulo: no hay que instalarlo ni leerlo a mano.
"""

_VERIFICACION = r'''
import contextlib, io, sys
import privado.ajustes as ajustes

ajustes.CUADERNO = "@CUADERNO@"
ajustes.TAREA_ID = ajustes.leer_config().get("cuadernos", {}).get("@CUADERNO@", "")

from privado import api, banco, califica, casos, identidad
from privado.referencia import ESPECIFICACIONES

with contextlib.redirect_stdout(io.StringIO()):
    api.identificacion("@CORREO@")

for numero in range(1, len(banco.nombres("@CUADERNO@")) + 1):
    correcta = banco.entrada(numero, "@CUADERNO@")["correcta"]
    with contextlib.redirect_stdout(io.StringIO()):
        califica.revisar_pregunta("@CUADERNO@", numero, correcta)

if casos.existe("@CUADERNO@"):
    entrada = casos.cargar("@CUADERNO@")
    metodo = next(iter(entrada["metodos"]))
    esperado = entrada["referencia"](entrada["datos"](identidad.rng_de("@CORREO@", sal=5)), metodo)
    with contextlib.redirect_stdout(io.StringIO()):
        califica.registrar_caso(metodo, esperado)

print(califica.calificacion("@CUADERNO@")[0])
'''


def _archivos_del_paquete(cuaderno: str) -> list[Path]:
    """Lista los archivos que van dentro del zip.

    Args:
        cuaderno: identificador del cuaderno, por ejemplo `u5_01_derivacion`.

    Returns:
        list[Path]: rutas absolutas, todas dentro del repositorio.

    Raises:
        FileNotFoundError: si falta el paquete de preguntas del cuaderno.
    """
    archivos = [ruta for ruta in (RAIZ / "privado").rglob("*.py") if "__pycache__" not in ruta.parts]
    carpeta_preguntas = RAIZ / "privado" / "preguntas" / cuaderno
    if not carpeta_preguntas.is_dir():
        raise FileNotFoundError(f"No existe el banco de preguntas de {cuaderno!r}: {carpeta_preguntas}")
    archivos += list(carpeta_preguntas.glob("*.md"))
    carpeta_caso = RAIZ / "privado" / "casos" / cuaderno
    if carpeta_caso.is_dir():
        archivos += list(carpeta_caso.glob("*.md"))
    for relativa in INCLUIR_SIEMPRE:
        ruta = RAIZ / relativa
        if ruta.exists():
            archivos.append(ruta)
    return sorted(set(archivos))


def _config_privada_limpia() -> bytes | None:
    """Devuelve `config/privado.yaml` sin el correo del profesor.

    El paquete lo recibe cualquiera que abra el cuaderno. El token del backend
    tiene que viajar (si no, el alumno no puede enviar), pero el correo del
    profesor no pinta nada ahí: si viajara, **todos los alumnos entrarían con su
    identidad**. El backend solo escribe en la hoja, nunca la lee.

    Returns:
        bytes | None: el YAML saneado, o `None` si no hay archivo privado.
    """
    ruta = RAIZ / CONFIG_PRIVADA
    if not ruta.exists():
        return None
    import yaml

    datos = yaml.safe_load(ruta.read_text(encoding="utf-8")) or {}
    datos.pop("correo_profesor", None)
    return yaml.safe_dump(datos, allow_unicode=True).encode("utf-8")


def empaquetar(cuaderno: str, destino: Path) -> Path:
    """Escribe el paquete de un cuaderno.

    Args:
        cuaderno: identificador del cuaderno.
        destino: carpeta donde se escribe `<cuaderno>.txt`.

    Returns:
        Path: el archivo escrito.

    Raises:
        FileNotFoundError: si falta algún archivo del paquete.
    """
    memoria = io.BytesIO()
    with zipfile.ZipFile(memoria, "w", zipfile.ZIP_DEFLATED) as paquete:
        paquete.writestr("LEEME.txt", LEEME)
        for archivo in _archivos_del_paquete(cuaderno):
            paquete.write(archivo, archivo.relative_to(RAIZ).as_posix())
        limpia = _config_privada_limpia()
        if limpia is not None:
            paquete.writestr(CONFIG_PRIVADA, limpia)

    destino.mkdir(parents=True, exist_ok=True)
    ruta = destino / f"{cuaderno}.txt"
    ruta.write_text(base64.b64encode(memoria.getvalue()).decode("ascii"), encoding="ascii")
    return ruta


def verificar(cuaderno: str, ruta: Path, correo: str) -> tuple[bool, str]:
    """Comprueba que el paquete funcione como lo recibirá el alumno.

    Lo descomprime en una carpeta temporal, fuera del repositorio, y resuelve el
    cuaderno con un alumno perfecto.

    Args:
        cuaderno: identificador del cuaderno.
        ruta: archivo `.txt` con el paquete.
        correo: correo institucional de prueba, con número de control.

    Returns:
        tuple[bool, str]: si pasó y el detalle.
    """
    datos = base64.b64decode(ruta.read_text(encoding="ascii"))
    carpeta = Path(tempfile.mkdtemp(prefix="grader_prueba_"))
    try:
        with zipfile.ZipFile(io.BytesIO(datos)) as paquete:
            nombres = paquete.namelist()
            paquete.extractall(carpeta)
        # El cuaderno baja `lib/` aparte (robomat, graficos y pantalla) y lo pone
        # en la ruta antes de importar el motor; aquí se imita eso.
        shutil.copy(RAIZ / "lib" / "pantalla.py", carpeta / "pantalla.py")
        esperados = ["privado/api.py", "privado/preguntas/" + cuaderno + "/__init__.py"]
        faltan = [nombre for nombre in esperados if nombre not in nombres]
        if faltan:
            return False, f"al paquete le faltan {faltan}"

        privada = carpeta / CONFIG_PRIVADA
        if privada.exists():
            texto = privada.read_text(encoding="utf-8")
            if "correo_profesor" in texto:
                return False, ("el paquete lleva el correo del profesor: los alumnos "
                               "entrarían con su identidad")
            if "webhook_token" not in texto:
                return False, "el paquete no lleva el token del backend: no se podría enviar"

        guion = (_VERIFICACION.replace("@CUADERNO@", cuaderno)
                               .replace("@CORREO@", correo))
        proceso = subprocess.run([sys.executable, "-c", guion], cwd=carpeta,
                                 capture_output=True, text=True, timeout=180)
        if proceso.returncode != 0:
            return False, "el paquete no corre:\n" + (proceso.stderr or proceso.stdout)[-800:]
        nota = proceso.stdout.strip().splitlines()[-1] if proceso.stdout.strip() else "?"
        if nota != "100":
            return False, f"un alumno perfecto saca {nota}, no 100"
        return True, f"{len(nombres)} archivos · alumno perfecto 100/100"
    finally:
        shutil.rmtree(carpeta, ignore_errors=True)


def main(argv: list[str] | None = None) -> int:
    """Empaqueta y verifica los cuadernos pedidos."""
    import yaml

    analizador = argparse.ArgumentParser(description="Empaqueta el motor en grader/.")
    analizador.add_argument("--cuaderno", action="append", default=None,
                            help="Solo este cuaderno (se puede repetir).")
    analizador.add_argument("--sin-verificar", action="store_true",
                            help="No comprueba con el alumno perfecto (no recomendado).")
    opciones = analizador.parse_args(argv)

    config = yaml.safe_load((RAIZ / "config" / "config.yaml").read_text(encoding="utf-8"))
    cuadernos = opciones.cuaderno or list(config.get("cuadernos", {}))
    privada = RAIZ / "config" / "privado.yaml"
    correo = "m16330887@hermosillo.tecnm.mx"
    if privada.exists():
        ajustes = yaml.safe_load(privada.read_text(encoding="utf-8")) or {}
        correo = str(ajustes.get("correo_profesor") or correo).strip() or correo

    fallos = 0
    for cuaderno in cuadernos:
        if not (RAIZ / "privado" / "preguntas" / cuaderno / "__init__.py").exists():
            print(f"  · {cuaderno}: todavía no tiene preguntas, se omite")
            continue
        try:
            ruta = empaquetar(cuaderno, DESTINO)
        except FileNotFoundError as exc:
            print(f"  ✘ {cuaderno}: {exc}")
            fallos += 1
            continue
        kilobytes = ruta.stat().st_size / 1024
        if opciones.sin_verificar:
            print(f"  ✔ {ruta.name} · {kilobytes:.1f} kB (sin verificar)")
            continue
        bien, detalle = verificar(cuaderno, ruta, correo)
        print(f"  {'✔' if bien else '✘'} {ruta.name} · {kilobytes:.1f} kB · {detalle}")
        if not bien:
            ruta.unlink()
            fallos += 1

    return 1 if fallos else 0


if __name__ == "__main__":
    sys.exit(main())
