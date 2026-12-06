"""Genera los cuadernos de la Unidad 5 con nbformat.

Un cuaderno se arma con la plantilla del plan (§5):

    1.1 entorno · 1.2 cuenta · 2.1 introducción · 2.2 pregunta
    3.1–3.5 subtema "hazlo" (teoría, a mano, programar, laboratorio, pregunta)
    4.1–4.4 subtema "decídelo" (teoría, Python/MATLAB, configurar, pregunta)
    5.1 caso de ingeniería · 6.1–6.3 calificar, enviar, consultar

Se genera en vez de editarse a mano para que los cinco cuadernos se muevan
juntos: si cambia la celda de entorno o el cierre, cambia en todos.

Uso:

    python tools/crear_cuadernos.py            # todos los que estén definidos
    python tools/crear_cuadernos.py --solo 01  # solo uno
"""

from __future__ import annotations

import argparse
import hashlib
import sys
from pathlib import Path

import nbformat as nbf

from ocultar_celdas import marcar

RAIZ = Path(__file__).resolve().parent.parent
DESTINO = RAIZ / "notebooks"
REPO = "ITH-MGL-MN/U5_derivadas_integrales_EDO"
FIGURAS = "https://raw.githubusercontent.com/" + REPO + "/main/docs/figuras/libro/"
DOCS = "https://github.com/" + REPO + "/blob/main/docs/"


# ---------------------------------------------------------------------------
# Utilidades de armado
# ---------------------------------------------------------------------------


def _md(texto: str):
    """Celda de markdown, sin espacios sobrantes al inicio ni al final."""
    return nbf.v4.new_markdown_cell(texto.strip() + "\n", id=_identificador(texto))


def _py(texto: str):
    """Celda de código, sin espacios sobrantes al inicio ni al final."""
    return nbf.v4.new_code_cell(texto.strip() + "\n", id=_identificador(texto))


def _identificador(texto: str) -> str:
    """Identificador estable de una celda, derivado de su contenido.

    nbformat inventa un id al azar en cada corrida, y eso hace que el cuaderno
    aparezca modificado aunque nada haya cambiado. Con un hash del texto, dos
    generaciones del mismo contenido dan el mismo archivo.
    """
    return hashlib.sha1(texto.strip().encode("utf-8")).hexdigest()[:8]


def _rellena(texto: str) -> str:
    """Cambia los marcadores de ruta por las URLs publicadas.

    Los cuadernos se leen en Colab, así que los enlaces a las figuras y a las
    guías tienen que ser absolutos: un enlace relativo no lleva a ningún lado
    fuera de GitHub.
    """
    return texto.replace("@FIGURAS@", FIGURAS).replace("@DOCS@", DOCS)


def _nuevo(titulo_curso: str):
    """Cuaderno vacío con la metadata que necesitan Jupyter y Colab."""
    cuaderno = nbf.v4.new_notebook()
    cuaderno.metadata.update({
        "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
        "language_info": {"name": "python", "version": "3.12"},
        "colab": {"provenance": [], "toc_visible": True},
    })
    return cuaderno


# ---------------------------------------------------------------------------
# Piezas comunes a los cinco cuadernos
# ---------------------------------------------------------------------------

ENTORNO = '''
#@title ⚙️ 1.1 · Entorno — ejecuta esta celda primero
# ---------------------------------------------------------------------------
# No hay nada que editar aquí: la celda prepara el material del curso en tu
# Drive y deja todo listo para trabajar. En Google Colab te va a pedir permiso
# para acceder a tu Drive (es el único permiso que pide esta celda).
# ---------------------------------------------------------------------------
import base64
import io
import os
import sys
import tempfile
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

CUADERNO = "@CUADERNO@"
CARPETA_MATERIAL = "CursoMN/material"
ORIGEN = "https://raw.githubusercontent.com/@REPO@/main"


try:
    import google.colab  # noqa: F401
    EN_COLAB = True
except ImportError:
    EN_COLAB = False


def _raiz_local():
    """Sube desde la carpeta del cuaderno hasta encontrar lib/robomat.py."""
    candidatas = []
    nb = globals().get("__vsc_ipynb_file__")
    if nb:
        candidatas.append(os.path.dirname(os.path.abspath(nb)))
    candidatas.append(os.getcwd())
    for base in candidatas:
        carpeta = Path(base)
        for _ in range(7):
            if (carpeta / "lib" / "robomat.py").exists():
                return carpeta
            carpeta = carpeta.parent
    return None


def _carpeta_material():
    """Deja el material del curso en el Drive del alumno y devuelve su ruta.

    Monta el Drive, actualiza los archivos que el cuaderno necesita y no
    pide nada por teclado.

    Returns:
        Path: carpeta con `lib/` y `grader/`.

    Raises:
        RuntimeError: si falta algún archivo del material (por ejemplo, porque
            todavía no se publicó el paquete del motor).
    """
    from google.colab import drive

    drive.mount("/content/drive")
    base = Path("/content/drive/MyDrive") / CARPETA_MATERIAL
    for relativa in ("lib/robomat.py", "lib/graficos.py", "lib/pantalla.py",
                     "grader/" + CUADERNO + ".txt"):
        destino = base / relativa
        destino.parent.mkdir(parents=True, exist_ok=True)
        try:
            with urllib.request.urlopen(f"{ORIGEN}/{relativa}", timeout=60) as respuesta:
                destino.write_bytes(respuesta.read())
        except urllib.error.HTTPError as exc:
            raise RuntimeError(
                f"Falta {relativa} del material del curso (HTTP {exc.code}). "
                "Avisa al profesor."
            ) from exc
    return base


if EN_COLAB:
    RAIZ = _carpeta_material()
else:
    RAIZ = _raiz_local()

if RAIZ is None:
    raise RuntimeError("No encuentro el material del curso: abre el cuaderno desde la carpeta notebooks/.")


def _prepara_motor(raiz, cuaderno):
    """Deja el motor importable y dice en qué modo quedó.

    Con la rama test se usa el código legible (F12 y pdb funcionan). Sin él, se
    descomprime el paquete de `grader/`, que es lo que recibe el alumno.
    """
    if (raiz / "privado").is_dir():
        sys.path.insert(0, str(raiz))
        return "local"
    carpeta = Path(tempfile.mkdtemp(prefix="u5motor_"))
    archivo = raiz / "grader" / (cuaderno + ".txt")
    with zipfile.ZipFile(io.BytesIO(base64.b64decode(archivo.read_bytes()))) as paquete:
        paquete.extractall(carpeta)
    sys.path.insert(0, str(carpeta))
    return "blob"


MODO = _prepara_motor(RAIZ, CUADERNO)
sys.path.insert(0, str(RAIZ / "lib"))

from privado.api import *          # noqa: F403,E402
from graficos import laboratorio   # noqa: E402

# El cuaderno le dice al motor cuál es su cuaderno. En el paquete de Colab ya
# viene fijo; en local hay que declararlo.
import privado.ajustes as _ajustes  # noqa: E402

_ajustes.CUADERNO = CUADERNO
try:
    _ajustes.TAREA_ID = _ajustes.leer_config().get("cuadernos", {}).get(CUADERNO, "")
except FileNotFoundError:
    _ajustes.TAREA_ID = ""

exec((RAIZ / "lib" / "robomat.py").read_text(encoding="utf-8"))   # noqa: S102

print(f"✅ Cuaderno {CUADERNO} listo. Continúa con la celda 1.2.")
'''

CUENTA = '''
#@title 🪪 1.2 · Cuenta — tus datos
# Tu cuenta fija el número de control y, con él, todos los datos de la unidad:
# el ejercicio a mano, el caso y la versión de cada pregunta.
# Usa tu correo INSTITUCIONAL (el que trae tu número de control): con otra
# cuenta no se puede registrar la calificación.
# En Google Colab se te va a pedir autorizar tu cuenta de Google: es un permiso
# aparte del que pediste para el Drive. En local no se pide nada.
MI_CUENTA = identificacion()
'''

CIERRE = '''
#@title 🧮 6.1 · Calificar
NOTA, TOPE = calificar()
'''

CIERRE_ENVIO = '''
#@title 📤 6.2 · Enviar
ENVIO = enviar()
'''

CIERRE_CONSULTA = '''
#@title 🔎 6.3 · Consultar la calificación guardada
GUARDADO = consultar_calificacion()
'''


def _entorno(cuaderno: str) -> str:
    """Arma la celda 1.1 para un cuaderno concreto."""
    return (ENTORNO.replace("@CUADERNO@", cuaderno)
                   .replace("@REPO@", REPO))


def _preguntas_del_cierre():
    """Las tres celdas de cierre, idénticas en todos los cuadernos."""
    return [_py(CIERRE), _py(CIERRE_ENVIO), _py(CIERRE_CONSULTA)]


# ---------------------------------------------------------------------------
# Cuaderno 01 · Derivación numérica
# ---------------------------------------------------------------------------

TITULO_01 = """
# 📉 Cuaderno 01 · Derivación numérica y diferenciación en tiempo real

Un encoder, una cámara, un termopar: todos entregan **muestras**, no funciones
matemáticas derivables analíticamente. En este cuaderno vas a estimar
$\\frac{\\mathrm{d}y}{\\mathrm{d}t}$ a partir de datos y a decidir **qué
diferencia usar** según el ruido, el lazo de control y dónde está la muestra.

> Las preguntas valen 20 puntos cada una y el caso vale 40. Las actividades a
> mano no restan: son evidencia de que seguiste el procedimiento.
"""

INTRO_01 = """
## 2.1 · Qué es derivar numéricamente y por qué duele

La derivada es un límite; con datos nunca llegamos al límite, solo a un
cociente de diferencias. La pregunta del tema no es "cuál es la fórmula" sino
**de qué lado del punto tomo la muestra** y **cuánto separo una muestra de otra**.

Las tres respuestas clásicas son las de las figuras 23.1 a 23.3 del libro:
hacia adelante, hacia atrás y centrada. Cambian dos cosas: el **orden del
error** y la **causalidad** (si para calcular la derivada de hoy necesito una
muestra de mañana, no puedo usarla en un lazo de control).

### Figura 23.4 · el caso que sí existe en la práctica

![Figura 23.4](@FIGURAS@fig23_4_temperatura.png)

Un termómetro se usa para medir la temperatura del suelo a 0, 1.25 y 3.75 cm de
profundidad y obtiene 13.5, 12 y 10 °C. Para estimar
$\\frac{\\mathrm{d}T}{\\mathrm{d}z}$ hay que dividir diferencias de temperatura
entre diferencias de profundidad **que no son iguales**. Ese es el caso normal:
los instrumentos no muestrean parejo.

*Qué muestra*: tres pares (profundidad, temperatura) sobre un eje vertical que
crece hacia abajo.

*Qué concluye*: la temperatura baja al profundizar, y con tres puntos desiguales
la diferencia centrada se generaliza dividiendo entre el intervalo total.

*Qué limitación tiene*: con tres puntos no hay forma de estimar el error sin
suponer algo sobre la curvatura.
"""

RUIDO_01 = """
### Figura 23.5 · por qué el ruido es el enemigo

Las dos imágenes siguientes son las dos mitades de la figura 23.5 del libro. En
la primera, los datos son limpios y la derivada sale suave; en la segunda, a los
mismos datos se les cambió un valor **muy poco** y la derivada se volvió un
zigzag.

![Figura 23.5, paneles a y c](@FIGURAS@fig23_5_ruido_1.png)

![Figura 23.5, paneles b y d](@FIGURAS@fig23_5_ruido_2.png)

*Qué muestra*: arriba los datos, abajo su derivada, en los dos casos.

*Qué concluye*: un error pequeño en $y$ se convierte en un error grande en
$\\frac{\\mathrm{d}y}{\\mathrm{d}x}$.

*Qué limitación tiene*: el método de diferencias no distingue entre una
variación real y un error de medición; por eso antes de derivar hay que decidir
si se filtra.

| Si necesitas… | Usa | Porque |
|---|---|---|
| Derivar dentro de un controlador | diferencia hacia atrás | Es la única que solo usa el pasado |
| Derivar con la mejor precisión y sin prisa | diferencia centrada | Su error es $O(h^2)$ y cuesta lo mismo |
| Derivar una señal ruidosa | filtrar y después centrada | El ruido se amplifica como $1/h$ |

Todo el catálogo (con los nombres exactos en Python y en MATLAB, y las figuras
del libro) está en la [guía de derivación numérica](@DOCS@guias/catalogo_01_derivacion.md).
"""

TEORIA_01 = """
## 3.1 · Diferencias finitas: las tres fórmulas y su error

Con una malla de paso $h$, el libro escribe las tres primeras derivadas así:

$$
f'(x_i) \\approx \\frac{f(x_{i+1}) - f(x_i)}{h}
$$

*Adelante, con error $O(h)$.*

$$
f'(x_i) \\approx \\frac{f(x_i) - f(x_{i-1})}{h}
$$

*Atrás, con error $O(h)$.*

$$
f'(x_i) \\approx \\frac{f(x_{i+1}) - f(x_{i-1})}{2h}
$$

*Centrada, con error $O(h^2)$.*

La centrada gana un orden **gratis**: usa los mismos dos valores, solo que uno a
cada lado. El precio es que hay que esperar la muestra siguiente, y que en el
primer y el último punto de la señal no se puede aplicar.

### La diferencia hacia atrás, que es la que corre en un microcontrolador

Es la única **causal**: para estimar la derivada en la muestra $i$ usa $i$ e
$i-1$, es decir, solo lo que ya ocurrió. Cuesta una resta y una división, y por
eso es la que aparece en un lazo de control a alta velocidad.

Su forma con espaciado desigual —que es la que necesitas cuando el
microcontrolador no muestrea parejo— es la misma división entre el intervalo
real:

$$
f'(x_i) \\approx \\frac{y_i - y_{i-1}}{t_i - t_{i-1}}
$$

**Lo que se te pide**: escribir dos funciones, la de atrás y la centrada. Reciben
la tabla completa y el índice, y devuelven un número.
"""

CONTRATO_01 = """
### 3.3 · Programa tus dos diferencias

Completa las funciones de la celda siguiente **sin cambiar sus nombres ni sus
parámetros**. Después ejecútalas con `practica(...)`, que las compara con la
referencia en tres casos cada una: el ejemplo 23.1 del libro, un caso con
espaciado desigual y tu propio caso sembrado con tu número de control.

- **Entra**: `t` (tiempos), `y` (valores) e `i` (índice de la muestra).
- **Sale**: un `float`, la derivada estimada.
- **Casos raros**: si `i` no tiene la muestra que hace falta, la función debe
  avisar con `ValueError` en vez de devolver un número inventado.

<details><summary>Pista 1 · dónde están en el libro</summary>

Son las fórmulas de las figuras 23.2 y 23.3: "diferencias divididas hacia atrás"
y "centradas".

</details>

<details><summary>Pista 2 · qué forma tienen las respuestas</summary>

Las dos son dos restas y una división. En la de atrás restas los valores de
`i` e `i-1`; en la centrada, los de `i+1` e `i-1`. El denominador no es `h`:
es la diferencia de tiempos, que funciona igual con espaciado uniforme o no.

</details>

<details><summary>Pista 3 · qué propiedad del problema mirar</summary>

Fíjate en el signo: si la señal sube, la derivada debe salir positiva. Y fíjate
en el rango de `i` que cada una puede aceptar.

</details>
"""

OBSERVA_01 = """
### 3.4 · Qué observar en el laboratorio

El laboratorio dibuja tres cosas. Míralas en este orden:

1. **La secante.** Es la derivada: la pendiente de la recta que une dos
   muestras. Si la señal es curva, la secante de un lado se queda corta o se
   pasa; la centrada promedia dos errores de signo contrario.
2. **La estimación contra la exacta.** Con la malla gruesa del ejemplo (h = 0.1)
   la diferencia hacia atrás se separa de la curva exacta sobre todo donde la
   curvatura es grande. La centrada casi se pega.
3. **El error al refinar.** Es la gráfica que decide el tema. En escala
   logarítmica, una recta de pendiente 1 significa error $O(h)$ y una de
   pendiente 2 significa $O(h^2)$. Al duplicar los intervalos, la primera baja a
   la mitad y la segunda a la cuarta parte.

> **Ojo con `np.gradient`.** Hace lo mismo que la centrada, pero además resuelve
> los extremos con diferencias de un solo lado. Por eso en el laboratorio los
> dos arreglos coinciden en el interior y solo difieren en los bordes.
"""

CATALOGO_01 = """
## 4.1 · Lo que no se programa, pero sí se elige

Ya tienes la diferencia hacia atrás. Los demás casos del capítulo 23 no se
escriben a mano: se configuran. Lo que hay que saber es **cuál pedir**.

- **Segunda derivada.** Se obtiene derivando dos veces, y ahí el ruido se vuelve
  el problema principal: si al derivar una vez el error crece como $1/h$, al
  derivar dos veces crece como $1/h^2$. Nunca se deriva dos veces una señal
  ruidosa sin filtrar.
- **Espaciado desigual.** La diferencia centrada se generaliza dividiendo entre
  el intervalo total entre las dos muestras que rodean al punto. Es la ecuación
  (23.9) del libro aplicada al caso lineal.
- **Extrapolación de Richardson.** Combina dos estimaciones con pasos distintos
  para cancelar el término de error dominante (ecuación 23.8). Gana orden, pero
  amplifica el ruido: solo con datos limpios.
- **Filtrado.** Una media móvil de $N$ muestras baja el ruido y también suaviza
  la señal real. Existe un $N$ que equilibra las dos cosas, y no es el mismo
  para todas las señales.

## 4.2 · Cómo se llaman en Python y en MATLAB

| Necesitas | Python | MATLAB |
|---|---|---|
| Diferencias simples | `np.diff(y)` | `diff(y)` |
| Derivada centrada, con ejes | `np.gradient(y, t)` | `gradient(y, t)` |
| Media móvil | `np.convolve(y, np.ones(N)/N, "same")` | `filter(ones(1,N)/N, 1, y)` |
| Suavizado que respeta la forma | `scipy.signal.savgol_filter` | `sgolayfilt` |
| Segunda derivada | `np.gradient(np.gradient(y, t), t)` | `gradient(gradient(y, t), t)` |

**Cuándo sí y cuándo no.** `np.gradient` es la opción por defecto cuando ya
tienes toda la señal en memoria: resuelve los bordes y acepta tiempos
irregulares. `np.diff` **no** divide entre `dt` ni resuelve bordes: sirve para
ver la diferencia bruta, no para reportar una velocidad. La media móvil es
barata y predecible, pero retrasa la señal media ventana; `savgol_filter`
conserva mejor los picos y cuesta más.
"""

CONFIGURA_01 = '''
#@title 🔧 4.3 · Configúralo tú (no lo programes)
# Cambia VENTANA y el RUÍDO del sensor y vuelve a ejecutar. El laboratorio
# dibuja la señal, su derivada y el error según el ancho de la ventana.
VENTANA = 7          # muestras que promedia la media móvil
RUIDO = 0.01         # desviación estándar del sensor, en unidades de la señal

FILTRO = laboratorio("filtrado", {"ventana": VENTANA, "ruido": RUIDO})
'''

OBSERVA_FILTRO_01 = """
### 4.4 · Qué observar en el laboratorio del filtro

Los tres paneles cuentan la misma historia en tres pasos:

1. **La señal.** La línea gris es lo que entrega el sensor: la curva real más
   ruido. La azul es la misma señal después de promediar `VENTANA` muestras. A
   simple vista se parecen; la diferencia está en la derivada.
2. **La derivada.** Al derivar la señal sin filtrar (gris), el ruido se
   multiplica y tapa la curva real. La derivada de la señal filtrada (azul) sí
   sigue a la exacta (negro a rayas). Ese es el motivo de filtrar antes de
   derivar.
3. **El ancho de la ventana.** El error no baja siempre: con ventanas pequeñas
   manda el ruido y con ventanas grandes el filtro se come la señal y la
   derivada se aplana. Hay un mínimo, y está marcado. Si eliges a ojo, casi
   siempre eliges de más: promediar 30 muestras se ve muy limpio y es un error
   grande.

Cambia `VENTANA` y vuelve a ejecutar la celda: la línea azul del panel 3 se
mueve. Con `VENTANA = 1` no hay filtro y el resultado es el de la señal cruda.
"""

CASO_01 = """
## 5.1 · Caso de ingeniería: aceleración de un brazo robótico

Un brazo gira con un movimiento suave, pero el encoder que mide el ángulo
entrega ruido. Con esas muestras hay que reportar **la velocidad angular
máxima**, y para eso hay que decidir tres cosas: cada cuánto se muestrea, si se
filtra, y qué diferencia se usa.

Ejecuta la celda siguiente: te va a dar **tus** datos (amplitud, frecuencia,
nivel de ruido y el arreglo de muestras) y la lista de métodos admitidos con lo
que vale cada uno. Elige tú.

<details><summary>Pista 1 · por dónde empezar</summary>

Con ruido, derivar directo es lo peor que puedes hacer: la figura 23.5 lo
muestra con datos de juguete, y tus datos son iguales. Antes de derivar, suaviza.

</details>

<details><summary>Pista 2 · qué forma tiene la respuesta</summary>

Un solo número, en rad/s, dentro de un diccionario con la clave
`"velocidad_max"`. Los extremos de la señal no se usan: la centrada no se puede
aplicar ahí.

</details>

<details><summary>Pista 3 · qué propiedad mirar</summary>

`np.convolve(..., mode="same")` mantiene el mismo tamaño que la señal, así que
el índice de la muestra i sigue significando lo mismo antes y después de
filtrar. La velocidad máxima es el máximo del **valor absoluto**: el brazo gira
en los dos sentidos.

</details>
"""

ESQUELETO_01 = """
### 5.1.1 · Tu solución

Completa los tres huecos. Nada de esto es de otra materia: la media móvil, el
máximo y el valor absoluto ya están resueltos; lo que falta es **tu** decisión.
"""

CODIGO_CASO_01 = '''
#@title 🛠️ 5.1.1 · Solución del caso
import numpy as np

VENTANA = 7                      # muestras de la media móvil
DATOS = CASO["datos"]
t = DATOS["t"]
theta = DATOS["theta"]

# Paso 1: quita el ruido sin cambiar el tamaño de la señal.
suave = ____

# Paso 2: estima la velocidad angular con tu función del numeral 3.3.
#         Recorre las muestras interiores (la centrada no se puede en los bordes).
velocidad = [____ for i in range(1, len(t) - 1)]

# Paso 3: el brazo gira en los dos sentidos, así que interesa el valor absoluto.
velocidad_max = ____

print(f"Velocidad angular máxima: {velocidad_max:.4f} rad/s")
'''

REVISA_01 = '''
#@title ✅ 5.1.2 · Revisar el caso
# Declara el método que usaste y entrega tu número.
VEREDICTO = caso_revisar(metodo="derivada_centrada", resultados={"velocidad_max": velocidad_max})
'''

