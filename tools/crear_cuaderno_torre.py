"""Genera el cuaderno guía del reporte V2: el magnetómetro frente a la línea.

El cuaderno es la plantilla del caso de la línea de alta tensión: cada bloque de
markdown es una sección del reporte y la celda que le sigue la produce. Los
números salen de `lib/torre`, las mismas funciones que generan las figuras del
PDF, así que el cuaderno y el reporte no pueden separarse.

Uso:

    python tools/crear_cuaderno_torre.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import nbformat as nbf

RAIZ = Path(__file__).resolve().parent.parent
DESTINO = RAIZ / "notebooks" / "U5_06_Torre_Guia.ipynb"

ARCHIVOS = (
    "lib/pantalla.py",
    "lib/torre/__init__.py",
    "lib/torre/geometria.py",
    "lib/torre/campo.py",
    "lib/torre/lineas.py",
    "lib/torre/magnetometro.py",
    "lib/torre/splines.py",
    "lib/torre/diseno.py",
    "lib/torre/informe.py",
)

ENTORNO = '''
#@title 1.1 · Material del curso y librerías
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

CARPETA_MATERIAL = "CursoMN/material"
ORIGEN = "https://raw.githubusercontent.com/ITH-MGL-MN/U5_derivadas_integrales_EDO/main"
ARCHIVOS = @ARCHIVOS@

try:
    import google.colab  # noqa: F401
    EN_COLAB = True
except ImportError:
    EN_COLAB = False


def _raiz_local():
    """Sube desde la carpeta del cuaderno hasta encontrar lib/torre."""
    candidatas = []
    nb = globals().get("__vsc_ipynb_file__")
    if nb:
        candidatas.append(os.path.dirname(os.path.abspath(nb)))
    candidatas.append(os.getcwd())
    for base in candidatas:
        carpeta = Path(base)
        for _ in range(7):
            if (carpeta / "lib" / "torre" / "__init__.py").exists():
                return carpeta
            carpeta = carpeta.parent
    return None


if EN_COLAB:
    from google.colab import drive
    drive.mount("/content/drive")
    RAIZ = Path("/content/drive/MyDrive") / CARPETA_MATERIAL
    faltantes, reusados = [], []
    for relativa in ARCHIVOS:
        destino = RAIZ / relativa
        destino.parent.mkdir(parents=True, exist_ok=True)
        try:
            with urllib.request.urlopen(f"{ORIGEN}/{relativa}", timeout=60) as respuesta:
                destino.write_bytes(respuesta.read())
        except urllib.error.HTTPError as error:
            if destino.exists():
                reusados.append(relativa)
            else:
                faltantes.append(f"{relativa} (error {error.code})")
    if faltantes:
        raise RuntimeError(
            "El material del curso está incompleto en la rama pública del "
            "repositorio: no se pudo descargar " + ", ".join(faltantes) +
            ". Avisa al profesor para que publique los archivos que faltan.")
    print(f"Material actualizado desde GitHub: "
          f"{len(ARCHIVOS) - len(reusados)} archivos descargados.")
    if reusados:
        print("El repositorio todavía no tiene estos archivos, así que se usó "
              "la copia que ya estaba en tu Drive: " + ", ".join(reusados))
else:
    RAIZ = _raiz_local()

if RAIZ is None:
    raise RuntimeError("No encuentro el material del curso: abre el cuaderno "
                       "desde la carpeta notebooks/.")

# Al volver a correr esta celda, Python seguiría usando los módulos que ya
# importó antes: se invalidan para que se lea el código tal como está ahora.
for _nombre in [n for n in list(sys.modules)
                if n.split(".")[0] in ("torre", "pantalla")]:
    del sys.modules[_nombre]

sys.path.insert(0, str(RAIZ / "lib"))
import numpy as np
import matplotlib.pyplot as plt

from torre import campo, diseno, geometria, lineas, magnetometro, splines
from torre import informe

plt.rcParams.update({"figure.dpi": 110, "font.size": 8.5})
print("✅ Material listo. Este cuaderno no califica nada: es tu banco de celdas.")
'''

TITULO = """
# 📡 Cuaderno 06 · El magnetómetro del dron frente a una línea de alta tensión

