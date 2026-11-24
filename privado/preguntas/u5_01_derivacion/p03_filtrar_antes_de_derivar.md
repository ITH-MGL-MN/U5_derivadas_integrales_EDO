# Pregunta 3 · Dos derivadas sobre la misma señal

El encoder del brazo entrega la posición angular con un ruido de
$\sigma = {{sigma}}\ \mathrm{rad}$ y una muestra cada $h = {{h}}\ \mathrm{ms}$.
Para estimar la **aceleración** hay que derivar dos veces.

¿Cuál es el orden correcto de las operaciones?

- [ ] Derivar dos veces y filtrar al final: así se quita el ruido ya amplificado
- [x] Filtrar primero y derivar después, porque al derivar el ruido crece como $1/h$ y al derivar dos veces como $1/h^2$
- [ ] Reducir $h$ todo lo posible: con pasos más finos el ruido también baja
- [ ] Da igual el orden: la derivada y el filtro son operaciones que conmutan
