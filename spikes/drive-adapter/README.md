# TASK-0005 — spike Drive-адаптера

Одноразовый исследовательский код к [TASK-0005](../../docs/agent-team/tasks/active/TASK-0005_drive-adapter-spike/task.md). Не production-код. Проверяет протокол публикации из [08](../../docs/baseline/08-save-recovery-design.md) §2–§6 и тесты ST-01…ST-11 (08 §11).

Python, только стандартная библиотека: в сессии агента сборка Kotlin недоступна (Maven Central закрыт), а spike проверяет поведение протокола и Drive, а не язык.

| Файл | Что это |
|---|---|
| `spike/storage.py` | примитив хранилища: create-once по заранее выделенному ID, чтение, «исход неизвестен» |
| `spike/fake_drive.py` | Drive в памяти с внедрением сбоев (тайм-аут до/после эффекта, падение процесса, отзыв доступа, внешняя правка) |
| `spike/chain.py` | цепочка create-once слотов: sequence, hash предыдущей записи, ID следующего слота |
| `spike/diary.py` | минимум протокола: CREATE, LEASE, REGISTER, SAVE, FAIL, цепочка автосейва записи, checkpoint |
| `tests/test_st_fake.py` | ST-01…ST-09 на фейковом Drive; ST-10 и ST-11 помечены как пропущенные с причиной |
| `smoke.py` | проверка доступа к тестовому Drive |

Запуск без сети:

    cd spikes/drive-adapter && python3 -m unittest discover -s tests -t . -v

**Что доказывают тесты на фейке:** логику протокола при внедрённых сбоях. **Чего не доказывают:** что Google Drive ведёт себя как фейк. Те же сценарии на тестовом Drive — шаг S5.