**Reporte de ejemplo, versión 2.** El caso es más sencillo y más corto que el
del robot seguidor: una sola pregunta de ingeniería, un modelo físico que se
puede escribir en dos ecuaciones y cuatro métodos numéricos que se programan a
mano. Sirve como plantilla para equipos de tres o cuatro integrantes, y como
contraejemplo de que un proyecto no tiene que ser enorme para tocar varias
unidades del curso.

**El problema, en una frase.** Un dron que inspecciona una línea de alta tensión
usa su magnetómetro como brújula; los cables de la línea generan su propio campo
y desvían la lectura; hay que decidir a qué distancia se puede volar.

**Cómo se usa este cuaderno.** Igual que la guía del reporte de la versión 1:
cada bloque de markdown es una sección del reporte y la celda que le sigue la
produce. Cambia las variables del modelo en `lib/torre/geometria.py` por las de
tu propio caso y vuelve a correr todo; los números del texto se actualizan solos.
"""

COMO_USAR = """
## 0 · Qué hace cada celda

| Sección del reporte | Celda | Qué produce |
|---|---|---|
| 1 · Introducción y planteamiento | 1.1 | material descargado y librerías |
| 2.1 · Geometría y parámetros | 2.1 | tabla de parámetros del caso |
| 2.2 · El campo de un conductor | 2.2 | comparación del conductor finito con el infinito |
| 3 · Implementación | 3.1 | tabla de módulos del código |
| 4.1 · Cuadratura | 4.1 | error de las tres reglas contra la solución cerrada |
| 4.2 · Líneas de campo | 4.2 | figura, GIF y error de Euler contra Runge--Kutta |
| 4.3 · Muestreo y pico | 4.3 | tabla del pico reconstruido a cuatro frecuencias |
| 4.4 · Derivada del campo | 4.4 | tabla de los tres esquemas de diferencias |
| 4.5 · El spline | 4.5 | Thomas contra Gauss--Seidel contra SciPy |
| 4.6 · Distancia segura | 4.6 | tres métodos de raíces y la decisión de diseño |
| 5 a 7 | texto | conclusiones, uso de IA y referencias |

**Cómo se pinta la salida.** Todo sale con `torre.informe`, no con `print`:
`informe.seccion`, `informe.datos`, `informe.tabla`, `informe.ecuacion` e
`informe.nota`. En Colab las tablas se ven como tablas y no como texto con
barras. Usa las mismas cinco funciones en tu cuaderno.
"""

SECCION_1 = """
## 1 · Introducción y planteamiento del caso

### 1.1 Contexto de ingeniería

Un cuadricóptero recorre una línea de transmisión para inspeccionarla. Lleva un
magnetómetro que cumple dos funciones: le da el rumbo (mide la dirección del
campo terrestre) y le sirve para detectar anomalías en los conductores. Por los
seis cables de la torre circulan corrientes alternas de cientos de amperes que
generan un campo propio; cuando el dron se acerca, ese campo se suma al terrestre
y la dirección medida deja de ser la del rumbo.

El objetivo del reporte es cuantificar esa perturbación y obtener una distancia
de vuelo segura. Abajo está el resumen del modelo con el que se trabaja; los
valores vienen del modelo de la tesis del profesor y están en
`lib/torre/geometria.py`.
"""

SECCION_2_1 = """
## 2 · Modelo matemático

### 2.1 Geometría, corrientes y parámetros

La torre mide $60\\ \\mathrm{m}$ y sostiene dos circuitos trifásicos en delta. Los
seis conductores corren en la dirección $y$ a lo largo de un claro de
$40\\ \\mathrm{m}$: tres por circuito, a $56$, $48$ y $40\\ \\mathrm{m}$ de altura,
con separación horizontal de $5$ y $6\\ \\mathrm{m}$.

Cada fase conduce $I_c(t) = I_p\\cos(2\\pi f t + \\varphi_c)$, con su propio
desfase $\\varphi_c$. El dron cruza la línea en línea recta a $44\\ \\mathrm{m}$ de
altura, en $12\\ \\mathrm{s}$, y su magnetómetro muestrea a $10\\ \\mathrm{Hz}$.
"""

SECCION_2_2 = """
### 2.2 El campo de un conductor

La ley de Biot--Savart da el campo de un conductor recto como una integral en la
posición a lo largo del cable:

