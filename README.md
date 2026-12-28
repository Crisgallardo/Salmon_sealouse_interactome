# Salmon_sealouse_interactome

Búsqueda de un antígeno vacunal en el piojo de mar *Caligus rogercresseyi* para *Salmo salar*,
desde un cribado estructural de interacciones proteína–proteína hasta tres constructos
recombinantes en síntesis. Los candidatos son inhibidores de proteasa del tipo Kunitz/BPTI
secretados por el parásito.

**Dashboard del proyecto: https://crisgallardo.github.io/Salmon_sealouse_interactome/**

Laboratorio de Biotecnología y Genómica Acuícola, INCAR, Universidad de Concepción.

## Estructura del repositorio

| Carpeta | Contenido |
|---|---|
| `dashboard/` | `estado.json`, la fuente única de cifras del dashboard, y los recursos de la página |
| `scripts/` | `build_dashboard.py`, que genera `_site/index.html` desde ese JSON |
| `analysis/` | Datos, secuencias, estructuras, figuras, scripts y el cuaderno del flujo de trabajo |

El dashboard se reconstruye solo en cada push a `main` que toque `dashboard/` o el script.
Para verlo en local:

```bash
python scripts/build_dashboard.py
open _site/index.html
```

## Cómo se actualiza

Las cifras no se escriben en el HTML: se editan en `dashboard/estado.json` y la página se
regenera. Lo que en ese archivo vale `null` se muestra como pendiente y nunca se rellena con
una estimación.

## Estado

Cuatro de ocho etapas completadas. Los tres genes sintéticos están en producción
(GenScript, orden U6047886G0); la expresión en *E. coli* y el ensayo de inhibición siguen
pendientes. Ningún par predicho se ha observado in vivo todavía.

El dashboard hermano de este proyecto, sobre *Piscirickettsia salmonis*, está en
[Ssal_Psal_interactome](https://crisgallardo.github.io/Ssal_Psal_interactome/).
