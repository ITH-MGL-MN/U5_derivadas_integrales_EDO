# Pregunta 2 · Los extremos de la señal

Tu lazo tiene $N = {{N}}$ muestras separadas por $h = {{h}}\ \mathrm{ms}$ y
estás derivando con la diferencia centrada:

$$
f'(x_i) \approx \frac{f(x_{i+1}) - f(x_{i-1})}{2h}
$$

En el **primer** y en el **último** punto de la señal, ¿qué pasa?

- [ ] Se obtiene el mismo orden de error, porque la fórmula no cambia
- [x] No se puede aplicar: falta un vecino, así que en los extremos hay que usar una diferencia de un solo lado
- [ ] Se obtiene el doble de precisión, porque solo hay un vecino
- [ ] Hay que repetir el primer y el último valor para poder calcularla