CIERRE_MD_01 = """
## 6 · Cierre

`calificar()` suma tus tres preguntas y el caso, y normaliza a 100. El resultado
queda en `NOTA` y `TOPE`, por si quieres consultarlo después.

`enviar()` manda el resultado al backend del curso y `consultar_calificacion()`
te dice lo que quedó guardado. Sin conexión, `enviar()` avisa y no falla.

Si te quedó duda de algún método que no programaste, la
[guía de métodos](@DOCS@guias/README.md) tiene la tabla de decisión rápida y los
nombres en Python y en MATLAB.
"""


def cuaderno_01():
    """Arma el cuaderno U5_01 completo."""
    cuaderno = _nuevo("Derivación numérica")
    celdas = [
        _md(_rellena(TITULO_01)),
        _py(_entorno("u5_01_derivacion")),
        _py(CUENTA),
        _md(_rellena(INTRO_01)),
        _md(_rellena(RUIDO_01)),
        _py("""
#@title 🧪 2.2 · Pregunta 1
pregunta(1)
"""),
        _md(TEORIA_01),
        _py("""
#@title ✍️ 3.2 · Tu ejercicio a mano
MANO = mano_enunciado("derivada_atras")
"""),
        _py("""
#@title ✍️ 3.2 · Comprueba tu resultado
# Escribe aquí el número que calculaste (con 4 decimales).
ACIERTO = mano_comprueba("derivada_atras", 0.0)
"""),
        _md(CONTRATO_01),
        _py('''
#@title 💻 3.3 · Programa las dos funciones
def derivada_atras(t, y, i):
    """Derivada en la muestra i por diferencia hacia atrás.

    Args:
        t: tiempos de las muestras, crecientes.
        y: valores muestreados, misma longitud que t.
        i: índice de la muestra donde se estima la derivada (1 o mayor).

    Returns:
        float: la derivada estimada.

    Raises:
        ValueError: si i no tiene muestra anterior.
    """
    raise NotImplementedError("Escribe aquí tu diferencia hacia atrás")


def derivada_centrada(t, y, i):
    """Derivada en la muestra i por diferencia centrada.

    Args:
        t: tiempos de las muestras, crecientes.
        y: valores muestreados, misma longitud que t.
        i: índice de la muestra donde se estima la derivada.

    Returns:
        float: la derivada estimada.

    Raises:
        ValueError: si i no tiene una muestra a cada lado.
    """
    raise NotImplementedError("Escribe aquí tu diferencia centrada")
'''),
        _py("""
#@title ▶️ 3.3 · Compáralas con la referencia
APROBADA_ATRAS = practica(derivada_atras)
"""),
        _py("""
#@title ▶️ 3.3 · La centrada, contra la referencia
APROBADA_CENTRADA = practica(derivada_centrada)
"""),
        _py("""
#@title 📊 3.4 · Laboratorio
laboratorio("derivada_atras")
"""),
        _md(OBSERVA_01),
        _py("""
#@title 🧪 3.5 · Pregunta 2
pregunta(2)
"""),
        _md(CATALOGO_01),
        _py(CONFIGURA_01),
        _md(OBSERVA_FILTRO_01),
        _md(CASO_01),
        _py("""
#@title 🏭 5.1 · Tus datos y los métodos admitidos
CASO = caso()
"""),
        _md(ESQUELETO_01),
        _py(CODIGO_CASO_01),
        _py(REVISA_01),
        _py("""
#@title 🧪 5.1.3 · Pregunta 3
pregunta(3)
"""),
        _md(_rellena(CIERRE_MD_01)),
    ]
    celdas.extend(_preguntas_del_cierre())
    cuaderno["cells"] = celdas
    marcar(cuaderno)
    return cuaderno


# ---------------------------------------------------------------------------
# Cuaderno 02 · Integración numérica
# ---------------------------------------------------------------------------

TITULO_02 = """
# 📈 Cuaderno 02 · Integración numérica e integradores en tiempo real

Un sensor de corriente, un caudalímetro, un encoder: todos entregan muestras de
una **tasa**. Integrarlas da el total que sí interesa: carga consumida, agua
servida, distancia recorrida. En este cuaderno vas a integrar datos y a decidir
**qué regla usar** según el paso, el ruido y si estás dentro de un lazo.

> Las preguntas valen 20 puntos cada una y el caso vale 40. Las actividades a
> mano no restan: son evidencia de que seguiste el procedimiento.
"""

INTRO_02 = """
## 2.1 · De sumar rectángulos a Newton–Cotes

Integrar con datos es sumar áreas. La diferencia entre un método y otro está en
**cómo se rellena el hueco entre dos muestras**: con un rectángulo, con un
trapecio o con una parábola. Todo el capítulo 21 del libro es esa idea, y cada
relleno distinto compra un orden de error.

### Figura 21.4 · el trapecio

![Figura 21.4](@FIGURAS@fig21_4_trapecio.png)

La curva se cambia por la recta que une sus dos extremos: el área sombreada es
el trapecio que se usa como estimación. La franja entre la recta y la curva es
exactamente el error que se comete.

*Qué muestra*: la función, sus dos extremos y el trapecio que los une.

*Qué concluye*: si la curva es cóncava, el trapecio queda por encima y
sobreestima; si es convexa, subestima. El error depende de la curvatura, no del
valor.

*Qué limitación tiene*: con un solo trapecio el error es enorme; su gracia
aparece al repetirlo en muchos intervalos.

### Las tres formas de tomar la altura

Antes del trapecio está la regla del rectángulo, que es la que de verdad se
programa en un microcontrolador. Su altura puede ser el valor de la izquierda,
el de la derecha o el del centro del intervalo. Las tres son de primer orden,
pero no cometen el mismo error: una se queda corta, otra se pasa y la tercera
reparte el error a partes iguales.
"""

TEORIA_02 = """
## 3.1 · Las reglas del rectángulo

Con muestras $(t_0, y_0), (t_1, y_1), \\dots$ y anchos $h_k = t_{k+1} - t_k$:

$$
I_{\\text{izq}} = \\sum_{k} y_k\\, h_k
$$

$$
I_{\\text{der}} = \\sum_{k} y_{k+1}\\, h_k
$$

$$
I_{\\text{med}} = \\sum_{k} \\frac{y_k + y_{k+1}}{2}\\, h_k
$$

Las tres son de primer orden, pero se equivocan hacia lados distintos:

- **izquierda** subestima si la señal crece y sobreestima si decrece;
- **derecha** hace lo contrario: es la **causal**, porque en el instante $k+1$
  solo se conoce $y_{k+1}$, y por eso es la que corre en un lazo;
- **punto medio** promedia los extremos. Con la función a mano se evalúa el
  centro del intervalo y se gana un orden; con muestras no hay centro que
  evaluar, así que promediar es lo único posible.

En un microcontrolador se escribe como un acumulador, una línea por muestra:

```python
carga += corriente[k] * dt      # regla de la izquierda, dentro del lazo
```

o lo que es lo mismo:

```python
carga = carga + corriente[k] * dt      # regla de la izquierda, dentro del lazo
```

notando que la carga se acumula en cada iteración.

### Por qué el trapecio es distinto

El trapecio es exactamente el promedio de las reglas de izquierda y derecha:

$$
I_{\\text{trap}} = \\sum_k \\frac{y_k + y_{k+1}}{2}\\, h_k
$$

Con datos muestreados coincide con la regla del punto medio, y esa coincidencia
es la que te va a aparecer en el laboratorio. Con la función disponible, en
cambio, el punto medio evalúa $f$ en el centro y es mejor.
"""

CONTRATO_02 = """
### 3.3 · Programa las tres reglas

Completa las tres funciones de la celda siguiente **sin cambiar sus nombres ni
sus parámetros**. Después ejecútalas con `practica(...)`: cada una se compara
con la referencia en dos casos del ejemplo 21.1 del libro y en tu caso sembrado
con tu número de control.

- **Entra**: `t` (instantes) e `y` (muestras), del mismo tamaño.
- **Sale**: un `float` con la integral.
- **Ojo**: los intervalos **no** son iguales. No uses un `h` único: usa el ancho
  de cada intervalo.

<details><summary>Pista 1 · dónde están en el libro</summary>

No tienen número de ecuación: son las reglas que se usan en un lazo de tiempo
real. El trapecio del libro es la ecuación (21.9) y es, literalmente, el
promedio de las dos primeras.

</details>

<details><summary>Pista 2 · qué forma tienen las respuestas</summary>

Un acumulador que recorre los intervalos. En cada uno, multiplica una altura por
su ancho: `y[k]` para la izquierda, `y[k+1]` para la derecha y el promedio de
los dos para el punto medio.

</details>

<details><summary>Pista 3 · qué propiedad del problema mirar</summary>

Si la señal es constante, las tres deben dar exactamente lo mismo: el valor por
el tiempo total. Si alguna falla ese caso, el error está en los índices.

</details>
"""

OBSERVA_02 = """
### 3.4 · Qué observar en el laboratorio

Los tres paneles responden tres preguntas distintas:

1. **¿Dónde toma la altura cada regla?** Los rectángulos azules usan el valor de
   la izquierda; la línea roja marca la altura que usaría la derecha. Con pocos
   intervalos, el hueco entre la recta y la curva es el error.
2. **¿Cómo se acumula el error?** La integral acumulada de la derecha se separa
   de la exacta y ya no vuelve: el sesgo se suma en cada intervalo. La del punto
   medio se mantiene pegada.
3. **¿Cuánto mejora al refinar?** En escala logarítmica, la pendiente del error
   es 1 para las tres: todas son de primer orden. Que la pendiente sea la misma
   no significa que cometan el mismo error, sino que **mejoran al mismo ritmo**.

> **Lo importante del panel 2.** La regla de la derecha no es "un poco peor":
> su error tiene el mismo signo en todos los intervalos y se acumula. En una
> batería eso es carga que se pierde de la cuenta, no ruido.
"""

RUIDO_02 = """
### 3.5 · Integrar también filtra el ruido

En el cuaderno anterior viste que **derivar amplifica** el ruido: una
fluctuación mínima en la señal se convierte en un zigzag enorme en la derivada.
Con la integral pasa lo contrario. No es casualidad, es la operación misma:

- **derivar** resta dos muestras vecinas y divide entre un paso pequeño. La
  resta deja el ruido completo y la división lo multiplica por el inverso del
  paso.
- **integrar** suma muchos valores. Las fluctuaciones de un signo se compensan
  con las del otro, así que el ruido crece apenas como la raíz del número de
  muestras, mientras la señal crece con el número de muestras: el error
  **relativo** baja.

La celda siguiente lo mide con la misma señal ruidosa de los dos casos.

<details><summary>Qué mirar en los tres paneles</summary>

1. La señal medida es la real más ruido: a simple vista, casi la misma curva.
2. **Derivar** destruye la información: la derivada de la señal medida es un
   zigzag que tapa la derivada exacta.
3. **Integrar** la conserva: la integral de la señal medida se pega a la exacta,
   y al final del intervalo se aparta apenas unas milésimas.

Esa es la razón por la que en la pregunta anterior integrar no amplifica el
ruido, y también la razón por la que en un lazo de control se prefiere integrar
antes que derivar cuando el sensor es ruidoso.

</details>
"""

CATALOGO_02 = """
## 4.1 · Lo que no se programa, pero sí se elige

Ya tienes las tres reglas. Los métodos de Newton–Cotes del capítulo 21 no se
escriben a mano en este curso: se configuran. Lo que hay que saber es cuál pedir.

- **Trapecio múltiple** (ecuación 21.9). Repite el trapecio en cada intervalo:
  error de segundo orden y funciona con paso irregular, porque cada intervalo
  usa su propio ancho (ecuación 21.22). Es la opción por defecto con datos.
- **Simpson 1/3** (ecuación 21.14). Cambia cada dos intervalos por una parábola:
  sube a cuarto orden **sin evaluar nada nuevo**, pero exige número par de
  intervalos y separación uniforme.
- **Simpson 3/8** (ecuación 21.20). Usa tres intervalos por parábola cúbica. Su
  razón de existir es cubrir un tramo final cuando el número de intervalos no es
  múltiplo de dos.
- **Cuadratura adaptativa.** Cuando tienes la **función** y no las muestras, el
  integrador elige los puntos y controla el error. Es otro problema: aquí no hay
  muestras que respetar.

### Figura 21.12 · combinar 1/3 con 3/8

![Figura 21.12](@FIGURAS@fig21_12_simpson_combinado.png)

La curva es unimodal y asimétrica. El tramo de la izquierda se integra con
Simpson 1/3 y el de la derecha con Simpson 3/8.

*Qué muestra*: dos reglas distintas cubriendo tramos contiguos del mismo
intervalo.

*Qué concluye*: cuando el número de intervalos no es par, no hay que tirar un
segmento ni bajar a trapecio: se cubre el final con la regla de tres octavos y
todo el intervalo queda con el mismo orden de error.

*Qué limitación tiene*: hay que llevar la cuenta de dónde empieza cada regla, y
por eso en la práctica se prefiere ajustar la malla para que sea par.

## 4.2 · Cómo se llaman en Python y en MATLAB

| Necesitas | Python | MATLAB |
|---|---|---|
| Trapecio | `np.trapezoid(y, t)` | `trapz(t, y)` |
| Trapecio acumulado | `scipy.integrate.cumulative_trapezoid` | `cumtrapz` |
| Simpson | `scipy.integrate.simpson(y, x=t)` | se compone con `trapz` o `integral` |
| Cuadratura adaptativa | `scipy.integrate.quad(f, a, b)` | `integral(@f, a, b)` |

**Cuándo sí y cuándo no.** `np.trapezoid` acepta `t` irregular y nunca falla:
es la apuesta segura con datos. `simpson` exige paso uniforme; si le pasas un
`t` irregular interpola por dentro y te devuelve un número que **parece** bueno.
`quad` necesita la función, así que no sirve para registros de un sensor.
`cumulative_trapezoid` es el que quieres cuando te interesa el valor en cada
instante y no solo el total.
"""

CONFIGURA_02 = '''
#@title 🔧 4.4 · Configúralo tú (no lo programes)
# Cambia N y vuelve a ejecutar. El laboratorio compara trapecio y Simpson sobre
# la misma función y muestra cómo cae el error de cada uno al refinar.
N = 8                # intervalos (Simpson necesita un número par)
COMPARACION = laboratorio("trapecio_simpson", {"n": N})
'''

EJEMPLOS_MD_02 = """
### 4.3 · Cada opción, con su documentación

Cada fila de la tabla de arriba tiene su página oficial. Ábrela cuando quieras
saber todos los parámetros: casi todas aceptan más de los que usa el cuaderno.

| Opción | Documentación | Qué recibe |
|---|---|---|
| `np.trapezoid(y, x)` | [NumPy: trapezoid](https://numpy.org/doc/stable/reference/generated/numpy.trapezoid.html) | muestras y sus instantes |
| `integrate.cumulative_trapezoid(y, x)` | [SciPy: cumulative_trapezoid](https://docs.scipy.org/doc/scipy/reference/generated/scipy.integrate.cumulative_trapezoid.html) | lo mismo, y devuelve un valor por muestra |
| `integrate.simpson(y, x=x)` | [SciPy: simpson](https://docs.scipy.org/doc/scipy/reference/generated/scipy.integrate.simpson.html) | muestras, con paso uniforme |
| `integrate.quad(f, a, b)` | [SciPy: quad](https://docs.scipy.org/doc/scipy/reference/generated/scipy.integrate.quad.html) | la **función**, no las muestras |
| `trapz(t, y)` | [MATLAB: trapz](https://www.mathworks.com/help/matlab/ref/trapz.html) | el equivalente en MATLAB |
| `cumtrapz(t, y)` | [MATLAB: cumtrapz](https://www.mathworks.com/help/matlab/ref/cumtrapz.html) | el acumulado |
| `integral(@f, a, b)` | [MATLAB: integral](https://www.mathworks.com/help/matlab/ref/integral.html) | la función |

La celda siguiente las usa todas con la **misma** función y las **mismas**
muestras, para que se vea qué devuelve cada una. Los valores son fijos: sirven
para comprobar que entendiste la llamada, no para tu caso.
"""

EJEMPLOS_02 = '''
#@title 🧰 4.3 · Las cuatro opciones, con la misma función
import numpy as np
from scipy import integrate

# Función de prueba y sus nueve muestras en [0, 2]
f = lambda x: 2 + 1.5 * x - 0.4 * x**2 + np.exp(-x)
x = np.linspace(0.0, 2.0, 9)    # 9 muestras equiespaciadas en [0, 2]
y = f(x)

# El valor exacto, para comparar (la primitiva, calculada a mano)
primitiva = lambda t: 2 * t + 0.75 * t**2 - 0.4 * t**3 / 3 - np.exp(-t)
exacta = primitiva(2.0) - primitiva(0.0)
print(f"exacta                {exacta:.6f}")

# 1) Trapecio: muestras y sus instantes. Acepta instantes irregulares.
print(f"np.trapezoid          {np.trapezoid(y, x):.6f}")

# 2) Trapecio acumulado: devuelve la integral en cada instante, no solo el total.
acumulada = integrate.cumulative_trapezoid(y, x, initial=0)
print(f"cumulative_trapezoid  {acumulada[-1]:.6f}   ({acumulada.size} valores)")

# 3) Simpson: pide un número par de intervalos y separación uniforme.
print(f"integrate.simpson     {integrate.simpson(y, x=x):.6f}")

# 4) Cuadratura adaptativa: necesita la función, porque elige sus propios puntos.
valor, error = integrate.quad(f, 0.0, 2.0)
print(f"integrate.quad        {valor:.6f}   (error estimado {error:.1e})")

# Compara: el trapecio se queda corto, Simpson acierta casi exacto y quad
# elige cuántos puntos evaluar. Por eso quad no sirve para datos de un sensor.
'''

OBSERVA_SIMPSON_02 = """
### 4.5 · Qué observar en el laboratorio de trapecio y Simpson

1. **El panel 1** une los nodos con rectas: eso es el trapecio. Con ocho
   intervalos la diferencia con la curva todavía se nota.
2. **El panel 2** une los nodos de tres en tres con parábolas: eso es Simpson.
   Con los **mismos** nodos, el área se pega mucho mejor a la curva.
3. **El panel 3** es la prueba del orden. El trapecio baja con pendiente 2 y
   Simpson con pendiente 4: al duplicar los intervalos, el primero divide su
   error entre 4 y el segundo entre 16.

Esa es la razón por la que Simpson, cuando el paso es uniforme, es la mejor
compra: cuesta lo mismo que el trapecio y gana dos órdenes. El precio es la
condición: **número par de intervalos e igual separación entre nodos**.
"""

CASO_02 = """
## 5.1 · Caso de ingeniería: estado de carga de una batería

Un paquete de baterías alimenta un robot. El bus CAN informa la corriente cada
cierto tiempo, **sin periodicidad**: hay ráfagas de datos rápidos y huecos
largos. Con esa corriente hay que estimar cuánta carga se consumió y en qué
estado de carga quedó la batería.

Ejecuta la celda siguiente: te da **tus** datos (capacidad, estado inicial,
muestras y picos de corriente) y la lista de métodos admitidos con lo que vale
cada uno. Elige tú.

<details><summary>Pista 1 · por dónde empezar</summary>

La carga es la integral de la corriente: cada amperio durante un segundo es un
coulomb. Para pasar a amperios-hora hay que dividir entre 3600.

</details>

<details><summary>Pista 2 · qué forma tiene la respuesta</summary>

Un solo número, el estado de carga final en porcentaje, dentro de un
diccionario con la clave `"soc_final"`.

</details>

<details><summary>Pista 3 · qué propiedad del problema mirar</summary>

Mira la separación entre muestras antes de elegir la regla. Si no es constante,
hay reglas de Newton–Cotes que dejan de ser válidas tal como están escritas.

</details>
"""

ESQUELETO_02 = """
### 5.1.1 · Tu solución

Completa los dos huecos. El ancho de cada intervalo y las muestras ya están
listos; lo que falta es **tu** elección de regla.
"""

CODIGO_CASO_02 = '''
#@title 🛠️ 5.1.1 · Solución del caso
import numpy as np

DATOS = CASO["datos"]
t = DATOS["t"]
corriente = DATOS["corriente"]

ANCHOS = np.diff(t)          # ancho de cada intervalo, en segundos

# Paso 1: carga consumida, en amperios-hora. Un amperio durante un segundo
#         es un coulomb, y 3600 coulombs son un amperio-hora.
carga_Ah = ____

# Paso 2: estado de carga final, en porcentaje.
soc_final = ____

print(f"Carga consumida: {carga_Ah:.4f} Ah")
print(f"Estado de carga final: {soc_final:.4f} %")
'''

REVISA_02 = '''
#@title ✅ 5.1.2 · Revisar el caso
# Declara el método que usaste y entrega tu número.
VEREDICTO = caso_revisar(metodo="trapecio_irregular", resultados={"soc_final": soc_final})
'''

CIERRE_MD_02 = """
## 6 · Cierre

`calificar()` suma tus tres preguntas y el caso, y normaliza a 100. El resultado
queda en `NOTA` y `TOPE`, por si quieres consultarlo después.

`enviar()` manda el resultado al backend del curso y `consultar_calificacion()`
te dice lo que quedó guardado. Sin conexión, `enviar()` avisa y no falla.

Si te quedó duda de algún método que no programaste, la
[guía de integración](@DOCS@guias/catalogo_02_integracion.md) tiene la tabla de
decisión y los nombres en Python y en MATLAB.
"""


