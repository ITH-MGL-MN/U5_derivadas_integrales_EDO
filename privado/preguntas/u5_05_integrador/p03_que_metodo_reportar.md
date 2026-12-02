# Pregunta 3 · Qué método entregar

La parte D del proyecto. En tus números, el lazo causal de 1 ms quedó a
**{{DESV}}\ %** de la solución del integrador, y el integrador que probaste costó
**{{NFEV}}** evaluaciones de la pendiente para {{PASOS}} instantes guardados.

Tu motor no es rígido: la constante eléctrica es de {{TAU}}\ ms contra {{TAUM}}\ s
de la mecánica, y el lazo de 1 ms es estable.

¿Qué entregas y cómo lo justificas?

- [ ] El lazo causal: es lo que correría en un microcontrolador y llega al mismo número
- [ ] El integrador, sin decir cuál: todos dan lo mismo y da igual
- [x] El integrador adaptativo (RK45 o DOP853), declarando su tolerancia y el número de evaluaciones; el lazo se reporta aparte como versión de tiempo real
- [ ] El implícito (BDF o Radau), porque siempre es más estable y por lo tanto mejor
