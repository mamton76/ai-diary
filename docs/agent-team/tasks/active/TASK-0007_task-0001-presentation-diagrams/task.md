# TASK-0007 — Схемы в презентации TASK-0001: состояния, роли, до/после, треды

**ID:** TASK-0007
**Status:** reviewing (isolated branch only)
**Owner / executor:** Claude Code (developer); reviewer — Codex или другой независимый агент; приёмка — Product Owner
**Created:** `2026-12-07T08:38:08+00:00`
**Request key:** `task0001-presentation-diagrams-20261207`
**Requested by:** Product Owner
**Source:** https://github.com/mamton76/ai-diary/blob/master/docs/agent-team/tasks/completed/TASK-0001_agent-team-protocol/presentation/index.html
**Related tasks:** [TASK-0001](../../completed/TASK-0001_agent-team-protocol/task.md)
**External links:** [Регистрация](https://github.com/mamton76/ai-diary/actions/runs/47782158754) · [PR #20](https://github.com/mamton76/ai-diary/pull/20)
**Presentation:** not-needed — результат задачи сам является правкой презентации TASK-0001; изменения видны в её preview и описаны в result.md.
**Presentation source:** —
**Presentation preview URL:** https://task-task-0007-task-0001-pre.ai-diary-935.pages.dev/TASK-0001/ — Cloudflare Pages, preview ветки PR #20; открытие проверено 2026-12-07

## Цель и границы

Сделать презентацию TASK-0001 наглядной: заменить текстовые списки на схемы там, где они объясняют процесс лучше текста.

В scope:
- кликабельная схема машины состояний (раздел «Путь задачи») вместо ряда кнопок;
- схема передачи работы между ролями (раздел «Роли»);
- схемы «до / после» (раздел «До / после»), переключаемые вместе с таблицей;
- схема потока `threads/ → build_discussions.py → 00_all.md → CI --check`, связанная с существующим синтетическим демо (раздел «Треды»);
- таймлайн шагов (раздел «Проверки»);
- приведение статусов в презентации к фактическому итогу TASK-0001 (задача `completed`, S1–S9 закрыты, S6/S7 приняты Product Owner без отдельной проверки другим агентом) — источник: `completed/TASK-0001_agent-team-protocol/task.md` и `result.md`.

Вне scope: изменение протокола, правил, task.md/result.md TASK-0001, скриптов, CI и allowlist публикации; новые факты, которых нет в документах TASK-0001.

**Исключение из правила «completed не мутировать молча»:** правка презентации завершённой TASK-0001 выполняется явно, в рамках этой задачи, по запросу Product Owner (2026-12-07). В самой презентации отмечено, что она обновлена в TASK-0007.

**WIP-лимит:** одновременно в `implementing` находится TASK-0003. Product Owner 2026-12-07 разрешил выполнять TASK-0007 параллельно («разрешаю тебе всё»).

## Канонический контекст

- [TASK-0001 task.md](../../completed/TASK-0001_agent-team-protocol/task.md), [result.md](../../completed/TASK-0001_agent-team-protocol/result.md), [presentation](../../completed/TASK-0001_agent-team-protocol/presentation/index.html).
- [orchestration/README.md](../../../orchestration/README.md) — состояния и переходы.
- [tasks/README.md](../../README.md) — требования к презентациям (самодостаточный HTML, без CDN, мобильный, без выдумок).
- [publishing/README.md](../../../publishing/README.md) — preview через Cloudflare Pages.

## План и исполнители

- [x] **S1 — Согласовать scope, критерии и распределение ролей**
  - **Исполнитель:** Claude Code · **Проверяет:** Product Owner
  - **Поставлен:** `2026-12-07T08:38:08+00:00`
  - **Закрыт:** `2026-12-07` — Product Owner в чате поручил Claude зарегистрировать задачу и взять её в работу
  - **Результат / evidence:** этот task.md
- [x] **S2 — Нарисовать схемы и обновить статусы в презентации**
  - **Исполнитель:** Claude Code · **Проверяет:** CI, independent reviewer
  - **Зависит от:** S1
  - **Закрыт:** `2026-12-07` — изменения в ветке `task/TASK-0007-task-0001-presentation-diagrams`
  - **Результат / evidence:** diff `presentation/index.html`; локальные проверки и рендер — в [result.md](result.md)
- [ ] **S3 — Независимое ревью фактов, доступности и интерактивности**
  - **Исполнитель:** Codex (или другой агент, не автор) · **Проверяет:** Product Owner
  - **Зависит от:** S2
- [ ] **S4 — Приёмка Product Owner, merge и проверка production preview**
  - **Исполнитель:** Product Owner
  - **Зависит от:** S3

## Acceptance criteria

- [ ] В разделах «Путь задачи», «Роли», «До / после», «Треды», «Проверки» есть схемы; переходы машины состояний совпадают с `orchestration/README.md`.
- [ ] Схема состояний кликабельна и доступна с клавиатуры; выбранное состояние подсвечивает допустимые следующие переходы.
- [ ] Статусы и шаги в презентации соответствуют итогу в `TASK-0001/task.md` и `result.md`; ничего нереализованного (Orchestrator и т. п.) не показано как готовое.
- [ ] HTML по-прежнему самодостаточный: без внешних ресурсов, работает локально, в светлой и тёмной теме, на ширине телефона (схемы прокручиваются горизонтально).
- [ ] CI `Agent-team documentation integrity` и сборка preview зелёные.
- [ ] Documentation Impact проверен.

## Documentation Impact

**Документы для проверки:** `TASK-0001/presentation/index.html`, `TASK-0001/task.md`, `TASK-0001/result.md`, `orchestration/README.md`, `publishing/README.md`.
**Изменения:** только `TASK-0001/presentation/index.html` и файлы этой задачи. Протокол и правила не меняются, поэтому source docs не обновляются.

## Безопасность / запрещённые действия

Без auto-merge/deploy; никаких реальных Google Drive/Calendar/Abacus или пользовательских данных. Только синтетические примеры, как в исходной презентации.

## Открытые вопросы

Нет.
