# Claude Wrapped

Tu año con Claude en historias, al estilo del Spotify Wrapped: cuánto tiempo pasaron juntos, tu hora peak, tus muletillas, tu racha, qué tipo de usuario eres y un roast de Claude sobre ti. Con tus datos reales, calculados en tu computador.

Proyecto personal de [@daniellr](https://instagram.com/daniellr). No es oficial ni está afiliado a Anthropic.

## Así se ve

<p>
  <img src="docs/screenshots/tiktok-06-catchphrase.png" width="260" alt="Slide de muletillas: el ranking de lo que más le repites a Claude">
  <img src="docs/screenshots/tiktok-13-type.png" width="260" alt="Slide del tipo de usuario que te salió">
  <img src="docs/screenshots/tiktok-15-card.png" width="260" alt="Tarjeta final con tus números, tu handle y el roast de Claude">
</p>

## Qué necesitas

- Una cuenta de Claude con tus chats. El export está disponible en los planes Free, Pro, Max y Ultra. En Team o Enterprise lo tiene que habilitar quien administra la organización.
- Claude Code en tu computador.
- Python 3 (viene con macOS).
- Opcional: tu teléfono en el mismo wifi, para verlo y grabarlo.

## Paso 1: pide tu export

1. En Claude, en la web o en la app de escritorio, ve a Settings > Privacy y toca Export data.
2. Te llega un correo que dice que está en proceso. Cuando esté listo, llega otro con el link. Puede tardar.
3. Descarga lo que te entregue en tu carpeta de Descargas. Si es un archivo manifest con links a varios zips, no te preocupes: el prompt del paso 2 te arma una página para bajarlos.

## Paso 2: pega este prompt en Claude Code

```
Quiero armar mi Claude Wrapped con la plantilla de github.com/daniellr/kit (carpeta claude-wrapped). Todo tiene que correr en mi computador: no subas mis datos a ningún lado.

1. Clona daniellr/kit en ~/claude-wrapped-kit (o actualízalo si ya existe) y trabaja en la carpeta claude-wrapped.
2. Busca mi export de Claude en Descargas: zips (conversations-*, projects-*, light_metadata-*, memories-*) o un archivo manifest-*.json. Si solo está el manifest, no abras sus links tú: arma una página local con los links, ábrela en mi navegador para que yo los descargue con mi sesión, y espera a que te avise.
3. Copia el export a export/, que nunca entra a git.
4. Si uso Claude Code o tengo gh con sesión iniciada, corre primero python3 scripts/local_stats.py para sumar mis sesiones de Claude Code y mis commits firmados con Claude. Si no, sigue sin eso.
5. Corre python3 scripts/export_stats.py export/ --web.
6. Pregúntame mi handle de Instagram para la tarjeta final, y si hay algo que le pido a Claude siempre y nunca hace caso (por ejemplo, que no use guiones largos o emojis), para la slide de paciencia. Eso último va en config/patience.json.
7. Muéstrame lo que hay en data/for_review.md y ayúdame a elegir: cómo aparece mi primer chat, la pregunta más random, lo que Claude piensa de mí (5 opciones de roast cariñoso, sin temas de salud, plata ni personas), las citas de paciencia y si muestro a la persona que más nombré. Guarda mis elecciones en data/overrides.json y regenera web/data.json.
8. Revisa que ninguna slide se desborde con mis textos.
9. Levanta un servidor en la red local desde web/ (python3 -m http.server 8000 --bind 0.0.0.0) y dame la URL para abrirlo en mi teléfono, también con ?grabar.
10. Dame un resumen con mis números y el tipo que me salió.
```

## Paso 3: elige lo tuyo

Claude Code te va a mostrar candidatos y tú decides:

- Cómo aparece tu primer chat del año, o si no aparece.
- La pregunta más random de tu año.
- Lo que Claude piensa de ti, en un roast cariñoso.
- Las citas para la slide de paciencia.
- Si muestras a la persona que más nombraste. Viene oculta.

## Paso 4: míralo y compártelo

- Abre en tu teléfono la URL que te da Claude Code.
- Agrega ?grabar al final para esconder los controles. En iPhone, Compartir > Agregar a inicio lo abre a pantalla completa, sin las barras de Safari.
- Cada slide se puede guardar como imagen de 1080×1920 para subirla a historias.

## Las slides

Primer chat, tiempo juntos, hora peak, racha, día con más mensajes, muletillas, educación, cómo fue escalando, paciencia, pregunta random, gente, obra, tu tipo, lo que Claude piensa de ti y la tarjeta final. Las que no tienen datos no aparecen: por ejemplo, Obra solo sale si tienes gh con sesión iniciada o le cuentas a Claude Code tus proyectos.

## Los tipos

| Tipo | Cuándo sale |
|---|---|
| Modo búho | Muchos mensajes entre las 0 y las 5 am |
| Jefatura | Muchas correcciones por chat |
| Puro protocolo | Mucho gracias, por favor y perdón |
| Telegrama | Mensajes cortísimos; Claude escribe 10 veces más que tú |
| Testamento | Mensajes larguísimos |
| Relación seria | Racha larga y uso casi diario |
| Visita de médico | Apareces y desapareces |
| Obra gruesa | Mucho código o mucho Claude Code |

Los umbrales están calibrados con pocos exports. Si te salió algo raro, cuéntame.

## Privacidad

- Todo corre en tu computador. Tus chats no se suben a ningún lado.
- El export trae todas tus conversaciones: no lo subas a otro servicio ni se lo pases a nadie.
- Las slides muestran conteos y etiquetas. Las únicas que muestran texto tuyo (primer chat, pregunta random y citas) las apruebas antes.
- El servidor solo se ve en tu red. Apágalo cuando termines y borra la carpeta export/.

## Preguntas

**¿Por qué dice "estimado"?** El export no guarda cuánto tiempo estuviste en cada chat. Se calcula juntando tus mensajes en sesiones, con un corte de 30 minutos sin actividad.

**¿Cuentan las tareas programadas?** No. Los chats automáticos se descartan.

Si lo subes, etiquétame en Instagram (@daniellr). Quiero ver qué tipo te salió.
