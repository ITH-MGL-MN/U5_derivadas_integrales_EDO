# 4 · EDO multipaso y rigidez

Guía del [cuaderno 04](../../notebooks/U5_04_EDO_Multipaso.ipynb). Aquí no se
programa nada: el ejercicio es **decidir** qué solver usar y demostrarlo con
números.

## Las fórmulas

Adams–Bashforth de cuarto orden, el predictor (26.44):

$$
y_{i+1}^{0} = y_i + h\left(\frac{55}{24}f_i - \frac{59}{24}f_{i-1} + \frac{37}{24}f_{i-2} - \frac{9}{24}f_{i-3}\right)
$$

Adams–Moulton de cuarto orden, el corrector (26.45):

$$
y_{i+1}^{j} = y_i + h\left(\frac{9}{24}f_{i+1}^{j-1} + \frac{19}{24}f_i - \frac{5}{24}f_{i-1} + \frac{1}{24}f_{i-2}\right)
$$

La idea es simple: en lugar de evaluar la pendiente cuatro veces en el paso
actual como RK4, se **reutilizan** las pendientes de los pasos anteriores, que
ya están calculadas.

## Figura 26.1 · una EDO rígida de una sola ecuación

![Figura 26.1: solución de una EDO rígida](../figuras/libro/fig26_1_edo_rigida.png)

El ejemplo del libro es una sola ecuación, la (26.1):

$$
\frac{\mathrm{d}y}{\mathrm{d}t} = -1000\,y + 3000 - 2000\,e^{-t}
$$

cuya solución analítica, con $y(0)=0$, es

$$
y = 3 - 0.998e^{-1000t} - 2.002e^{-t}
$$

La gráfica parece una curva que arranca en $y = 1$ y sube despacio hasta 3; el
recuadro amplía los primeros 0.02 s y ahí aparece el salto real de 0 a 1, que
dura menos de 0.005 s. Son dos exponenciales con ritmos separados por mil veces:
el término rápido se agota en la primera milésima y después manda el lento. Esa
convivencia es la rigidez, y es la razón de que haya que ampliar para verla.

## Figura 26.2 · Euler explícito contra implícito

![Figura 26.2a: Euler explícito](../figuras/libro/fig26_2a_euler_explicito.png)

Con Euler explícito y $h = 0.0005$ s la curva numérica sigue a la exacta; con
$h = 0.0015$ s salta a 1.5 en el primer paso, cae a 0.75, vuelve a subir a 1.13 y
oscila alrededor del valor correcto. El factor que multiplica al error en cada
paso es $1 - 1000h$: con $0.0005$ vale $0.5$, con $0.0015$ vale $-0.5$ (se apaga
cambiando de signo) y con $0.0025$ vale $-1.5$, o sea que crece. El límite de
estabilidad es $h = 2/1000 = 0.002$ s, y el paso que da precisión es menor aún.

![Figura 26.2b: Euler implícito](../figuras/libro/fig26_2b_euler_implicito.png)

La misma EDO con Euler implícito y $h = 0.05$ s, hasta $t = 0.4$ s: la poligonal
numérica se encima con la exacta en todo el intervalo (acierta hasta el cuarto
decimal) con un paso más de treinta veces mayor que el que hacía oscilar al
explícito. Al mirar hacia adelante, el método amortigua justo lo que al explícito
lo hacía explotar. El precio: cada paso cuesta resolver una ecuación (aquí un
despeje; en un sistema, un sistema de ecuaciones) y el método es de primer orden.

## Figura 26.6 · cómo trabaja un multipaso

![Figura 26.6: estrategia multipaso](../figuras/libro/fig26_6_multipaso.png)

Tres paneles de la misma curva. Los círculos son los nodos ya conocidos y la
cruz es el punto que hay que estimar; el rótulo "Interpolación" señala el nodo
que se obtiene combinando a sus vecinos, y las líneas verticales proyectan los
nodos del panel a) sobre los de b) y c). Lo que cambia entre un método y otro es
**cuántos nodos anteriores se usan y con qué pesos**: el panel a) usa tres, el
b) siete y el c) tres. Con más nodos, el mismo tramo se describe con más
información y el error baja sin evaluar la función de nuevo. El ahorro tiene
precio: al principio no hay nodos previos y hay que arrancar con un método de un
paso. La figura no trae escala ni fórmula: dice cómo se elige la información, no
cuánto se gana.

## Qué método, en Python y en MATLAB

| Método | En Python | En MATLAB | Cuándo usarlo | Cuándo no |
|---|---|---|---|---|
| Adams–Bashforth 4 | se programa | se programa | Cada evaluación de la pendiente es carísima | Al arrancar: necesita cuatro puntos previos |
| Adams–Moulton 4 | se programa | se programa | Como corrector del predictor anterior | Solo: es implícito y hay que iterarlo |
| Predictor–corrector con tolerancia | se programa | se programa | Quieres controlar cuántas iteraciones del corrector haces | Implementación rápida: `ode113` ya lo hace |
| Adams de orden variable | `solve_ivp(method='LSODA')` o a mano | `ode113` | Trayectorias largas y suaves, tolerancias exigentes | Sistemas rígidos: el paso se hunde |
| BDF | `solve_ivp(method='BDF')` | `ode15s` | **Sistemas rígidos**: constantes de tiempo muy distintas | Sistemas no rígidos y cortos: más caro que RK45 |
| Radau | `solve_ivp(method='Radau')` | `ode23s`, `ode23tb` | Rigidez fuerte con tolerancias finas | Integraciones cortas y suaves |
| LSODA | `solve_ivp(method='LSODA')` | `ode15s` automático | No sabes si es rígido y no quieres averiguarlo | Cuando quieres control explícito del método |

## Cómo se diagnostica la rigidez

Un sistema es rígido cuando sus escalas de tiempo están muy separadas: el
cociente entre el eigenvalor más grande y el más pequeño de la matriz jacobiana
es enorme. En la práctica se detecta por el **síntoma**, no por el cálculo:

| Síntoma | Qué significa | Qué hacer |
|---|---|---|
| El número de evaluaciones es altísimo sobre una curva que se ve suave | El paso explícito está limitado por estabilidad, no por precisión | Cambiar a un método implícito |
| El paso se encoge casi a cero en un tramo corto | Ahí hay una constante de tiempo rápida | `BDF`, `Radau`, `LSODA` |
| `status != 0` ("step size too small") | El integrador explícito no puede avanzar | Lo mismo que arriba |
| RK45 tarda segundos donde BDF tarda milisegundos | Rigidez confirmada | Reportar las evaluaciones de ambos como evidencia |

```python
sol45 = solve_ivp(f, [0, 1], y0, method="RK45")
solbdf = solve_ivp(f, [0, 1], y0, method="BDF")
print(sol45.nfev, solbdf.nfev)     # si difieren en órdenes de magnitud: es rígido
```

```matlab
s45 = ode45(@f, [0 1], y0, odeset('Stats', 'on'));
s15 = ode15s(@f, [0 1], y0, odeset('Stats', 'on'));
s45.stats.nfev, s15.stats.nfev
```

## Cómo se elige

1. **Primero el diagnóstico:** corre el método explícito y mira cuántas veces
   evaluó la pendiente.
2. **Si el número es razonable**, quédate ahí: los implícitos cuestan más por
   paso.
3. **Si el número explota o el paso se hunde**, cambia a un implícito y vuelve a
   medir. La comparación de los dos números **es** la justificación.
4. **Si no quieres diagnosticar**, `LSODA` decide solo; pero entonces no tienes
   evidencia que reportar.