def cuaderno_02():
    """Arma el cuaderno U5_02 completo."""
    cuaderno = _nuevo("Integración numérica")
    celdas = [
        _md(_rellena(TITULO_02)),
        _py(_entorno("u5_02_integracion")),
        _py(CUENTA),
        _md(_rellena(INTRO_02)),
        _py("""
#@title 🧪 2.2 · Pregunta 1
pregunta(1)
"""),
        _md(TEORIA_02),
        _py("""
#@title ✍️ 3.2 · Tu ejercicio a mano
MANO = mano_enunciado("integral_derecha")
"""),
        _py("""
#@title ✍️ 3.2 · Comprueba tu resultado
# Escribe aquí el número que calculaste (con 4 decimales).
ACIERTO = mano_comprueba("integral_derecha", 0.0)
"""),
        _md(CONTRATO_02),
        _py('''
#@title 💻 3.3 · Programa las tres reglas
def integral_izquierda(t, y):
    """Integral por la regla del rectángulo con el valor de la izquierda.

    Args:
        t: instantes de las muestras, crecientes.
        y: muestras, misma longitud que t.

    Returns:
        float: la integral aproximada.
    """
    raise NotImplementedError("Escribe aquí tu regla de la izquierda")


def integral_derecha(t, y):
    """Integral por la regla del rectángulo con el valor de la derecha.

    Args:
        t: instantes de las muestras, crecientes.
        y: muestras, misma longitud que t.

    Returns:
        float: la integral aproximada.
    """
    raise NotImplementedError("Escribe aquí tu regla de la derecha")


def integral_punto_medio(t, y):
    """Integral por la regla del punto medio sobre datos muestreados.

    Args:
        t: instantes de las muestras, crecientes.
        y: muestras, misma longitud que t.

    Returns:
        float: la integral aproximada.
    """
    raise NotImplementedError("Escribe aquí tu regla del punto medio")
'''),
        _py("""
#@title ▶️ 3.3 · Compáralas con la referencia
APROBADA_IZQUIERDA = practica(integral_izquierda)
APROBADA_DERECHA = practica(integral_derecha)
APROBADA_MEDIO = practica(integral_punto_medio)
"""),
        _py("""
#@title 📊 3.4 · Laboratorio
laboratorio("rectangulos")
"""),
        _md(OBSERVA_02),
        _md(RUIDO_02),
        _py("""
#@title 📊 3.5 · Laboratorio: derivar contra integrar con la misma señal
RUIDO_LAB = laboratorio("ruido")
"""),
        _py("""
#@title 🧪 3.6 · Pregunta 2
pregunta(2)
"""),
        _md(_rellena(CATALOGO_02)),
        _md(_rellena(EJEMPLOS_MD_02)),
        _py(EJEMPLOS_02),
        _py(CONFIGURA_02),
        _md(OBSERVA_SIMPSON_02),
        _md(CASO_02),
        _py("""
#@title 🏭 5.1 · Tus datos y los métodos admitidos
CASO = caso()
"""),
        _md(ESQUELETO_02),
        _py(CODIGO_CASO_02),
        _py(REVISA_02),
        _py("""
#@title 🧪 5.1.3 · Pregunta 3
pregunta(3)
"""),
        _md(_rellena(CIERRE_MD_02)),
    ]
    celdas.extend(_preguntas_del_cierre())
    cuaderno["cells"] = celdas
    marcar(cuaderno)
    return cuaderno


# ---------------------------------------------------------------------------
# Cuaderno 03 · EDO de un paso
# ---------------------------------------------------------------------------

TITULO_03 = """
# 🧮 Cuaderno 03 · Ecuaciones diferenciales de un paso

Un motor que arranca, una suspensión que absorbe un bache, un tanque que se
llena: todos se describen con una ecuación diferencial y todos se resuelven
**avanzando paso a paso**. En este cuaderno vas a dar un paso de Euler con tus
manos y con código, y a decidir qué integrador usar para el resto.

> Las preguntas valen 20 puntos cada una y el caso vale 40. Las actividades a
> mano no restan: son evidencia de que seguiste el procedimiento.
"""

INTRO_03 = r"""
## 2.1 · Qué es una ecuación diferencial

En cálculo diferencial aprendiste que la derivada es una **razón de cambio**: si
$x(t)$ es la posición en el tiempo, $\frac{\mathrm{d}x}{\mathrm{d}t}$ es la velocidad;
si $P(h)$ es la presión atmosférica según la altura, $\frac{\mathrm{d}P}{\mathrm{d}h}$
indica cómo cambia con la altitud. Una **ecuación diferencial** es una ecuación donde
la incógnita no es un número, sino una **función**, y donde aparece al menos una de sus
derivadas. Es el lenguaje base con el que la física y la ingeniería modelan sistemas
que varían de forma continua respecto a una o más variables.

La diferencia con lo que ya has resuelto es el tipo de incógnita:

| Ecuación | Incógnita | Lo que buscas |
|---|---|---|
| $$3x + 5 = 11$$ | un número | el valor de $x$ |
| $$A\mathbf{x} = \mathbf{b}$$ | un vector de números | los valores de cada incógnita |
| $$m\frac{\mathrm{d}v}{\mathrm{d}t} = mg - c\,v$$ | **una función** | la curva completa $v(t)$ |

Un ejemplo de ingeniería: una masa que cae con fricción del aire. La segunda ley
de Newton dice que la fuerza neta es masa por aceleración, y la aceleración es la
derivada de la velocidad:

$$
m\frac{\mathrm{d}v}{\mathrm{d}t} = mg - c\,v
$$

Eso es una ecuación diferencial: relaciona la función $v(t)$ con su propia
derivada. No se despeja $v$ como se despeja un número; lo que se busca es **la
función** que cumple la igualdad en todo instante.

**El orden** es el de la derivada más alta que aparece. La de arriba es de primer
orden; la de una suspensión, que tiene aceleración, es de segundo orden. Cuando
la incógnita depende de una sola variable se llama **ordinaria** (EDO); si
depende de varias, **parcial**, y eso es otro curso.
"""

SISTEMAS_03 = r"""
### La condición inicial

Una EDO tiene infinitas soluciones, que se distinguen por una constante: la misma
constante de integración del cálculo integral que a veces olvidas poner. Para quedarse con una sola hay que
saber por dónde pasa la curva: el valor de la función en un instante, por ejemplo, $v(0) = 0$ (si un sistema $v(t)$ arranca en $t=0$ en reposo o $v=0$). Ese par, ecuación más condición
inicial, se llama **problema de valor inicial (PVI)**.

### Qué es un sistema de ecuaciones diferenciales

Casi nunca hay una sola cosa cambiando. En la suspensión, la posición y la
velocidad cambian a la vez y **cada una depende de la otra**: la derivada de la
posición es la velocidad, y la derivada de la velocidad depende de la posición y
de la velocidad. Eso es un sistema: varias funciones cuyas derivadas están
acopladas.

$$
\frac{\mathrm{d}x}{\mathrm{d}t} = v
$$

$$
\frac{\mathrm{d}v}{\mathrm{d}t} = \frac{F - c\,v - k\,x}{m}
$$

Esto no es un objeto nuevo para ti: ya trabajaste con sistemas de ecuaciones
lineales, donde varias incógnitas se resolvían juntas. La diferencia es que ahora
las incógnitas son **funciones del tiempo** y el sistema dice cómo cambian. Si se
escribe el estado como un vector $\mathbf{x} = [x, v]$, el sistema se ve como una
ecuación matricial, igual que las del curso de álgebra lineal, solo que con
derivadas:

$$
\frac{\mathrm{d}\mathbf{x}}{\mathrm{d}t} = A\,\mathbf{x} + \mathbf{b}
$$

Y funciona como en cálculo vectorial: se deriva **componente a componente**, y el
estado es un vector que se mueve por el plano.

> **Por qué sirve esto.** Una ecuación de segundo orden, como la de la
> suspensión, siempre se puede escribir como un sistema de dos de primer orden
> metiendo la velocidad como incógnita. Por eso los métodos que vas a ver
> resuelven sistemas: con ellos resuelves también las de orden superior.

### Por qué se resuelve a pasos con métodos numéricos

De la ecuación diferencial no se obtiene una fórmula: se obtiene **una tabla de
valores**. Se parte de la condición inicial y se avanza un poco en el tiempo para
calcular el valor siguiente, y con ese el siguiente, y así. Cada método se
distingue en cómo estima el cambio en ese intervalo. Además, la mayoría de las
ecuaciones de la práctica no tienen solución exacta conocida, así que el método
numérico no es un atajo: es la única salida.

## 2.2 · Avanzar un paso y equivocarse poco

Conocido el valor en $t_i$, el valor en $t_{i+1}$ se estima avanzando con una
pendiente. La diferencia entre métodos está en **qué pendiente se usa**:

- **Euler** usa la pendiente del punto de partida. Es la más barata y la más
  burda: un solo cálculo por paso.
- **Heun** promedia la pendiente del inicio con la del final, que estima con
  Euler. Dos cálculos y un orden más.
- **RK4 (Runge Kutta de cuarto orden)** sondea cuatro pendientes dentro del paso y las combina con pesos.

### Figura 25.9 · Heun, predictor y corrector

![Figura 25.9](@FIGURAS@fig25_9_heun.png)

*Qué muestra*: en el panel a) se predice con Euler hasta el final del intervalo
y se evalúa ahí la pendiente otra vez; en el b) la recta definitiva usa el
promedio de las dos.

*Qué concluye*: con dos evaluaciones se gana un orden, y la corrección siempre
va en la dirección de la curva real.

*Qué limitación tiene*: el promedio sigue siendo una recta; si la solución se
curva mucho dentro del paso, el error se nota.

### Figura 25.15 · las cuatro pendientes de RK4

![Figura 25.15](@FIGURAS@fig25_15_rk4.png)

*Qué muestra*: cuatro pendientes de sondeo, $k_1$ al inicio, $k_2$ y $k_3$ en el
punto medio, $k_4$ al final, y la pendiente efectiva $(k_1+2k_2+2k_3+k_4)/6$.

*Qué concluye*: sondeando el interior del paso se consigue un error de orden
cuatro sin derivar la función.

*Qué limitación tiene*: cuatro evaluaciones por paso, y el costo se nota cuando
cada evaluación es cara.

| Si necesitas… | Usa | Porque |
|---|---|---|
| Correr en un microcontrolador | Euler | Un cálculo por paso y paso fijo |
| Un resultado que se va a reportar | RK4 o el solver | El error de Euler se acumula |
| No sabes si el sistema es difícil | el solver | Elige el paso solo |
"""

TEORIA_03 = """
## 3.1 · Euler y el lazo de control

Euler, ecuación (25.2) del libro:

$$
y_{i+1} = y_i + f(t_i, y_i)\\, h
$$

Con datos no hay magia: se evalúa la pendiente en el punto donde estás y se
avanza un paso $h$ en esa dirección. Su error local es $O(h^2)$, pero al sumar muchos
pasos el error del resultado es $O(h)$: por eso se dice que es de **primer
orden**.

Es el método que corre en un lazo de control porque cabe en una línea y usa un
solo cálculo de la pendiente. Su precio es que hay que elegir el tamaño del paso a mano: si $h$
es grande, el resultado se va; si es chico, el lazo no alcanza a terminar.

**Lo que se te pide**: escribir un solo paso. La función recibe la pendiente, el
instante, el valor actual y el paso, y devuelve el valor siguiente. El bucle lo
escribe el cuaderno del caso.
"""

CONTRATO_03 = """
### 3.3 · Programa un paso de Euler

Completa la función de la celda siguiente **sin cambiar su nombre ni sus
parámetros**. Después ejecútala con `practica(...)`: se compara con la referencia
en dos casos del libro y en tu propio caso sembrado con tu número de control.

- **Entra**: `f` (la pendiente, una función de `t` e `y`), `t` (instante actual),
  `y` (valor actual) y `h` (tamaño del paso).
- **Sale**: un `float` con el valor en `t + h`.
- **Casos raros**: si el paso no es positivo, la función debe avisar con
  `ValueError`.

<details><summary>Pista 1 · dónde está en el libro</summary>

Es la ecuación (25.2), la primera del capítulo 25.

</details>

<details><summary>Pista 2 · qué forma tiene la respuesta</summary>

No hay bucle: es **un** paso. El valor nuevo es el actual más la pendiente
evaluada en el punto actual, multiplicada por el paso.

</details>

<details><summary>Pista 3 · qué propiedad del problema mirar</summary>

Si la pendiente es cero, el valor no debe cambiar. Si el paso es el doble, el
cambio también debe ser el doble: la fórmula es lineal en `h`.

</details>
"""

OBSERVA_03 = """
### 3.4 · Qué observar en el laboratorio de un paso

1. **Panel 1.** La recta de Euler sale del punto inicial con la pendiente de
   ahí y no se dobla. La curva exacta sí: por eso, al final del intervalo, los
   dos valores están separados. Esa separación **es** el error del método.
2. **Panel 2.** Con el mismo paso, Heun queda mucho más cerca y RK4 casi
   encima. Los tres usan la misma información: la función de pendiente.
3. **Panel 3.** Es la prueba de los órdenes. Al reducir el paso a la mitad,
   Euler divide su error entre 2, Heun entre 4 y RK4 entre 16. En escala
   logarítmica son tres rectas de pendiente 1, 2 y 4.

> **Cuidado con la lectura.** El panel 3 mide el error de **un** paso. El error
> del resultado final, después de muchos pasos, baja un orden menos: es la
> pregunta 1 de este cuaderno.
"""

CATALOGO_03 = """
## 4.1 · Lo que no se programa, pero sí se elige

Ya tienes un paso de Euler. Los demás métodos del capítulo 25 y los integradores
de la librería no se escriben a mano para producción: se configuran. Lo que hay
que saber es cuál pedir y qué costo computacional tiene cada uno.

- **Heun** (ecuaciones 25.15 y 25.16). Predictor con Euler y corrección con el
  promedio de pendientes en los extremos. Dos evaluaciones de $f$ por paso,
  error global de segundo orden, $O(h^2)$.
- **Punto medio** (ecuación 25.27). Sondea la pendiente en el centro del
  intervalo ($t + h/2$) en vez del final. Igual orden que Heun ($O(h^2)$) y
  mismo costo (dos evaluaciones de $f$), pero con distinto error de truncamiento.
- **RK4** (ecuación 25.40). Cuatro sondeos por paso y error de cuarto orden,
  $O(h^4)$. Es el equilibrio estándar entre trabajo y precisión para sistemas
  no rígidos.
- **Los integradores de la librería** eligen el tamaño de paso solos, comparando
  el error estimado contra las tolerancias que se les dan (`rtol` para error
  relativo y `atol` para error absoluto, indispensable cuando $y$ cruza por cero).
- **El paso fijo es una decisión de ingeniería**, no un detalle: en un lazo de
  control embebido el paso lo impone el reloj del microcontrolador, no un
  algoritmo adaptativo.
"""

TABLA_03 = """
## 4.2 · Cómo se llaman en Python y en MATLAB

| Necesitas | Python (`scipy.integrate`) | MATLAB |
|---|---|---|
| Un paso de Euler | `y + f(t, y) * h` | `y + f(t, y) * h` |
| Un paso de Heun | a mano, con dos evaluaciones | a mano, con dos evaluaciones |
| Un paso de RK4 | a mano, con cuatro evaluaciones | a mano, con cuatro evaluaciones |
| Resolver el PVI completo | `solve_ivp(f, [t0, tf], [y0], method="RK45")` | `ode45(@f, [t0 tf], y0)` |
| Controlar la tolerancia | `rtol=1e-6, atol=1e-9` | `odeset('RelTol', 1e-6, 'AbsTol', 1e-9)` |
| Guardar la solución en instantes fijos | `t_eval=t_puntos` | `ode45(@f, t_puntos, y0)` |
| Contar el trabajo | `sol.nfev` | `odeset('Stats', 'on')` |
| Interfaz antigua (legado) | `odeint(f, y0, t_puntos)` | `ode45` |
"""

EJEMPLOS_MD_03 = """
### 4.3 · Cada opción, con su documentación

| Opción | Documentación | Qué recibe / para qué sirve |
|---|---|---|
| `solve_ivp(f, [t0, tf], [y0])` | [SciPy: solve_ivp](https://docs.scipy.org/doc/scipy/reference/generated/scipy.integrate.solve_ivp.html) | la función pendiente, el intervalo y el estado inicial |
| `method="RK45"` | [SciPy: métodos de solve_ivp](https://docs.scipy.org/doc/scipy/reference/generated/scipy.integrate.solve_ivp.html) | el integrador por defecto: sistemas no rígidos, paso adaptativo |
| `method="RK23"` | lo mismo | menor orden (2/3), útil si la tolerancia es holgada |
| `method="Radau"` / `"BDF"` | lo mismo | métodos implícitos para sistemas **rígidos** (*stiff*) |
| `odeint(f, y0, t_puntos)` | [SciPy: odeint](https://docs.scipy.org/doc/scipy/reference/generated/scipy.integrate.odeint.html) | interfaz antigua (nota: pide `f(y, t)` con argumentos invertidos) |
| `ode45(@f, [t0 tf], y0)` | [MATLAB: ode45](https://www.mathworks.com/help/matlab/ref/ode45.html) | el equivalente directo en MATLAB (`ode15s` si es rígido) |
| `odeset(...)` | [MATLAB: odeset](https://www.mathworks.com/help/matlab/ref/odeset.html) | configuración de tolerancias, eventos y estadísticas |

La celda siguiente resuelve el **mismo** problema con un paso fijo de Euler,
con `solve_ivp` y con la solución exacta. Los valores son fijos: sirven para
comprobar que entendiste la llamada, no para tu caso.
"""

EJEMPLOS_03 = '''
#@title 🧰 4.3 · Las tres formas de resolver el mismo problema
import numpy as np
from scipy.integrate import solve_ivp

# y' = 4 e^(0.8 t) - 0.5 y,  y(0) = 2  (ejemplo 25.5 del libro)
f = lambda t, y: 4 * np.exp(0.8 * t) - 0.5 * y

# La solución exacta, para comparar
exacta = lambda t: (4 / 1.3) * (np.exp(0.8 * t) - np.exp(-0.5 * t)) + 2 * np.exp(-0.5 * t)

# 1) Un paso de Euler, escrito a mano
t0, y0, h = 0.0, 2.0, 1.0
print(f"exacta en t=1        {exacta(1.0):.6f}")
print(f"un paso de Euler     {y0 + f(t0, y0) * h:.6f}")

# 2) El PVI completo con el integrador: devuelve instantes y estados
solucion = solve_ivp(f, [0.0, 1.0], [2.0], method="RK45", t_eval=[1.0], rtol=1e-8)
print(f"solve_ivp RK45       {solucion.y[0][-1]:.6f}   ({solucion.nfev} evaluaciones)")

# 3) La solución en instantes fijos: t_eval decide dónde queda guardada
solucion = solve_ivp(f, [0.0, 1.0], [2.0], method="RK45", t_eval=np.linspace(0, 1, 5))
print("instantes guardados:", np.round(solucion.t, 2))
print("valores            :", np.round(solucion.y[0], 4))

# Cambia method a "RK23" y compara: mismo resultado, más evaluaciones.
'''

CONFIGURA_03 = '''
#@title 🔧 4.4 · Configúralo tú (no lo programes)
# Cambia el paso de Euler y vuelve a ejecutar: la trayectoria gris se separa o se
# pega a la exacta, y el panel 3 cambia el número de evaluaciones.
PASO = 0.05          # paso fijo de Euler, en segundos
COMPARACION = laboratorio("solvers", {"paso": PASO})
'''

OBSERVA_SOLVERS_03 = """
### 4.5 · Qué observar en el laboratorio de los integradores

1. **Panel 1.** Euler con paso fijo se separa de la solución exacta y no vuelve.
   RK23 y RK45 se pegan tanto que parecen la misma línea.
2. **Panel 2.** El error en escala logarítmica. El de Euler crece con el tiempo
   —se acumula— mientras el de los otros dos se queda plano en valores
   diminutos.
3. **Panel 3.** El costo: cuántas veces se evaluó la pendiente. Es el número que
   permite comparar de verdad.

> **La decisión.** Con 80 evaluaciones, Euler comete un error de casi una unidad
> y RK45 comete un error de una diezmilésima. Cuesta lo mismo y no es lo mismo.
> Ese es el argumento completo para elegir un integrador y no escribir el bucle.
"""

CASO_03 = """
## 5.1 · Caso de ingeniería: la suspensión de un robot

Una masa sobre un resorte con amortiguador recibe una fuerza constante. La
ecuación es de **segundo** orden, así que hay que convertirla en un sistema de
dos ecuaciones de primer orden antes de integrarla.

Ejecuta la celda siguiente: te da **tus** parámetros (masa, rigidez,
amortiguamiento y fuerza) y la lista de métodos admitidos con lo que vale cada
uno. Elige tú.

<details><summary>Pista 1 · por dónde empezar</summary>

El sistema ya viene resuelto en el enunciado: `dx_dt` y `dv_dt` se copian de
ahí, en el mismo orden en que el vector de estado los recibe. Si el orden se
invierte, la simulación se cae.

</details>

<details><summary>Pista 2 · qué forma tiene la respuesta</summary>

Un solo número, el desplazamiento máximo en metros y en valor absoluto, dentro
de un diccionario con la clave `"x_max"`.

</details>

<details><summary>Pista 3 · qué propiedad del problema mirar</summary>

`solve_ivp` recibe la función, el intervalo, el estado inicial y el método. Si no
le pasas `t_eval`, guarda solo los instantes que él eligió: para dibujar hace
falta pedirlos, y para el máximo absoluto alcanza pedir una malla densa o usar
`dense_output=True`.

</details>
"""

ESQUELETO_03 = """
### 5.1.1 · Tu solución

El esqueleto trae el nombre del sistema, el vector de estado y el paso donde se
reporta el resultado. Te faltan tres huecos: las dos derivadas del vector de
estado —que salen de la sección de espacio de estados del enunciado— y la
llamada al integrador. Usa `DATOS`, que ya tiene tus parámetros.
"""

CODIGO_CASO_03 = '''
#@title 🛠️ 5.1.1 · Solución del caso
import numpy as np
from scipy.integrate import solve_ivp

DATOS = CASO["datos"]
m, c, k, F = DATOS["m"], DATOS["c"], DATOS["k"], DATOS["F"]


def sistema(t, estado):
    """Derivadas del vector de estado: [dx/dt, dv/dt]."""
    x, v = estado
    dx_dt = ____
    dv_dt = ____
    return [dx_dt, dv_dt]


# Paso 1: resuelve el PVI de 0 a 3.0 s con el integrador. El estado inicial es [0, 0].
solucion = ____

# Paso 2: la posición es la fila 0 de solucion.y; reporta su máximo absoluto.
x_max = ____

print(f"Desplazamiento máximo: {x_max:.5f} m")
print(f"Evaluaciones: {solucion.nfev}")
'''

REVISA_03 = '''
#@title ✅ 5.1.2 · Revisar el caso
# Declara el método que usaste y entrega tu número.
VEREDICTO = caso_revisar(metodo="RK45", resultados={"x_max": x_max})
'''

CIERRE_MD_03 = """
## 6 · Cierre

`calificar()` suma tus tres preguntas y el caso, y normaliza a 100. El resultado
queda en `NOTA` y `TOPE`, por si quieres consultarlo después.

`enviar()` manda el resultado al backend del curso y `consultar_calificacion()`
te dice lo que quedó guardado. Sin conexión, `enviar()` avisa y no falla.

Si te quedó duda de algún método que no programaste, la
[guía de EDO de un paso](@DOCS@guias/catalogo_03_edo_un_paso.md) tiene la tabla
de decisión y los nombres en Python y en MATLAB.
"""


