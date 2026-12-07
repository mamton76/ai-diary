# TASK-0005 — Spike Drive-адаптера: create-once, сбои и восстановление (ST-01…ST-11)

**ID:** TASK-0005
**Status:** ready
**Owner / executor:** Claude (реализация); независимое ревью — Codex
**Created:** `2026-12-05T22:41:46+00:00`
**Request key:** `spike-drive-adapter-20261205`
**Requested by:** Product Owner
**Source:** https://github.com/mamton76/ai-diary/pull/13
**Related tasks:** [TASK-0002](../../completed/TASK-0002_review-file-format-save/task.md) (проект 07/08, принят как основа spike)
**External links:** —
**Presentation:** required — вторая презентация TASK-0002/TASK-0005: отчёт spike, по решению Product Owner 2026-12-05
**Presentation source:** —
**Presentation preview URL:** not deployed

**Status history:** `draft` — регистратор, 2026-12-05T22:41:46Z (run 47578317576). `ready` — Product Owner в чате с Claude 2026-12-05 («переводи в ready, возьми его»); Claude оформил план ниже.

## Цель и границы

Проверить на настоящем Google Drive, что протокол публикации из [08](../../../../baseline/08-save-recovery-design.md) §2–§6 работает: create-once по заранее выделенному file ID, конкурирующие писатели, повторы, обрывы и восстановление. Итог — подписанный Product Owner отчёт по ST-01…ST-11 (08 §11). Только после подписи 07/08 утверждаются окончательно. Запись backend в реальный дневник дополнительно заблокирована до прохождения production gates 08 §13.2–13.3.

**Входит:**
- минимальный адаптер публикации (`publishOnce(expectedHead, bytes)` → PUBLISHED / HEAD_ADVANCED / UNKNOWN) для общей цепочки и цепочки автосейва записи;
- тестовый стенд: фейковый Drive в памяти с внедрением сбоев (без сети) и прогон тех же сценариев на настоящем тестовом Drive;
- автоматические тесты ST-01…ST-11 с логами и отчётом;
- `operationInput` для CATALOG и LIFECYCLE в 07 и схеме (перенесено из TASK-0002 решением PO);
- отчёт и презентация.

**Язык spike (отступление от первоначального плана, 2026-12-06):** Python, только стандартная библиотека, вместо Kotlin: в сессии агента Maven Central и Gradle недоступны, Kotlin здесь не собрать и не запустить. Spike проверяет поведение протокола и Drive; production-адаптер в P1 пишется на Kotlin по итогам отчёта.

**Не входит:** production backend, API, UI, миграция живого дневника, Calendar/Abacus, выбор FQ-08 (retention). Код spike изолирован и не считается production-кодом; что переносится в P1 — решается по итогам.

## Канонический контекст

- [07 — формат файлов v1](../../../../baseline/07-file-format-v1-draft.md), [08 — Save/recovery](../../../../baseline/08-save-recovery-design.md) (§2.1 примитив, §2.2 что проверить, §6 сбои, §11 тесты ST).
- [Схема](../../../../baseline/schemas/file-format-v1/core-record.schema.json), [пример](../../../../baseline/examples/file-format-v1/save-with-new-tag.json), `tools/format-check/check_format.py`.
- [Архитектура §4](../../../../architecture.md), [план реализации, Save protocol gate](../../../../implementation-plan-web-mvp.md).

## План и исполнители

