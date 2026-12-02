# Pregunta 1 · Qué decide el paso del lazo

En la parte A el lazo corre a $h = {{H}}\ \text{ms}$ y la constante eléctrica de
tu motor es $L/R = {{TAU}}\ \text{ms}$. Con ese paso el lazo es estable y llega
al final del intervalo sin explotar.

Si mañana el mismo lazo tiene que correr **cuatro veces más rápido** (en una
tarjeta con menos memoria, por ejemplo), ¿qué gana y qué pierde?

- [ ] Gana exactitud y pierde velocidad, porque hace más pasos por segundo
- [x] Gana velocidad al hacer menos pasos por segundo y pierde exactitud, porque el error de Euler crece con el paso
- [ ] No cambia nada: el método es el mismo
- [ ] Pierde estabilidad: con un paso más grande el método explícito siempre explota