def cuaderno_03():
    """Arma el cuaderno U5_03 completo."""
    cuaderno = _nuevo("EDO de un paso")
    celdas = [
        _md(_rellena(TITULO_03)),
        _py(_entorno("u5_03_edo_un_paso")),
        _py(CUENTA),
        _md(_rellena(INTRO_03)),
        _md(_rellena(SISTEMAS_03)),
        _py("""
#@title 🧪 2.3 · Pregunta 1
pregunta(1)
"""),
        _md(TEORIA_03),
        _py("""
#@title ✍️ 3.2 · Tu ejercicio a mano
MANO = mano_enunciado("euler_paso")
"""),
        _py("""
#@title ✍️ 3.2 · Comprueba tu resultado
# Escribe aquí el número que calculaste (con 4 decimales).
ACIERTO = mano_comprueba("euler_paso", 0.0)
"""),
        _md(CONTRATO_03),
        _py('''
#@title 💻 3.3 · Programa un paso de Euler
def euler_paso(f, t, y, h):
    """Un paso del método de Euler.

    Args:
        f: función f(t, y) que devuelve la pendiente.
        t: instante actual.
        y: valor actual de la solución.
        h: tamaño del paso, positivo.

    Returns:
        float: el valor estimado en t + h.

    Raises:
        ValueError: si h no es positivo.
    """
    raise NotImplementedError("Escribe aquí tu paso de Euler")
'''),
        _py("""
#@title ▶️ 3.3 · Compárala con la referencia
APROBADA_EULER = practica(euler_paso)
"""),
        _py("""
#@title 📊 3.4 · Laboratorio de un paso
UN_PASO = laboratorio("euler_paso")
"""),
        _md(OBSERVA_03),
        _py("""
#@title 🧪 3.5 · Pregunta 2
pregunta(2)
"""),
        _md(_rellena(CATALOGO_03)),
        _md(_rellena(TABLA_03)),
        _md(_rellena(EJEMPLOS_MD_03)),
        _py(EJEMPLOS_03),
        _py(CONFIGURA_03),
        _md(OBSERVA_SOLVERS_03),
        _md(CASO_03),
        _py("""
#@title 🏭 5.1 · Tus datos y los métodos admitidos
CASO = caso()
"""),
        _md(ESQUELETO_03),
        _py(CODIGO_CASO_03),
        _py(REVISA_03),
        _py("""
#@title 🧪 5.1.3 · Pregunta 3
pregunta(3)
"""),
        _md(_rellena(CIERRE_MD_03)),
    ]
    celdas.extend(_preguntas_del_cierre())
    cuaderno["cells"] = celdas
    marcar(cuaderno)
    return cuaderno


# ---------------------------------------------------------------------------
# Cuaderno 04 · EDO multipaso y rigidez
# ---------------------------------------------------------------------------

TITULO_04 = """
# 🔁 Cuaderno 04 · EDO multipaso y rigidez

Este cuaderno **no se programa**: se decide. Los métodos multipaso y los
integradores para sistemas rígidos ya están escritos y probados en cualquier
librería; lo que hay que saber es cuál pedir y cuánto te va a costar.

Al terminar vas a poder:

1. Explicar por qué un multipaso gasta menos evaluaciones y por qué no desplazó
   a los métodos de un paso.
2. Reconocer un **sistema rígido** mirando sus dos escalas de tiempo.
3. Elegir el integrador correcto para él y justificarlo con números.

**Lo que se califica**: tres preguntas de 20 puntos y el caso de ingeniería de
40. Los pesos los reparte `calificar()` al final.
"""

INTRO_04 = r"""
## 2.1 · Por qué existen los multipaso

Todos los métodos que viste hasta ahora son de **un paso**: para calcular el
valor en $t_{i+1}$ miran solo lo que pasa entre $t_i$ y $t_{i+1}$. Euler evalúa
la pendiente al inicio, Heun la evalúa al inicio y al final, RK4 la evalúa
cuatro veces dentro del intervalo. Ninguno necesita acordarse de $t_{i-1}$.

Un método **multipaso** hace lo contrario: se apoya en lo que ya calculó. Para
avanzar hasta $t_{i+1}$ combina las pendientes de los últimos nodos:

$$y_{i+1} = y_i + h\left(\beta_0 f_i + \beta_1 f_{i-1} + \beta_2 f_{i-2} + \cdots\right)$$

Las pendientes de los nodos viejos ya están calculadas: no cuestan nada. Por eso
un multipaso alcanza un orden alto con **una sola evaluación nueva por paso**,
mientras RK4 necesita cuatro. El precio es que arrastra historia, y al empezar
no la tiene.

### Figura 26.6 · la idea del multipaso

![Figura 26.6](@FIGURAS@fig26_6_multipaso.png)

*Qué muestra*: tres paneles a), b) y c) de la misma curva, con los nodos ya
conocidos marcados con un círculo y un punto marcado con × que hay que estimar.
El rótulo "Interpolación" señala el nodo que se obtiene combinando a sus vecinos.

*Qué concluye*: lo que cambia entre un método y otro es **cuántos nodos
anteriores usa y con qué pesos los combina**. Con más nodos, el mismo tramo de
curva se describe con más información y el error baja sin evaluar la función de
nuevo.

*Qué limitación tiene*: la figura no trae escala ni fórmula. Enseña cómo se
elige la información, no cuánto se gana; eso se mide con números, y se mide más
abajo.

### El otro problema del capítulo: la rigidez

Hay ecuaciones que no fallan por falta de orden sino por tener **dos ritmos
dentro del mismo sistema**: una parte que cambia en microsegundos y otra que
tarda segundos. Ahí el método explícito no puede dar pasos grandes aunque la
solución se vea lenta, porque se inestabiliza. Eso es la rigidez, y es el tema
de la sección 4.

| Si el problema es… | Lo que decide |
|---|---|
| Suave y sin escalas muy distintas | el orden: RK4 o un integrador adaptativo |
| Con muchas evaluaciones que evitar | el ahorro: multipaso |
| Con dos ritmos muy distintos | la estabilidad: integrador implícito |
"""

MULTIPASO_MD_04 = r"""
## 3.1 · Adams-Bashforth y Adams-Moulton

La familia de **Adams-Bashforth** es explícita: el valor nuevo se calcula con
las pendientes de los nodos anteriores. La de **Adams-Moulton** es implícita:
usa también la pendiente del nodo que se está calculando.

Con dos nodos, Adams-Bashforth (segundo orden) es:

$$y_{i+1} = y_i + \frac{h}{2}\left(3f_i - f_{i-1}\right)$$

Con cuatro nodos (cuarto orden, ecuación 26.44 del libro) es:

$$y_{i+1} = y_i + \frac{h}{24}\left(55f_i - 59f_{i-1} + 37f_{i-2} - 9f_{i-3}\right)$$

El corrector de Adams-Moulton de cuatro nodos (ecuación 26.45), que usa la
pendiente nueva, es:

$$y_{i+1} = y_i + \frac{h}{24}\left(9f_{i+1} + 19f_i - 5f_{i-1} + f_{i-2}\right)$$

El corrector es implícito: $f_{i+1}$ depende de $y_{i+1}$, que es lo que se
quiere calcular. La salida práctica es no iterar: se **predice** con
Adams-Bashforth y se **corrige** una sola vez con Adams-Moulton usando la
pendiente del valor predicho. Eso se llama predictor-corrector, cuesta dos
evaluaciones nuevas por paso y gana un orden de precisión frente a Bashforth
solo.

**Lo que cuesta cada uno.** Todos usan el mismo $h$; la diferencia está en
cuántas veces se evalúa la pendiente:

| Método | Orden global | Evaluaciones nuevas por paso | Para arrancar |
|---|---|---|---|
| Euler | 1 | 1 | — |
| Adams-Bashforth 2 nodos | 2 | 1 | 1 paso de otro método |
| Adams-Bashforth 3 nodos | 3 | 1 | 2 pasos |
| Adams-Bashforth 4 nodos | 4 | 1 | 3 pasos |
| Adams-Bashforth 4 + corrector | 4 | 2 | 3 pasos |
| RK4 | 4 | 4 | — |

**El problema del arranque.** En $t_0$ solo hay un valor: la condición inicial.
Un método de cuatro nodos necesita cuatro. Se resuelve sembrando los primeros
pasos con un método de un paso (RK4 con el mismo $h$, que es lo habitual) y
guardando las pendientes conforme se calculan. Ese arranque cuesta evaluaciones
y, peor, obliga a volver a sembrar cada vez que el paso cambia: por eso los
integradores adaptativos prefieren métodos de un paso, o cargan con la
administración de la historia como hace `ode113` en MATLAB.
"""

TABLA_04 = """
## 3.2 · Cómo se llaman en Python y en MATLAB

| Necesitas | Python (`scipy.integrate`) | MATLAB |
|---|---|---|
| Un paso de Adams-Bashforth | a mano: las pendientes guardadas en un arreglo y los coeficientes de arriba | igual |
| Un paso de predictor-corrector | a mano: predecir, evaluar y corregir una vez | igual |
| Un multipaso ya hecho, de orden y paso variables | no hay nombre propio: `solve_ivp(method="BDF")` es multipaso, pero implícito | `ode113` (Adams-Bashforth-Moulton) |
| Un integrador adaptativo de un paso | `solve_ivp(method="RK45")` | `ode45` |
| Contar el trabajo | `sol.nfev` | `odeset('Stats', 'on')` |

En Python no existe un Adams-Bashforth listo para usar, y no es un descuido: los
integradores serios que se usan en la práctica son adaptativos, y ahí el
multipaso explícito pierde contra un Runge-Kutta con control de paso. Escribirlo
a mano sirve para entender el ahorro; para entregar un resultado, se usa el
solver.
"""

EJEMPLOS_MD_04 = """
### 3.3 · Cada opción, con su documentación

| Opción | Documentación | Qué recibe |
|---|---|---|
| `solve_ivp(..., method="BDF")` | [SciPy: solve_ivp](https://docs.scipy.org/doc/scipy/reference/generated/scipy.integrate.solve_ivp.html) | un multipaso implícito de orden variable: para sistemas rígidos |
| `solve_ivp(..., method="LSODA")` | [SciPy: solve_ivp](https://docs.scipy.org/doc/scipy/reference/generated/scipy.integrate.solve_ivp.html) | cambia solo entre Adams (no rígido) y BDF (rígido) |
| `solve_ivp(..., method="Radau")` | [SciPy: solve_ivp](https://docs.scipy.org/doc/scipy/reference/generated/scipy.integrate.solve_ivp.html) | Runge-Kutta implícito de orden 5: caro por paso, muy estable |
| `sol.nfev` | [SciPy: clase OdeResult](https://docs.scipy.org/doc/scipy/reference/generated/scipy.integrate.solve_ivp.html) | cuántas veces se evaluó la pendiente: la factura |
| `ode113(@f, [t0 tf], y0)` | [MATLAB: ode113](https://www.mathworks.com/help/matlab/ref/ode113.html) | el multipaso de orden variable de MATLAB |
| `odeset(...)` | [MATLAB: odeset](https://www.mathworks.com/help/matlab/ref/odeset.html) | tolerancias, estadísticas y eventos |

La celda siguiente hace la cuenta con valores fijos: el mismo problema que el
laboratorio, resuelto con un paso de $h = 0.5$, para que veas de dónde salen los
coeficientes y cuánto se ahorra. Los valores son fijos a propósito; no son tu
caso.
"""

EJEMPLOS_04 = r'''
#@title 📋 3.3 · La cuenta con valores fijos
import numpy as np


def f(t, y):
    return 4.0 * np.exp(0.8 * t) - 0.5 * y


def exacta(t):
    return (4.0 / 1.3) * (np.exp(0.8 * t) - np.exp(-0.5 * t)) + 2.0 * np.exp(-0.5 * t)


H = 0.5
T_FINAL = 4.0
N = int(round(T_FINAL / H))
t = np.linspace(0.0, T_FINAL, N + 1)

# --- Arranque con RK4: guarda en p[] la pendiente de cada nodo ya conocido ----
y = np.zeros(N + 1)
y[0] = 2.0
p = np.zeros(N + 1)
for i in range(3):
    k1 = f(t[i], y[i])
    k2 = f(t[i] + H / 2, y[i] + k1 * H / 2)
    k3 = f(t[i] + H / 2, y[i] + k2 * H / 2)
    k4 = f(t[i] + H, y[i] + k3 * H)
    y[i + 1] = y[i] + (k1 + 2 * k2 + 2 * k3 + k4) * H / 6
    p[i] = k1
p[3] = f(t[3], y[3])                 # el nodo que falta, una evaluación

print("Nodos del arranque (t, y, pendiente):")
for i in range(4):
    print(f"  t = {t[i]:.1f}   y = {y[i]:9.5f}   f = {p[i]:9.5f}")

# --- Un paso de Adams-Bashforth de 4 nodos, con los números a la vista -------
paso = H * (55 * p[3] - 59 * p[2] + 37 * p[1] - 9 * p[0]) / 24
print()
print("Un paso de AB4 desde t = 1.5 hasta t = 2.0:")
print(f"  h*(55*f3 - 59*f2 + 37*f1 - 9*f0)/24 = {paso:.5f}")
print(f"  y(2.0) estimada = {y[3]:.5f} + {paso:.5f} = {y[3] + paso:.5f}")
print(f"  y(2.0) exacta   = {exacta(2.0):.5f}")

# --- El intervalo completo con AB2 y con AB4 --------------------------------
for nodos in (2, 4):
    yb = np.zeros(N + 1)
    yb[0] = 2.0
    pb = np.zeros(N + 1)
    arranque = nodos - 1
    for i in range(arranque):
        k1 = f(t[i], yb[i])
        k2 = f(t[i] + H / 2, yb[i] + k1 * H / 2)
        k3 = f(t[i] + H / 2, yb[i] + k2 * H / 2)
        k4 = f(t[i] + H, yb[i] + k3 * H)
        yb[i + 1] = yb[i] + (k1 + 2 * k2 + 2 * k3 + k4) * H / 6
        pb[i] = k1
    pb[arranque] = f(t[arranque], yb[arranque])
    for i in range(arranque, N):
        if nodos == 2:
            yb[i + 1] = yb[i] + H * (3 * pb[i] - pb[i - 1]) / 2
        else:
            yb[i + 1] = yb[i] + H * (55 * pb[i] - 59 * pb[i - 1]
                                     + 37 * pb[i - 2] - 9 * pb[i - 3]) / 24
        pb[i + 1] = f(t[i + 1], yb[i + 1])
    print(f"AB{nodos}: y(4) = {yb[-1]:9.5f}   error = {abs(yb[-1] - exacta(T_FINAL)):.3e}")

print(f"exacta: y(4) = {exacta(T_FINAL):9.5f}")

CUENTA_FIJA = {"y_2_0": float(y[3] + paso), "exacta_2_0": float(exacta(2.0))}
'''

CONFIGURA_04 = '''
#@title 📊 3.4 · Laboratorio de multipaso
# Cambia el paso y el extremo del intervalo y vuelve a ejecutar: cada método
# divide su error al partir el paso, y el panel 3 se mueve.
PASO = 0.5
EXTREMO = 4.0
MULTIPASO = laboratorio("multipaso", {"h": PASO, "b": EXTREMO})
'''

OBSERVA_04 = """
### 3.4 · Qué observar en el laboratorio de multipaso

1. **Panel 1.** Con el mismo paso, todas las curvas se pegan; la de Euler es la
   que se separa. Para ver diferencias entre AB4, AB4 más corrector y RK4 hay que
   ampliar.
2. **Panel 2.** El error a lo largo del tiempo. Euler abre la brecha en los
   primeros pasos y no la cierra. En los multipaso mira el arranque: los primeros
   nodos los pone RK4, y ahí todavía no hay ningún ahorro.
3. **Panel 3.** Cada punto es una corrida con otro paso, y el eje horizontal es
   lo que costó. Euler queda fuera de la nube: barato por paso e inútil. Heun y
   AB2 quedan parejos entre sí. AB4, AB4 más corrector y RK4 forman la frontera
   de los métodos de orden 4, y entre esos tres la diferencia de error es de un
   factor pequeño.

> **La lectura de ingeniería.** El multipaso es más barato **por paso**, no más
> exacto a igual paso: compra orden con pendientes que ya estaban calculadas. Su
> precio es el arranque (los primeros nodos se pagan con un método de un paso) y
> no poder cambiar el paso sin volver a sembrar. Por eso los integradores
> adaptativos siguen prefiriendo un método de un paso, y el multipaso se queda
> donde el paso es fijo y evaluar la pendiente es caro.
"""

RIGIDEZ_MD_04 = r"""
## 4.1 · Rigidez: dos ritmos muy distintos en el mismo sistema

Un motor de corriente directa combina dos dinámicas que ocurren a velocidades completamente distintas. La parte eléctrica responde en **milisegundos** porque la inductancia es muy pequeña; la parte mecánica tarda **segundos** porque la inercia del rotor es grande. Sus tiempos característicos de respuesta (constantes de tiempo) son:

$$\tau_e = \frac{L}{R}, \qquad \tau_m = \frac{J}{b}$$

Cuando $\tau_m$ es miles de veces mayor que $\tau_e$, el sistema es **rígido** (*stiff*). En la gráfica, la solución tiene un cambio brusco al principio (el arranque eléctrico) y luego evoluciona muy lento (la aceleración mecánica). El problema es que cualquier método explícito (Euler, RK4) está obligado a avanzar al ritmo del fenómeno más rápido, incluso cuando ese transitorio ya terminó y la curva parece plana.
"""

RIGIDEZ_FIGURA_MD_04 = r"""
### Figura 26.1 · la rigidez no necesita un sistema

El caso más simple es una sola ecuación (26.1 del libro). El término rápido y el lento están en la misma fórmula:

$$\frac{\mathrm{d}y}{\mathrm{d}t} = -1000\,y + 3000 - 2000\,e^{-t}$$

Con $y(0) = 0$, su solución analítica (26.2) es:

$$y = 3 - 0.998\,e^{-1000t} - 2.002\,e^{-t}$$

![Figura 26.1](@FIGURAS@fig26_1_edo_rigida.png)

*Qué muestra*: una curva que parece arrancar en $y = 1$ y subir despacio hasta 3. El recuadro amplía los primeros $0.02$ s: ahí se ve el salto de 0 a 1, que ocurre en menos de $0.005$ s.

*Qué concluye*: hay dos exponenciales con ritmos separados por mil veces, $e^{-1000t}$ y $e^{-t}$. La rápida se agota en la primera milésima de segundo y de ahí en adelante manda la lenta. Esa convivencia es la rigidez, y es la razón de que la gráfica completa necesite un recuadro para que el transitorio se note.

*Qué limitación tiene*: a simple vista la curva parece suave y sin sorpresas, así que la figura por sí sola no advierte que el paso está limitado.
"""

RIGIDEZ_PASO_MD_04 = r"""
### Por qué el paso no lo pone la precisión, sino la estabilidad

Para que el método de Euler no pierda el control en un sistema cuya dinámica más rápida tiene constante de tiempo $\tau_{\text{mín}}$, el tamaño de paso debe cumplir:

$$h < 2\,\tau_{\text{mín}}$$

*(En teoría de sistemas dinámicos esto se escribe $h < 2/|\lambda_{\max}|$, donde $|\lambda_{\max}| \approx 1/\tau_{\text{mín}}$ es la rapidez del modo más veloz).*

Veamos qué pasa con números reales. Si la parte eléctrica del motor tiene $\tau_e = 0.1\text{ ms}$ ($10^{-4}\text{ s}$), la condición exige $h < 2 \times 10^{-4}\text{ s}$. Si tú eliges un paso aparentemente razonable como $h = 10^{-3}\text{ s}$ ($1\text{ ms}$):

1. En cada paso, el método da un salto tan grande que **se pasa de largo** del equilibrio eléctrico hacia el lado contrario.
2. En el siguiente paso, la pendiente intenta corregir ese exceso dando un salto **todavía más grande** en sentido opuesto.
3. El resultado no es una curva "poco exacta": los valores oscilan cambiando de signo y creciendo exponencialmente ($y_1 = -9$, $y_2 = +81$, $y_3 = -729\dots$) hasta que en unas cuantas iteraciones desbordan la memoria (`inf` o `NaN`). En ingeniería numérica se dice que la solución **explota** (inestabilidad numérica).

Esa es la esencia de la rigidez: **el paso deja de ser una decisión de precisión y se vuelve una barrera de supervivencia numérica**. Los métodos implícitos —como `BDF`, `Radau` o `LSODA` en SciPy— resuelven una ecuación en cada paso mirando hacia adelante, lo que amortigua esas oscilaciones y les permite dar pasos grandes sin explotar en cuanto la curva se vuelve suave.
"""

EJEMPLO_26_1_MD_04 = """
### 4.1.1 · El mismo problema, con números

Con la EDO de la figura 26.1 se ve completo. En el método de Euler explícito el
error del paso se multiplica cada vez por el factor $1 - 1000h$:

$$1 - 1000h$$

Si ese factor está entre $-1$ y $1$, el error se apaga. Con $h = 0.0005$ s vale
$0.5$ y la solución sigue a la exacta. Con $h = 0.0015$ s vale $-0.5$: se apaga,
pero **cambiando de signo en cada paso**, y eso es la oscilación de la figura.
Con $h = 0.0025$ s vale $-1.5$: su valor absoluto ya pasa de uno, así que el
error crece en cada iteración y la solución se va. El límite de estabilidad es
$h = 2/1000$.

Euler implícito, con un paso más de treinta veces mayor, no oscila y acierta
hasta el cuarto decimal.

La celda siguiente hace la cuenta. Las dos gráficas que vienen después son los
incisos a) y b) de la figura 26.2 del libro, con ese mismo ejemplo.
"""

EJEMPLO_26_1_04 = r'''
#@title 📋 4.1.1 · Euler explícito contra implícito
import numpy as np


def f(t, y):
    return -1000.0 * y + 3000.0 - 2000.0 * np.exp(-t)


def exacta(t):
    return 3.0 - 0.998 * np.exp(-1000.0 * t) - 2.002 * np.exp(-t)


def explicito(h, t_final):
    """Euler explícito: y_{i+1} = y_i + f(t_i, y_i) h."""
    pasos = int(round(t_final / h))
    y, peor = 0.0, 0.0
    for i in range(pasos):
        y = y + f(i * h, y) * h
        peor = max(peor, abs(y))
    return y, peor


def implicito(h, t_final):
    """Euler implícito: se despeja y_{i+1} de la ecuación del paso."""
    pasos = int(round(t_final / h))
    y = 0.0
    for i in range(pasos):
        t_siguiente = (i + 1) * h
        y = (y + 3000.0 * h - 2000.0 * h * np.exp(-t_siguiente)) / (1.0 + 1000.0 * h)
    return y


print("Euler explícito, de 0 a 0.006 s:")
for paso in (0.0005, 0.0015, 0.0025):
    y_final, peor = explicito(paso, 0.006)
    print(f"  h = {paso:<7} y(0.006) = {y_final:9.4f}   máximo |y| = {peor:8.4f}"
          f"   1 - 1000h = {1 - 1000 * paso:+.2f}")

print()
print("Euler implícito, de 0 a 0.4 s, con h = 0.05:")
print(f"  y(0.4) = {implicito(0.05, 0.4):.4f}   exacta = {exacta(0.4):.4f}")

EXPLICITO_CONTRA_IMPLICITO = {
    "explicito_h_0.0005": explicito(0.0005, 0.006)[0],
    "explicito_h_0.0015": explicito(0.0015, 0.006)[0],
    "implicito_h_0.05": implicito(0.05, 0.4),
    "exacta_h_0.05": float(exacta(0.4)),
}
'''