- [x] **S1 — Подготовить внешние условия (Product Owner)**
  - **Исполнитель:** Product Owner · **Проверяет:** Claude
  - **Поставлен:** `2026-12-05T23:00:00+00:00`
  - **Закрыт:** `2026-12-06`
  - **Зависит от:** —
  - **Результат / evidence:** решение PO 2026-12-06: аккаунт Product Owner, но отдельный проект Google Cloud `ai-diary-drive-spike` и scope только `drive.file` — токен видит лишь файлы, созданные spike, дневник ему недоступен. Приложение в режиме Testing: refresh token живёт 7 дней, при истечении PO выпускает новый в OAuth Playground. Секреты `DRIVE_SPIKE_CLIENT_ID`, `DRIVE_SPIKE_CLIENT_SECRET`, `DRIVE_SPIKE_REFRESH_TOKEN` — в environment `drive-spike`; корневую папку `ai-diary-drive-spike` spike создаёт сам. Первый выпущенный токен попал в чат и отозван, в работе — новый. Проверка: smoke run [47581573778](https://github.com/mamton76/ai-diary/actions/runs/47581573778) — токен, папка, generateIds, create 200, повтор с тем же ID 409, прочитан первый писатель.

- [x] **S2 — Каркас spike, фейковый Drive и сценарии ST без сети**
  - **Исполнитель:** Claude · **Проверяет:** Codex (S7)
  - **Поставлен:** `2026-12-05T23:00:00+00:00`
  - **Закрыт:** `2026-12-06`
  - **Зависит от:** —
  - **Результат / evidence:** [`spikes/drive-adapter/`](../../../../../spikes/drive-adapter/README.md): примитив хранилища, фейковый Drive с внедрением сбоев, цепочка create-once слотов, минимальный протокол (CREATE, LEASE, REGISTER, SAVE, FAIL, цепочка автосейва, checkpoint). `tests/test_st_fake.py` (позже переименован в `tests/test_st.py`): ST-01…ST-09 — 18 тестов зелёные локально; ST-10 (нужен дизайн FQ-08) и ST-11 (только настоящий Drive) помечены пропущенными с причиной. Проверка, что тесты не пустые: при отключённом create-once падает ST-01, без проверки epoch — ST-05, без ограничения cleanup — ST-08. Тесты нашли ошибку в цепочке: ответ «EXISTS», когда слот не читается, считался повреждением, а должен быть «исход неизвестен» — исправлено. CI без сети и секретов: `.github/workflows/drive-spike-fake.yml`. Это доказательство логики протокола, не поведения Drive (S5).

- [x] **S3 — Адаптер настоящего Drive (pre-generated ID, multipart create, чтение слота)**
  - **Исполнитель:** Claude · **Проверяет:** Codex (S7)
  - **Поставлен:** `2026-12-05T23:00:00+00:00`
  - **Закрыт:** `2026-12-06`
  - **Зависит от:** S2
  - **Результат / evidence:** `spikes/drive-adapter/spike/drive.py`: Drive v3, create по заранее выделенному ID (multipart), 409 → EXISTS, 404 → «нет файла», остальное → «исход неизвестен», backoff на ограничения частоты; `spike/faulty.py` — внедрение сбоев вокруг любого хранилища. Те же сценарии ST идут на фейке и на Drive (`SPIKE_STORAGE=drive`).

- [x] **S4 — Workflow ручного запуска на тестовом Drive**
  - **Исполнитель:** Claude · **Проверяет:** Codex (S7)
  - **Поставлен:** `2026-12-05T23:00:00+00:00`
  - **Закрыт:** `2026-12-06`
  - **Зависит от:** S1, S3
  - **Результат / evidence:** `.github/workflows/drive-spike-real.yml`: environment `drive-spike`; запуск только при изменении `spikes/drive-adapter/RUN_REQUEST.json` в ветке TASK-0005 (или вручную после попадания в master) — изменения кода сами по себе настоящий Drive не трогают. Отступление: `workflow_dispatch` работает только для файла в master, поэтому запуск — коммитом запроса прогона.

- [x] **S5 — Прогон ST-01…ST-11, логи и цифры OPS-008**
  - **Исполнитель:** Claude · **Проверяет:** Codex (S7)
  - **Поставлен:** `2026-12-05T23:00:00+00:00`
  - **Закрыт:** `2026-12-06`
  - **Зависит от:** S4
  - **Результат / evidence:** [run 1](evidence/run-1-47582898400.md), [run 2](evidence/run-2-47584459646.md): ST-01…ST-09 и проверки только для Drive — PASS; ST-01 в run 2 — 1000 раундов × 8 писателей. ST-10 не выполнен (FQ-08), ST-11 — цифры в отчёте. Выводы и вопросы к решению: [findings.md](evidence/findings.md).

- [x] **S6 — `operationInput` для CATALOG и LIFECYCLE в 07 и схеме**
  - **Исполнитель:** Claude · **Проверяет:** Codex (S7)
  - **Поставлен:** `2026-12-05T23:00:00+00:00`
  - **Закрыт:** `2026-12-06`
  - **Зависит от:** —
  - **Результат / evidence:** 07 §8.1 — три вида входа операции (содержимое Entry, каталог тегов, lifecycle); схема: `operationInput` = oneOf `entryCommandInput` / `catalogCommandInput` / `lifecycleCommandInput` с условиями (TAG_MERGE требует цель, lifecycle — допустимое исходное состояние); примеры `records/operation-input-catalog-merge.json`, `operation-input-lifecycle-trash.json`; `check_format.py` — OK; ручная проверка: ARCHIVE из TRASH и MERGE без цели отклоняются. Permanent delete не включён (FQ-08).

- [x] **S7 — Независимое ревью: тесты действительно воспроизводят сбои 08 §6**
  - **Исполнитель:** Codex · **Проверяет:** Product Owner
  - **Поставлен:** `2026-12-05T23:00:00+00:00`
  - **Закрыт:** `2026-12-07` (техническое ревью; приёмка PO — S8/D7)
  - **Зависит от:** S5, S6
  - **Результат / evidence:** ревью Codex 2026-12-06 ([PR #17, review 6207303567](https://github.com/mamton76/ai-diary/pull/17#pullrequestreview-6207303567)): 5 замечаний P1 и 5 общих; S7 не закрыт. Исправления — коммит после этой записи, ответ в PR. Повторные прогоны на Drive — только с явного разрешения PO. Разрешение PO на прогон №3 получено 2026-12-06 ([комментарий в PR #17](https://github.com/mamton76/ai-diary/pull/17)): только тестовый Drive, синтетика, scope `drive.file`; это не приёмка задачи и не разрешение на merge/deploy. Запрос — `spikes/drive-adapter/RUN_REQUEST.json` (run 3); после прогона — отчёт с SHA и повторное ревью Codex. **Run 3 выполнен 2026-12-06** (workflow 47636787638, SHA `27fbee8` = `0f3c156` + запрос): 31 PASS, 0 FAIL, 2 SKIP (ST-10, ST-11-фейк); отчёт — [`evidence/run-3-47636787638.md`](evidence/run-3-47636787638.md), выводы — [`evidence/findings.md`](evidence/findings.md). Передано на повторное ревью Codex; S7 не закрыт до его итога. Повторное ревью Codex по `a18879b`: 2 × P1 и 1 × P2 (гонки: граница Draft при перехвате, fingerprint после проигранного REGISTER, ложный CorruptChain при конкурентной публикации) — исправлены, на каждое тест, падающий на коде run 3; фейк 28 PASS (см. `evidence/findings.md`). Исправления меняют протокол — нужен прогон №4 на тестовом Drive по отдельному разрешению PO, затем ревью Codex. **Run 4 выполнен 2026-12-06** по решению PO, только ST-05b, ST-06b, ST-09 (workflow 47644683365, SHA `3ac2dbb` = код `3cc8b18` + запрос): 12 PASS, 0 FAIL — [`evidence/run-4-47644683365.md`](evidence/run-4-47644683365.md). Передано на ревью Codex. Ревью `b15cae7` (PR #17, review 6210456185): 2 × P1 (автосейв на старой базе после Save; чужая сессия срывает Save через FAIL) и 1 × P2 (сбой checkpoint после зафиксированной публикации) — исправлены, тесты падают на `b15cae7`, фейк зелёный; на Drive не прогонялись. Production gates, которые spike не закрывает, перечислены в `evidence/findings.md`. **Run 5 выполнен 2026-12-06** — полный, по решению PO (workflow 47646330053, SHA `9381669` = код `9443658` + запрос): 43 PASS, 0 FAIL, 2 SKIP (ST-10, ST-11-фейк) — [`evidence/run-5-47646330053.md`](evidence/run-5-47646330053.md). Save/автосейв ~в 1,6 раза медленнее, чем run 2 при той же сети (лишние обходы цепочки Draft + маркер SAVED), — см. findings. Передано на ревью Codex. Ревью Codex `cb2394d`: 1 × P1 (гонка автосейва: Save между чтением состояния и обходом Draft) — исправлено, тест падает на `cb2394d`; на Drive не прогонялось. **Run 6 выполнен 2026-12-06** — полный, по решению PO (вариант 1: оптимизация чтений и один полный прогон; workflow 47662285332, SHA `6451d3c` = код `9186986`): 46 PASS, 0 FAIL, 2 SKIP — [`evidence/run-6-47662285332.md`](evidence/run-6-47662285332.md). Save p50/p95 7,3/8,7 с при медленной сети (run 5 — 10,6/13,3 с, run 2 до ревью — 6,6/8,0 с). Передано на ревью Codex.

  - **Итог S7 (2026-12-07):** финальное ревью `f65c347` — 3 P1 и 1 P2; исправления `05e8f71`, целевой run 7 (`02dd30f`, 29 PASS, 0 FAIL), документация ST-13 в `4f6537d`. [Codex на `4f6537d`](https://github.com/mamton76/ai-diary/pull/17#issuecomment-7477205806) — без замечаний; ChatGPT перепроверил исходные четыре замечания и CI. Технических блокеров в scope spike нет. Production gates сохраняются; D7 не подписан.

- [ ] **S8 — Отчёт, презентация, подпись Product Owner, статусы 07/08**
  - **Исполнитель:** Claude, Product Owner · **Проверяет:** Codex
  - **Поставлен:** `2026-12-05T23:00:00+00:00`
  - **Закрыт:** —
  - **Зависит от:** S7
  - **Результат / evidence:** черновик 2026-12-06: [`result.md`](result.md) (отчёт, решения D1–D7 для PO), [`presentation/index.html`](presentation/index.html) (в публичный список не добавлена — с согласия PO). Решения PO 2026-12-06: D1 — ST-10 отложен до FQ-08; D2 — задержки пока приемлемы; D3 — checkpoint каждые 50 публикаций; D6 — подтверждать прогоны с секретами не нужно; D4 (2026-12-07) — Л1 gate, Л2 требование, Л3 принятый риск, «мягкая остановка» с выходом без разработчика ([тред](discussion/threads/01_d4-known-limitations.md)); D5 (2026-12-07) — внесено в 08 §13, 07 §2.1, §5.1. Итоговое ревью S7 2026-12-07 ([review 6217927839](https://github.com/mamton76/ai-diary/pull/17#pullrequestreview-6217927839)): 3 × P1 исправлены (схема `draftMarker`/`draftCursor.maxEpoch` + сценарии правила Draft в `check_format.py`; 08 §13.2 — свидетель по hash и предку, восстановление в тот же ID помечено неподтверждённым, разрыв в середине → новая инкарнация; добавлен Drive-зонд ST-13); P2 — **run 7 выполнен 2026-12-07** по решению PO (workflow 47783244476, SHA `02dd30f` = код `05e8f71`): 29 PASS, 0 FAIL — [`evidence/run-7-47783244476.md`](evidence/run-7-47783244476.md); ST-13: корзина восстанавливается, повторный create в ID безвозвратно удалённого файла — HTTP 400 → 08 §13.2 обновлён. Повторная проверка Codex завершена без замечаний; ChatGPT подтвердил исправления. Отчёт и презентация актуализированы; осталось явное утверждение PO (D7), финальные статусы 07/08 и плана, перевод PR из draft.

## Presentation / human-facing handoff

- **Формат / путь:** `presentation/index.html`.
- **Что демонстрируем:** результаты ST-01…ST-11 с логами, цифры нагрузки (OPS-008), найденные отличия поведения Drive от ожиданий 08, что меняется в 07/08.
- **Acceptance:** открывается локально и на Cloudflare Pages; только синтетические данные; публикация — с согласия PO.

## Acceptance criteria

- [x] Применимые к spike ST-01…ST-09, ST-11 выполнены на тестовом Drive; отчёты run 6 и run 7. ST-10 отложен до FQ-08 по решению PO 2026-12-06 (D1); destructive-операции над дневником запрещены. ST-13 — отдельная проверка примитивов восстановления на синтетике.
- [x] Те же применимые сценарии проходят на фейковом Drive с внедрением сбоев в CI без сети и секретов (Drive-only тесты — на тестовом Drive).
- [x] Create-once без видимого неполного слота подтверждён ST-01/ST-03 на тестовом Drive (08 §2.2).
- [x] `operationInput` для CATALOG и LIFECYCLE описан в 07 и схеме; `check_format.py` зелёный.
- [x] Независимое ревью без блокирующих замечаний.
- [ ] Product Owner подписал отчёт; статусы 07/08 обновлены по итогу.

## Documentation Impact

- **Документы для проверки:** 07, 08 (§2.2, §11), схема, plan.md, implementation-plan-web-mvp.md (Save protocol gate).
- **Предполагаемые изменения:** 08 §2.2 — подтверждено/опровергнуто по фактам; 07 — operationInput CATALOG/LIFECYCLE; статусы 07/08 после подписи; plan.md.
- **Требования / архитектурные решения на согласование:** если примитив не проходит — выбор другого примитива выносится Product Owner через discussion thread.

## Безопасность / запрещённые действия

Только отдельный тестовый Google-аккаунт и синтетические данные; аккаунт и папки с реальным дневником, Calendar и Abacus не трогаются. OAuth-секреты только в GitHub environment secrets, не в Git, логах, отчёте и чате. Workflow с секретами — только ручной запуск. Без auto-merge и deploy.

## Открытые вопросы

- D7: явное утверждение Product Owner; production gates и FQ-08 остаются за пределами spike.