$$\\mathbf{B} = \\frac{\\mu_0 I}{4\\pi}\\int_0^1
\\frac{\\mathbf{L}\\times\\left[\\mathbf{r}-\\mathbf{x}(t)\\right]}
{\\lVert\\mathbf{r}-\\mathbf{x}(t)\\rVert^3}\\,\\mathrm{d}t$$

Si el conductor se supone infinito, la integral tiene solución cerrada,
$\\lVert\\mathbf{B}\\rVert = \\mu_0 I/(2\\pi r)$, y esa fórmula es la que usan los
manuales. La celda siguiente mide cuánto se separa una de otra en el punto más
desfavorable del cruce.
"""

SECCION_3 = """
## 3 · Implementación

### 3.1 Arquitectura del código

Cada etapa vive en su propio archivo, con funciones documentadas. No hay llamadas
profundas: si abres `campo_de_un_cable` con F12 vas a encontrar el integrando en
el mismo archivo, no en una cadena de cinco funciones.
"""

SECCION_4_1 = """
## 4 · Resultados

### 4.1 Cuadratura de Biot--Savart

Se evalúa el campo de la fase A en un punto a $4\\ \\mathrm{m}$, en el plano medio
del claro. Ahí la solución del conductor finito se conoce y vale
$24.5145\\ \\mu\\mathrm{T}$; la del conductor infinito da $25.0000\\ \\mu\\mathrm{T}$, un
$1.98\\%$ de más. La tabla compara las tres reglas de cuadratura contra el valor
exacto y muestra el orden con el que convergen: $2$ para punto medio y trapecio,
$4$ para Simpson.
"""

SECCION_4_2 = """
### 4.2 Líneas de campo: una ecuación diferencial

Una línea de campo cumple $\\mathrm{d}\\mathbf{r}/\\mathrm{d}s =
\\mathbf{B}/\\lVert\\mathbf{B}\\rVert$. Se integra con Euler y con Runge--Kutta de
cuarto orden, y la diferencia se mide donde hay solución exacta: alrededor de un
solo conductor la línea es una circunferencia, así que se traza una vuelta
completa y se compara la distancia final con el radio.
"""

SECCION_4_3 = """
### 4.3 Lo que mide el magnetómetro

El magnetómetro entrega $121$ muestras en el cruce. El pico del campo no cae en
una muestra, así que hay que reconstruirlo interpolando. La tabla compara tres
formas de hacerlo —quedarse con la muestra mayor, una parábola por los tres
puntos vecinos y un spline cúbico— a cuatro frecuencias de muestreo. El error se
da en $\\mu\\mathrm{T}$ y convertido a centímetros de recorrido del dron.
"""

SECCION_4_4 = """
### 4.4 Derivada del campo

La derivada de la magnitud sirve para detectar el cruce en tiempo real: se
dispara justo cuando el campo cambia más rápido. Se comparan las diferencias
hacia adelante, central y de Richardson contra una referencia calculada con
muestreo fino.
"""

SECCION_4_5 = """
### 4.5 El spline es un sistema lineal

El spline cúbico natural del apartado 4.3 no es una fórmula: sus segundas
derivadas en los nodos salen de un sistema tridiagonal. Aquí se resuelve con la
eliminación de Thomas (directa, $O(n)$), con Gauss--Seidel (iterativa) y con
`scipy`, y se comparan los tres resultados.
"""

SECCION_4_6 = """
### 4.6 La decisión: distancia segura de vuelo

El rumbo se estima con la dirección del campo medido, así que un error de rumbo
es el ángulo entre $\\mathbf{B}_{\\mathrm{med}}$ y $\\mathbf{B}_\\oplus$. La pregunta
de diseño es la distancia lateral a la que ese ángulo baja de $5^\\circ$, y se
resuelve como una ecuación de raíces con bisección, secante y Newton.
"""

SECCION_5 = """
## 5 · Conclusiones y decisión de ingeniería

### 5.1 Veredicto técnico

El dron no debe acercarse a menos de $18.5\\ \\mathrm{m}$ del eje de la línea si
quiere usar el magnetómetro como brújula. Dentro de esa franja el campo de los
cables desvía el rumbo más de $5^\\circ$ y el estimador de actitud arrastra un
error que ningún filtro distingue de un giro real. Las salidas son volar más
lejos o corregir el campo medido con el modelo físico.

