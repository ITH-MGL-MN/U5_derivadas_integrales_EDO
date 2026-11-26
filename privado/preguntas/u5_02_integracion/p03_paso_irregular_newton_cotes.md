# Pregunta 3 · El bus CAN no respeta el paso

En el caso de la batería las muestras llegan cada ${{dt_min}}$ a ${{dt_max}}$
segundos, sin ninguna periodicidad. Quieres integrar la corriente con más
precisión que la regla de un rectángulo.

¿Qué regla de Newton–Cotes puedes aplicar **tal cual** a esos datos?

- [ ] Simpson 1/3, porque usa tres puntos y con eso corrige la curvatura
- [ ] Simpson 3/8, porque usa cuatro puntos y se adapta mejor
- [x] El trapecio, aplicando a cada intervalo su propio ancho
- [ ] Ninguna: con paso irregular hay que interpolar primero a una malla uniforme
