# Reporte del proyecto final (plantilla con ejemplo)

Este directorio es el **reporte ya escrito**: el ejemplo perfecto que acompaña al
[cuaderno 05b](../../notebooks/U5_05b_Guia_del_Reporte.ipynb). Sirve como
plantilla: se copia, se cambia el caso y se entrega.

## Cómo compilarlo

```bash
cd reporte
pdflatex main.tex
bibtex main
pdflatex main.tex
pdflatex main.tex          # la segunda pasada resuelve las referencias
```

Si usas Overleaf: sube la carpeta completa (`main.tex`, `clases.cls`,
`referencias.bib`, `portada/`, `secciones/` e `img/`) y compila con pdfLaTeX. El
`.bib` se procesa solo.

## Qué cambiar para convertirlo en tu reporte

| Paso | Qué cambiar | Archivo |
|---|---|---|
| 1 | Portada: equipo, título y fotos | `portada/portada.tex` |
| 2 | Los parámetros de tu caso | `lib/reporte/modelo.py` (claves `MOTOR` y `ROBOT`) |
| 3 | Las ecuaciones si tu sistema es otro | `lib/reporte/modelo.py`, función `motor()` |
| 4 | Regenerar las figuras | `python tools/figuras_reporte.py` |
| 5 | La interpretación de cada figura | `secciones/04_resultados.tex` |
| 6 | Tus referencias, citadas en el texto | `referencias.bib` y `\cite{}` |

## Estructura

```text
reporte/
├── main.tex                  documento maestro
├── clases.cls                clase con los paquetes del curso
├── referencias.bib           bibliografía (IEEE)
├── portada/portada.tex       portada con logos y tabla de contribución
├── secciones/
│   ├── 01_introduccion.tex
│   ├── 02_modelo.tex         incluye los métodos "invisibles"
│   ├── 03_implementacion.tex
│   ├── 04_resultados.tex     ocho figuras y siete tablas
│   └── 05_conclusion.tex
└── img/                      figuras PNG y el GIF de la animación
```

## Reglas de forma que revisa la rúbrica

1. **Todas las figuras y tablas llevan pie con fuente** ("Fuente: elaboración
   propia" o la cita).
2. **Las ecuaciones son nativas de LaTeX**, nunca capturas de pantalla.
3. **La bibliografía se cita en el texto**, no solo se lista al final.
4. **Cada figura se interpreta** en el párrafo siguiente: qué se aprende de ella.

> Las figuras se generan con `tools/figuras_reporte.py`, que lee el mismo modelo
> que el cuaderno. Si cambias los parámetros, vuelve a correrlo antes de compilar.