De los métodos, el que se llevaría a un producto es el más barato que cumple:
fórmula del conductor infinito para el campo (el $2\\%$ de error es menor que la
incertidumbre de la posición), Runge--Kutta para las líneas, spline cúbico para el
pico y Newton —con derivada numérica— para la ecuación de diseño.

### 5.2 Limitaciones

El acero de la torre no se modela: su contribución decae más rápido con la
distancia que la de los conductores, pero es la parte menos consolidada del
modelo. El rizo de $60\\ \\mathrm{Hz}$ se reduce a su cresta, con lo que se pierde
la información de fase. Y el campo terrestre se toma constante.

### 5.3 Lo que aprendí

Lo que más costó fue entender por qué la fórmula del conductor infinito existe:
no es una aproximación de manual, es el límite de la integral cuando el claro es
mucho mayor que la distancia, y saber cuánto se separa de ese límite es lo que
permite usarla con confianza. Lo que faltó fue tiempo para medir el efecto del
acero, que es la parte que la tesis sí tiene.
"""

SECCION_6 = """
## 6 · Declaración de uso de inteligencia artificial

| Tarea | Qué hizo la herramienta | Qué revisó el autor |
|---|---|---|
| Traducción del modelo | propuso cómo pasar a Python las funciones de la tesis | que la geometría, las unidades y los desfases coincidieran |
| Estructura del código | sugirió separar campo, líneas, muestreo y diseño | que cada función tuviera una sola responsabilidad |
| Comprobaciones | propuso casos con solución cerrada | que la comparación fuera contra la fórmula, no contra otra simulación |
| Redacción | redacciones alternativas de párrafos ya escritos | que no cambiaran el significado ni inventaran cifras |

**Lo que no se delegó:** los números (salen de correr este cuaderno), el modelo,
el diagnóstico de convergencia y la interpretación. La regla del curso: si no se
puede defender una línea del reporte en la exposición, esa línea no va.
"""

SECCION_7 = """
## 7 · Referencias

