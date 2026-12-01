# Pregunta 3 · Una ecuación de segundo orden, dos de primero

La suspensión es $m\,\frac{\mathrm{d}^2x}{\mathrm{d}t^2} =
{{F}} - c\,\frac{\mathrm{d}x}{\mathrm{d}t} - k\,x$, una ecuación de **segundo**
orden, pero los integradores como `solve_ivp` solo aceptan sistemas de
**primer** orden.

¿Qué vector de estado hay que entregarle?

- [ ] `[x]`, y dejar que el integrador resuelva la segunda derivada
- [x] `[x, v]` con dos ecuaciones: $\frac{\mathrm{d}x}{\mathrm{d}t} = v$ y $\frac{\mathrm{d}v}{\mathrm{d}t} = (F - cv - kx)/m$
- [ ] `[x, v, a]`, incluyendo la aceleración como tercera incógnita
- [ ] `[m, c, k]`, los parámetros del sistema
