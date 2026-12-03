# Esquema de `data.json`

La plantilla (`web/`) lee `web/data.json`; si no existe, usa `web/data.sample.json`.
`?sample` en la URL fuerza el ejemplo. `scripts/export_stats.py --web` escribe
`web/data.json` (ignorado por git).

Una slide no aparece si le falta su dato o si su id está en `hidden`.

| Campo | Tipo | Slide | Notas |
|---|---|---|---|
| `year` | número | todas | Año del Wrapped |
| `handle` | texto | `card` | Tu handle (`@…`). Va al pie de la tarjeta final, sobre el crédito del kit |
| `firstChat` | `{date, title, message}` | `firstChat` | Primer chat del año. `date` ISO. La burbuja escribe `message`; si es null, usa `title` |
| `hoursTotal` | número | `time` | Horas estimadas: bloques de actividad con corte de 30 min, sin contar dos veces el mismo rato |
| `daysTotal` | número | `time` | `hoursTotal / 24` |
| `peakHour` | 0–23 | `peak` | Hora con más mensajes tuyos (zona horaria de tu computador) |
| `hourHistogram` | 24 números | `peak` | Mensajes tuyos por hora |
| `lateNightShare` | 0–1 | (tipo) | Parte de tus mensajes entre 0 y 5 am |
| `streak` | `{days, from, to}` | `streak` | Racha más larga de días seguidos |
| `activeDays` | fechas ISO | `streak` | Días con al menos un mensaje tuyo; prenden el calendario |
| `topDay` | `{date, messages}` | `topDay` | |
| `catchphrase` | `{ranking?, word, count, claudeCount, remate?, cardWord?, cardCount?}` | `catchphrase`, `card` | Con `ranking` (`[{text, count}]`, 3 o 5 filas) es un top al estilo Spotify: entran de la última a la primera y la 1 queda gigante. Sin `ranking`, muletilla única (`claudeCount` 0 → "Claude no te devolvió ninguno."). El ranking sale del diccionario de muletillas informales de `config/catchphrases.json`; si "weón" no entra, el remate dice cuántas veces lo usaste. `cardWord`/`cardCount`: otra palabra para la tarjeta, aunque no esté en el ranking (se define en `cardWord` de `config/catchphrases.json`; sin ella va la primera del ranking) |
| `manners` | `{gracias, porFavor, perdon, total?}` | `manners` | `porFavor` suma "por favor", "porfavor", "porfa" y "pls" (por eso no entran al ranking de muletillas) y sale grande; gracias y perdón van debajo. Con `total` muestra "en N mensajes"; si las gracias son menos del 5% del total, el remate es "N 'gracias'. Poco para lo mucho que trabajamos juntos." |
| `patience` | `{count, detail, label, remate, rotan, pairs, banned, cardLabel, quotes?}` | `patience`, `card` | Sale de `config/patience.json`: tus palabras clave (por defecto "de nuevo", "otra vez", "así no"), la etiqueta y el remate (`{next}` = total + 1). `rotan`: palabras que pasan en la animación; `pairs`: pares `[mala, buena]` que se tachan y corrigen. `banned`: cuántas palabras le dejaste prohibidas; agrega "Y le dejé una lista de N palabras prohibidas." `cardLabel`: etiqueta en la tarjeta. `quotes` (`[{date, text}]`, hasta 4): la slide `escalation` las muestra como mensajes que llegan; sin `quotes`, se oculta. Candidatas en `data/for_review.md` |
| `randomQuestion` | texto o `{text, date}` | `random` | Lo eliges tú (ver `data/for_review.md`). Con `date`, la fecha sale chica bajo la burbuja, como la hora de un mensaje |
| `people` | `[{name, count}]` | `people` | Solo nombre de pila. Oculta por defecto |
| `work` | `{commits, commitsTotal, prs, named, projects, brandings, fastest, slowest}` | `work` | Se muestran hasta 5 filas, en ese orden, de los que no son null. Con `commitsTotal`, la fila de commits dice "de N commits (X%)". `named` es una lista de nombres |
| `type` | `{id, name, why, remate, near?}` | `type`, `card` | Sale de `config/types.json`. `id: buho` dibuja la luna. `near`: tipo que quedó entre 0,9 y 1 de puntaje ("a un pelo de…") |
| `claudeLine` | texto | `claudeLine`, `card` | Lo eliges tú. Hasta ~45 palabras: la letra se achica con el largo |
| `card` | 4 × `{value, label}` | `card` | `value` va como texto, ya formateado ("1.240", "23:00") |
| `hidden` | ids | — | Si falta, vale `["people"]` |
| `copy` | objeto | todas | Opcional. Pisa cualquier texto: `copy.<id>.<campo>` (ver `COPY` en `web/app.js`) |

## Ids y orden de las slides

1. `firstChat` · 2. `time` · 3. `peak` · 4. `streak` · 5. `topDay` · 6. `catchphrase` ·
7. `manners` · 8. `escalation` · 9. `patience` · 10. `random` · 11. `people` · 12. `work` ·
13. `type` · 14. `claudeLine` · 15. `card`

## Parámetros de URL

- `?sample`: usa `data.sample.json` aunque exista `data.json`.
- `?grabar`: modo grabación. Esconde todo menos la historia; en el teléfono va a pantalla completa. Si agregas la página a la pantalla de inicio del iPhone, abre sin las barras de Safari (`manifest.webmanifest` parte en `?grabar`).
- `?s=5`: parte en la slide 5 (contando solo las visibles).

## Elecciones a mano: `data/overrides.json`

`scripts/export_stats.py` regenera `data/wrapped.json` (y `web/data.json` con `--web`) en
cada corrida. Lo que eliges a mano (pregunta random, frase de Claude, proyectos, `hidden`,
`copy`) va en `data/overrides.json`, que se mezcla encima: los objetos se mezclan por clave
y el resto se reemplaza.

```json
{
  "handle": "@tunombre",
  "randomQuestion": "¿…?",
  "claudeLine": "…",
  "work": { "brandings": 5 },
  "hidden": []
}
```

## Reglas de los conteos de texto

- Solo mensajes con fecha entre el 1 de enero y hoy, en la zona horaria de tu computador.
- Muletilla, educación, paciencia (palabras clave de `config/patience.json`), palabras y gente usan solo lo que escribiste: sin bloques
  de código, código en línea, citas (`>`) ni adjuntos. Tus mensajes de más de 2.000
  caracteres cuentan como mensaje pero no entran a esos conteos (casi siempre son textos
  pegados).
- Las comparaciones no distinguen mayúsculas ni tildes.
- Tiempo, racha, hora peak y día top suman chats y sesiones de Claude Code, uniendo los
  intervalos que se pisan.
- Lo automático sale de todos los conteos: chats que parten con el mismo prompt largo que
  otros 2 o más chats (tareas programadas), mensajes largos idénticos que se repiten en 3
  chats o más (plantillas) con su respuesta, y sesiones de Claude Code con `<scheduled-task>`.
