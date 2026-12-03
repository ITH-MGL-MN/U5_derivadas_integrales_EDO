# 5 · Proyecto integrador

Versión larga del proyecto. El ejemplo resuelto, paso a paso y con el reporte completo, está en
[cuaderno 05b](../../notebooks/U5_05b_Guia_del_Reporte.ipynb), para imprimir o
leer sin el cuaderno. Los datos numéricos son los de tu semilla: están en el
cuaderno, no aquí.

## El sistema

Un motor de corriente directa de imán permanente con carga inercial. Recibe un
escalón de tensión y arranca detenido y sin corriente. Sus dos ecuaciones, con
$i$ la corriente y $\omega$ la velocidad angular, son:

$$
L\,\frac{\mathrm{d}i}{\mathrm{d}t} = V - R\,i - K_e\,\omega
$$

$$
J\,\frac{\mathrm{d}\omega}{\mathrm{d}t} = K_t\,i - b\,\omega - T_L
$$

donde $R$ es la resistencia, $L$ la inductancia, $K_t = K_e$ las constantes de
par y de fuerza electromotriz, $J$ la inercia, $b$ la fricción viscosa, $V$ la
tensión aplicada y $T_L$ el par de carga.

Este motor **no es rígido**: la constante eléctrica $L/R$ está en milisegundos y
la mecánica $J/b$ en segundos, con una separación que un lazo de 1 ms cubre con
holgura. El proyecto, por lo tanto, no se trata de estabilidad sino de exactitud
y de costo.

## Los seis pasos

Cada paso tiene su celda en el cuaderno y una comprobación que dice **qué**
revisar, nunca el resultado.

1. **Los datos.** Copiar los diez números del enunciado en el diccionario
   `PARAMETROS`. La comprobación los revisa uno por uno.
2. **La ecuación.** Escribir `pendiente(i, w)`, que devuelve las dos derivadas,
   con las variables del paso 1.
3. **El paso de Euler.** Reescribir `euler_paso(f, t, y, h)`, la misma función
   del cuaderno 03, con `ValueError` si el paso no es positivo.
4. **El lazo.** Correr el motor a paso fijo de 1 ms y reportar
   `omega_causal` (rad/s).
5. **Los indicadores.** De ese lazo: `aceleracion_max` (rad/s², con la
   diferencia centrada del cuaderno 01) y `carga_mah` (miliamperes-hora, con la
   regla de la derecha del cuaderno 02, dividiendo entre 3.6).
6. **El integrador.** Resolver el mismo sistema con `solve_ivp`, con el método
   que salga de la [guía del cuaderno 04](catalogo_04_edo_multipaso.md), y
   reportar `omega_solver` (rad/s) y `nfev_solver` (evaluaciones).

Después, la conclusión: comparar el lazo con el integrador usando los propios
números y contestar la pregunta 3 del cuaderno.

## Cómo se califica

| Concepto | Puntos |
|---|---|
| Método declarado en la parte C | 20 |
| `omega_causal` | 5 |
| `aceleracion_max` | 5 |
| `carga_mah` | 5 |
| `omega_solver` | 5 |

Los números se comparan contra la referencia **calculada con tu mismo camino**:
el lazo contra un lazo de 1 ms, y el integrador contra el método que declaraste.
No hay una única verdad numérica; hay caminos defendibles y caminos que no lo
son. Las tres preguntas del cuaderno valen 20 puntos cada una.

## Errores que cuestan puntos

1. **Evaluar la aceleración en $t = 0$.** Ahí la corriente es cero y la
   aceleración es pequeña: el pico está algunos milisegundos después.
2. **Reportar la carga en Ah cuando se pide en mAh.** La integral da coulombs;
   entre 3600 son amperes-hora y entre 3.6, miliamperes-hora.
3. **Confundir el máximo de $\omega$ con el máximo de su derivada.** Son dos
   variables distintas.
4. **Declarar un método que no usaste.** La comparación se hace contra la
   referencia de ese método, así que el número deja de cuadrar.
5. **No reportar `nfev`.** Sin ese número la elección del método es una opinión,
   y la pregunta 3 no se puede contestar con evidencia.
6. **Presentar el lazo causal como el resultado final.** El lazo no se descarta:
   se reporta como la versión de tiempo real, con su desviación medida al lado.
