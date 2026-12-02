Un motor de corriente directa de imán permanente mueve una carga inercial. Recibe un escalón de tensión de ${{V}}\ \text{V}$ en $t = 0$ y arrastra un par resistente de ${{TL}}\ \text{N}\cdot\text{m}$. Sus datos: $R = {{R}}\ \Omega$, $L = {{L_mH}}\ \text{mH}$, $K_t = K_e = {{Ke}}$, $J = {{J}}\ \text{kg}\cdot\text{m}^2$ y $b = {{b}}\ \text{N}\cdot\text{m}\cdot\text{s}$. Arranca detenido y sin corriente.

Las dos ecuaciones del motor, con $i$ la corriente en amperes y $\omega$ la velocidad en rad/s, son:

$$L\,\frac{\mathrm{d}i}{\mathrm{d}t} = V - R\,i - K_e\,\omega$$

$$J\,\frac{\mathrm{d}\omega}{\mathrm{d}t} = K_t\,i - b\,\omega - T_L$$

Este motor **no es rígido**: su constante eléctrica es $L/R = {{tau_electrica_ms}}\ \text{ms}$ y la mecánica $J/b = {{tau_mecanica}}\ \text{s}$, así que un lazo de 1 ms alcanza a ver la parte rápida con holgura.

**El proyecto, en seis pasos**

Cada paso tiene su celda y su comprobación. El cuaderno te dice **qué** revisar, nunca el resultado.

1. **Los datos.** Copia los diez números de arriba en el diccionario del cuaderno.
2. **La ecuación.** Escribe `pendiente(i, w)` con esas variables.
3. **El paso de Euler.** Vuelve a escribir tu `euler_paso` del cuaderno 03.
4. **El lazo.** Corre el motor a paso fijo de $1\ \text{ms}$ hasta ${{t_final}}\ \text{s}$ y reporta la velocidad final.

`omega_causal`

5. **Los indicadores.** De tu lazo, saca la aceleración angular máxima en $\text{rad/s}^2$ con la diferencia centrada del cuaderno 01, y la carga en miliamperes-hora integrando la corriente con la regla de la derecha del cuaderno 02 y dividiendo entre 3.6.

`aceleracion_max` y `carga_mah`

6. **El integrador.** Resuelve el mismo sistema con `solve_ivp`, con el método que elijas de la tabla de abajo, y reporta la velocidad final y las evaluaciones de la pendiente.

`omega_solver` y `nfev_solver`

Al final, compara el lazo con el integrador y contesta la pregunta 3 con **tus** números.

**Cómo se califica**

Cada uno de los cuatro números vale 5 puntos y el método que declares vale 20. Los números se comparan contra la referencia **calculada con tu mismo camino**: el lazo contra un lazo de 1 ms, y el integrador contra el método que declaraste. La conclusión es la pregunta 3, que vale sus propios puntos.