FIGURAS_26_2_MD_04 = """
### Figura 26.2 · el mismo ejemplo con Euler explícito e implícito

![Figura 26.2a: Euler explícito](@FIGURAS@fig26_2a_euler_explicito.png)

*Qué muestra*: la solución exacta y Euler explícito con dos pasos, entre $t = 0$ y $0.006$ s. Con $h = 0.0005$ la curva numérica se pega a la exacta. Con $h = 0.0015$ el primer paso salta a 1.5, el segundo cae a 0.75, el tercero sube a 1.13: la solución oscila alrededor del valor correcto en vez de acercarse a él.

*Qué concluye*: un paso apenas tres veces mayor cambia el comportamiento de la solución, y el intervalo es de seis milésimas de segundo. El límite de estabilidad es $h < 2/1000 = 0.002$ s, y el paso que da precisión es todavía más chico: la parte rápida, aunque dura nada, impone el paso de todo el cálculo.

*Qué limitación tiene*: sólo cubre los primeros 6 ms. No deja ver que el resto de la solución es lento y fácil de integrar con cualquier paso.

![Figura 26.2b: Euler implícito](@FIGURAS@fig26_2b_euler_implicito.png)

*Qué muestra*: la misma EDO con Euler implícito y $h = 0.05$ s, hasta $t = 0.4$ s. La poligonal numérica se encima con la exacta en todo el intervalo: arranca en 0, salta a 1.076 en el primer paso y de ahí sigue el crecimiento lento de la curva.

*Qué concluye*: con un paso más de treinta veces mayor que el que hacía oscilar al explícito, el implícito acierta. Al mirar hacia adelante, el método amortigua justo lo que al explícito lo hacía explotar, y la estabilidad deja de depender del tamaño del paso.

*Qué limitación tiene*: cada paso cuesta resolver una ecuación (aquí un despeje; en un sistema, un sistema de ecuaciones), y el método es sólo de primer orden: se gana estabilidad, no precisión. Las líneas de la gráfica son pocas por eso: un punto cada $0.05$ s.
"""

RIGIDEZ_EJEMPLO_MD_04 = """
### 4.1.2 · El diagnóstico, con números

La celda siguiente arma la matriz del motor, saca sus dos autovalores y decide.
No resuelve nada: solo mira el problema. Es el paso que se hace **antes** de
elegir el integrador.
"""

EJEMPLO_RIGIDEZ_04 = r'''
#@title 🩺 4.1.2 · El diagnóstico del motor
import numpy as np

# Datos del motor del laboratorio (los tuyos vienen en la celda del caso).
R, L, Ke, Kt = 2.0, 2.0e-4, 0.05, 0.05
J, b = 1.0e-3, 1.0e-3

# El sistema, en forma matricial: d[x]/dt = A x + c
A = np.array([[-R / L, -Ke / L],
              [Kt / J, -b / J]])
autovalores = np.linalg.eigvals(A)

tau_e = L / R
tau_m = J / b
razon = abs(autovalores.real.max()) / abs(autovalores.real.min())

print(f"tau electrica  L/R = {tau_e:.3e} s")
print(f"tau mecanica   J/b = {tau_m:.3e} s")
print(f"autovalores         = {np.round(autovalores.real, 4)}")
print(f"cociente |lambda_max| / |lambda_min| = {razon:,.0f}")
print(f"paso maximo de Euler 2/|lambda_max|  = {2 / abs(autovalores.real.max()):.3e} s")
print()
print("Cociente mayor que 1000 -> sistema RIGIDO: pide un integrador implicito.")
DIAGNOSTICO = {"tau_electrica": tau_e, "tau_mecanica": tau_m, "razon": float(razon)}
'''

TABLA_RIGIDEZ_04 = """
## 4.2 · Cómo se llaman en Python y en MATLAB

| Necesitas | Python (`scipy.integrate`) | MATLAB |
|---|---|---|
| Rígido, el estándar | `solve_ivp(..., method="BDF")` | `ode15s` |
| Rígido, muy estable | `solve_ivp(..., method="Radau")` | `ode23s` |
| Que elija solo | `solve_ivp(..., method="LSODA")` | `ode15s` ya lo hace |
| No rígido | `solve_ivp(..., method="RK45")` | `ode45` |
| Interfaz antigua | `odeint(...)` usa LSODA por dentro | — |

El nombre `LSODA` viene de *Livermore Solver for Ordinary Differential Equations
with Automatic method switching*: es el único de la lista que decide en cada
paso si el problema se comporta como no rígido (usa Adams) o como rígido (usa
BDF). Por eso es el que se pide cuando no se sabe de antemano.
"""

EJEMPLOS_RIGIDEZ_MD_04 = """
### 4.3 · Cada opción, con su documentación

| Opción | Documentación | Qué recibe |
|---|---|---|
| `method="BDF"` | [SciPy: solve_ivp](https://docs.scipy.org/doc/scipy/reference/generated/scipy.integrate.solve_ivp.html) | multipaso implícito de orden variable: la opción por omisión para rígidos |
| `method="Radau"` | [SciPy: solve_ivp](https://docs.scipy.org/doc/scipy/reference/generated/scipy.integrate.solve_ivp.html) | Runge-Kutta implícito: más estable, más caro por paso |
| `method="LSODA"` | [SciPy: solve_ivp](https://docs.scipy.org/doc/scipy/reference/generated/scipy.integrate.solve_ivp.html) | cambia de familia solo, según lo que encuentre |
| `rtol` y `atol` | [SciPy: solve_ivp](https://docs.scipy.org/doc/scipy/reference/generated/scipy.integrate.solve_ivp.html) | el error que toleras; en un rígido, bajarlos casi no cuesta |
| `ode15s` | [MATLAB: ode15s](https://www.mathworks.com/help/matlab/ref/ode15s.html) | el rígido de MATLAB |
| `odeset('Stats','on')` | [MATLAB: odeset](https://www.mathworks.com/help/matlab/ref/odeset.html) | cuenta pasos y evaluaciones como `sol.nfev` |

La celda siguiente resuelve un motor rígido con los cuatro integradores y cuenta
lo que costó cada uno. Los datos son fijos; los tuyos vienen en el caso.
"""

EJEMPLOS_RIGIDEZ_04 = r'''
#@title 🧰 4.3 · El mismo motor con cuatro integradores
import numpy as np
from scipy.integrate import solve_ivp


def motor(t, estado):
    """Derivadas de un motor de CD: [di/dt, domega/dt]."""
    i, omega = estado
    return [(12.0 - 2.0 * i - 0.05 * omega) / 2.0e-4,
            (0.05 * i - 1.0e-3 * omega - 0.01) / 1.0e-3]


print("El mismo problema, cuatro maneras de resolverlo:")
print(f"{'metodo':7s} {'omega(0.5)':>12s} {'nfev':>7s} {'pasos':>7s}")
filas = {}
for metodo in ("RK45", "BDF", "Radau", "LSODA"):
    filas[metodo] = solve_ivp(motor, [0.0, 0.5], [0.0, 0.0], method=metodo)
    print(f"{metodo:7s} {filas[metodo].y[1][-1]:12.4f} "
          f"{filas[metodo].nfev:7d} {filas[metodo].t.size:7d}")

print()
print("RK45 llega al mismo numero, pero con dos ordenes de magnitud mas trabajo.")

COMPARACION_RIGIDA = {"evaluaciones": {metodo: int(filas[metodo].nfev) for metodo in filas}}
'''

CONFIGURA_RIGIDEZ_04 = '''
#@title 📊 4.4 · Laboratorio de rigidez
# Cambia el extremo del intervalo y vuelve a ejecutar: la escala rapida sigue
# igual de rapida y el costo de RK45 no baja.
T_FINAL = 0.5
RIGIDEZ = laboratorio("rigidez", {"t_final": T_FINAL})
'''

OBSERVA_RIGIDEZ_04 = """
### 4.4 · Qué observar en el laboratorio de rigidez

1. **Panel 1.** La corriente en los primeros milisegundos: sube de golpe por la
   inductancia y se acomoda en la constante eléctrica, marcada con la línea
   punteada. Esa es la escala rápida.
2. **Panel 2.** La velocidad hasta el final del intervalo. Las cuatro curvas se
   encima: todos los métodos llegan al mismo número. La diferencia no está en el
   resultado, está en el costo.
3. **Panel 3.** Las evaluaciones. RK45 hace más de diez mil para dar la misma
   respuesta que BDF consigue con un centenar: el paso lo está imponiendo la
   parte eléctrica, no la precisión que se le pidió.

> **La decisión.** Un sistema con dos ritmos distintos no se resuelve bajando la
> tolerancia ni afinando el método explícito: se cambia de familia. El implícito
> resuelve en cada paso una ecuación (cuesta más por paso), y a cambio puede dar
> pasos cien veces más grandes.
"""

CASO_04 = """
## 5.1 · Caso de ingeniería: el motor de corriente directa

Un motor de CD arranca con un escalón de tensión. Tiene dos ecuaciones acopladas
—corriente y velocidad— y dos constantes de tiempo muy distintas. Ejecuta la
celda siguiente: te da **tus** parámetros, tus dos escalas de tiempo y la lista
de métodos admitidos con lo que vale cada uno. Elige tú.

<details><summary>Pista 1 · por dónde empezar</summary>

El vector de estado es `[i, omega]`. Las dos derivadas ya vienen despejadas en el
enunciado: cópialas tal cual, en ese orden. Si las inviertes, la simulación se
cae.

</details>

<details><summary>Pista 2 · qué forma tiene la respuesta</summary>

Dos números en un diccionario: `"omega_final"` (rad/s, la velocidad al final del
intervalo) y `"i_max"` (A, el pico de corriente del arranque).

</details>

<details><summary>Pista 3 · qué propiedad del problema mirar</summary>

El pico de corriente dura menos de un milisegundo. Si le pides al integrador
pocos instantes, se lo salta: pide una malla fina con `t_eval` (miles de
puntos) o usa `dense_output=True`. Y elige el método pensando en las dos
constantes de tiempo que te dieron, no en la precisión.

</details>
"""

ESQUELETO_04 = """
### 5.1.1 · Tu solución

El esqueleto trae el nombre de la función, el vector de estado y el paso donde
se reporta el resultado. Te faltan la malla de instantes, las dos derivadas del
vector de estado —que salen del enunciado— y la llamada al integrador con el
método que elegiste.
"""

CODIGO_CASO_04 = '''
#@title 🛠️ 5.1.1 · Solución del caso
import numpy as np
from scipy.integrate import solve_ivp

DATOS = CASO["datos"]
R, L, Ke, Kt = DATOS["R"], DATOS["L"], DATOS["Ke"], DATOS["Kt"]
J, b, V, TL = DATOS["J"], DATOS["b"], DATOS["V"], DATOS["TL"]


def motor(t, estado):
    """Derivadas del motor: [di/dt, domega/dt]."""
    i, omega = estado
    di_dt = ____
    domega_dt = ____
    return [di_dt, domega_dt]


# Paso 1: los instantes donde quieres la solución. El pico de corriente vive en
# el primer milisegundo: con pocos puntos te lo pierdes.
MALLA = np.linspace(0.0, DATOS["t_final"], 5000)

# Paso 2: resuelve con el método que elegiste.
solucion = ____

# Paso 3: lee los dos números que te piden.
omega_final = ____
i_max = ____

print(f"Velocidad final: {omega_final:.4f} rad/s")
print(f"Corriente máxima: {i_max:.4f} A")
print(f"Evaluaciones:    {solucion.nfev}")
'''

REVISA_04 = '''
#@title ✅ 5.1.2 · Revisar el caso
# Declara el método que usaste y entrega tus números.
VEREDICTO = caso_revisar(metodo="LSODA",
                         resultados={"omega_final": omega_final, "i_max": i_max})
'''

CIERRE_MD_04 = """
## 6 · Cierre

`calificar()` suma tus tres preguntas y el caso, y normaliza a 100. El resultado
queda en `NOTA` y `TOPE`, por si quieres consultarlo después.

`enviar()` manda el resultado al backend del curso y `consultar_calificacion()`
te dice lo que quedó guardado. Sin conexión, `enviar()` avisa y no falla.

Este cuaderno era el de decidir. Si te quedó duda de qué pedir en cada caso, la
[guía de EDO multipaso y rigidez](https://github.com/ITH-MGL-MN/U5_derivadas_integrales_EDO/blob/main/docs/guias/catalogo_04_edo_multipaso.md)
tiene la tabla de decisión y los nombres en Python y en MATLAB.
"""


def cuaderno_04():
    """Arma el cuaderno U5_04 completo."""
    cuaderno = _nuevo("EDO multipaso y rigidez")
    celdas = [
        _md(_rellena(TITULO_04)),
        _py(_entorno("u5_04_edo_multipaso")),
        _py(CUENTA),
        _md(_rellena(INTRO_04)),
        _py("""
#@title 🧪 2.2 · Pregunta 1
pregunta(1)
"""),
        _md(_rellena(MULTIPASO_MD_04)),
        _md(_rellena(TABLA_04)),
        _md(_rellena(EJEMPLOS_MD_04)),
        _py(EJEMPLOS_04),
        _py(CONFIGURA_04),
        _md(OBSERVA_04),
        _py("""
#@title 🧪 3.5 · Pregunta 2
pregunta(2)
"""),
        _md(_rellena(RIGIDEZ_MD_04)),
        _md(_rellena(RIGIDEZ_FIGURA_MD_04)),
        _md(_rellena(RIGIDEZ_PASO_MD_04)),
        _md(EJEMPLO_26_1_MD_04),
        _py(EJEMPLO_26_1_04),
        _md(_rellena(FIGURAS_26_2_MD_04)),
        _md(RIGIDEZ_EJEMPLO_MD_04),
        _py(EJEMPLO_RIGIDEZ_04),
        _md(_rellena(TABLA_RIGIDEZ_04)),
        _md(_rellena(EJEMPLOS_RIGIDEZ_MD_04)),
        _py(EJEMPLOS_RIGIDEZ_04),
        _py(CONFIGURA_RIGIDEZ_04),
        _md(OBSERVA_RIGIDEZ_04),
        _md(CASO_04),
        _py("""
#@title 🏭 5.1 · Tus datos y los métodos admitidos
CASO = caso()
"""),
        _md(ESQUELETO_04),
        _py(CODIGO_CASO_04),
        _py(REVISA_04),
        _py("""
#@title 🧪 5.1.3 · Pregunta 3
pregunta(3)
"""),
        _md(_rellena(CIERRE_MD_04)),
    ]
    celdas.extend(_preguntas_del_cierre())
    cuaderno["cells"] = celdas
    marcar(cuaderno)
    return cuaderno


# ---------------------------------------------------------------------------
# Cuaderno 05 · Proyecto integrador
# ---------------------------------------------------------------------------

ENTORNO_LIBRE = '''
#@title ⚙️ 1.1 · Entorno — ejecuta esta celda primero
# ---------------------------------------------------------------------------
# No hay nada que editar. En Google Colab deja el material del curso en tu
# Drive (te pedirá permiso del Drive una vez); en local usa el del repositorio.
# Este cuaderno NO califica nada: no pide cuenta ni manda resultados.
# ---------------------------------------------------------------------------
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

CARPETA_MATERIAL = "CursoMN/material"
ORIGEN = "https://raw.githubusercontent.com/@REPO@/main"
ARCHIVOS = @ARCHIVOS@

try:
    import google.colab  # noqa: F401
    EN_COLAB = True
except ImportError:
    EN_COLAB = False


def _raiz_local():
    """Sube desde la carpeta del cuaderno hasta encontrar lib/robomat.py."""
    candidatas = []
    nb = globals().get("__vsc_ipynb_file__")
    if nb:
        candidatas.append(os.path.dirname(os.path.abspath(nb)))
    candidatas.append(os.getcwd())
    for base in candidatas:
        carpeta = Path(base)
        for _ in range(7):
            if (carpeta / "lib" / "robomat.py").exists():
                return carpeta
            carpeta = carpeta.parent
    return None


if EN_COLAB:
    from google.colab import drive
    drive.mount("/content/drive")
    RAIZ = Path("/content/drive/MyDrive") / CARPETA_MATERIAL
    faltantes = []
    reusados = []
    for relativa in ARCHIVOS:
        destino = RAIZ / relativa
        destino.parent.mkdir(parents=True, exist_ok=True)
        try:
            with urllib.request.urlopen(f"{ORIGEN}/{relativa}", timeout=60) as respuesta:
                destino.write_bytes(respuesta.read())
        except urllib.error.HTTPError as error:
            # Si el archivo ya estaba en el Drive, se usa ese; si no, se anota
            # para avisar con claridad en vez de reventar con un 404 pelón.
            if destino.exists():
                reusados.append(relativa)
            else:
                faltantes.append(f"{relativa} (error {error.code})")
    if faltantes:
        raise RuntimeError(
            "El material del curso está incompleto en la rama pública del "
            "repositorio: no se pudo descargar " + ", ".join(faltantes) +
            ". Este cuaderno va un paso adelante del repositorio: avisa al "
            "profesor para que publique los archivos que faltan.")
    print(f"Material del curso actualizado desde GitHub: "
          f"{len(ARCHIVOS) - len(reusados)} archivos descargados.")
    if reusados:
        print("El repositorio todavía no tiene estos archivos, así que se usó "
              "la copia que ya estaba en tu Drive: " + ", ".join(reusados))
else:
    RAIZ = _raiz_local()

if RAIZ is None:
    raise RuntimeError("No encuentro el material del curso: abre el cuaderno desde la carpeta notebooks/.")

# Al volver a correr esta celda, Python seguiría usando los módulos que ya
# importó antes: se invalidan para que se lea el código tal como está ahora.
for _nombre in [n for n in list(sys.modules)
                if n.split(".")[0] in ("reporte", "graficos", "pantalla", "robomat")]:
    del sys.modules[_nombre]

sys.path.insert(0, str(RAIZ / "lib"))
from graficos import laboratorio  # noqa: E402

print("✅ Material listo. Este cuaderno no califica nada: es tu banco de celdas.")
'''

TITULO_05A = """
# 🧰 Cuaderno 05a · Banco de celdas para tu proyecto

Este cuaderno **no se califica**. Es una caja de herramientas: celdas listas
para calcular, para copiar y para cambiar por tus datos. El reporte se hace con
la guía del [cuaderno 05b](https://github.com/ITH-MGL-MN/U5_derivadas_integrales_EDO/blob/main/notebooks/U5_05b_Guia_del_Reporte.ipynb) y se entrega en Google Classroom.

**Cómo se usa**

1. Busca la sección del método que necesitas.
2. Copia la celda (o cámbiale las líneas marcadas con `# ← tus datos`).
3. Ejecútala: la celda imprime el número y, cuando tiene sentido, dibuja la
   figura.
4. Lleva el número y la figura a tu reporte. **No copies las celdas al
   reporte**: en el reporte va el resultado, la gráfica y la explicación.

**Qué hay aquí**

| Sección | Métodos | Para qué te sirve |
|---|---|---|
| 2 | datos y diagnóstico rápido | ver qué tienes antes de calcular |
| 3 | derivación | velocidad o aceleración desde un sensor |
| 4 | integración | distancia, energía, área, ISE |
| 5 | raíces | cuándo llega a un valor, parámetros que igualan algo |
| 6 | interpolación | medir en instantes que no coinciden con tus muestras |
| 7 | sistemas lineales y ajuste | modelos, curvas, parámetros |
| 8 | ecuaciones diferenciales | simular el sistema y saber si es rígido |
| 9 | gráficas para el reporte | cajas, animación, tablas |

> **Lo que no está aquí**: la teoría. La teoría está en los cuadernos 01 a 04 y
> en las guías de `docs/guias/`. Este cuaderno solo calcula.
"""

DATOS_05A = '''
#@title 📥 2 · Tus datos
# Cambia estas dos líneas por tus datos. Sirve cualquier par de columnas que
# midas: tiempo y señal. Aquí va un ejemplo inventado para que la celda corra.
import numpy as np

t = np.linspace(0.0, 5.0, 501)                      # ← tus tiempos, en segundos
y = 2.0 * (1.0 - np.exp(-t / 1.5))                  # ← tu señal, en sus unidades

print(f"{t.size} muestras, de t = {t[0]:g} a t = {t[-1]:g}")
print(f"paso medio = {np.mean(np.diff(t)):.4g}, paso mínimo = {np.min(np.diff(t)):.4g}")
print(f"uniforme: {np.allclose(np.diff(t), np.mean(np.diff(t)))}")
'''

DERIVACION_05A = '''
#@title 📉 3 · Derivación
# Atrás, centrada y filtrada. La centrada es más exacta; la de atrás es la única
# que puede correr en tiempo real. Filtra ANTES de derivar si hay ruido.
import numpy as np
import plotly.graph_objects as go


def derivada_atras(t, y, i):
    """Diferencia hacia atrás: causal, sirve en un lazo de tiempo real."""
    return (y[i] - y[i - 1]) / (t[i] - t[i - 1])


def derivada_centrada(t, y, i):
    """Diferencia centrada: más exacta, pero necesita el dato siguiente."""
    return (y[i + 1] - y[i - 1]) / (t[i + 1] - t[i - 1])


def filtrar_media_movil(y, ventana):
    """Media móvil de `ventana` muestras, del mismo tamaño que la señal."""
    return np.convolve(y, np.ones(ventana) / ventana, mode="same")


atras = [derivada_atras(t, y, i) for i in range(1, len(t))]
centrada = [derivada_centrada(t, y, i) for i in range(1, len(t) - 1)]
suave = filtrar_media_movil(y, 15)
centrada_filtrada = [derivada_centrada(t, suave, i) for i in range(1, len(t) - 1)]

figura = go.Figure()
figura.add_trace(go.Scatter(x=t[1:], y=atras, name="atrás"))
figura.add_trace(go.Scatter(x=t[1:-1], y=centrada, name="centrada"))
figura.add_trace(go.Scatter(x=t[1:-1], y=centrada_filtrada, name="centrada + filtro"))
figura.update_layout(template="plotly_white", xaxis_title="t (s)", yaxis_title="dy/dt",
                     legend=dict(orientation="h", y=1.08), height=420)
figura.show()

DERIVADAS = {"atras": atras, "centrada": centrada, "centrada_filtrada": centrada_filtrada}
'''

