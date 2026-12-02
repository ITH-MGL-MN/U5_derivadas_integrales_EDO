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

TITULO_05 = """
# 🧩 Cuaderno 05 · Proyecto integrador

Este cuaderno no enseña nada nuevo: es el proyecto donde las tres herramientas
de la unidad se usan **juntas** sobre el mismo sistema. Y se hace como se hace un
proyecto de verdad: **por pasos**, con una comprobación después de cada uno.

Un motor de corriente directa, un lazo de tiempo real a 1 ms, dos indicadores de
ingeniería y un integrador con el método que tú elijas. Los cuatro números se
califican contra la referencia de **tu mismo camino**, así que no hay una única
respuesta correcta: hay caminos bien y mal elegidos.

**Los seis pasos**

| Paso | Qué escribes | Qué comprueba el cuaderno |
|---|---|---|
| 1 | Los datos de tu motor | que los copiaste bien |
| 2 | La ecuación del motor | que la escribiste en el código |
| 3 | El paso de Euler | que avanza un paso como debe |
| 4 | El lazo de 1 ms | que el lazo llega al número correcto |
| 5 | Los dos indicadores | que los sacaste de tu lazo |
| 6 | El integrador | que resuelve el mismo sistema |

Cada comprobación te dice **qué** revisar, no la respuesta. Si un paso sale en
rojo, no sigas: el siguiente lo va a arrastrar.

**Lo que se califica**: tres preguntas de 20 puntos y el proyecto de 40 (20 por
el método que declares y 5 por cada uno de los cuatro números). Las
comprobaciones por paso no dan puntos: son tu red de seguridad.
"""

INTRO_05 = """
## 2.1 · El proyecto en una página

El sistema es un motor de corriente directa con carga inercial. Tiene dos
ecuaciones acopladas —corriente y velocidad— y **no es rígido**: su parte
eléctrica tarda milisegundos y la mecánica segundos, pero con una diferencia que
un lazo de 1 ms alcanza a cubrir. Eso importa: significa que aquí el problema es
de **exactitud y de costo**, no de estabilidad.

El proyecto se hace en seis pasos, y cada uno tiene su celda de comprobación:

| Paso | Qué haces | Con qué | Qué queda en la variable |
|---|---|---|---|
| **1** | Copias los datos de tu motor en un diccionario | el enunciado | `PARAMETROS` |
| **2** | Escribes la ecuación del motor | lo que sabes del cuaderno 03 | `pendiente` |
| **3** | Escribes un paso de Euler | la ecuación (25.2) | `euler_paso` |
| **4** | Corres el lazo de 1 ms | los dos anteriores | `omega_causal` |
| **5** | Sacas los indicadores de tu lazo | la centrada del 01 y la regla del 02 | `aceleracion_max`, `carga_mah` |
| **6** | Resuelves el mismo sistema con la librería | el método que elijas del cuaderno 04 | `omega_solver`, `nfev_solver` |

**La ruta de trabajo.** Ejecuta en orden. Cada comprobación termina con "puedes
seguir" o con una pista: si está en rojo, corrige ahí antes de avanzar.

**Si algo no cuadra y la pista no alcanza:**

| Síntoma | Causa probable | Qué mirar |
|---|---|---|
| La comprobación de la ecuación falla sólo en un punto | un signo o un término cambiado | el orden de las restas y que cada derivada vaya con su incógnita |
| El lazo escupe `inf` o `nan` | el paso rebasó la estabilidad | revisa que el paso sea de 1 ms |
| La aceleración máxima sale diminuta | la estás evaluando en $t = 0$ | recorre los puntos interiores de la malla |
| La carga sale del orden de 1e-6 | la reportaste en Ah en vez de mAh | la regla de la derecha se divide entre 3.6, no entre 3600 |
| `omega_solver` no cuadra | el estado inicial o el intervalo | `[0.0, 0.0]` y el instante final del enunciado |
| `caso_revisar` dice que falta una clave | el diccionario no usa los nombres del enunciado | cópialos del enunciado |

**Las pistas** están dentro de cada paso, plegadas. Ábrelas solo cuando te
atasques.
"""

