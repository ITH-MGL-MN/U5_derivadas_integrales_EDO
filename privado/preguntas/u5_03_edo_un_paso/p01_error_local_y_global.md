# Pregunta 1 · El error de un paso y el de todo el intervalo

Euler comete un error de orden $h^2$ en **cada paso**. Para llegar de $t_0$ a
$t_f$ con paso $h$ hacen falta $N = {{N}}$ pasos.

¿Qué orden tiene el error **acumulado** al final del intervalo?

- [ ] $O(h^2)$, porque cada paso comete ese error
- [x] $O(h)$, porque los $N$ errores de cada paso se suman y $N$ crece al reducir $h$
- [ ] $O(h^3)$, porque los errores se cancelan entre pasos
- [ ] No tiene orden: depende solo de la ecuación
