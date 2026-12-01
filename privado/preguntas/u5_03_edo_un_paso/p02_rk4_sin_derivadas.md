# Pregunta 2 · Lo que RK4 no necesita

Un método de Taylor de cuarto orden para resolver una EDO necesita las derivadas
de la pendiente respecto de $t$ y de $y$: es decir, derivar la función a mano.

RK4 también es de cuarto orden, pero con $h = {{h}}$ solo evalúa la pendiente
cuatro veces. ¿Qué usa en lugar de esas derivadas?

- [ ] Aproxima las derivadas con diferencias finitas de la propia pendiente
- [x] Combina cuatro pendientes evaluadas en puntos distintos del intervalo, con pesos elegidos para cancelar los términos de error
- [ ] Interpola la solución con un polinomio de cuarto grado al final
- [ ] Repite Euler cuatro veces con pasos de distinto tamaño
