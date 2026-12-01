# Pregunta 3 · Por qué el paso no lo pone la precisión

En el motor de tu caso, la parte eléctrica tiene una constante de tiempo de
${{TAU_E}}$ s y la mecánica de ${{TAU_M}}$ s. La corriente se acomoda en
milisegundos; la velocidad tarda segundos.

Un integrador explícito como RK45 pidió del orden de **{{VECES}} veces** más
evaluaciones que LSODA para dar el mismo número.

¿Qué significa eso?

- [ ] Que RK45 es más preciso y por eso trabaja más
- [ ] Que el modelo está mal planteado
- [x] Que el paso está limitado por la estabilidad del método (la escala rápida), no por la precisión que pediste: paga pasos diminutos donde la solución ya es suave
- [ ] Que hay que relajar la tolerancia para que corra
