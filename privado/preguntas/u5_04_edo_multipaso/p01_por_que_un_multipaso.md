# Pregunta 1 · De dónde sale el ahorro de un multipaso

Un método de un paso calcula la pendiente $f(t, y)$ varias veces **dentro** del
mismo intervalo: RK4 la evalúa 4 veces para avanzar un solo paso.

Un método multipaso de 4 nodos, con el mismo paso $h$, avanza un paso
recalculando la pendiente **una sola vez**.

Si el intervalo tiene $N = {{N}}$ pasos y los primeros ya están calculados,
¿qué se ahorra Adams-Bashforth de 4 nodos frente a RK4?

- [ ] Nada: los dos evalúan la pendiente cuatro veces por paso
- [x] Tres evaluaciones por paso: las otras tres pendientes ya se habían calculado antes y se guardan
- [ ] La mitad del error, porque el paso puede ser el doble de grande
- [ ] Las condiciones iniciales, porque no necesita ninguna
