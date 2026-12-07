# TASK-0006 — Результат согласования FQ-08/SQ-07

**Дата:** 2026-12-06; уточнения явно подтверждены 2026-12-07  
**Статус:** требования согласованы и уточнены после [review Claude](https://github.com/mamton76/ai-diary/pull/19#pullrequestreview-6210722584), [повторное review](https://github.com/mamton76/ai-diary/pull/19#pullrequestreview-6211655632) подтвердило исправление основных замечаний. Оставшиеся замечания обработаны 2026-12-07, ожидается финальная проверка; задача не завершена до приёмки.  
**История:** [FQ-08/SQ-07](../../../../baseline/AI-Diary-Functional-Spec-v0.1.threads/04_FQ-08_discard-uploads/07_SQ-07_backup-retention/00_thread.md), [PR #19](https://github.com/mamton76/ai-diary/pull/19), [task.md](task.md).

| Параметр | Принято |
|---|---|
| Область действия | Только управляемые AI Diary backup; независимые exports/provider copies не регулируются |
| Место хранения MVP | Отдельная папка на Drive пользователя вне рабочего дерева |
| Срок хранения | 30 дней от создания по умолчанию; настраиваемый |
| Частота | Автоматическое расписание включено; ежедневно при изменениях canonical данных по умолчанию, варианты ежедневно/еженедельно/ежемесячно/выкл; ручное создание независимо от расписания |
| Выключение | Не удаляет копии; обычный expiry продолжается, последняя пригодная защищена |
| Пригодность | Полный согласованный snapshot, post-create manifest/completeness/hash validation; restore drill по команде |
| Ручной backup | По команде пользователя; snapshot перед migration обязателен |
| Исключение из expiry | Всегда сохраняется последняя пригодная копия, пока нет новой; необходимый предмиграционный snapshot сохраняется до безопасного окончания операции, затем обычный срок от создания |
| Permanent delete | В новые копии удалённое содержимое не попадает; старые могут содержать его до expiry с исключениями |
| Полный restore | Состояние на дату выбранной копии, включая данные, удалённые позднее; явное предупреждение |
| Проверка restore | По команде в изолированном месте; AQ-OPS-003 без изменений |

**Ограничение:** отдельная папка на том же Drive не защищает от потери всего аккаунта. Обычный Restore отдельной записи из Trash и runtime reconciliation не меняются. Технический physical cleanup protocol, формат и безопасное создание/валидация/expiry backup, restore implementation остаются открыты. Открытые технические вопросы: full vs incremental backup, дедупликация managed assets и других неизменившихся объектов без потери целостности retained backup, фактическое потребление storage quota Drive, предупреждение о нехватке места и поведение при неуспешном backup; измерить в рамках ST-11/дополнительной проверки backup до mutating release на синтетических данных. Не назначать жёсткие min/max retention или обещать бессрочное хранение без измерений. Не удалять последнюю пригодную копию для освобождения места при неуспешном создании.

## Documentation Impact

Обновлены [Functional Spec](../../../../baseline/AI-Diary-Functional-Spec-v0.1.md), [Screens Spec](../../../../baseline/AI-Diary-Screens-Spec-v0.1.md), [inventory](../../../../baseline/02-requirements-inventory.md), [product baseline](../../../../baseline/03-product-baseline.md), [07](../../../../baseline/07-file-format-v1-draft.md), [08](../../../../baseline/08-save-recovery-design.md), [architecture](../../../../architecture.md), [plan](../../../../plan.md), SQ-07 и index/parent; [историческая схема Abacus](../../../../../scripts/abacus/01_File_Storage_Structure.md) помечена как историческая для backup layout. Не изменены runtime, схемы, реальные данные и принятый AQ-OPS-003.

## Проверки и приёмка

- Сопоставлены принятые решения и исходные ограничения.
- Review Claude получено: замечания по permanent delete/AC-64, storage quota, default enable/disable, пригодности, migration snapshot, настройкам/change detection, дублированию и мелким ссылкам обработаны. Повторное review на `37dd2d0` подтвердило исправления и закрыло три треда; оставшиеся замечания обработаны: явное подтверждение PO от 2026-12-07, исторический статус схемы Abacus и отметка снятого решения. Финальная проверка ожидается. Реализация и тесты backup/restore не запускались.
- CI на `37dd2d0`: `documentation` и `Cloudflare Pages` — success; `Workers Builds: ai-diary-reports` — failure. На `master` (`b0229d1`) тот же check падает, поэтому это существующая проблема, не регрессия данного PR; повторные проверки после документационных правок ожидаются.
- Требуется приёмка Product Owner и отдельное разрешение merge. 
