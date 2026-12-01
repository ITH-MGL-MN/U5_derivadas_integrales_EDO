La suspensión de un robot es una masa de ${{m}}\ \text{kg}$ sobre un resorte de ${{k}}\ \text{N/m}$ con un amortiguador de ${{c}}\ \text{N}\cdot\text{s/m}$. Se aplica una fuerza constante de ${{F}}\ \text{N}$ y el sistema arranca en reposo. Su frecuencia natural es ${{frecuencia}}\ \text{rad/s}$.

La ecuación de movimiento de segundo orden es:

$$m\,\frac{\mathrm{d}^2x}{\mathrm{d}t^2} = F - c\,\frac{\mathrm{d}x}{\mathrm{d}t} - k\,x$$

con $x(0) = 0$ y $v(0) = 0$, donde $m$ es la masa, $c$ el amortiguamiento, $k$ la rigidez y $F$ la fuerza aplicada.

**🔄 Cómo convertirla a un sistema de primer orden (Espacio de Estados)**

Los integradores numéricos (`solve_ivp`, Euler, RK4) solo resuelven ecuaciones de **primer orden**. Para bajar el orden, definimos un vector de estado con dos variables: la posición $x$ y la velocidad $v$.

1. **Primera ecuación (derivada de la posición):** por definición, $\dfrac{\mathrm{d}x}{\mathrm{d}t} = v$.
2. **Segunda ecuación (derivada de la velocidad):** como $\dfrac{\mathrm{d}v}{\mathrm{d}t} = \dfrac{\mathrm{d}^2x}{\mathrm{d}t^2}$, despejamos la aceleración de la ecuación original:

$$\frac{\mathrm{d}v}{\mathrm{d}t} = \frac{F - c\,v - k\,x}{m}$$

Así obtenemos el sistema listo para programar:

$$\frac{\mathrm{d}}{\mathrm{d}t}\begin{bmatrix} x \\ v \end{bmatrix} = \begin{bmatrix} v \\ \dfrac{F - c\,v - k\,x}{m} \end{bmatrix}$$

Simula hasta ${{t_final}}\ \text{s}$ y reporta el desplazamiento máximo en metros. Para un lazo de paso fijo, usa un paso de ${{dt_recomendado}}\ \text{s}$.
