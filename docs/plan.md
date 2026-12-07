# AI Diary — план: что делаем и что обсуждаем

Живой файл: что делаем сейчас и какие вопросы нужно закрыть к каждому этапу. Обновляется в том же коммите, где закрывается шаг или решается вопрос.

Здесь нет статусов и формулировок решений: они живут в тредах и source-документах ([04-open-questions.md](baseline/04-open-questions.md), [Functional Spec §14](baseline/AI-Diary-Functional-Spec-v0.1.md#14-открытые-системные-вопросы), [Screens Spec](baseline/AI-Diary-Screens-Spec-v0.1.md)). Сводку статусов строит `python3 tools/readiness/build_readiness.py <out-dir>`. Этапы реализации P0–P7 — в [implementation-plan-web-mvp.md](implementation-plan-web-mvp.md), продуктовые этапы E0–E4 — в [requirements inventory](baseline/02-requirements-inventory.md).

Состояние на 2026-11-16, с учётом решений из [PR #9](https://github.com/mamton76/ai-diary/pull/9).

## 1. Сейчас

1. **Слить [PR #9](https://github.com/mamton76/ai-diary/pull/9)**: формат и сравнение времени события (FQ-05/SQ-07…SQ-09), контракт ошибок API (FQ-09), записи запусков AI (AQ-AI-003), проверка ответов AI (AQ-AI-007), детали минимального дайджеста (AQ-AI-011), метрики вместо лимитов (FQ-10).
2. **Проверка адаптера Drive (spike)** по [07](baseline/07-file-format-v1-draft.md) и [08](baseline/08-save-recovery-design.md) — обязательный gate до первой версии, меняющей данные: тесты ST-01…ST-11 (08 §11), отчёт подписывает Product Owner; после этого окончательное утверждение 07/08. В spike же — `operationInput` для CATALOG/LIFECYCLE и загрузка больших файлов в обход лимита Cloud Run 32 MiB на HTTP/1-запрос (OPS-008).

## 2. Обсудить до этапа

### До P1 — первый Kotlin-код

- Пункт 2 раздела «Сейчас». Требования к сроку хранения backup согласованы (FQ-08/SQ-07); реализация и проверка безопасного backup/restore остаются отдельным gate до работы с реальными данными.
- Конкретная очередь (queue provider) выбирается по ходу реализации, отдельного обсуждения не требует ([план, P1](implementation-plan-web-mvp.md#p1-backend-portable-canonical-repository-и-надёжный-capture)).

### До минимального дайджеста (P6a, параллельно P3)

- Продуктовых вопросов нет. При реализации выбрать срок устаревания непринятого дайджеста по умолчанию (AQ-AI-011/SQ-02, настройка пользователя).

### До web — P3

- **UI-Q13** — точная раскладка компонентов ([Screens Spec](baseline/AI-Diary-Screens-Spec-v0.1.md)).

### До E1–E2 — P3/P4

- **FQ-06** — модель review items для «Требует внимания» и прочие агрегаты ([Functional Spec §14](baseline/AI-Diary-Functional-Spec-v0.1.md#14-открытые-системные-вопросы)).
- **FQ-08** — физический протокол очистки (корзина, permanent delete).
- **UI-Q12** — как показывать старые названия и цвета тегов в истории ревизий.
- **UI-Q01** — на каком этапе расширенная библиотека материалов.
- **UI-Q11** — отдельный Inbox, детали редактора рутин, экраны export/maintenance.
- **UI-Q05** — технический протокол прерванных загрузок; решается при реализации загрузок, продуктового выбора не требует.

### До E4 — AI workflows (P6)

- **AQ-AI-004** — как workflow выбирает материал дневника ([04](baseline/04-open-questions.md#aq-ai-004--context-building)).
- **AQ-AI-005** — границы пользовательских промптов ([04](baseline/04-open-questions.md#aq-ai-005--prompt-customization)).
- **FQ-07** — схема и версии пользовательских рутин, политика применения.
- **AQ-AI-009** — навык для внешнего ассистента с трекерами ([04](baseline/04-open-questions.md#aq-ai-009--навык-для-внешнего-ассистента-с-текущими-трекерами)).
- **AQ-AI-011** — настраиваемая частота дайджеста, детекция эпизодов ([04](baseline/04-open-questions.md#aq-ai-011--детали-дайджеста-и-детекции-эпизодов)).

### После измерений

- **FQ-10** — объёмы, задержки, лимиты загрузки: решаем по метрикам OPS-008.

### Later / отложено

- **UI-Q10** — AI-помощь внутри редактора.
- **TAG-006** — отдельные сущности People/Places; **PRIV-004** — локальный AI.

## 3. Сделано недавно

- **2026-12-06** — [TASK-0006](agent-team/tasks/active/TASK-0006_backup-retention-requirements/task.md), [FQ-08/SQ-07](baseline/AI-Diary-Functional-Spec-v0.1.threads/04_FQ-08_discard-uploads/07_SQ-07_backup-retention/00_thread.md): согласованы продуктовые настройки хранения и частота backup, исключение последней пригодной копии, point-in-time restore, отдельная папка Drive. Уточнения после review: включение/выключение автоматического расписания, критерии пригодности и изменения, обычный retention после migration. 07.12.2026 PO явно подтвердила место хранения и уточнения, а также ручное удаление целых незащищённых backup. Реализация и physical cleanup не входят в задачу; оценка storage quota/full vs incremental/dedup в ST-11 или отдельной backup-проверке до mutating release.
- **2026-12-05** — [TASK-0002](agent-team/tasks/completed/TASK-0002_review-file-format-save/task.md), [PR #13](https://github.com/mamton76/ai-diary/pull/13): review формата файлов v1 (07) и протокола Save (08); Product Owner принял их как проект для spike.
- **2026-12-05** — решения Product Owner по доставке: бэклог = статус `draft`, автоисполнение не больше одной задачи, WEB-008 (frontend hosting), сначала только синтетика ([§8](delivery-planning-2026-11-16.md#8-решения-product-owner-2026-12-05)).
- **2026-11-15** — [PR #9](https://github.com/mamton76/ai-diary/pull/9): FQ-05 закрыт целиком (SQ-07 формат времени, SQ-08 дата без основания, SQ-09 сравнение по местному времени записи); FQ-09; AQ-AI-003; AQ-AI-007; AQ-AI-011 — пустая неделя и устаревание дайджеста; FQ-10 отложен до измерений; независимое ревью PR.
- **2026-11-08** — первый продуктовый AI и дайджест на раннем этапе (PQ-019, AQ-AI-012); модель трекеров (AQ-AI-010); веб-вопросы AQ-WEB-001…006; FQ-03, FQ-04; [ревью требований](audits/2026-11-08-requirements-review.md).

## 4. Подготовка задач, оркестрации и раннего деплоя (обсуждение 2026-11-16)

Рабочие договорённости и предложения, ещё **не заменяющие утверждённый baseline**, записаны в [delivery-planning-2026-11-16.md](delivery-planning-2026-11-16.md).

- При нарезке требований с Claude/ChatGPT сначала подготовить **проект бэклога** с трассировкой требований, зависимостями и этапами, приоритизировать ранние работающие вертикальные срезы и HTTPS-демонстрацию на синтетических данных.
- Модель очереди решена 2026-12-05 ([§8 заметки](delivery-planning-2026-11-16.md#8-решения-product-owner-2026-12-05), [orchestration](agent-team/orchestration/README.md)). Регистратор ([PR #14](https://github.com/mamton76/ai-diary/pull/14)) в master; защита `master` (запрет force-push и удаления) включена; ручной пилотный dispatch прошёл (шаг 1, TASK-0004), шаги 2–5 пилота — в TASK-0003.
- Для первой реальной записи/изменения данных по-прежнему обязательны проверки безопасного Save, recovery, Drive adapter и OAuth; не использовать живой Abacus как тестовый стенд.
- WEB-008 решён 2026-12-05 ([requirements inventory](baseline/02-requirements-inventory.md#web-008--frontend-hosting)). Первый HTTPS vertical slice — только на синтетике. Cloudflare Pages для презентаций агентов — отдельный уже действующий контур.
- CI на PR автоматический; deploy продукта — только после разрешения Product Owner и с rollback. Целевая голосовая цепочка ChatGPT → Actions → Claude → Codex пока не подключена.
