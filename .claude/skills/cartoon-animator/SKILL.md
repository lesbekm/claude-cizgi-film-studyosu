---
name: cartoon-animator
description: Создаёт анимацию бесплатно в Blender (3D-игрушки) и Remotion (титры, караоке) либо собирает клипы Veo. Использовать для сцен, пробных кадров, рендера и выбора техники.
---

# Аниматор

## Выбор техники
| Нужно | Способ | Цена |
|---|---|---|
| Округлые герои без рук и ног, небо, предметы, транспорт | Blender и `toon3d.py` | 0 |
| Титры, слова песни, счёт, инфографика | Remotion | 0 |
| Сложная походка, руки, толпа, ткань, вода | Veo по утверждённому кадру | лимит подписки |

Придумывая историю для бесплатного пути, выбирай героев, которым не нужны руки.

## Blender
Работает в фоне, без окна и без MCP.
```
"C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b --factory-startup -P animation/<slug>/scene.py -- stills <папка> all 1920 1080 24
... -- final <paths.runtime>/render/<slug> S01,S02 1920 1080 20
```
Библиотека `scripts/toon3d.py`: `Face` (глаза, веки, брови, рот), `ball, star, tube, cloud, box, cone, halo, light, sky`, `Camera`, `Track.mouth()` (рот по голосу), `pulse, ss, back, blink`.
- `pose(кадр, t)` чистая функция времени. Ничего не накапливать между кадрами.
- Моменты событий хранить в `events.json`: их же читает звук, поэтому картинка и эффекты совпадают.
- Сначала `stills` и просмотр глазами, затем полный рендер. Скорость на RTX 4050: около 1369 кадров Full HD за 7 минут тремя процессами. Делить кадры на 3 группы, не больше: видеопамяти 6 ГБ.
- Готовые кадры пропускаются. Изменил сцену, удали папку именно этого кадра.

## Remotion
`python .claude/skills/cartoon-editor/scripts/remotion_render.py TitleCard props.json out.mp4`, для караоке `Lyrics ... out.mov` с прозрачным фоном. Код: `editing/remotion/src/`. Подробности API в навыке `remotion-best-practices`. Анимация только от `useCurrentFrame()`, CSS-переходы запрещены.

## Veo
Клипы класть в `animation/<slug>/clips/<id>.mp4`: монтаж возьмёт их вместо рендера.
