# Pregunta 2 · Por qué el multipaso no desplazó a RK4

En el laboratorio, con el mismo paso de ${{H}}$, Adams-Bashforth de 4 nodos
llegó con un error parecido al de RK4 y con menos evaluaciones de la pendiente.
Aun así, los integradores modernos siguen prefiriendo métodos de un paso.

¿Cuál es la razón de fondo?

- [ ] Que Adams-Bashforth es inestable y RK4 no
- [x] Que no arranca solo: necesita varios valores previos, así que hay que sembrarlo con un método de un paso, y cambiar el paso a media marcha obliga a volver a sembrarlo
- [ ] Que solo funciona con ecuaciones lineales
- [ ] Que exige que la solución sea periódica