PASO_1_MD_05 = """
## 3.1 · Paso 1 · tus datos

Lo primero de cualquier proyecto es dejar los datos en variables con nombre. El
enunciado te dio diez números; escríbelos en el diccionario de la celda
siguiente, cada uno en su lugar, con las unidades que dice el comentario.

Cuando lo corras, el cuaderno revisa uno por uno y te dice cuáles no coinciden
con tu semilla. No te dice el valor correcto: para eso está el enunciado.

<details><summary>Pista 1 · dónde están tus números</summary>

En el enunciado de la sección 2.3. Son **tuyos**: no sirven los de un compañero.

</details>

<details><summary>Pista 2 · qué unidades usa cada uno</summary>

La inductancia va en henry (ojo con el prefijo mili) y el paso del lazo y el
instante final en segundos.

</details>

<details><summary>Pista 3 · qué hacer si dos números no coinciden</summary>

Vuelve al enunciado y compáralos cifra por cifra. La comprobación te dice
**cuál** está mal, no cuánto debería valer.

</details>
"""

CODIGO_PASO_1_05 = '''
#@title 📋 3.1 · Paso 1 · tus datos
# Copia del enunciado los diez números de TU motor. Sustituye cada ____.

PARAMETROS = {
    "R": ____,          # resistencia, en ohm
    "L": ____,          # inductancia, en henry
    "Ke": ____,         # constante de fuerza electromotriz
    "Kt": ____,         # constante de par
    "J": ____,          # inercia, en kg·m²
    "b": ____,          # fricción viscosa
    "V": ____,          # tensión del escalón, en volt
    "TL": ____,         # par de carga, en N·m
    "t_final": ____,    # instante final, en segundo
    "dt": ____,         # paso del lazo, en segundo
}

PASO_DATOS = proyecto_paso("datos", PARAMETROS)
'''

PASO_2_MD_05 = """
## 3.2 · Paso 2 · la ecuación del motor

Ahora la física. La celda desempaca tus diez datos en variables con nombre y te
deja el esqueleto de `pendiente(i, w)`: una función que recibe la corriente y la
velocidad y devuelve las dos derivadas.

Escríbelas tú, con las variables de arriba. Es la misma ecuación que usaste en
el cuaderno 03, con dos incógnitas en vez de una.

<details><summary>Pista 1 · de dónde sale cada derivada</summary>

La primera ecuación del enunciado despeja la derivada de la corriente; la
segunda, la de la velocidad. Cada una se divide entre su constante (la
inductancia en una, la inercia en la otra).

</details>

<details><summary>Pista 2 · qué papel juega cada término</summary>

La tensión empuja la corriente; la caída $R\\,i$ y la fuerza electromotriz se
oponen. En la mecánica, el par del motor empuja y la fricción y el par de carga
se oponen.

</details>

<details><summary>Pista 3 · cómo saber que ya quedó sin correrlo</summary>

Si apagas la tensión y el par de carga y el motor está en reposo, las dos
derivadas deben dar cero. Y si sólo cambias el signo de la velocidad, la primera
derivada tiene que cambiar de signo por el término de la fuerza electromotriz.

</details>
"""

CODIGO_PASO_2_05 = '''
#@title ✍️ 3.2 · Paso 2 · la ecuación del motor
# Los diez datos quedan como variables con nombre.
R, L, Ke, Kt = PARAMETROS["R"], PARAMETROS["L"], PARAMETROS["Ke"], PARAMETROS["Kt"]
J, b, V, TL = PARAMETROS["J"], PARAMETROS["b"], PARAMETROS["V"], PARAMETROS["TL"]
t_final, dt = PARAMETROS["t_final"], PARAMETROS["dt"]


def pendiente(i, w):
    """Derivadas del motor en el punto (i, w): devuelve [di/dt, domega/dt].

    Args:
        i: corriente en el instante actual, en amperes.
        w: velocidad angular en el instante actual, en rad/s.

    Returns:
        tuple[float, float]: la derivada de la corriente y la de la velocidad.

    Escribe las dos ecuaciones del enunciado usando las variables de arriba.
    """
    di_dt = ____
    domega_dt = ____
    return di_dt, domega_dt


PASO_ECUACION = proyecto_paso("pendiente", pendiente)
'''

