# Функциональное ТЗ — индекс обсуждений

**Source:** [Функциональное ТЗ](../AI-Diary-Functional-Spec-v0.1.md)  
**Workflow:** [discussion-threads](../../../skills/discussion-threads/SKILL.md)

Один вопрос — один canonical thread. FQ-01 хранится в ранее созданном дочернем узле PQ-004; здесь только ссылка, не параллельная история.

| № | ID | Вопрос | Статус | Lifecycle | Claim | Ведёт | Тред | Куда переносим решение |
|---|---|---|---|---|---|---|---|---|
| — | FQ-01 | Revision/Save/Apply/Restore и AI auto-apply | решён | resolved | none | — | [PQ-004/FQ-01](../04-open-questions.threads/04_PQ-004_raw-revisions-ux/01_FQ-01_revision-commit-actions/00_thread.md) | Functional/Screens Specs, inventory/product baseline |
| 1 | FQ-02 | Merge tags / immutable revisions | решён | resolved | none | — | [Тред](01_FQ-02_tag-merge/00_thread.md) | Functional/Screens Specs, inventory/product baseline |
| 2 | FQ-03 | Надёжный Save / partial failure / retry | решён | resolved | none | — | [Тред](02_FQ-03_reliable-save/00_thread.md) | Functional/Screens Specs, inventory/product baseline |
| 2.1 | FQ-03/SQ-01 | Save при незавершённом upload / attachments в Draft | решён | resolved | none | — | [Тред](02_FQ-03_reliable-save/01_SQ-01_upload-before-save/00_thread.md) | Functional/Screens Specs, file-format / Save design |
| 2.2 | FQ-03/SQ-02 | Manual Save без изменения content | решён | resolved | none | — | [Тред](02_FQ-03_reliable-save/02_SQ-02_no-change-save/00_thread.md) | Functional/Screens Specs, file-format / Save design |
| 3 | FQ-04 | Tag aliases / unlink text / normalizer | решён | resolved | none | — | [Тред](03_FQ-04_tag-aliases/00_thread.md) | Functional/Screens Specs, inventory/product baseline |
| 4 | FQ-08 (подпункт) | Готовые Asset после Discard / unlink | решён | resolved | none | — | [Тред](04_FQ-08_discard-uploads/00_thread.md) | Functional/Screens Specs, file-format / Save design |
| 4.1 | FQ-08/SQ-01 | Restore Entry из Trash → ACTIVE | решён | resolved | none | — | [Тред](04_FQ-08_discard-uploads/01_SQ-01_restore-lifecycle/00_thread.md) | Functional/Screens Specs, file-format / Save design |
| 4.2 | FQ-08/SQ-02 | Внешние originals не удаляются | решён | resolved | none | — | [Тред](04_FQ-08_discard-uploads/02_SQ-02_external-original-delete/00_thread.md) | Functional/Screens Specs, inventory/product baseline |
| 4.3 | FQ-08/SQ-03 | Полное удаление Entry; исключительно связанные Asset | решён | resolved | none | — | [Тред](04_FQ-08_discard-uploads/03_SQ-03_entry-permanent-delete-content/00_thread.md) | Functional/Screens Specs, inventory/product baseline |
| 4.4 | FQ-08/SQ-04 | Срок хранения Asset Trash: без автоматического срока | решён | resolved | none | — | [Тред](04_FQ-08_discard-uploads/04_SQ-04_asset-trash-retention/00_thread.md) | Functional/Screens Specs, inventory/product baseline |
| 4.5 | FQ-08/SQ-05 | Очистка orphaned partial uploads через 7 дней | решён | resolved | none | — | [Тред](04_FQ-08_discard-uploads/05_SQ-05_orphaned-partial-upload-cleanup/00_thread.md) | Functional/Screens Specs, inventory/product baseline |
| 4.6 | FQ-08/SQ-06 | Late completion успешной загрузки после Discard | решён | resolved | none | — | [Тред](04_FQ-08_discard-uploads/06_SQ-06_late-upload-completion-after-discard/00_thread.md) | Functional/Screens Specs, file-format / Save design |
| 4.7 | FQ-08/SQ-07 | Срок и настройки хранения резервных копий | решён | resolved | none | — | [Тред](04_FQ-08_discard-uploads/07_SQ-07_backup-retention/00_thread.md) | Functional/Screens Specs, inventory/product baseline, file-format / Save design |
| 5 | FQ-05 (подпункт) | Overlap интервальной записи с периодом фильтра | решён | resolved | none | — | [Тред](05_FQ-05_period-overlap/00_thread.md) | Functional/Screens Specs, file-format, inventory/product baseline |
| 6 | FQ-06 (подпункт) | Updated sort учитывает Draft | решён | resolved | none | — | [Тред](06_FQ-06_updated-sort/00_thread.md) | Functional/Screens Specs, file-format, inventory/product baseline |
| 6.1 | FQ-06/SQ-01 | Lifecycle-охват Drafts / Needs attention на Home | решён | resolved | none | — | [Тред](06_FQ-06_updated-sort/01_SQ-01_home-queue-scope/00_thread.md) | Functional/Screens Specs, inventory/product baseline |
| 6.2 | FQ-06/SQ-02 | Lifecycle-охват Total entries на Home | решён | resolved | none | — | [Тред](06_FQ-06_updated-sort/02_SQ-02_total-entries-scope/00_thread.md) | Functional/Screens Specs, inventory/product baseline |
| 6.3 | FQ-06/SQ-03 | Lifecycle периодных статистических counters Home | решён | resolved | none | — | [Тред](06_FQ-06_updated-sort/03_SQ-03_period-counter-scope/00_thread.md) | Functional/Screens Specs, inventory/product baseline |
| 5.1 | FQ-05/SQ-01 | Timezone границы rolling days на Home | решён | resolved | none | — | [Тред](05_FQ-05_period-overlap/01_SQ-01_rolling-day-timezone/00_thread.md) | Functional/Screens Specs, inventory/product baseline |
| 5.2 | FQ-05/SQ-02 | Время события и отображение в пользовательской зоне | решён | resolved | none | — | [Тред](05_FQ-05_period-overlap/02_SQ-02_event-time-display/00_thread.md) | Functional/Screens Specs, file-format, inventory/product baseline |
| 5.3 | FQ-05/SQ-03 | Дата события при группировании Calendar | решён | resolved | none | — | [Тред](05_FQ-05_period-overlap/03_SQ-03_calendar-event-date/00_thread.md) | Functional/Screens Specs, file-format, inventory/product baseline |
| 5.4 | FQ-05/SQ-04 | EventTimeRange записи без окончания | решён | resolved | none | — | [Тред](05_FQ-05_period-overlap/04_SQ-04_missing-event-end/00_thread.md) | Functional/Screens Specs, file-format, inventory/product baseline |
| 5.5 | FQ-05/SQ-05 | Последний день date-only интервала | решён | resolved | none | — | [Тред](05_FQ-05_period-overlap/05_SQ-05_date-only-end-inclusion/00_thread.md) | Functional/Screens Specs, file-format, inventory/product baseline |
| 5.6 | FQ-05/SQ-06 | Date-only запись в фильтре по часам | решён | resolved | none | — | [Тред](05_FQ-05_period-overlap/06_SQ-06_date-only-clock-filter/00_thread.md) | Functional/Screens Specs, file-format, inventory/product baseline |
| 5.7 | FQ-05/SQ-07 | Формат времени, смешанная точность, пояса, неизвестная дата | решён | resolved | none | — | [Тред](05_FQ-05_period-overlap/07_SQ-07_time-precision-serialization/00_thread.md) | Functional Spec, 07-file-format, schema, inventory |
| 5.8 | FQ-05/SQ-08 | Дата события без основания | решён | resolved | none | — | [Тред](05_FQ-05_period-overlap/08_SQ-08_date-without-evidence/00_thread.md) | Functional Spec, 07-file-format, schema, inventory |
| 5.9 | FQ-05/SQ-09 | Сравнение дат и времени при разных поясах записи и пользователя | решён | resolved | none | — | [Тред](05_FQ-05_period-overlap/09_SQ-09_timezone-comparison/00_thread.md) | Functional/Screens Specs, 07-file-format, inventory; при варианте 2 — SQ-03 |
| 6.4 | FQ-06/SQ-04 | Ошибка AI / мягкий статус работы / счётчик Needs attention | решён | resolved | none | — | [Тред](06_FQ-06_updated-sort/04_SQ-04_failed-ai-attention/00_thread.md) | Functional/Screens Specs, inventory/product baseline |
| 6.5 | FQ-06/SQ-05 | Убрать конкретную ошибку AI из внимания | решён | resolved | none | — | [Тред](06_FQ-06_updated-sort/05_SQ-05_dismiss-ai-error/00_thread.md) | Functional/Screens Specs, inventory/product baseline |
| 7 | FQ-07 (подпункт) | Исход complex proposal после частичного Apply | решён | resolved | none | — | [Тред](07_FQ-07_partial-proposal/00_thread.md) | Functional/Screens Specs, inventory/product baseline |
| 7.1 | FQ-07/SQ-01 | Сохранить прогресс незавершённого review | решён | resolved | none | — | [Тред](07_FQ-07_partial-proposal/01_SQ-01_review-draft-resume/00_thread.md) | Functional/Screens Specs, inventory/product baseline |
| 7.2 | FQ-07/SQ-02 | Обычный повтор после failed AI Run | решён | resolved | none | — | [Тред](07_FQ-07_partial-proposal/02_SQ-02_failed-run-retry/00_thread.md) | Functional/Screens Specs, inventory/product baseline |
| 7.3 | FQ-07/SQ-03 | Готовые результаты при отмене batch | решён | resolved | none | — | [Тред](07_FQ-07_partial-proposal/03_SQ-03_batch-cancel-results/00_thread.md) | Functional/Screens Specs, inventory/product baseline |
| 7.4 | FQ-07/SQ-04 | Повтор отменённой части batch | решён (UI-названия уточняются) | resolved | none | — | [Тред](07_FQ-07_partial-proposal/04_SQ-04_interrupted-batch-retry/00_thread.md) | Functional/Screens Specs, inventory/product baseline |
| 7.5 | FQ-07/SQ-05 | Набор записей при продолжении/повторе batch | решён | resolved | none | — | [Тред](07_FQ-07_partial-proposal/05_SQ-05_batch-selection-snapshot/00_thread.md) | Functional/Screens Specs, inventory/product baseline |
| 7.6 | FQ-07/SQ-06 | Версия Entry при новом продолжении/повторе | решён | resolved | none | — | [Тред](07_FQ-07_partial-proposal/06_SQ-06_repeat-entry-version/00_thread.md) | Functional/Screens Specs, inventory/product baseline |
| 6.6 | FQ-06/SQ-06 | Lifecycle Calendar на Home | решён (default) | resolved | none | — | [Тред](06_FQ-06_updated-sort/06_SQ-06_home-calendar-scope/00_thread.md) | Functional/Screens Specs, inventory/product baseline |
| 6.7 | FQ-06/SQ-07 | Единая настройка архива для всей главной | решён | resolved | none | — | [Тред](06_FQ-06_updated-sort/07_SQ-07_archive-visibility-setting/00_thread.md) | Functional/Screens Specs, inventory/product baseline |
| 8 | FQ-09 | Контракт ошибок и повторов API, индекс, миграции | решён | resolved | none | — | [Тред](08_FQ-09_api-errors-index-migrations/00_thread.md) | Functional Spec, architecture, inventory |
| 9 | FQ-10 | Объёмы данных, задержки, лимиты загрузки | отложен | resolved | none | — | [Тред](09_FQ-10_volumes-limits/00_thread.md) | Functional Spec, inventory OPS-008 |
