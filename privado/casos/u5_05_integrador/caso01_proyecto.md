Un motor de corriente directa de imán permanente mueve una carga inercial. Recibe un escalón de tensión de ${{V}}\ \text{V}$ en $t = 0$ y arrastra un par resistente de ${{TL}}\ \text{N}\cdot\text{m}$. Sus datos: $R = {{R}}\ \Omega$, $L = {{L_mH}}\ \text{mH}$, $K_t = K_e = {{Ke}}$, $J = {{J}}\ \text{kg}\cdot\text{m}^2$ y $b = {{b}}\ \text{N}\cdot\text{m}\cdot\text{s}$. Arranca detenido y sin corriente.

Las dos ecuaciones del motor, con $i$ la corriente en amperes y $\omega$ la velocidad en rad/s, son:

$$L\,\frac{\mathrm{d}i}{\mathrm{d}t} = V - R\,i - K_e\,\omega$$

$$J\,\frac{\mathrm{d}\omega}{\mathrm{d}t} = K_t\,i - b\,\omega - T_L$$

Este motor **no es rígido**: su constante eléctrica es $L/R = {{tau_electrica_ms}}\ \text{ms}$ y la mecánica $J/b = {{tau_mecanica}}\ \text{s}$, así que un lazo de 1 ms alcanza a ver la parte rápida con holgura.

**Parte A · el lazo causal**

Corre el motor con un bucle de paso fijo de $1\ \text{ms}$ hasta ${{t_final}}\ \text{s}$, usando el mismo paso de Euler que escribiste en el cuaderno 03. Reporta la velocidad angular final:

`omega_causal`

**Parte B · los indicadores**

Con la solución del lazo, calcula dos indicadores:

1. La **aceleración angular máxima**, en $\text{rad/s}^2$, estimando $\dfrac{\mathrm{d}\omega}{\mathrm{d}t}$ con la diferencia centrada del cuaderno 01 sobre la malla de 1 ms.
2. La **carga eléctrica total** que entregó la fuente, en miliamperes-hora, integrando la corriente con la regla de la derecha del cuaderno 02 y dividiendo entre 3.6.

`aceleracion_max` y `carga_mah`

**Parte C · el integrador**

Resuelve el mismo sistema con `solve_ivp`, con el método que tú elijas de la tabla de abajo, y reporta la velocidad final y el número de evaluaciones de la pendiente:

`omega_solver` y `nfev_solver`

**Parte D · la conclusión**

Compara el lazo causal con el integrador y contesta la pregunta 3 del cuaderno con **tus** números: qué tan lejos quedó el lazo, cuánto costó cada camino y qué método conviene reportar.

**Cómo se califica el proyecto**

Cada uno de los cuatro números vale 5 puntos y el método que declares en la parte C vale 20. Los números se comparan contra la referencia **calculada con tu mismo camino**: el lazo causal contra un lazo de 1 ms, y el integrador contra el método que declaraste.