PASO_3_MD_05 = """
## 3.3 · Paso 3 · el paso de Euler

Con la ecuación lista, el paso de tiempo real. `euler_paso` es la misma función
que entregaste en el cuaderno 03, y aquí la vuelves a escribir porque es la
pieza que convierte la ecuación en un lazo.

Fíjate en el contrato del docstring: recibe la pendiente, el instante, el valor y
el paso; si el paso no es positivo, avisa con `ValueError`.

<details><summary>Pista 1 · dónde está en el libro</summary>

Ecuación (25.2), la primera del capítulo 25.

</details>

<details><summary>Pista 2 · qué forma tiene la respuesta</summary>

No hay bucle: es **un** paso. El valor nuevo es el actual más la pendiente
evaluada en el punto actual, multiplicada por el paso.

</details>

<details><summary>Pista 3 · qué prueba la comprobación</summary>

Tres casos con funciones conocidas y un paso inválido. Si dos salen bien y uno
mal, el error está en cómo usas alguno de los argumentos.

</details>
"""

CODIGO_PASO_3_05 = '''
#@title ✍️ 3.3 · Paso 3 · tu paso de Euler
def euler_paso(f, t, y, h):
    """Un paso del método de Euler.

    Args:
        f: función f(t, y) que devuelve la pendiente.
        t: instante actual.
        y: valor actual.
        h: tamaño del paso, positivo.

    Returns:
        float: el valor estimado en t + h.

    Raises:
        ValueError: si h no es positivo.
    """
    raise NotImplementedError("Escribe aquí tu paso de Euler")


PASO_EULER = proyecto_paso("euler_paso", euler_paso)
'''

PASO_4_MD_05 = """
## 3.4 · Paso 4 · el lazo de 1 ms

Aquí la ecuación y el paso se juntan. La celda ya reserva las dos series
—corriente y velocidad— y el bucle; lo que falta son **los dos renglones que
avanzan el estado** y el número final.

Es el paso de Euler aplicado componente a componente: cada renglón usa la
derivada que devuelve `pendiente` en el punto donde estás.

<details><summary>Pista 1 · qué va en cada renglón</summary>

El valor nuevo es el valor actual más la derivada en ese punto por el paso. Las
dos series se avanzan con el **mismo** `n`, porque las dos se calculan con el
estado del instante actual.

</details>

<details><summary>Pista 2 · cuántos pasos debe tener</summary>

El lazo cubre todo el intervalo con el paso que copiaste: la comprobación revisa
que el número de puntos sea el correcto.

</details>

<details><summary>Pista 3 · qué usa la comprobación para decir que está bien</summary>

Corre el mismo lazo por dentro y compara tu velocidad final. Si no cuadra, el
error está en el orden de las derivadas o en el signo del par de carga.

</details>
"""

CODIGO_PASO_4_05 = '''
#@title 🔁 3.4 · Paso 4 · el lazo de 1 ms
import numpy as np

PASOS = int(round(t_final / dt))
t = np.arange(PASOS + 1) * dt
corriente = np.zeros(PASOS + 1)
omega = np.zeros(PASOS + 1)

for n in range(PASOS):
    di_dt, domega_dt = pendiente(corriente[n], omega[n])
    corriente[n + 1] = ____
    omega[n + 1] = ____

omega_causal = ____

PASO_LAZO = proyecto_paso("lazo", {"corriente": corriente, "omega": omega})
print(f"Velocidad final: {omega_causal:.4f} rad/s")
print(f"Corriente máxima: {corriente.max():.4f} A")
'''

PASO_5_MD_05 = """
## 3.5 · Paso 5 · los indicadores

De tu lazo salen dos cosas que un ingeniero reportaría. Las dos funciones ya
están escritas (son las tuyas de los cuadernos 01 y 02, copiadas aquí para que
el proyecto se explique solo). Lo que decides tú es **dónde las aplicas**.

1. La **aceleración angular máxima**, en $\\text{rad/s}^2$, con la diferencia
   centrada.
2. La **carga total**, en miliamperes-hora, con la regla de la derecha.

<details><summary>Pista 1 · cuántos puntos recorrer</summary>

La centrada necesita un punto antes y uno después: se recorre desde el segundo
punto hasta el penúltimo.

</details>

<details><summary>Pista 2 · el máximo, no el último</summary>

La aceleración cambia de signo durante el arranque. Se pide el máximo en valor
absoluto, así que hay que quedarse con el mayor de la lista.

</details>

<details><summary>Pista 3 · las unidades</summary>

La integral de corriente por tiempo da coulombs. Un miliamper-hora son 3.6 C:
por eso se divide entre 3.6.

</details>
"""

