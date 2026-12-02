# 5 · Proyecto integrador

Versión larga del enunciado del
[cuaderno 05](../../notebooks/U5_05_Proyecto_Integrador.ipynb), para imprimir o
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

## Parte A · el lazo causal (20 puntos con la parte C)

Corre el motor con un bucle de paso fijo de 1 ms hasta el instante final del
enunciado, usando el paso de Euler del cuaderno 03. Reporta:

- `omega_causal`: la velocidad angular final, en rad/s.

## Parte B · los indicadores (incluidos en los 20 de los números)

Con la solución del lazo:

- `aceleracion_max`: la aceleración angular máxima, en rad/s², estimando
  $\mathrm{d}\omega/\mathrm{d}t$ con la diferencia centrada del cuaderno 01 sobre
  la malla de 1 ms.
- `carga_mah`: la carga eléctrica total entregada por la fuente, en
  miliamperes-hora, integrando la corriente con la regla de la derecha del
  cuaderno 02 y dividiendo entre 3.6.

## Parte C · el integrador (20 puntos)

Resuelve el mismo sistema con `solve_ivp`, con el método que elijas según la
[guía del cuaderno 04](catalogo_04_edo_multipaso.md), y reporta:

- `omega_solver`: la velocidad angular final, en rad/s.
- `nfev_solver`: el número de evaluaciones de la pendiente (no se califica, se
  usa en la conclusión).

## Parte D · la conclusión

Contesta la pregunta 3 del cuaderno comparando tus propios números: qué tan
lejos quedó el lazo causal, cuánto costó cada camino y qué conviene entregar. La
respuesta correcta no es "el mejor método", sino **el método adecuado a este
sistema, con la evidencia a la vista**.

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