INTEGRACION_05A = '''
#@title ∫ 4 · Integración
# Izquierda, derecha, punto medio, trapecio y Simpson. Con paso uniforme, el
# trapecio y Simpson son los que valen la pena; con paso irregular, el trapecio
# con el ancho de cada intervalo.
import numpy as np
from scipy.integrate import simpson

anchos = np.diff(t)


def integral_izquierda(t, y):
    """Regla de la izquierda: toma el valor del inicio de cada intervalo."""
    return float(np.sum(y[:-1] * np.diff(t)))


def integral_derecha(t, y):
    """Regla de la derecha: toma el valor del final de cada intervalo."""
    return float(np.sum(y[1:] * np.diff(t)))


def integral_trapecio(t, y):
    """Trapecio: promedio de los extremos por el ancho de cada intervalo."""
    return float(np.sum(0.5 * (y[:-1] + y[1:]) * np.diff(t)))


def integral_en_ventana(t, y, a, b, metodo="trapecio"):
    """Integra solo entre a y b, recortando la señal."""
    dentro = (t >= a) & (t <= b)
    funciones = {"izquierda": integral_izquierda, "derecha": integral_derecha,
                 "trapecio": integral_trapecio,
                 "simpson": lambda tt, yy: float(simpson(yy, x=tt))}
    return funciones[metodo](t[dentro], y[dentro])


print(f"{'método':10s} {'todo el intervalo':>18s} {'primeros 5 s':>14s}")
for nombre in ("izquierda", "derecha", "trapecio", "simpson"):
    print(f"{nombre:10s} {integral_en_ventana(t, y, t[0], t[-1], nombre):18.6f} "
          f"{integral_en_ventana(t, y, 0.0, min(5.0, t[-1]), nombre):14.6f}")

acumulada = np.concatenate(([0.0], np.cumsum(0.5 * (y[:-1] + y[1:]) * anchos)))
INTEGRALES = {"trapecio_total": integral_trapecio(t, y), "acumulada": acumulada}
'''

RAICES_05A = '''
#@title 🎯 5 · Raíces
# Para responder "¿en qué instante llega a este valor?" o "¿qué parámetro hace
# que se cumpla esto?". Aquí, sobre una función cualquiera.
import numpy as np
from scipy.optimize import brentq, fsolve


def f(x):
    """Función de prueba: cámbiala por la tuya."""
    return x**3 - 2.0 * x - 5.0


def biseccion(f, a, b, tolerancia=1e-10, maximo=200):
    """Bisección: parte el intervalo a la mitad hasta que el signo cambia de tan poco."""
    if f(a) * f(b) > 0:
        raise ValueError("los extremos deben tener signos opuestos")
    for _ in range(maximo):
        medio = 0.5 * (a + b)
        if abs(f(medio)) < tolerancia or 0.5 * (b - a) < tolerancia:
            return medio
        if f(a) * f(medio) < 0:
            b = medio
        else:
            a = medio
    return 0.5 * (a + b)


def newton_raphson(f, x0, derivada=None, tolerancia=1e-10, maximo=100):
    """Newton-Raphson: usa la pendiente para caer rápido en la raíz."""
    x = x0
    for _ in range(maximo):
        pendiente = derivada(x) if derivada else (f(x + 1e-8) - f(x - 1e-8)) / 2e-8
        if abs(pendiente) < 1e-14:
            break
        nuevo = x - f(x) / pendiente
        if abs(nuevo - x) < tolerancia:
            return nuevo
        x = nuevo
    return x


raiz = {"biseccion": biseccion(f, 2.0, 3.0),
        "newton": newton_raphson(f, 2.0),
        "brentq": brentq(f, 2.0, 3.0),
        "fsolve": float(fsolve(f, 2.0)[0])}
for nombre, valor in raiz.items():
    print(f"{nombre:10s} x = {valor:.12f}   f(x) = {f(valor):.2e}")
RAICES = raiz
'''

INTERPOLACION_05A = '''
#@title 🔗 6 · Interpolación
# Para leer tu señal en instantes que no coinciden con tus muestras: sensores
# asíncronos, muestreo irregular, o comparar dos equipos que no comparten reloj.
import numpy as np
import plotly.graph_objects as go
from scipy.interpolate import CubicSpline, interp1d

# Muestras irregulares de prueba (cámbialas por las tuyas).
rng = np.random.default_rng(7)
t_muestras = np.sort(rng.uniform(0.0, 5.0, 30))
y_muestras = np.sin(t_muestras) + 0.05 * rng.normal(size=t_muestras.size)
t_consulta = np.linspace(0.0, 5.0, 300)

lineal = interp1d(t_muestras, y_muestras, kind="linear", fill_value="extrapolate")
spline = CubicSpline(t_muestras, y_muestras, extrapolate=True)

figura = go.Figure()
figura.add_trace(go.Scatter(x=t_muestras, y=y_muestras, mode="markers", name="muestras"))
figura.add_trace(go.Scatter(x=t_consulta, y=lineal(t_consulta), name="lineal"))
figura.add_trace(go.Scatter(x=t_consulta, y=spline(t_consulta), name="spline cúbico"))
figura.update_layout(template="plotly_white", xaxis_title="t (s)", yaxis_title="y",
                     legend=dict(orientation="h", y=1.08), height=420)
figura.show()

print("Valor en t = 1.234 s:")
print(f"  lineal: {float(lineal(1.234)):.6f}")
print(f"  spline: {float(spline(1.234)):.6f}")
INTERPOLADORES = {"lineal": lineal, "spline": spline}
'''

AJUSTE_05A = '''
#@title 📈 7 · Sistemas lineales y ajuste de curvas
# Un modelo es un sistema de ecuaciones; una curva ajustada es un sistema
# sobredeterminado resuelto por mínimos cuadrados.
import numpy as np
from scipy.optimize import curve_fit

# Sistema lineal: A x = b (cámbialo por el tuyo).
A = np.array([[4.0, -1.0], [-1.0, 4.0]])
b = np.array([1.0, 2.0])
x = np.linalg.solve(A, b)
print(f"solución del sistema: {np.round(x, 6)}   residual: {np.max(np.abs(A @ x - b)):.2e}")

# Ajuste de una curva con una función con sentido físico.
def modelo(t, k, tau):
    """Respuesta de primer orden: se acerca a k con constante de tiempo tau."""
    return k * (1.0 - np.exp(-t / tau))


t_datos = np.linspace(0.0, 5.0, 40)
y_datos = modelo(t_datos, 2.5, 1.2) + 0.05 * np.random.default_rng(3).normal(size=t_datos.size)
(parametros, _) = curve_fit(modelo, t_datos, y_datos, p0=[1.0, 1.0])
print(f"parámetros ajustados: k = {parametros[0]:.4f}, tau = {parametros[1]:.4f}")

# Recta por mínimos cuadrados (la versión lineal, con polyfit).
pendiente, ordenada = np.polyfit(t_datos, y_datos, 1)
AJUSTES = {"sistema": x, "k": parametros[0], "tau": parametros[1],
           "recta": (pendiente, ordenada)}
'''

EDO_05A = '''
#@title 🧮 8 · Ecuaciones diferenciales
# Un paso de Euler a mano (para el lazo de tiempo real), RK4 y el integrador de
# la librería. Abajo se compara el costo, que es lo que decide en un reporte.
import numpy as np
from scipy.integrate import solve_ivp


def f(t, y):
    """PVI de prueba: cámbialo por tu sistema."""
    return -2.0 * y + np.sin(t)


def euler_paso(f, t, y, h):
    """Un paso de Euler: lo que cabe en un microcontrolador."""
    return y + f(t, y) * h


def rk4_paso(f, t, y, h):
    """Un paso de RK4: cuatro evaluaciones y orden cuatro."""
    k1 = f(t, y)
    k2 = f(t + h / 2, y + k1 * h / 2)
    k3 = f(t + h / 2, y + k2 * h / 2)
    k4 = f(t + h, y + k3 * h)
    return y + (k1 + 2 * k2 + 2 * k3 + k4) * h / 6


# Lazo de paso fijo.
h = 1e-3
t_lazo = np.arange(0.0, 5.0 + h, h)
y_lazo = np.zeros(t_lazo.size)
for i in range(t_lazo.size - 1):
    y_lazo[i + 1] = euler_paso(f, t_lazo[i], y_lazo[i], h)

# Integrador con método a elección: cámbialo por "BDF" o "Radau" si sospechas rigidez.
solucion = solve_ivp(f, [0.0, 5.0], [y_lazo[0]], method="RK45", t_eval=t_lazo)
print(f"lazo de Euler: y(5) = {y_lazo[-1]:.6f}")
print(f"integral: p{'RK45':6s} y(5) = {solucion.y[0][-1]:.6f}   nfev = {solucion.nfev}   status = {solucion.status}")
print(f"el lazo costó {t_lazo.size - 1} evaluaciones")

# Diagnóstico de rigidez de un sistema lineal: separación de autovalores.
J = np.array([[-500.0, 0.0], [0.0, -2.0]])
autovalores = np.linalg.eigvals(J)
print(f"autovalores {np.round(autovalores.real, 2)}  cociente {abs(autovalores.real.max() / autovalores.real.min()):,.0f}")
EDO_LAB = laboratorio("solvers")
'''

GRAFICAS_05A = '''
#@title 📊 9 · Gráficas para el reporte
# Dos cosas que se piden siempre y que casi nadie sabe hacer: la caja que
# compara métodos y la animación de la trayectoria. Las dos van al reporte.
import numpy as np
import plotly.graph_objects as go

# --- Cajas: el mismo método corriendo con varios ruidos -------------------
ruido = np.linspace(0.0, 0.1, 40)
errores = {"Euler": [], "RK4": [], "BDF": []}
for escala in ruido:
    errores["Euler"].append(0.5 + escala * 10)
    errores["RK4"].append(0.01 + escala * 0.4)
    errores["BDF"].append(0.02 + escala * 0.6)

figura = go.Figure()
for nombre, valores in errores.items():
    figura.add_trace(go.Box(y=valores, name=nombre, boxpoints="all", jitter=0.3))
figura.update_layout(template="plotly_white", yaxis_title="error final", height=420,
                     title="Distribución del error con 40 niveles de ruido")
figura.show()

# --- Animación: un punto siguiendo una trayectoria -----------------------
# En el reporte va como GIF; en el cuaderno se ve con el botón de play.
tiempo = np.linspace(0.0, 2.0 * np.pi, 60)
x_tray = np.cos(tiempo)
y_tray = np.sin(tiempo)

figura = go.Figure(
    data=[go.Scatter(x=x_tray, y=y_tray, mode="lines", line=dict(color="#cccccc")),
          go.Scatter(x=[x_tray[0]], y=[y_tray[0]], mode="markers",
                     marker=dict(size=16, color="#d62728"))],
    layout=go.Layout(template="plotly_white", xaxis=dict(range=[-1.2, 1.2]),
                     yaxis=dict(range=[-1.2, 1.2], scaleanchor="x"),
                     updatemenus=[dict(type="buttons", buttons=[
                         dict(label="▶", method="animate", args=[None])])]))
figura.frames = [go.Frame(data=[go.Scatter(x=[x_tray[k]], y=[y_tray[k]])])
                 for k in range(1, x_tray.size)]
figura.show()

# --- Tabla en markdown, lista para pegar ---------------------------------
print("| Método | Error final |")
print("|---|---|")
for nombre, valores in errores.items():
    print(f"| {nombre} | {np.mean(valores):.4f} |")
'''


# Material que necesita el cuaderno del reporte: la caja de herramientas y los
# datos fijos del caso, para que todos vean los mismos números.
ARCHIVOS_DEL_REPORTE = (
    "lib/robomat.py",
    "lib/graficos.py",
    "lib/pantalla.py",
    "lib/reporte/__init__.py",
    "lib/reporte/modelo.py",
    "lib/reporte/mediciones.py",
    "lib/reporte/derivacion.py",
    "lib/reporte/integracion.py",
    "lib/reporte/interpolacion.py",
    "lib/reporte/ajuste.py",
    "lib/reporte/graficas.py",
    "lib/reporte/tablas.py",
    "lib/reporte/informe.py",
    "lib/reporte/animacion.py",
    "lib/reporte/montecarlo.py",
    "lib/reporte/sensores.py",
    "lib/reporte/componentes.py",
    "datos/seguidor_linea/mediciones.csv",
)


def _entorno_libre(archivos: tuple = ("lib/robomat.py", "lib/graficos.py",
                                      "lib/pantalla.py")) -> str:
    """Arma la celda 1.1 de los cuadernos que no califican.

    No descarga el motor privado ni pide cuenta: solo el material de `lib/` y,
    si se pide, los datos del caso.

    Args:
        archivos: rutas relativas a la raíz del repositorio.

    Returns:
        str: el código de la celda.
    """
    lista = "(" + ", ".join(f'"{ruta}"' for ruta in archivos) + ")"
    return ENTORNO_LIBRE.replace("@REPO@", REPO).replace("@ARCHIVOS@", lista)


def cuaderno_05a():
    """Arma el banco de celdas del proyecto final (no califica nada)."""
    cuaderno = _nuevo("Banco de celdas para el proyecto")
    celdas = [
        _md(_rellena(TITULO_05A)),
        _py(_entorno_libre()),
        _md("""
## 2 · Tus datos

Todo empieza por dos columnas: el tiempo y la señal. Cárgalas aquí y revisa si
el muestreo es uniforme, porque de eso depende qué método puedes usar después.
"""),
        _py(DATOS_05A),
        _md("""
## 3 · Derivación

Cuaderno 01 y [guía de derivación](https://github.com/ITH-MGL-MN/U5_derivadas_integrales_EDO/blob/main/docs/guias/catalogo_01_derivacion.md).
"""),
        _py(DERIVACION_05A),
        _md("""
## 4 · Integración

Cuaderno 02 y [guía de integración](https://github.com/ITH-MGL-MN/U5_derivadas_integrales_EDO/blob/main/docs/guias/catalogo_02_integracion.md).
"""),
        _py(INTEGRACION_05A),
        _md("""
## 5 · Raíces

Unidad 2 del curso. Sirve para responder "¿en qué instante llega?" y para
despejar el parámetro que hace que algo se cumpla.
"""),
        _py(RAICES_05A),
        _md("""
## 6 · Interpolación

Unidad 4 del curso. Es la que necesitas cuando tus muestras no caen en los
instantes que te interesan.
"""),
        _py(INTERPOLACION_05A),
        _md("""
## 7 · Sistemas lineales y ajuste de curvas

Unidades 3 y 5. Un modelo es un sistema; una curva ajustada es un sistema
sobredeterminado.
"""),
        _py(AJUSTE_05A),
        _md("""
## 8 · Ecuaciones diferenciales

Cuadernos 03 y 04, y [guía de EDO multipaso y rigidez](https://github.com/ITH-MGL-MN/U5_derivadas_integrales_EDO/blob/main/docs/guias/catalogo_04_edo_multipaso.md).
"""),
        _py(EDO_05A),
        _md("""
## 9 · Gráficas que se piden en un reporte

La caja que compara métodos y la animación de la trayectoria. Las dos van al
reporte; la animación se entrega como GIF.
"""),
        _py(GRAFICAS_05A),
        _md("""
## 10 · Qué sigue

El reporte no se hace aquí: se hace con la guía del
[cuaderno 05b](https://github.com/ITH-MGL-MN/U5_derivadas_integrales_EDO/blob/main/notebooks/U5_05b_Guia_del_Reporte.ipynb),
que trae el ejemplo completo sección por sección y la plantilla de LaTeX.
"""),
    ]
    cuaderno["cells"] = celdas
    marcar(cuaderno)
    return cuaderno


CODIGO_REPORTE = "https://github.com/ITH-MGL-MN/U5_derivadas_integrales_EDO/blob/main/lib/reporte"
GUIA_UNIDAD = "https://github.com/ITH-MGL-MN/U5_derivadas_integrales_EDO/blob/main/docs/guias/README.md"

TITULO_05B = f"""
# 📄 Cuaderno 05b · Guía del reporte del proyecto

Este cuaderno **no se califica**. Es el **ejemplo perfecto** de un reporte del
proyecto final, sección por sección, con las figuras y tablas ya hechas.

La idea es simple: cada sección del reporte que vas a entregar aparece aquí con
su texto, su figura y la celda que la produce. Tú cambias el caso, no la
estructura.

**Lo que sí tienes que hacer tú**: elegir tu caso, correr las celdas con tus
datos y escribir tu interpretación. **Lo que no**: programar el método ni pelear
con una gráfica.

| Documento | Para qué |
|---|---|
| Este cuaderno | aprender la estructura y ver el estándar de calidad |
| [Reporte en LaTeX](https://github.com/ITH-MGL-MN/U5_derivadas_integrales_EDO/tree/main/reporte) | plantilla con el ejemplo ya escrito |
| [Banco de celdas (05a)](https://github.com/ITH-MGL-MN/U5_derivadas_integrales_EDO/blob/main/notebooks/U5_05a_Banco_de_Celdas.ipynb) | celdas sueltas para tu propio caso |
| [Lineamientos y rúbrica](https://github.com/ITH-MGL-MN/U5_derivadas_integrales_EDO/blob/main/docs/proyecto/lineamientos.md) | qué se evalúa y cuánto vale |
| [Guías de los métodos]({GUIA_UNIDAD}) | el catálogo de cada método, con su equivalente en Python y MATLAB |
"""

COMO_USAR_05B = """
## 0 · Cómo usar esta guía

Cada bloque de markdown de aquí abajo **es** una sección del reporte; la celda
que le sigue la produce. La columna del medio dice en qué sección del reporte
cae.

| Sección del reporte | Celda | Qué produce |
|---|---|---|
| 1 · Introducción y planteamiento | 1.1 | diagrama de flujo del problema |
| 2.1 · Ecuaciones y parámetros | 2.1 | tabla de parámetros y diagnóstico de rigidez |
| 2.1 · Componentes del robot | 2.1.0 | esquema del robot y del sensor |
| 2.2 · Cadena de métodos | — | tabla (texto) |
| 2.3 · Criterio ingenieril | — | las cuatro preguntas contestadas |
| 2.4 · Métodos que no se ven | — | tabla (texto) |
| 3 · Implementación | 3.1 | enlaces al código |
| 4.1 · Sensores | 4.1 | señal medida y su tabla |
| 4.2 · Derivada filtrada | 4.2 | figura y tabla de error |
| 4.3 · Interpolación asíncrona | 4.3 | figura y tabla |
| 4.4 · Integral en la ventana | 4.4 | tabla de las cuatro reglas |
| 4.5 · Rigidez | 4.5 | tabla de evaluaciones |
| 4.6 · Identificación del sistema | 4.6 | figura de ajuste y tabla |
| 4.7 · Control digital | 4.7 | barrido del periodo y trayectoria |
| 4.8 · Animación | 4.8 | animación y GIF |
| 4.9 · Comparación estadística | 4.9 | cajas, intervalo y prueba |
| 4.10 · Actuador real | 4.10 | tabla del costo de suponer la rueda instantánea |
| 5 · Conclusiones | — | veredicto (impersonal) + una subsección por integrante |
| 6 · Uso de IA | — | qué te ayudó la herramienta y qué revisaste |
| 7 · Referencias | — | texto |

> **Aviso honesto**: este ejemplo está hecho para un equipo de 5 a 8 integrantes.
> Si tu equipo es más chico, al final hay una sección que dice **qué quitar** sin
> que el reporte pierda sentido.

**Cómo se pinta la salida.** Todo lo que ves aquí sale con `reporte.informe`, no
con `print`: `informe.seccion("...")` para un encabezado, `informe.datos({...})`
para una tabla de concepto y valor, `informe.tabla(encabezados, filas)` para una
de varias columnas, `informe.ecuacion("...")` para una ecuación y
`informe.nota("...")` para una nota al margen. Usa las mismas cinco funciones en
tu cuaderno: en Colab las tablas se ven como tablas y no como texto con barras.

**Si un cambio del material te da un error raro** (`argumento inesperado`,
`no existe el atributo`, un tipo de dato que no cuadra), casi siempre es código
viejo en memoria. Vuelve a correr la celda 1.1 —que descarga la versión más
reciente— y después la celda que falló. Si el error sigue, reinicia el entorno:
*Entorno de ejecución ▸ Reiniciar sesión* en Colab, o el botón *Restart* en VS
Code. Los cuadernos guardan los módulos ya importados y no los recargan solos.
"""

SECCION_1_05B = """
## 1 · Introducción y planteamiento del caso

### 1.1 Contexto de ingeniería

Un robot móvil de tracción diferencial debe seguir una pista en forma de
estadio: un rectángulo de 1 m por 0.5 m cerrado con dos semicírculos, mientras
transporta una carga. Cada rueda la mueve un motor de corriente directa con su
propio encoder, y un sensor de línea mide qué tan lejos va del trazado. Los
encoders no entregan una señal limpia ni periódica, y el controlador corre en un
microcontrolador que solo ve el mundo cada 20 ms.

El objetivo del reporte no es el robot: es **decidir qué métodos numéricos hacen
falta y justificar por qué**. El robot es el escenario que obliga a usarlos
todos.

### Diagrama de flujo del problema

*Figura 1.1. Cadena del proyecto: cada bloque es una etapa; debajo, la unidad
del curso que la resuelve y, en gris, los métodos de otras unidades que quedan
dentro de las funciones ya implementadas. La produce la celda
siguiente.*

**Objetivo y alcance.** Simular el seguidor, medir su desempeño, identificar su
modelo y decidir, con evidencia cuantitativa, qué métodos se dejarían en
operación. Alcance: derivación, integración, interpolación, ajuste de curvas,
ecuaciones diferenciales (con diagnóstico de rigidez) y un lazo de control
digital.
"""

CODIGO_FLUJO = '''
#@title 🗺️ 1.1 · Diagrama de flujo del problema
# Se dibuja con Plotly para que quede nítido en el PDF.
import plotly.graph_objects as go

etapas = [
    (0.5, 3.0, "Sensor<br>encoder + línea"),
    (2.5, 3.0, "Suavizado y<br>derivada"),
    (4.5, 3.0, "Interpolación<br>asíncrona"),
    (6.5, 3.0, "EDO del<br>motor"),
    (8.5, 3.0, "Control<br>ZOH"),
]
unidades = ["Unidad 5", "Unidad 5", "Unidad 4", "Unidad 5", "Modelo propio"]
dentro = ["promedio del byte", "mínimos cuadrados<br>(unidad 3)",
          "sistema tridiagonal<br>(unidad 3)",
          "raíces (unidad 2)<br>y sistemas (unidad 3)", "tangente inversa"]

figura = go.Figure()
for x, y, texto in etapas:
    figura.add_shape(type="rect", x0=x - 0.85, x1=x + 0.85, y0=y - 0.6, y1=y + 0.6,
                     line=dict(color="#1f77b4", width=2), fillcolor="rgba(31,119,180,0.12)")
    figura.add_annotation(x=x, y=y, text=texto, showarrow=False, font=dict(size=12))
for x, unidad in zip([0.5, 2.5, 4.5, 6.5, 8.5], unidades):
    figura.add_annotation(x=x, y=2.15, text=unidad, showarrow=False,
                          font=dict(size=10, color="#666666"))
# Debajo de la unidad, los métodos de otras unidades que van dentro de las
# funciones ya implementadas: nadie los vuelve a programar, pero se usan.
for x, oculto in zip([0.5, 2.5, 4.5, 6.5, 8.5], dentro):
    figura.add_annotation(x=x, y=1.55, text=oculto, showarrow=False,
                          font=dict(size=8, color="#999999"))
for x in (1.35, 3.35, 5.35, 7.35):
    figura.add_annotation(x=x + 0.3, y=3.0, ax=x, ay=3.0, axref="x", ayref="y",
                          text="", showarrow=True, arrowhead=2, arrowcolor="#888888")
figura.update_layout(template="plotly_white", height=360, showlegend=False,
                     xaxis=dict(visible=False, range=[-0.7, 9.7]),
                     yaxis=dict(visible=False, range=[1.3, 3.9]),
                     margin=dict(l=10, r=10, t=20, b=10))
figura.show()

DIAGRAMA = "figuras/flujo.png"
'''