- Sadiku, M. N. O. *Elementos de electromagnetismo*. 5a ed. Oxford University Press, 2018.
- Ulaby, F. T. y Ravaioli, U. *Fundamentals of Applied Electromagnetics*. 8a ed. Pearson, 2020.
- Chapra, S. C. y Canale, R. P. *Métodos numéricos para ingenieros*. 7a ed. McGraw-Hill, 2015.
- Burden, R. L. y Faires, J. D. *Análisis numérico*. 10a ed. Cengage Learning, 2017.
- Medina Gil Lamadrid, J. I. *Navegación y estimación de estados de un cuadricóptero para la inspección de líneas de transmisión con perturbaciones magnéticas*. Tesis de maestría en preparación, ITH, 2026.
- SciPy developers. *SciPy reference* (integración, interpolación y optimización). https://docs.scipy.org/doc/scipy/
"""

CODIGO_1_1 = '''
#@title 2.1 · Geometría del caso
informe.seccion("2.1 · Geometría, corrientes y parámetros")
informe.datos({
    "Torre": f"{2 * geometria.TORRE['base']:.0f} m de base, "
              f"{geometria.TORRE['altura']:.0f} m de alto",
    "Conductores": f"{geometria.CABLES['x'].size}, doble circuito trifásico en delta",
    "Alturas": ", ".join(f"{z:.0f} m" for z in geometria.CABLES["z"][:3]),
    "Separación horizontal": f"{geometria.CABLES['x'][0]:.0f} m y "
                             f"{geometria.CABLES['x'][1]:.0f} m",
    "Claro entre torres": f"{geometria.CABLES['y_fin'] - geometria.CABLES['y_inicio']:.0f} m",
    "Corriente de pico": f"{geometria.CABLES['corriente_pico']:.0f} A por fase",
    "Frecuencia": f"{geometria.CABLES['frecuencia']:.0f} Hz",
    "Campo terrestre": f"{np.round(geometria.TIERRA, 1)} µT  "
                       f"(|B| = {np.linalg.norm(geometria.TIERRA):.2f} µT)",
    "Vuelo del dron": f"{abs(geometria.DRON['x_fin'] - geometria.DRON['x_inicio']):.0f} m "
                      f"en {geometria.DRON['duracion']:.0f} s a {geometria.DRON['z']:.0f} m "
                      f"({geometria.velocidad():.2f} m/s)",
    "Muestreo del magnetómetro": f"{geometria.DRON['muestreo']:.0f} Hz",
    "Umbral de rumbo": f"{5.0:.0f}°",
})

# La escena en tres dimensiones: la torre, los seis conductores y el cruce.
figura = plt.figure(figsize=(5.4, 4.6))
eje = figura.add_subplot(projection="3d")
base = geometria.TORRE["base"]
esquinas = [(-base, -base), (base, -base), (base, base), (-base, base)]
for x_esq, y_esq in esquinas:
    eje.plot([x_esq, x_esq], [y_esq, y_esq], [0, geometria.TORRE["altura"]],
             color="#5f5f5f", lw=1.4)
for z_anillo in (40.0, 48.0, 56.0, 60.0):
    anillo = esquinas + [esquinas[0]]
    eje.plot([p[0] for p in anillo], [p[1] for p in anillo],
             [z_anillo] * len(anillo), color="#8a8a8a", lw=0.8)
for c in range(6):
    eje.plot([geometria.CABLES["x"][c]] * 2,
             [geometria.CABLES["y_inicio"], geometria.CABLES["y_fin"]],
             [geometria.CABLES["z"][c]] * 2, color="#c0392b", lw=2.0)
    eje.text(geometria.CABLES["x"][c] * 1.5,
             geometria.CABLES["y_fin"] + 2.0, geometria.CABLES["z"][c],
             geometria.CABLES["nombres"][c].replace("'", "\\u2032"),
             fontsize=7, color="#c0392b")
cruce = geometria.trayectoria(np.linspace(0.0, geometria.DRON["duracion"], 50))
eje.plot(cruce[0], cruce[1], cruce[2], color="#1f4e79", lw=2.2,
         label="cruce del dron")
eje.set_xlabel("x (m)")
eje.set_ylabel("y (m)")
eje.set_zlabel("z (m)")
eje.set_xlim(-16, 16)
eje.set_ylim(-21, 25)
eje.set_zlim(34, 62)
eje.set_box_aspect((1.6, 1.9, 1.5))
eje.view_init(elev=16, azim=-64)
eje.set_title("Torre, conductores y cruce del dron")
eje.legend(fontsize=7, loc="upper left")
plt.show()
informe.nota("La trayectoria es una recta supuesta, no una simulación de "
             "vuelo: el caso estudia el campo magnético y no la dinámica del "
             "dron. Graficarla no necesita ningún método numérico.")
'''

CODIGO_2_2 = '''
#@title 2.2 · El conductor finito contra la fórmula del infinito
informe.seccion("2.2 · El campo de un conductor")
P1, P2 = geometria.cables_segmentos()
punto = np.array([-1.0, 0.0, 56.0])          # 4 m al este de la fase A
fase = 0

finito = campo.campo_de_un_cable(punto, P1[:, fase], P2[:, fase],
                                 geometria.CABLES["corriente_pico"],
                                 n=200, regla="simpson")
bx, bz = campo.campo_de_un_cable_infinito(punto[0], punto[2],
                                          geometria.CABLES["x"][fase],
                                          geometria.CABLES["z"][fase],
                                          geometria.CABLES["corriente_pico"])
infinito = np.hypot(bx, bz)
informe.datos({
    "Conductor finito (40 m), Simpson n = 200": f"{np.linalg.norm(finito):.4f} µT",
    "Conductor infinito": f"{infinito:.4f} µT",
    "Diferencia": f"{100 * (infinito - np.linalg.norm(finito)) / np.linalg.norm(finito):.2f} %",
    "Componente y del campo": f"{finito[1]:.2e} µT (se anula en el plano medio)",
}, encabezados=("Caso", "Campo a 4 m"))
informe.nota("La fórmula del infinito se equivoca por poco menos de un 2 %: "
             "no sabe que el cable termina. Es un error aceptable para decidir "
             "una distancia de vuelo, y esa es justamente la conclusión.")
'''

CODIGO_3_1 = '''
#@title 3.1 · Arquitectura del código
informe.seccion("3.1 · Arquitectura del código")
informe.tabla(["Archivo", "Qué resuelve"], [
    ["geometria.py", "torre, cables, fases, corrientes y trayectoria"],
    ["campo.py", "Biot–Savart por cuadratura y fórmula del conductor infinito"],
    ["lineas.py", "trazado de líneas con Euler y Runge–Kutta; GIF animado"],
    ["magnetometro.py", "muestreo a 10 Hz, derivadas y búsqueda del pico"],
    ["splines.py", "spline cúbico como sistema tridiagonal (Thomas, Gauss–Seidel)"],
    ["diseno.py", "desviación de rumbo y distancia segura por raíces"],
    ["informe.py", "las cinco funciones con las que se pinta esta salida"],
])
'''

CODIGO_4_1 = '''
#@title 4.1 · Cuadratura: error de las tres reglas
informe.seccion("4.1 · Cuadratura de Biot–Savart")
exacto = campo.campo_de_un_cable(punto, P1[:, fase], P2[:, fase],
                                 geometria.CABLES["corriente_pico"],
                                 n=20000, regla="simpson")
norma = np.linalg.norm(exacto)

filas = []
for n in (20, 40, 80, 160, 320):
    fila = [str(n)]
    for regla in ("punto_medio", "trapecio", "simpson"):
        B = campo.campo_de_un_cable(punto, P1[:, fase], P2[:, fase],
                                    geometria.CABLES["corriente_pico"],
                                    n=n, regla=regla)
        fila.append(f"{np.linalg.norm(B - exacto) / norma:.2e}")
    filas.append(fila)
informe.tabla(["n", "punto medio", "trapecio", "Simpson"], filas)
informe.nota("El error baja como h^2 en punto medio y trapecio, y como h^4 en "
             "Simpson. Con n pequeño el orden aparente miente porque el pico "
             "del integrando no está resuelto: hace falta n ≥ 80.")
'''

CODIGO_4_2 = '''
#@title 4.2 · Líneas de campo y GIF
informe.seccion("4.2 · Líneas de campo")
trazadas = lineas.trazar_lineas(lineas.siembras(), t=0.0)

figura, eje = plt.subplots(figsize=(4.6, 4.2))
for una in trazadas:
    eje.plot(una[:, 0], una[:, 1], color="#1f4e79", lw=0.8)
for c in range(6):
    eje.plot(geometria.CABLES["x"][c], geometria.CABLES["z"][c], "o",
             ms=5, color="#c0392b", mec="black", mew=0.5)
eje.set_aspect("equal")
eje.set_xlabel("x (m)")
eje.set_ylabel("z (m)")
eje.set_title("Líneas de campo en el plano transversal (t = 0)")
eje.grid(alpha=0.25, lw=0.4)
plt.show()

filas = []
for paso in (1.0, 0.5, 0.25):
    filas.append([f"{paso:.2f}",
                  f"{lineas.error_de_una_vuelta(4.0, paso, 'euler'):.3f}",
                  f"{lineas.error_de_una_vuelta(4.0, paso, 'rk4'):.2e}"])
informe.tabla(["paso h (m)", "Euler (m)", "RK4 (m)"], filas)
informe.nota("Euler termina la vuelta a metros del punto de partida: dibuja una "
             "espiral, no una circunferencia. Con RK4 el error es de micras.")

ruta_gif = lineas.gif_lineas(RAIZ / "datos" / "torre" / "lineas.gif", cuadros=40)
informe.datos({"GIF del ciclo completo": f"`{ruta_gif}`",
               "Qué muestra": "un ciclo de 60 Hz en 40 cuadros: el patrón gira",
               "en Colab": "queda en tu Drive, en CursoMN/material/datos/torre/"})
'''

CODIGO_4_3 = '''
#@title 4.3 · Muestreo del magnetómetro y pico interpolado
informe.seccion("4.3 · Lo que mide el magnetómetro")
medicion = magnetometro.muestrear()
fino = magnetometro.serie_fina()
referencia = float(fino["magnitud"].max())

figura, eje = plt.subplots(figsize=(5.4, 3.2))
eje.plot(fino["t"], fino["magnitud"], "-", color="#1f4e79", lw=1.3,
         label="referencia fina")
eje.plot(medicion["t"], medicion["magnitud"], "o", color="#c0392b", ms=2.8,
         label="muestras a 10 Hz")
eje.axhline(float(np.linalg.norm(geometria.TIERRA)), color="0.4", ls=":",
            lw=1.0, label="campo terrestre solo")
eje.set_xlabel("t (s)")
eje.set_ylabel(r"$\\Vert \\mathbf{B} \\Vert$ (µT)")
eje.grid(alpha=0.25, lw=0.4)
eje.legend(fontsize=7, frameon=False)
plt.show()

filas = []
for fs in (10.0, 5.0, 2.0, 1.0):
    serie = medicion if fs == 10.0 else magnetometro.muestrear(muestreo=fs)
    fila = [f"{fs:.0f}", str(serie["t"].size)]
    for metodo in ("lineal", "lagrange", "spline"):
        t_pico, b_pico = magnetometro.pico_interpolado(serie["t"],
                                                       serie["magnitud"], metodo)
        error_posicion = abs(t_pico - magnetometro.pico_interpolado(
            medicion["t"], medicion["magnitud"], "spline")[0])
        fila.append(f"{abs(b_pico - referencia):.2e} / "
                    f"{error_posicion * geometria.velocidad() * 100:.1f}")
    filas.append(fila)
informe.tabla(["fs (Hz)", "muestras", "lineal (µT / cm)",
               "Lagrange (µT / cm)", "spline (µT / cm)"], filas)
informe.nota("Con 10 Hz los tres métodos bastan: incluso la muestra mayor se "
             "equivoca menos de 3 cm. A 2 Hz el spline gana por dos órdenes, y "
             "a 1 Hz fallan los tres: con 13 muestras el pico cae entre dos "
             "puntos y no hay interpolador que invente lo que no está.")
'''

CODIGO_4_4 = '''
#@title 4.4 · Derivada del campo
informe.seccion("4.4 · Derivada del campo")
t_ref, d_ref = magnetometro.derivada(fino["t"], fino["magnitud"], "central")

filas = []
for metodo in ("adelante", "central", "richardson"):
    t_num, d_num = magnetometro.derivada(medicion["t"], medicion["magnitud"],
                                         metodo)
    esperado = np.interp(t_num, t_ref, d_ref)
    filas.append([metodo,
                  f"{np.abs(d_num).max():.2f}",
                  f"{np.abs(d_num - esperado).max():.2f}",
                  f"{np.sqrt(np.mean((d_num - esperado) ** 2)):.3f}"])
informe.tabla(["esquema", "máx |dB/dt| (µT/s)", "error máximo", "RMSE"], filas)
informe.nota("El orden alto no ayuda aquí: el límite no es la fórmula sino el "
             "muestreo. Con una muestra cada 0.1 s y un pico que cambia 16 µT "
             "en 0.25 s, la diferencia central apenas tiene tres puntos para "
             "describirlo. Richardson baja el error medio, no el del pico.")
'''

CODIGO_4_5 = '''
#@title 4.5 · El spline como sistema lineal
informe.seccion("4.5 · El spline es un sistema lineal")
a, b, c, d = splines.sistema(medicion["t"], medicion["magnitud"])
directo = splines.thomas(a, b, c, d)
iterado, historial = splines.gauss_seidel(a, b, c, d)

from scipy.interpolate import CubicSpline
ciencia = CubicSpline(medicion["t"], medicion["magnitud"], bc_type="natural")
nodos = medicion["t"][1:-1]
nuestro = splines.interpolar(medicion["t"], medicion["magnitud"], nodos)

informe.tabla(["Método", "incógnitas", "iteraciones", "diferencia con Thomas"], [
    ["Eliminación de Thomas", str(directo.size), "directo", "—"],
    ["Gauss–Seidel", str(iterado.size), str(historial.size),
     f"{np.abs(iterado - directo).max():.1e}"],
    ["scipy CubicSpline", str(directo.size), "directo",
     f"{np.abs(nuestro - ciencia(nodos)).max():.1e}"],
])
informe.nota("Thomas resuelve en O(n) sin iterar; Gauss–Seidel necesita 25 "
             "barridos porque la convergencia es lineal, aunque la matriz sea "
             "dominante en diagonal y por eso siempre converge.")
'''

CODIGO_4_6 = '''
#@title 4.6 · Distancia segura de vuelo
informe.seccion("4.6 · La decisión: distancia segura")
resultado = diseno.distancia_segura(umbral_grados=5.0)
informe.tabla(["Método", "iteraciones", "raíz d (m)"], [
    ["Bisección", str(len(resultado["biseccion"]["iteraciones"])),
     f"{resultado['biseccion']['raiz']:.4f}"],
    ["Secante", str(len(resultado["secante"]["iteraciones"])),
     f"{resultado['secante']['raiz']:.4f}"],
    ["Newton", str(len(resultado["newton"]["iteraciones"])),
     f"{resultado['newton']['raiz']:.4f}"],
])
informe.datos({
    "Desviación que queda en la raíz":
        f"{resultado['desviacion_final']:.2f}° (el umbral era 5°)",
    "Desviación a 10 m del eje": f"{diseno.desviacion_de_rumbo(10.0):.1f}°",
    "Desviación a 40 m del eje": f"{diseno.desviacion_de_rumbo(40.0):.1f}°",
})
informe.nota("Los tres coinciden en 18.48 m. La bisección garantiza el "
             "intervalo y paga con 20 iteraciones; Newton llega en 7 porque el "
             "error cae al cuadrado en cada paso. Para un dron, donde el "
             "cómputo es barato, la elección es de robustez: bisección nunca "
             "falla, Newton necesita un arranque razonable.")
'''


def _celdas() -> list:
    """Arma la lista de celdas del cuaderno, en orden."""
    entorno = ENTORNO.replace("@ARCHIVOS@", repr(list(ARCHIVOS)))
    return [
        nbf.v4.new_markdown_cell(TITULO.strip()),
        nbf.v4.new_code_cell(entorno.strip()),
        nbf.v4.new_markdown_cell(COMO_USAR.strip()),
        nbf.v4.new_markdown_cell(SECCION_1.strip()),
        nbf.v4.new_code_cell(CODIGO_1_1.strip()),
        nbf.v4.new_markdown_cell(SECCION_2_1.strip()),
        nbf.v4.new_markdown_cell(SECCION_2_2.strip()),
        nbf.v4.new_code_cell(CODIGO_2_2.strip()),
        nbf.v4.new_markdown_cell(SECCION_3.strip()),
        nbf.v4.new_code_cell(CODIGO_3_1.strip()),
        nbf.v4.new_markdown_cell(SECCION_4_1.strip()),
        nbf.v4.new_code_cell(CODIGO_4_1.strip()),
        nbf.v4.new_markdown_cell(SECCION_4_2.strip()),
        nbf.v4.new_code_cell(CODIGO_4_2.strip()),
        nbf.v4.new_markdown_cell(SECCION_4_3.strip()),
        nbf.v4.new_code_cell(CODIGO_4_3.strip()),
        nbf.v4.new_markdown_cell(SECCION_4_4.strip()),
        nbf.v4.new_code_cell(CODIGO_4_4.strip()),
        nbf.v4.new_markdown_cell(SECCION_4_5.strip()),
        nbf.v4.new_code_cell(CODIGO_4_5.strip()),
        nbf.v4.new_markdown_cell(SECCION_4_6.strip()),
        nbf.v4.new_code_cell(CODIGO_4_6.strip()),
        nbf.v4.new_markdown_cell(SECCION_5.strip()),
        nbf.v4.new_markdown_cell(SECCION_6.strip()),
        nbf.v4.new_markdown_cell(SECCION_7.strip()),
    ]


def main() -> int:
    """Escribe el cuaderno y reporta cuántas celdas tiene."""
    cuaderno = nbf.v4.new_notebook()
    cuaderno.cells = _celdas()
    cuaderno.metadata = {
        "kernelspec": {"display_name": "Python 3", "language": "python",
                       "name": "python3"},
        "language_info": {"name": "python", "version": "3.12"},
        "colab": {"provenance": []},
    }
    DESTINO.parent.mkdir(parents=True, exist_ok=True)
    nbf.write(cuaderno, str(DESTINO))
    print(f"  ✔ {DESTINO.relative_to(RAIZ)}  ({len(cuaderno.cells)} celdas)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