CODIGO_PASO_5_05 = '''
#@title 🧮 3.5 · Paso 5 · los indicadores
import numpy as np


def derivada_centrada(t, y, i):
    """Diferencia centrada del cuaderno 01: (y[i+1] - y[i-1]) / (t[i+1] - t[i-1])."""
    return (y[i + 1] - y[i - 1]) / (t[i + 1] - t[i - 1])


def integral_derecha(t, y):
    """Regla de la derecha del cuaderno 02: suma de y[k+1] por el ancho del intervalo."""
    return sum(y[k + 1] * (t[k + 1] - t[k]) for k in range(len(t) - 1))


# Paso 1: la aceleración en cada punto donde la centrada se puede aplicar.
aceleraciones = [derivada_centrada(t, omega, k) for k in ____]

# Paso 2: el máximo en valor absoluto, no el último valor.
aceleracion_max = ____

# Paso 3: la carga total que entregó la fuente, en miliamperes-hora.
carga_mah = ____

PASO_INDICADORES = proyecto_paso(
    "indicadores", {"aceleracion_max": aceleracion_max, "carga_mah": carga_mah})
'''

PASO_6_MD_05 = """
## 3.6 · Paso 6 · el integrador

Ahora el mismo sistema, pero con la librería, y aquí decides tú: el método sale
de la tabla de la sección 4 del cuaderno 04 y de las dos constantes de tiempo de
tu motor, que están en el enunciado.

Reporta la velocidad final y el número de evaluaciones. El segundo no se
califica, pero es la evidencia de la pregunta 3: sin él, la elección de método es
una opinión.

<details><summary>Pista 1 · qué método pedir</summary>

Tu motor no es rígido (mira la constante eléctrica del enunciado). Para un
sistema no rígido, el adaptativo por defecto es la respuesta correcta; los
implícitos son para cuando el paso explícito se hunde.

</details>

<details><summary>Pista 2 · qué forma tiene la llamada</summary>

`solve_ivp` recibe la función, el intervalo, el estado inicial, el método y una
malla con `t_eval` para que la solución quede guardada en los instantes del
lazo.

</details>

<details><summary>Pista 3 · de dónde sale cada número</summary>

La velocidad angular es la fila 1 de `solucion.y` en el último instante; las
evaluaciones están en `solucion.nfev`. Si `solucion.status` no es cero, la
integración no terminó y el número no sirve.

</details>
"""

CODIGO_PASO_6_05 = '''
#@title 🧰 3.6 · Paso 6 · el integrador
import numpy as np
from scipy.integrate import solve_ivp


def motor(t, estado):
    """Derivadas del motor en espacio de estados: reusa TU ecuación."""
    i, w = estado
    return list(pendiente(i, w))


# Paso 1: elige el método pensando en las dos constantes de tiempo del enunciado.
solucion = ____

# Paso 2: los dos números que se reportan.
omega_solver = ____
nfev_solver = ____

PASO_SOLVER = proyecto_paso(
    "solver", {"omega_solver": omega_solver, "status": solucion.status,
               "nfev": nfev_solver})

print(f"Velocidad final: {omega_solver:.4f} rad/s")
print(f"Evaluaciones:    {nfev_solver}")
'''

PARTE_D_MD_05 = """
## 4.1 · La conclusión

Los seis pasos ya están. La celda siguiente pone tus números lado a lado y
calcula la desviación del lazo causal contra el integrador. No la tienes que
escribir: léela.

Lo que hay que mirar, en este orden:

1. **Qué tan lejos quedó el lazo** en velocidad. Con este motor el lazo acierta
   bastante: la diferencia se mide en centésimas de por ciento.
2. **Cuánto costó cada camino**, en evaluaciones de la pendiente. Ahí está la
   diferencia de verdad.
3. **Qué se entrega y qué se reporta aparte.** El lazo no se descarta: es la
   versión que cabría en un microcontrolador, y su desviación es lo que se
   sacrifica por correr en tiempo real.

Con eso contestas la pregunta 3, que va al final del cuaderno.
"""