SECCION_2_05B = """
## 2 · Modelo matemático y justificación metodológica

### 2.1 Ecuaciones gobernantes y parámetros

El motor de cada rueda se describe con dos ecuaciones acopladas: la eléctrica y
la mecánica.

$$L\\,\\frac{\\mathrm{d}i}{\\mathrm{d}t} = V - R\\,i - K_e\\,\\omega$$

$$J\\,\\frac{\\mathrm{d}\\omega}{\\mathrm{d}t} = K_t\\,i - b\\,\\omega - T_L$$

El robot, con tracción diferencial, se mueve según

$$\\frac{\\mathrm{d}x}{\\mathrm{d}t} = v\\cos\\theta, \\qquad \\frac{\\mathrm{d}y}{\\mathrm{d}t} = v\\sin\\theta, \\qquad \\frac{\\mathrm{d}\\theta}{\\mathrm{d}t} = u$$

donde $u$ es la corrección de rumbo que calcula el controlador. La pista es un
estadio de largo recto $L$ y radio $R_p$ en los extremos, así que el error
lateral vale por partes: la distancia al recto menos $R_p$ cuando va por el tramo
recto, y la distancia al centro del semicírculo menos $R_p$ cuando va por las
curvas,

$$e(x,y) = \\begin{cases} |y| - R_p, & |x| \\le L/2 \\\\ \\sqrt{(|x| - L/2)^2 + y^2} - R_p, & |x| > L/2 \\end{cases}$$

Con un círculo la curvatura sería constante y el robot solo tendría que girar
siempre igual; con un estadio pasa de no girar en los rectos a girar a razón
$v_0/R_p = 1.2$ rad/s en las curvas, y ahí está lo difícil.

**Los parámetros.** La tabla de abajo los lista y agrega el diagnóstico: es el
paso que casi nadie hace y que decide el resto del reporte.
"""

CODIGO_2_1 = '''
#@title 📐 2.1 · Parámetros y diagnóstico de rigidez
from reporte import informe, modelo

rigido, tau_e, tau_m = modelo.es_rigido()

informe.seccion("Diagnóstico de rigidez")
informe.datos({
    "Constante eléctrica $L/R$": f"{tau_e * 1e3:.3f} ms",
    "Constante mecánica $J/b$": f"{tau_m:.3f} s",
    "Razón entre las dos": f"{tau_m / tau_e:,.0f}",
    "¿Es rígido?": "sí" if rigido else "no",
})

informe.seccion("Parámetros del motor")
informe.datos({clave: f"{valor:g}" for clave, valor in modelo.MOTOR.items()},
              encabezados=("Parámetro", "Valor"))

informe.seccion("Parámetros del robot y del lazo")
informe.datos({clave: f"{valor:g}" for clave, valor in modelo.ROBOT.items()},
              encabezados=("Elemento", "Valor"))

informe.datos({"Periodo de control $T_s$": f"{modelo.CONTROL['Ts'] * 1e3:.0f} ms"})
PARAMETROS = {"rigido": rigido, "tau_e": tau_e, "tau_m": tau_m}
'''

COMPONENTES_05B = """
### 2.1.0 ¿Qué es cada cosa? El robot, pieza por pieza

En el reporte se habla de "el motor", "la tira", "el chasis". Si el lector no
ubica esas piezas, las ecuaciones no le dicen nada. Estas dos figuras son el
mapa.

La primera es el robot completo: la planta (quién es quién) y el perfil (las
cotas que sí importan). La segunda es el sensor: por qué un fototransistor
devuelve 1 o 0, y cómo ocho bits se convierten en un error lateral.

**Las nueve piezas, una por una:**

1. **Chasis** — la placa base; su ancho fija la separación entre las ruedas.
2. **Motorreductor de CD de 6 V** — gira la rueda; el reductor aporta el par.
3. **Encoder en cuadratura** — cuenta las vueltas del eje. *Esa* es la medición.
4. **Rueda motriz** de radio $r$ — convierte el giro en avance, $v = \\omega r$.
5. **Tira de 8 fototransistores** — mira la línea. De ahí sale el error.
6. **Placa controladora** — microcontrolador y puente H; corre el lazo.
7. **Batería** — alimenta los motores y la electrónica ($V = 6$ V).
8. **Rueda loca** — tercer punto de apoyo; no tracciona ni mide.
9. **Línea negra** — la pista de 1 m por 0.5 m con extremos semicirculares.

Los esquemas son **dibujos propios**: por eso las cotas son exactamente las del
modelo y no hay que pedir permiso para publicarlos.

> **Curiosidad, no requisito.** Los dos esquemas del reporte no son imágenes:
> están dibujados con *código* dentro del LaTeX, con una herramienta que se llama
> **TikZ**. Por eso salen con la letra del documento y las medidas nunca se
> desincronizan del modelo. No necesitas aprenderlo.
>
> Si algún día quieres una figura así, pídesela a una IA —
> *"dibuja en TikZ un rectángulo de 120 por 60 mm con dos ruedas a 75 mm del
> centro y acótalo"*— y **revisa que las medidas coincidan con tus parámetros**.
> Eso es lo que se aprende; la herramienta da igual.
>
> Lo normal, y lo que te recomiendo, es hacerla en Python y guardarla vectorial:
>
> ```python
> figura.savefig("mi_figura.pdf")   # PDF = vectorial, no se pixelea al imprimir
> ```
>
> y en el `.tex`: `\\includegraphics[width=\\textwidth]{mi_figura.pdf}`. Si la
> guardas como `.png` a 72 dpi se va a ver borrosa; ahí se pierden puntos.

En el cuaderno las figuras se hacen con matplotlib (Colab no compila LaTeX), pero
salen de los mismos parámetros que el TikZ del reporte: una prueba automática
compara las dos versiones contra `modelo.ROBOT`.

Si prefieres **fotografías reales**, hay que citarlas: las del hardware de
referencia están en
[`reporte/img/fotos/`](https://github.com/ITH-MGL-MN/U5_derivadas_integrales_EDO/tree/main/reporte/img/fotos)
y su fuente es Pololu Corporation. Regla del curso: figura ajena → siempre
fuente y cita; figura propia → no se pone "fuente: elaboración propia".

**De la pieza al parámetro.** Esta es la traducción que necesitas para escribir
la tabla de parámetros de tu reporte:

| Pieza | Parámetro | Valor en el ejemplo |
|---|---|---|
| Rueda motriz | radio $r$ | 30 mm |
| Par de ruedas | separación $2d$ | 150 mm |
| Tira de sensores | número $n$ | 8 fototransistores |
| Tira de sensores | paso $s_p$ | 4 mm |
| Tira de sensores | distancia al centro $s_f$ | 20 mm |
| Línea negra | ancho | 12 mm |
| Batería | tensión $V$ | 6 V |

**Equivalencia comercial.** El modelo no copia un producto, pero sus números son
los de un robot pequeño real. Si tu reporte quiere respaldarse con hardware que
existe, cita estos:

| Pieza | Producto comercial | Dimensiones |
|---|---|---|
| Chasis diferencial | [Pololu Romi Chassis Kit](https://www.pololu.com/product/3504) | $163 \\times 149 \\times 70$ mm, 160 g |
| Motor de CD 6 V con encoder | [Pololu 25D, 47:1, con encoder de 48 CPR](https://www.pololu.com/product/4825) | $\\varnothing 25 \\times 67$ mm, 95–110 g |
| Rueda | [Pololu Wheel 60×8 mm](https://www.pololu.com/product/1420) | $\\varnothing 60 \\times 8$ mm, 11.3 g |
| Tira de reflectancia | [Pololu QTR-8RC](https://www.pololu.com/docs/pdf/0j12/qtr-8x.pdf) | $74.9 \\times 12.7 \\times 3.2$ mm, 3.09 g |

Dos honestidades que conviene escribir en el reporte: la tira comercial estándar
separa sus sensores $9.525$ mm y el modelo usa 4 mm (versión de alta densidad);
y la tira va montada más adelante de los $s_f = 20$ mm del modelo, porque un
sensor más alejado del centro anticipa la curva y haría el lazo más fácil de lo
que es.
"""

CODIGO_COMPONENTES_05B = '''
#@title 🔧 2.1.0 · El robot, pieza por pieza
import matplotlib.pyplot as plt
from reporte import componentes

# 1) Planta y perfil, con los nueve componentes numerados.
componentes.mapa_del_robot()
plt.show()

# 2) El sensor: el par LED/fototransistor y la tira de 8 con su byte.
componentes.detalle_del_sensor()
plt.show()

# La lista de los nueve números vive en el código, no en un dibujo:
for numero, texto in componentes.LEYENDA:
    print(f"{numero}. {texto}")

# Si tu caso es otro robot, cambia los valores en modelo.ROBOT y estas figuras
# se redibujan solas: no hay nada dibujado "a mano" aquí.
'''

SENSOR_PASO_05B = """
### 2.1.1 De dónde sale la lectura del sensor (paso a paso)

La información con la que el robot sigue la línea no es magia: sale de **8
fototransistores** en una tira delante del robot. Todo está en
[`lib/reporte/sensores.py`](https://github.com/ITH-MGL-MN/U5_derivadas_integrales_EDO/blob/main/lib/reporte/sensores.py),
y la celda siguiente lo recorre función por función:

1. **`posiciones(x, y, theta)`** — coloca cada sensor en el mundo. La tira va
   perpendicular al rumbo, a 2 cm del centro, con 4 mm entre sensor y sensor.
2. **`leer_bits(...)`** — cada sensor vale 1 si la línea (el estadio de 1 m por
   0.5 m) pasa debajo de él, 0 si no.
3. **`byte(bits)`** — los 8 bits forman un número de 0 a 255.
4. **`error_desde_bits(bits)`** — el error es el **centroide** de los sensores
   encendidos, pasado a metros. Si ninguno está encendido, la línea se perdió.

El robot **solo** conoce ese byte y ese error. Lo demás (el error real de
`modelo.error_de_linea`) es la verdad de la simulación, que sirve para medir qué
tan bien va, pero que el robot nunca ve.
"""

CODIGO_SENSOR_05B = '''
#@title 🔬 2.1.1 · El sensor, función por función
from reporte import informe, modelo, sensores

# Posición de prueba: sobre el tramo recto inferior, 4 mm por dentro de la línea.
# (El robot arranca 20 cm afuera; ahí no ve nada y el byte vale cero.)
x, y, theta = 0.0, -0.246, 0.0

# 1) Dónde está cada sensor en el mundo.
informe.seccion("1 · Dónde está cada sensor, en metros")
sx, sy = sensores.posiciones(x, y, theta)
informe.datos({f"sensor {k}": f"({px:.4f}, {py:.4f})"
               for k, (px, py) in enumerate(zip(sx, sy))})

# 2) Qué lee cada uno (1 = línea debajo, 0 = no) y el byte que forman.
informe.seccion("2 · Qué lee cada uno: 1 si la línea pasa debajo")
bits = sensores.leer_bits(x, y, theta)
byte = sensores.byte(bits)
informe.datos({"bits": f"`{bits.tolist()}`",
               "byte": f"`{byte}` = `{byte:08b}`"})

# 3) El error, como centroide de los encendidos.
informe.seccion("3 · El error, como centroide de los encendidos")
e_leido = sensores.error_desde_bits(bits)
e_real = float(modelo.error_de_linea(x, y))
informe.datos({
    "error que ve el robot (cuantizado)":
        "no ve la línea" if e_leido is None else f"{e_leido:+.4f} m",
    "error real (la verdad)": f"{e_real:+.4f} m",
})

# 4) Y una prueba de la pérdida: 20 cm afuera, como en el arranque.
informe.seccion("4 · Y 20 cm afuera, como en el arranque")
lejos = sensores.leer(modelo.ROBOT["x0"], modelo.ROBOT["y0"],
                      modelo.ROBOT["theta0"])
informe.datos({"bits": f"`{lejos['bits'].tolist()}`",
               "byte": f"`{lejos['byte']}`",
               "error": "no ve la línea" if lejos["e"] is None else f"{lejos['e']:+.4f} m"})
'''

CADENA_05B = """
### 2.2 Cadena de métodos numéricos seleccionados

No se eligen sueltos: se eligen porque el anterior deja el problema planteado.

| Etapa | Método | Por qué ese |
|---|---|---|
| Medición | muestreo irregular + ruido simulado | es lo que entrega un encoder real |
| Suavizado | media móvil y Savitzky-Golay | el ruido se amplifica al derivar |
| Derivada | diferencia hacia adelante y centrada | la causal sirve en tiempo real; la centrada es más exacta |
| Interpolación | lineal, spline cúbico y Lagrange local | los dos sensores no comparten reloj |
| Integración | izquierda, derecha, trapecio y Simpson | miden la misma área con distinto error |
| EDO | RK45, BDF, Radau y LSODA | el sistema es rígido en unas condiciones y no en otras |
| Identificación | mínimos cuadrados no lineales | un modelo de primer orden explica la respuesta |
| Control | búsqueda pura + alimentación directa, con ZOH | el lazo corre a tasa fija en un microcontrolador |

### 2.3 Criterio ingenieril: las cuatro preguntas obligatorias

**1. ¿Por qué fue indispensable usar métodos numéricos?**

Porque nada del problema tiene forma cerrada útil. Las mediciones son discretas
y con ruido (no hay función que derivar), el motor es un sistema de dos
ecuaciones acopladas con dos escalas de tiempo, y el lazo de control necesita un
número cada 20 ms. Un desarrollo analítico daría una fórmula que nadie puede
evaluar con datos de un encoder.

**2. ¿Por qué se eligieron estos métodos y se descartaron otros?**

- **Derivada:** se descartó derivar sin filtrar porque el ruido se amplifica
  como $1/h$; la tabla del apartado 4.2 lo cuantifica.
- **Interpolación:** se descartó el polinomio de Lagrange global porque oscila y
  se desborda con 300 muestras; se usó Lagrange local solo como comparación.
- **Integración:** se descartó Simpson sobre los datos del encoder porque el
  muestreo es irregular y Simpson exige paso uniforme.
- **EDO:** se descartó RK45 en el escenario rígido porque el paso lo impone la
  estabilidad, no la precisión; ahí gana BDF.
- **Control:** se descartó sintonizar a mano porque el modelo ya da las
  ganancias: alimentación directa de la curvatura más corrección proporcional.

**3. ¿Cómo se adaptaron las herramientas base?**

Se cambiaron los parámetros físicos (el motor del ejemplo, la geometría del
robot), el periodo de muestreo del controlador y las tolerancias de los
integradores. El código base está en
[`lib/reporte/`](https://github.com/ITH-MGL-MN/U5_derivadas_integrales_EDO/tree/main/lib/reporte)
y cada función documenta qué recibe.

**4. ¿Qué significado físico tienen las tablas y gráficas?**

Cada figura del apartado 4 trae, debajo, una frase que dice qué se aprende de
ella. Ese es el trabajo del reporte: la gráfica no se explica sola.

### 2.4 Los métodos que no se ven, pero están dentro

Esta es la sección que distingue un reporte de una lista de resultados. Muchos
métodos numéricos no aparecen porque van **dentro** de otra cosa:

| Donde parece que no hay método | Qué hay dentro |
|---|---|
| `BDF` y `Radau` resuelven sistemas rígidos | en cada paso hay que resolver un **sistema de ecuaciones no lineal**: Newton-Raphson (unidad 2) con su jacobiano |
| El control de paso de `RK45` | estimar el error y **buscar** el paso que cumple la tolerancia |
| `solve_ivp` devuelve valores en instantes arbitrarios | interpolación del *dense output* (un polinomio por tramo, unidad 4) |
| El spline cúbico dibuja una curva suave | un **sistema tridiagonal** cuyas incógnitas son las segundas derivadas (unidad 3) |
| `curve_fit` ajusta la exponencial | **Gauss-Newton**: en cada iteración se resuelve un sistema lineal por QR (unidades 2 y 3) |
| `np.linalg.eigvals` saca los polos del motor | **iteración QR** sobre la matriz del sistema (unidad 3) |
| El filtro de Savitzky-Golay | un ajuste polinomial por mínimos cuadrados en cada ventana (unidad 3) |
| La búsqueda pura del controlador | una **tangente inversa** resuelta con `arctan2` |
| La prueba $t$ del Monte Carlo | medias, varianzas y cuantiles de la **distribución $t$** (estadística) |

Escribir esta tabla en el reporte demuestra que se entiende que la librería no
hace magia: hace, muy bien, lo que ya se vio en el curso. Fíjate en las unidades:
el proyecto programa las 4 y 5, pero **toca las cinco** del curso, porque las 2
y 3 viven dentro de las funciones que ya están hechas.
"""

SECCION_3_05B = f"""
## 3 · Implementación computacional

### 3.1 Arquitectura del código

El código está partido por familia de funciones, para que se encuentre por el
nombre del archivo y no haya que leer un archivo gigante:

| Archivo | Qué contiene |
|---|---|
| [`modelo.py`]({CODIGO_REPORTE}/modelo.py) | motor, cinemática, controlador, diagnóstico de rigidez y retardo del actuador |
| [`mediciones.py`]({CODIGO_REPORTE}/mediciones.py) | simulación del encoder y del sensor de línea |
| [`sensores.py`]({CODIGO_REPORTE}/sensores.py) | los 8 fototransistores: bits, byte y centroide |
| [`componentes.py`]({CODIGO_REPORTE}/componentes.py) | esquemas del robot y del sensor |
| [`derivacion.py`]({CODIGO_REPORTE}/derivacion.py) | velocidad desde conteos, filtros y error |
| [`integracion.py`]({CODIGO_REPORTE}/integracion.py) | las cuatro reglas y las integrales del caso |
| [`interpolacion.py`]({CODIGO_REPORTE}/interpolacion.py) | lineal, spline y Lagrange local |
| [`ajuste.py`]({CODIGO_REPORTE}/ajuste.py) | identificación por mínimos cuadrados |
| [`montecarlo.py`]({CODIGO_REPORTE}/montecarlo.py) | repetición con ruido y prueba pareada |
| [`graficas.py`]({CODIGO_REPORTE}/graficas.py) | figuras con el estilo del reporte |
| [`tablas.py`]({CODIGO_REPORTE}/tablas.py) | tablas en markdown |
| [`informe.py`]({CODIGO_REPORTE}/informe.py) | pinta el reporte en markdown: títulos, tablas y ecuaciones |
| [`animacion.py`]({CODIGO_REPORTE}/animacion.py) | GIF de la trayectoria |

### 3.2 Cómo se adapta cada bloque

El cuaderno llama **una línea** por figura o tabla; la explicación del método va
en el texto del reporte, no en el código. Eso es lo que pide la rúbrica: "no
pegar scripts completos sin explicación".
"""

SECCION_4_05B = """
## 4 · Resultados, simulación y análisis comparativo

Todo lo que sigue se produce con los datos del curso (los mismos para todos), así
que los números del PDF deben coincidir con los del cuaderno. Si no coinciden,
alguien cambió los parámetros.

### 4.1 La señal de los sensores

Hay dos sensores y ninguno entrega una señal limpia:

- **El encoder** da cuentas enteras en instantes irregulares (el bus no es
  periódico) y a veces cuenta un pulso de más o de menos. Se usa en la sección
  4.2 para derivar.
- **El sensor de línea** son 8 fototransistores: su lectura es un byte, y del
  byte sale un error **cuantizado** (solo unos pocos niveles, no una posición
  continua). Se explicó paso a paso en la sección 2.1.1.

La celda siguiente muestra lo que el robot **ve** (el error del byte) contra lo
que **es** (el error real). La diferencia entre las dos curvas es la
cuantización: el robot no distingue posiciones más finas que la separación entre
sensores.
"""

CODIGO_4_1 = '''
#@title 📡 4.1 · Lo que ve el robot contra la verdad
import numpy as np
import plotly.graph_objects as go
from reporte import informe, mediciones, modelo

med = mediciones.generar()
sim = modelo.simular_seguidor(30.0)

paso = np.diff(med["t"]) * 1000
informe.datos({
    "muestras del encoder": f"{med['t'].size} en {med['t'][-1]:.2f} s",
    "paso entre muestras": f"{paso.mean():.2f} ms de media, de {paso.min():.2f} a {paso.max():.2f} ms",
    "separación entre los 8 sensores": f"{modelo.ROBOT['sep_sensor'] * 1000:.0f} mm",
})

figura = go.Figure()
figura.add_trace(go.Scatter(x=sim["t"], y=sim["e_sensor"], mode="lines",
                            name="lo que ve el robot (byte)", line=dict(color="#d62728", width=1.5)))
figura.add_trace(go.Scatter(x=sim["t"], y=sim["e"], mode="lines",
                            name="error real", line=dict(color="#1f77b4", width=2)))
figura.update_layout(template="plotly_white", height=380, xaxis_title="t (s)",
                     yaxis_title="error lateral (m)", legend=dict(orientation="h", y=1.1))
figura.show()
SENSORES = {"e_final": float(sim["e"][-1]), "ise": sim["ise"]}
'''

SECCION_4_2_05B = """
### 4.2 Derivada: el ruido se amplifica

Derivar es restar dos muestras y dividir entre un paso pequeño. Si la señal
tiene ruido, esa resta amplifica el ruido: por eso se filtra **antes** de
derivar. La comparación cuantitativa es la que justifica el filtro.
"""

CODIGO_4_2 = '''
#@title 📉 4.2 · Derivada sin filtro, con media móvil y con Savitzky-Golay
from reporte import derivacion, graficas, informe, tablas

comparacion = derivacion.comparar_derivadas(med["t"], med["cuentas_izq"], med["w_exacta"])
informe.mostrar(tablas.tabla_derivadas(comparacion["errores"]))
graficas.figura_derivadas(comparacion).show()
DERIVADA = comparacion["errores"]
'''

SECCION_4_3_05B = """
### 4.3 Interpolación asíncrona

El encoder y el sensor de línea no comparten reloj: sus muestras no caen en los
mismos instantes. Para compararlos o para leer la señal en el instante en que
dispara otro sensor hay que interpolar. La pregunta es con qué.
"""

