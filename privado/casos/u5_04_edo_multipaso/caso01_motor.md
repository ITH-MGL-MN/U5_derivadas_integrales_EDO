Un motor de corriente directa de imán permanente recibe un escalón de tensión de ${{V}}\ \text{V}$ en $t = 0$ y arrastra una carga de ${{TL}}\ \text{N}\cdot\text{m}$. Sus datos son: resistencia $R = {{R}}\ \Omega$, inductancia $L = {{L_mH}}\ \text{mH}$, constante de par y de fuerza electromotriz $K_t = K_e = {{Ke}}$, inercia $J = {{J}}\ \text{kg}\cdot\text{m}^2$ y fricción viscosa $b = {{b}}\ \text{N}\cdot\text{m}\cdot\text{s}$.

Las dos ecuaciones del motor, con $i$ la corriente en amperes y $\omega$ la velocidad angular en rad/s, son:

$$L\,\frac{\mathrm{d}i}{\mathrm{d}t} = V - R\,i - K_e\,\omega$$

$$J\,\frac{\mathrm{d}\omega}{\mathrm{d}t} = K_t\,i - b\,\omega - T_L$$

El motor arranca detenido y sin corriente: $i(0) = 0$ y $\omega(0) = 0$.

**⚡ Las dos escalas de tiempo**

La parte eléctrica se acomoda en la constante de tiempo $L/R = {{tau_electrica_ms}}\ \text{ms}$; la mecánica tarda $J/b = {{tau_mecanica}}\ \text{s}$. Son ${{razon}}$ veces distintas en el mismo sistema, y eso es lo que hace rígido al problema.

**📌 El vector de estado**

Igual que en el cuaderno anterior, el estado es el vector con las dos incógnitas:

$$\mathbf{x} = \begin{bmatrix} i \\ \omega \end{bmatrix}$$

$$\frac{\mathrm{d}\mathbf{x}}{\mathrm{d}t} = \begin{bmatrix} \dfrac{V - R\,i - K_e\,\omega}{L} \\ \dfrac{K_t\,i - b\,\omega - T_L}{J} \end{bmatrix}$$

Simula hasta ${{t_final}}\ \text{s}$ y reporta dos números: la **velocidad angular final** en rad/s y la **corriente máxima** del arranque, en amperes.

**Sobre los métodos**

Euler no está en la lista: para no amplificar el error necesita un paso del
orden de la constante eléctrica, y con ese paso no llega al final del intervalo.
Los admitidos y lo que vale cada uno aparecen en la tabla de abajo.