COMPARA_05 = '''
#@title 📊 4.1 · La comparación, con tus números
desviacion = abs(omega_causal - omega_solver) / abs(omega_solver) * 100

print("| | Lazo causal (1 ms) | Integrador |")
print("|---|---|---|")
print(f"| Velocidad final (rad/s) | {omega_causal:.4f} | {omega_solver:.4f} |")
print(f"| Desviación | {desviacion:.4f} % | referencia |")
print(f"| Evaluaciones | {PASOS} | {nfev_solver} |")
print()
print("El lazo causal hace una evaluación por paso y por ecuación; el integrador")
print("elige sus propios pasos. Compara la desviación con el trabajo de cada uno.")
COMPARACION_PROYECTO = {"desviacion_pct": float(desviacion), "nfev_solver": int(nfev_solver)}
'''

REVISA_05 = '''
#@title ✅ 4.2 · Revisar el proyecto
# Declara el método que usaste en el paso 6 y entrega tus cuatro números.
VEREDICTO = caso_revisar(metodo="RK45", resultados={
    "omega_causal": omega_causal,
    "aceleracion_max": aceleracion_max,
    "carga_mah": carga_mah,
    "omega_solver": omega_solver,
})
'''

CIERRE_MD_05 = """
## 5 · Cierre

`calificar()` suma tus tres preguntas y el proyecto, y normaliza a 100. El
resultado queda en `NOTA` y `TOPE`.

`enviar()` manda el resultado al backend del curso y `consultar_calificacion()`
te dice lo que quedó guardado. Sin conexión, `enviar()` avisa y no falla.

Con esto cierras la unidad: derivar, integrar y resolver ecuaciones
diferenciales, y sobre todo **elegir**. Si vas a volver a alguno de los métodos,
la [guía de la unidad](https://github.com/ITH-MGL-MN/U5_derivadas_integrales_EDO/blob/main/docs/guias/README.md)
tiene la tabla de decisión completa.
"""


def cuaderno_05():
    """Arma el cuaderno U5_05 completo."""
    cuaderno = _nuevo("Proyecto integrador")
    celdas = [
        _md(_rellena(TITULO_05)),
        _py(_entorno("u5_05_integrador")),
        _py(CUENTA),
        _md(_rellena(INTRO_05)),
        _py("""
#@title 🧪 2.2 · Pregunta 1
pregunta(1)
"""),
        _py("""
#@title 🏭 2.3 · El enunciado y tus datos
ENUNCIADO = caso()
"""),
        _md(PASO_1_MD_05),
        _py(CODIGO_PASO_1_05),
        _md(PASO_2_MD_05),
        _py(CODIGO_PASO_2_05),
        _md(PASO_3_MD_05),
        _py(CODIGO_PASO_3_05),
        _md(PASO_4_MD_05),
        _py(CODIGO_PASO_4_05),
        _md(PASO_5_MD_05),
        _py(CODIGO_PASO_5_05),
        _py("""
#@title 🧪 3.5 · Pregunta 2
pregunta(2)
"""),
        _md(PASO_6_MD_05),
        _py(CODIGO_PASO_6_05),
        _md(PARTE_D_MD_05),
        _py(COMPARA_05),
        _py(REVISA_05),
        _py("""
#@title 🧪 4.2 · Pregunta 3 · la conclusión
pregunta(3)
"""),
        _md(_rellena(CIERRE_MD_05)),
    ]
    celdas.extend(_preguntas_del_cierre())
    cuaderno["cells"] = celdas
    marcar(cuaderno)
    return cuaderno


CUADERNOS = {
    "01": ("U5_01_Derivacion_Numerica.ipynb", cuaderno_01),
    "02": ("U5_02_Integracion_Numerica.ipynb", cuaderno_02),
    "03": ("U5_03_EDO_Un_Paso.ipynb", cuaderno_03),
    "04": ("U5_04_EDO_Multipaso.ipynb", cuaderno_04),
    "05": ("U5_05_Proyecto_Integrador.ipynb", cuaderno_05),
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