CODIGO_4_3 = '''
#@title 🔗 4.3 · Interpolación en instantes arbitrarios
import numpy as np
from reporte import graficas, informe, interpolacion

t_consulta = np.linspace(med["t"][0], med["t"][-1], 400)
valores = {m: interpolacion.en_instantes(med["t"], med["e"], t_consulta, m)
           for m in ("lineal", "spline", "lagrange")}
verdad = np.interp(t_consulta, sim["t"], sim["e"])
errores = interpolacion.error_de_interpolacion(med["t"], med["e"], t_consulta, verdad)

informe.tabla(["Método", "Error RMS (m)"],
              [[nombre, f"{valor:.6f}"] for nombre, valor in errores.items()])

graficas.figura_interpolacion(med["t"], med["e"], t_consulta, valores).show()
INTERPOLACION = errores
'''

SECCION_4_4_05B = """
### 4.4 Integral en los primeros 5 segundos

Con el error del seguidor se mide el desempeño del controlador (el ISE, integral
del error al cuadrado). Con la corriente se mediría la carga consumida. La misma
área se calcula con cuatro reglas y se comparan.
"""

CODIGO_4_4 = '''
#@title ∫ 4.4 · Cuatro reglas sobre la misma ventana
from reporte import informe, integracion, tablas

reglas = integracion.comparar_integrales(sim["t"], sim["e"] ** 2, 0.0, 5.0)
informe.mostrar(tablas.tabla_integrales(reglas))

primeros = sim["t"] <= 5.0
informe.datos({
    "ISE en los primeros 5 s": f"{integracion.ise(sim['t'][primeros], sim['e'][primeros]):.6f}",
    "ISE en todo el intervalo": f"{sim['ise']:.6f}",
})
INTEGRALES = reglas
'''

SECCION_4_5_05B = """
### 4.5 ¿Es rígido el sistema? La comparación que lo decide

Esta es la sección central. Un sistema es rígido cuando tiene dos escalas de
tiempo muy separadas: aquí, la eléctrica es 1000 veces más rápida que la
mecánica. Pero **la rigidez depende de las condiciones**, así que se mide en tres
escenarios y con cuatro integradores. La evidencia es el número de evaluaciones
de la pendiente (`nfev`).
"""

CODIGO_4_5 = '''
#@title 🔬 4.5 · Rigidez en tres escenarios
from reporte import informe, modelo, tablas

costos = modelo.tabla_de_rigidez()
informe.mostrar(tablas.tabla_rigidez(costos))
informe.nota("Con inductancia grande, RK45 es tan barato como el implícito. Con el "
             "motor real, RK45 pide dos órdenes más de evaluaciones para el mismo "
             "resultado: el paso lo impone la estabilidad, no la precisión.")
RIGIDEZ = costos
'''

SECCION_4_6_05B = """
### 4.6 Identificación del sistema

Con la respuesta al escalón se ajusta un modelo de primer orden por mínimos
cuadrados. Después se comparan sus parámetros con los polos del modelo de segundo
orden: si el polo rápido no aparece en el ajuste, es porque es invisible en la
respuesta, y eso **explica** la rigidez de otra forma.
"""

CODIGO_4_6 = '''
#@title 📈 4.6 · Regresión y polos del modelo
from reporte import ajuste, graficas, informe, tablas

respuesta = ajuste.respuesta_al_escalon()
identificacion = ajuste.identificar(respuesta["t"], respuesta["omega"])
informe.mostrar(tablas.tabla_ajuste(identificacion))
graficas.figura_ajuste(respuesta["t"], respuesta["omega"], identificacion).show()
AJUSTE = identificacion
'''

SECCION_4_7_05B = """
### 4.7 Control digital: el retenedor de orden cero

El controlador **no** corre dentro del solver. En un robot real corre en un
microcontrolador cada $T_s$ y mantiene su orden constante entre muestras: eso es
un retenedor de orden cero (ZOH). El solver integra la planta con un paso más
fino, pero la orden no cambia hasta la siguiente muestra.

Eso deja una pregunta de ingeniería: **¿qué tan rápido hay que muestrear?** La
tabla lo responde con el mismo criterio que todo el reporte: midiendo.
"""

CODIGO_4_7 = '''
#@title 🎛️ 4.7 · Periodo de muestreo del controlador y trayectoria
from reporte import graficas, informe, modelo

informe.seccion("Con las ganancias que salen del modelo")
barrido = modelo.comparar_periodos_de_control(t_final=10.0)
informe.tabla(["Ts (ms)", "ISE", "error máximo (m)"],
              [[f"{Ts * 1000:.0f}", f"{fila['ise']:.3e}", f"{fila['e_max']:.4f}"]
               for Ts, fila in barrido.items()])

ganancias = modelo.ganancias_del_modelo()
informe.seccion("Con ganancias 2.5 veces mayores: más fino, pero se rompe antes")
rapido = {"Kp": 2.5 * ganancias["Kp"], "Kd": 2.5 * ganancias["Kd"],
          "Ld": ganancias["Ld"]}
barrido_rapido = modelo.comparar_periodos_de_control(t_final=10.0,
                                                     ganancias=rapido)
informe.tabla(["Ts (ms)", "ISE", "error máximo (m)"],
              [[f"{Ts * 1000:.0f}", f"{fila['ise']:.3e}", f"{fila['e_max']:.4f}"]
               for Ts, fila in barrido_rapido.items()])
graficas.figura_trayectoria(sim).show()
PERIODOS = {"normal": barrido, "rapido": barrido_rapido}
'''

SECCION_4_8_05B = """
### 4.8 Animación de la trayectoria

Una animación convence más que una tabla. En el PDF va como GIF; en la
exposición puedes reproducirlo desde el archivo o subirlo a Classroom.

**En este cuaderno la animación no se dibuja dentro de la celda.** Se genera el
GIF y se te da la ruta para verlo aparte, por dos razones: el GIF se reproduce a
velocidad real en cualquier visor, y las animaciones de JavaScript (Plotly)
consumen mucha memoria y en Colab se ven a saltos porque el navegador no alcanza
a redibujar tantos cuadros. Si quieres la figura interactiva en tu computadora,
existe `animacion.animar_plotly`, con la advertencia de que su fluidez depende
del equipo.

**Cómo pedirle una animación a una IA** (útil y honesto decirlo en el reporte):

> "Tengo un robot que sigue una pista en forma de estadio (rectángulo de 1 m por
> 0.5 m con dos semicírculos). Tienes `t`, `x`, `y` y `theta` en arreglos de
> numpy, muestreados cada 1 ms durante 12 s. Genera una animación en la que se
> vean la pista, la trayectoria recorrida hasta el instante actual y el robot
> dibujado a escala: chasis rectangular de 120 mm por 60 mm, una tira de 36 mm
> al frente y dos rectángulos rojos de 52 mm por 8 mm a cada lado,
> perpendiculares al rumbo. Que sea un GIF de unos 300 cuadros, con la misma
> escala en los dos ejes."

Lo que hay que revisar de lo que devuelva: la escala igual en $x$ y en $y$, que
el robot esté en el cuadro correcto y con el rumbo correcto, y que el archivo no
pese más de unos MB.
"""

CODIGO_4_8 = '''
#@title 🎬 4.8 · Animación: se genera el GIF y se abre aparte
from reporte import animacion, informe, modelo

# Doce segundos bastan para ver el enganche y una curva completa.
sim_anim = modelo.simular_seguidor(12.0)

# El GIF se guarda junto al material del curso, no en la carpeta desde donde
# abriste el cuaderno: así funciona igual en Colab y en local.
ruta_gif = animacion.guardar_gif(sim_anim, RAIZ / "datos" / "seguidor_linea" / "trayectoria.gif",
                                 cada=40)

# En Colab te lo descarga; en local lo abre en su propio visor. Nada de
# animaciones de JavaScript dentro del cuaderno.
animacion.mostrar_gif(ruta_gif)
informe.datos({
    "GIF": f"`{ruta_gif}`",
    "ritmo": "tiempo real: 25 cuadros por segundo (40 ms de simulación por cuadro)",
    "en Colab": "queda en tu Drive, en CursoMN/material/datos/seguidor_linea/",
})
ANIMACION = ruta_gif
'''

SECCION_4_9_05B = """
### 4.9 Comparación estadística: ¿el filtro sirve de verdad?

Una gráfica con dos curvas no demuestra nada: puede ser casualidad del ruido.
Aquí se corre el lazo 20 veces con ruidos distintos, con el mismo ruido para las
dos configuraciones (comparación **pareada**), y se aplica una prueba t. Con eso
se puede afirmar si la diferencia es real.
"""

CODIGO_4_9 = '''
#@title 📊 4.9 · Monte Carlo, cajas e intervalo de confianza
import numpy as np
from scipy.stats import ttest_rel
from reporte import graficas, montecarlo, tablas

# Sin ganancias explícitas se usan las que salen del modelo.
resultado = montecarlo.comparar_filtros(n=20, p_flip=0.05)

informe.mostrar(tablas.tabla_comparacion_montecarlo(
    {"sin filtro": resultado["sin_filtro"], "con filtro": resultado["filtrado"]}))
informe.datos({
    "mejora media": f"{resultado['ganancia_pct']:.1f} %",
    "prueba $t$ pareada": f"$t = {resultado['t']:.2f}$, $p = {resultado['p']:.2e}$",
})
informe.nota("Con $p < 0.05$ se rechaza que las dos configuraciones sean iguales.")

graficas.boxplot_montecarlo(
    {"sin filtro": resultado["sin_filtro"], "con filtro": resultado["filtrado"]}).show()
MONTE_CARLO = resultado
'''

SECCION_4_10_05B = """
### 4.10 Lo que cuesta suponer que el motor obedece al instante

Hasta aquí la rueda tomaba la velocidad que se le pedía en el acto. Un motor no
hace eso: la constante de tiempo que se identificó en 4.6 dice cuánto tarda. Esta
sección repite el mismo lazo con cada rueda como un estado más y mide el costo de
la idealización. Es material de discusión, no un método nuevo: el integrador y el
controlador son los mismos.

Si tu caso no tiene actuador (una viga, un tanque, una curva ajustada), esta
sección se cambia por la incertidumbre equivalente: qué pasa si el parámetro que
identificaste está mal, o si el sensor tiene un retardo.
"""

CODIGO_4_10 = '''
#@title 🐢 4.10 · El mismo lazo con el retardo real del motor
import numpy as np
from reporte import informe, modelo

TAU = modelo.MOTOR["J"] / modelo.MOTOR["b"]           # s, la del polo lento
ARRANQUE = (0.0, -modelo.ROBOT["radio_pista"], 0.0)   # ya sobre la línea

ideal = modelo.simular_seguidor(10.0, estado_inicial=ARRANQUE)
real = modelo.simular_seguidor(10.0, estado_inicial=ARRANQUE, tau_rueda=TAU)

filas = []
for nombre, corrida in (("ideal", ideal), (f"con retardo tau = {TAU:.2f} s", real)):
    error = np.abs(corrida["e"][corrida["linea"]])
    aceleracion = np.abs(np.diff(corrida["wL"])) / 1e-3   # entre muestras guardadas
    filas.append([nombre, f"{error.max() * 100:.2f} cm",
                  f"{corrida['ise']:.1e}", f"{aceleracion.max():.0f}"])

informe.tabla(["Actuador", "error máx.", "ISE", "aceleración de rueda (rad/s²)"], filas)
informe.nota(f"El retardo no desestabiliza el lazo, pero lo deja oscilando: el error "
             f"máximo pasa de {filas[0][1]} a {filas[1][1]} y el ISE se multiplica "
             f"por {real['ise'] / ideal['ise']:.0f}. El avance medio no cambia, "
             f"porque la corrección se reparte en partes iguales entre las dos ruedas.")
ACTUADOR = {"ideal": ideal, "real": real, "tau": TAU}
'''

SECCION_5_05B = """
## 5 · Conclusiones y decisión de ingeniería

La conclusión tiene **dos partes que no se mezclan**: el veredicto técnico, en
impersonal como todo el reporte, y lo que aprendió cada integrante, en primera
persona y con su nombre. La primera se califica por criterio; la segunda, por
honestidad y por ser concreta.

**Veredicto técnico.** Si esto fuera un producto, se dejaría en operación:

1. **Filtro de media móvil sobre la medición** antes de usarla en el lazo: baja
   el ISE 95 % y la dispersión entre corridas, y cuesta nueve sumas.
2. **BDF o LSODA** para simular el motor: con el motor real, un explícito paga
   dos órdenes más de evaluaciones por la misma respuesta.
3. **Control cada 20 ms**: es el óptimo medido. Más rápido, el lazo reacciona al
   salto de cuantización de 4 mm del sensor; más lento, el retenedor deja pasar
   las curvas y a 200 ms el robot se sale de la pista.
4. **Spline cúbico** para leer los sensores en instantes que no coinciden: el
   error es comparable al lineal pero sin los quiebres, y el Lagrange global no
   se usa porque oscila.

**Limitaciones y trabajo futuro.** El resultado más frágil es el enganche: el
robot arranca 20 cm afuera y a 45°, y solo se engancha porque la tira mide
28 mm. El modelo no incluye deslizamiento de ruedas ni fricción seca; incluirlos
obligaría a volver a identificar el sistema.

### 5.3 Lo que aprendió cada integrante

Aquí **no** se escribe en plural. Una subsección por persona, con su nombre, y
tres cosas: qué entendí, qué me costó, qué me faltó. Cinco o seis líneas bastan.
No se califica la redacción: se califica que sea honesto y concreto.

> **Ejemplo de cómo se ve una** (cámbiala por la tuya):
>
> **Apellido, Nombre · integrante 2**
>
> Yo pensaba que resolver la ecuación diferencial y simular el motor eran lo
> mismo, y no. Entendí que el motor tiene dos ritmos —uno eléctrico de menos de
> un milisegundo y uno mecánico de dos décimas— y que por eso RK45 da pasos
> diminutos aunque la curva se vea suave. Lo que me faltó fue el control: el
> retenedor de orden cero lo entiendo en el dibujo, pero no sabría diseñar las
> ganancias sin el modelo.
"""

SECCION_6_05B = """
## 6 · Declaración de uso de inteligencia artificial

Esta sección **es obligatoria y no resta puntos**. Lo que resta es no decirla, o
decir que hiciste algo que no sabes explicar. Escribe una tabla con tres
columnas:

| Tarea | Qué hizo la herramienta | Qué revisaste tú |
|---|---|---|
| Esquemas del robot | propuso el dibujo a partir de mis cotas | que cada medida coincidiera con mi tabla de parámetros |
| Animación | la estructura del GIF | que el robot se viera del tamaño real |
| Redacción | alternativas para párrafos que ya tenía | que no cambiara el significado |

Y una lista de lo que **no** delegaste: los números (todos salen de correr tu
código), el modelo, el diagnóstico de rigidez y la interpretación. La regla que
te conviene escribir tal cual: *si no puedo defender una línea del reporte en la
exposición, esa línea no va*.

**Cómo pedirle bien una figura** (esto sí sirve y no es trampa):

> "Dibuja en TikZ una pista en forma de estadio: rectángulo de 1 m por 0.5 m con
> dos semicírculos. Acota el radio de la curva y pon un robot de 120 por 60 mm
> con dos ruedas a 75 mm del centro."

Lo que hay que revisar: que las cotas sean las tuyas, que la escala sea igual en
los dos ejes y que el archivo salga en PDF (vectorial), no en imagen.

## 7 · Referencias bibliográficas

Formato IEEE, y **citadas en el texto**: una referencia que no aparece referida en
el cuerpo no cuenta. Estas son las del ejemplo; cambia las tuyas.

1. S. C. Chapra y R. P. Canale, *Métodos numéricos para ingenieros*, 7.ª ed.
   México: McGraw-Hill, 2015, caps. 21 a 26.
2. E. Hairer y G. Wanner, *Solving Ordinary Differential Equations II: Stiff and
   Differential-Algebraic Problems*, 2.ª ed. Berlín: Springer, 1996.
3. L. Shampine, *Numerical Solution of Ordinary Differential Equations*. Nueva
   York: Chapman & Hall, 1994.
4. SciPy developers, "Integration and ODEs (`scipy.integrate`)", *SciPy
   documentation*. [En línea]. Disponible en:
   https://docs.scipy.org/doc/scipy/reference/integrate.html
5. R. Siegwart, I. R. Nourbakhsh y D. Scaramuzza, *Introduction to Autonomous
   Mobile Robots*, 2.ª ed. Cambridge, MA: MIT Press, 2011.
6. Pololu Corporation, *25D Metal Gearmotors Datasheet*, rev. 2.0, 2026. [En
   línea]. Disponible en:
   https://www.pololu.com/file/0J1829/pololu-25d-metal-gearmotors-rev-2-0.pdf

1. S. C. Chapra y R. P. Canale, *Métodos numéricos para ingenieros*, 7.ª ed.
   México: McGraw-Hill, 2015. Capítulos 21 a 26.
2. E. Hairer y G. Wanner, *Solving Ordinary Differential Equations II: Stiff and
   Differential-Algebraic Problems*, 2.ª ed. Berlín: Springer, 1996.
3. L. Shampine, *Numerical Solution of Ordinary Differential Equations*. Nueva
   York: Chapman & Hall, 1994.
4. SciPy developers, "Integration and ODEs (`scipy.integrate`)", *SciPy
   documentation*. [En línea]. Disponible en:
   https://docs.scipy.org/doc/scipy/reference/integrate.html
5. R. Siegwart, I. R. Nourbakhsh y D. Scaramuzza, *Introduction to Autonomous
   Mobile Robots*, 2.ª ed. Cambridge, MA: MIT Press, 2011.
"""

CHECKLIST_05B = """
## 8 · Checklist de adaptación y qué quitar si el equipo es pequeño

### Para convertir este ejemplo en **tu** reporte

| Paso | Qué cambiar | Dónde |
|---|---|---|
| 1 | El caso y sus parámetros | `lib/reporte/modelo.py`, diccionarios `MOTOR` y `ROBOT` |
| 2 | Las ecuaciones del modelo | si tu sistema no es un motor, reescribe `motor()` |
| 3 | Las mediciones | tu CSV, o simula el sensor de tu caso |
| 4 | Las figuras | cambian solas: todas salen de los datos |
| 5 | La interpretación | **esto sí lo escribes tú**: qué significa cada número para tu caso |
| 6 | La conclusión individual | una subsección por integrante, en primera persona |
| 7 | La declaración de uso de IA | qué te ayudó la herramienta y qué revisaste |
| 8 | Las referencias | las tuyas, citadas en el texto |

### Qué quitar según el tamaño del equipo

La rúbrica pide que el alcance sea proporcional al equipo. Si son menos
integrantes, se puede **entregar el mismo caso con menos etapas**, sin que el
reporte pierda sentido:

| Equipo | Etapas que se conservan | Etapas que se pueden quitar |
|---|---|---|
| 1–2 | derivada o integración + EDO | control, Monte Carlo, interpolación, animación |
| 3–4 | derivación + interpolación + EDO | control, Monte Carlo |
| 5–8 | todo | nada: es el estándar de este documento |

**Atajo legítimo**: si no tienen mediciones, usen datos ya procesados (el CSV de
`datos/seguidor_linea/`) y digan en el reporte de dónde salieron. Lo que no se
vale es inventar resultados y presentarlos como medidos.

### Errores que cuestan puntos

1. **Presentar la gráfica sin interpretarla.** Cada figura necesita su frase.
2. **Decir "es rígido" sin evidencia.** Falta el `nfev` y la comparación.
3. **Usar Simpson con paso irregular.** Los datos del encoder no son uniformes.
4. **Reportar el controlador como si corriera continuo.** En un robot real hay
   muestreo: dilo y mide el periodo.
5. **No comparar métodos.** La rúbrica pide al menos dos en una misma etapa.
6. **Citar sin citar en el texto.** La bibliografía del final debe aparecer
   referida en el cuerpo.
7. **Entregar sin la declaración de IA.** No es un castigo por usarla: es que sin
   ella no se sabe qué es tuyo.
8. **Conclusiones en plural cuando toca hablar de ti.** La parte individual va
   con tu nombre y en primera persona.
"""


def cuaderno_05b():
    """Arma la guía del reporte del proyecto final (no califica)."""
    cuaderno = _nuevo("Guía del reporte del proyecto")
    celdas = [
        _md(_rellena(TITULO_05B)),
        _py(_entorno_libre(ARCHIVOS_DEL_REPORTE)),
        _md(COMO_USAR_05B),
        _md(_rellena(SECCION_1_05B)),
        _py(CODIGO_FLUJO),
        _md(_rellena(SECCION_2_05B)),
        _py(CODIGO_2_1),
        _md(_rellena(COMPONENTES_05B)),
        _py(CODIGO_COMPONENTES_05B),
        _md(_rellena(SENSOR_PASO_05B)),
        _py(CODIGO_SENSOR_05B),
        _md(CADENA_05B),
        _md(SECCION_3_05B),
        _md(SECCION_4_05B),
        _py(CODIGO_4_1),
        _md(SECCION_4_2_05B),
        _py(CODIGO_4_2),
        _md(SECCION_4_3_05B),
        _py(CODIGO_4_3),
        _md(SECCION_4_4_05B),
        _py(CODIGO_4_4),
        _md(SECCION_4_5_05B),
        _py(CODIGO_4_5),
        _md(SECCION_4_6_05B),
        _py(CODIGO_4_6),
        _md(SECCION_4_7_05B),
        _py(CODIGO_4_7),
        _md(SECCION_4_8_05B),
        _py(CODIGO_4_8),
        _md(SECCION_4_9_05B),
        _py(CODIGO_4_9),
        _md(SECCION_4_10_05B),
        _py(CODIGO_4_10),
        _md(_rellena(SECCION_5_05B)),
        _md(_rellena(SECCION_6_05B)),
        _md(CHECKLIST_05B),
    ]
    cuaderno["cells"] = celdas
    marcar(cuaderno)
    return cuaderno


CUADERNOS = {
    "01": ("U5_01_Derivacion_Numerica.ipynb", cuaderno_01),
    "02": ("U5_02_Integracion_Numerica.ipynb", cuaderno_02),
    "03": ("U5_03_EDO_Un_Paso.ipynb", cuaderno_03),
    "04": ("U5_04_EDO_Multipaso.ipynb", cuaderno_04),
    "05a": ("U5_05a_Banco_de_Celdas.ipynb", cuaderno_05a),
    "05b": ("U5_05b_Guia_del_Reporte.ipynb", cuaderno_05b),
}


def main(argv: list[str] | None = None) -> int:
    """Escribe los cuadernos en `notebooks/`."""
    analizador = argparse.ArgumentParser(description="Genera los cuadernos de la Unidad 5.")
    analizador.add_argument("--solo", choices=sorted(CUADERNOS), default=None,
                            help="Genera solo el cuaderno indicado.")
    opciones = analizador.parse_args(argv)

    DESTINO.mkdir(parents=True, exist_ok=True)
    for clave, (nombre, constructor) in sorted(CUADERNOS.items()):
        if opciones.solo and opciones.solo != clave:
            continue
        ruta = DESTINO / nombre
        nbf.write(constructor(), ruta)
        print(f"  ✔ {ruta.relative_to(RAIZ)}  ({len(nbf.read(ruta, as_version=4)['cells'])} celdas)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
