# TASK-0006 — Результат согласования FQ-08/SQ-07

**Дата:** 2026-12-06  
**Статус:** требования согласованы, документация готова к независимому review; задача не завершена до приёмки.  
**История:** [FQ-08/SQ-07](../../../../baseline/AI-Diary-Functional-Spec-v0.1.threads/04_FQ-08_discard-uploads/07_SQ-07_backup-retention/00_thread.md), [PR #19](https://github.com/mamton76/ai-diary/pull/19), [task.md](task.md).

| Параметр | Принято |
|---|---|
| Область действия | Только управляемые AI Diary backup; независимые exports/provider copies не регулируются |
| Место хранения MVP | Отдельная папка на Drive пользователя вне рабочего дерева |
| Срок хранения | 30 дней от создания по умолчанию; настраиваемый |
| Частота | Раз в сутки при изменении данных по умолчанию; настраиваемая |
| Ручной backup | По команде пользователя; snapshot перед migration обязателен |
| Исключение из expiry | Всегда сохраняется последняя пригодная копия, пока нет новой; необходимый предмиграционный snapshot сохраняется до безопасного окончания операции |
| Permanent delete | В новые копии удалённое содержимое не попадает; старые могут содержать его до expiry с исключениями |
| Полный restore | Состояние на дату выбранной копии, включая данные, удалённые позднее; явное предупреждение |
| Проверка restore | По команде в изолированном месте; AQ-OPS-003 без изменений |

**Ограничение:** отдельная папка на том же Drive не защищает от потери всего аккаунта. Обычный Restore отдельной записи из Trash и runtime reconciliation не меняются. Технический physical cleanup protocol, формат и безопасное создание/валидация/expiry backup, restore implementation остаются открыты.

## Documentation Impact

Обновлены [Functional Spec](../../../../baseline/AI-Diary-Functional-Spec-v0.1.md), [Screens Spec](../../../../baseline/AI-Diary-Screens-Spec-v0.1.md), [inventory](../../../../baseline/02-requirements-inventory.md), [product baseline](../../../../baseline/03-product-baseline.md), [07](../../../../baseline/07-file-format-v1-draft.md), [08](../../../../baseline/08-save-recovery-design.md), [architecture](../../../../architecture.md), [plan](../../../../plan.md), SQ-07 и index/parent. Не изменены runtime, схемы, реальные данные и принятый AQ-OPS-003.

## Проверки и приёмка

- Сопоставлены принятые решения и исходные ограничения.
- Независимое review и CI ожидаются. Реализация и тесты backup/restore не запускались.
- Требуется приёмка Product Owner и отдельное разрешение merge. 
