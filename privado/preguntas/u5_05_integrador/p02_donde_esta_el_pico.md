# Pregunta 2 · Dónde buscar el pico de la aceleración

En la parte B tienes que reportar la **aceleración angular máxima** de la
solución del lazo, que tiene {{N}} muestras separadas por 1 ms.

Tu motor arranca con corriente cero, y el pico de aceleración aparece cuando la
corriente llega a su máximo, entre {{A}}\ ms y {{B}}\ ms después del arranque.

¿Cómo se busca ese pico sin equivocarse?

- [ ] Evaluando $\dfrac{\mathrm{d}\omega}{\mathrm{d}t}$ en $t = 0$, que es el punto inicial conocido
- [ ] Quedándose con el valor más grande de $\omega$ y tomando ese instante
- [x] Recorriendo todos los puntos interiores de la malla y quedándose con el mayor valor absoluto de la diferencia centrada
- [ ] Sumando las diferencias hacia adelante de toda la malla
