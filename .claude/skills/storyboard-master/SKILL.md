---
name: storyboard-master
description: Делает раскадровку storyboard.json с планами, камерой, длительностью, репликами и переходами и собирает из неё HTML и задания. Использовать после утверждения сценария.
---

# Раскадровка

Источник правды: `storyboards/<slug>/storyboard.json`.

Фильм: `title, slug, age, logline, style, characters[id, name, look, draft_voice], shots[]`.
Кадр: `id, seconds, size, camera, action, purpose, sound, dialogue[who, text, at], tail, characters, image_prompt, motion_prompt, end_pose, transition`.

## Правила
- `purpose`: зачем кадр истории. Не можешь ответить, вырежи кадр.
- Длина кадра не больше 10 с (предел клипа). Реплика: знаки / 13 плюс 0,5 с. `at` это начало реплики, `tail` это запас на реакцию после неё.
- Соседние кадры отличаются крупностью или углом. Новое место начинается с общего плана.
- Один кадр, одно действие. «Прыгает, смеётся и улетает» это три кадра.
- По умолчанию простая склейка. Растворение для прохода времени, затемнение только в конце.
- `image_prompt` описывает первый кадр, `motion_prompt` только то, что изменится.

## Сборка и проверка
`python .claude/skills/cartoon-showrunner/scripts/studio.py board <slug>` проверяет поля, создаёт `storyboard.html` и задания для ChatGPT и Gemini. Картинки кадров кладутся в `storyboards/<slug>/stills/<id>.jpg`.
