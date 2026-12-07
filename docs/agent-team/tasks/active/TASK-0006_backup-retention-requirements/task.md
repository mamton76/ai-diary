# TASK-0006 — FQ-08: согласование настроек хранения резервных копий

**ID:** TASK-0006
**Status:** reviewing
**Owner / executor:** Product Owner (решения), ChatGPT (planner); независимый reviewer Claude
**Created:** `2026-12-06T11:27:52+00:00`
**Request key:** `fq08-backup-retention-20261206`
**Requested by:** Product Owner
**Source:** https://github.com/mamton76/ai-diary/blob/master/docs/plan.md
**Related tasks:** [TASK-0005](../TASK-0005_drive-adapter-spike/task.md), [TASK-0002](../../completed/TASK-0002_review-file-format-save/task.md)
**External links:** [Регистрация](https://github.com/mamton76/ai-diary/actions/runs/47643928788)
**Presentation:** not-needed — результат этой задачи представляет собой согласованную политику и обновление требований; короткая таблица решений в result.md достаточна.
**Presentation source:** —
**Presentation preview URL:** not deployed

## Цель и границы

Согласовать продуктовые требования к настройкам хранения резервных копий (backup retention), включая параметры и значения по умолчанию, до начала записи backend в реальный дневник. Согласованные параметры: N последних пригодных обычных копий (default 7, min 1, без срока в днях), последний предмиграционный snapshot вне N, отдельная частота, полный самостоятельно восстанавливаемый ZIP для MVP.

Это задача по требованиям, а не реализация механизма backup/restore, GC или physical cleanup. Не запускать работу автоматически при смене статуса: начало обсуждения/исполнения — по отдельной команде Product Owner.

## Канонический контекст

- [Принятое решение FQ-08/SQ-07](../../../../baseline/AI-Diary-Functional-Spec-v0.1.threads/04_FQ-08_discard-uploads/07_SQ-07_backup-retention/00_thread.md) — согласовано Product Owner 2026-12-06, уточнения, ручное управление, пересмотр на N пригодных копий и полный ZIP явно подтверждены 2026-12-07.
- [Живой план, §1 и §2](../../../../plan.md).
- [Functional Spec, FQ-08](../../../../baseline/AI-Diary-Functional-Spec-v0.1.md#14-открытые-системные-вопросы) и [канонический тред](../../../../baseline/AI-Diary-Functional-Spec-v0.1.threads/04_FQ-08_discard-uploads/00_thread.md), включая SQ-03, SQ-04 и SQ-05.
- [AQ-OPS-003: восстановление по команде](../../../../baseline/04-open-questions.threads/38_AQ-OPS-003_backup-restore-test/00_thread.md).
- [Save/recovery design](../../../../baseline/08-save-recovery-design.md), [inventory](../../../../baseline/02-requirements-inventory.md), [product baseline](../../../../baseline/03-product-baseline.md).
- Уже согласованные Trash/Restore, permanent delete, запрет удаления external originals и cleanup orphaned partial uploads не переоткрывать. Независимые копии провайдера не регулируются политикой AI Diary.

## План и исполнители

- [x] **S1 — Исследовать действующие требования и границы типов резервных копий**
  - **Исполнитель:** ChatGPT (planner)
  - **Проверяет:** Product Owner
  - **Результат:** краткий перечень типов backup/provider copies, различий retention / частота / восстановление, вариантов и ограничений.
- [x] **S2 — Согласовать параметры, defaults и поведение после permanent delete**
  - **Исполнитель:** Product Owner совместно с planner
  - **Результат:** явные решения по каждому параметру, отдельно отмеченные технические остатки.
- [x] **S3 — Перенести принятые решения в canonical FQ-08 thread и связанные source-документы**
  - **Исполнитель:** planner
  - **Проверяет:** независимый reviewer
  - **Результат:** [PR #19](https://github.com/mamton76/ai-diary/pull/19), [result.md](result.md) со сводкой и ссылками; план обновлён. [Review Claude](https://github.com/mamton76/ai-diary/pull/19#pullrequestreview-6210722584) получено; основные замечания приняты в [повторном review](https://github.com/mamton76/ai-diary/pull/19#pullrequestreview-6211655632); оставшиеся замечания приняты в [финальном review](https://github.com/mamton76/ai-diary/pull/19#pullrequestreview-6217405534); добавлено новое подтверждённое требование ручного управления backup, [review ручного управления](https://github.com/mamton76/ai-diary/pull/19#pullrequestreview-6217795821) подтвердило исправления. N/ZIP и согласованные уточнения подтверждены [review 66b7c7d](https://github.com/mamton76/ai-diary/pull/19#pullrequestreview-6219637943); дополнено исключение для предмиграционного snapshot, финальное review ожидается.
- [ ] **S4 — Приёмка Product Owner**
  - **Результат:** согласованный итог; merge только по отдельному разрешению.

## Acceptance criteria

- [x] Согласованы N последних пригодных обычных backup (default 7, min 1, без срока в днях), последний предмиграционный snapshot сверх N и его защита/ручное удаление, отдельная частота, полный самостоятельно восстанавливаемый ZIP и безопасная ротация после validation.
- [x] Определено, как retention относится к backup, содержащим удалённый контент, без обещания немедленного удаления независимых копий, если оно технически не доказано.
- [x] Принятые решения отражены в каноническом FQ-08 discussion thread, соответствующих source-документах и плане; не закрыты заодно иные оставшиеся части FQ-08.
- [ ] Documentation Impact проверен; независимый review подтверждает согласованность с существующими решениями; result.md содержит итоги и нерешённые вопросы.
- [x] Нет изменений runtime, реальных данных или запусков implementation.

## Documentation Impact

**Документы для проверки:** Functional Spec и FQ-08 thread/index, baseline inventory и product baseline, Screens Spec (настройки при наличии), 07/08 (последствия для формата/Save/recovery), architecture, 06/FQ-EXPORT-001 (общий ZIP формат) и docs/plan.md. AQ-OPS-003 учитывать как действующее решение, не переоткрывать без согласования.
**Изменения:** canonical SQ-07 и index, Functional/Screens Specs, baseline и inventory, 07/08, 06/FQ-EXPORT-001, architecture, plan, историческая пометка в `scripts/abacus/01_File_Storage_Structure.md` и result.md. Review Claude получено 2026-12-06; правки и согласованные уточнения внесены; повторная проверка ожидается.

## Безопасность / запрещённые действия

Без auto-merge/deploy; никаких реальных Google Drive/Calendar/Abacus, пользовательских данных, удаления backup или изменения backend. Статус ready подтверждает сформулированный scope задачи, но не разрешает запуск реализации.

## Открытые вопросы

Продуктовые решения по scope задачи согласованы (N и полный ZIP, не цепочка диффов). Технические параметры реализации (точный ZIP layout/manifest, streaming, тайм-ауты/возобновление, размеры файлов, crash-safe публикация/валидация/ротация, cleanup только заведомо неудачных архивов, повторная проверка защиты и обработка Drive Trash, безопасный restore, совместимость восстановления старого formatVersion, crash-safe смена защищённого предмиграционного snapshot) не выполнены. Storage quota (ST-11), верхняя граница N, предупреждения и failure behavior, concurrency/partial failure и фактическое освобождение квоты остаются технической проработкой. Dedup/incremental — возможные будущие оптимизации, не требования MVP. Ожидается независимое review документации и приёмка Product Owner.
