# AI Diary — инвентаризация требований

**Дата среза:** 2026-09-27  
**Цель:** перечислить требования и решения, найденные в repo-документах, project-файлах и наших обсуждениях, не скрывая противоречий и не превращая старые технические решения в новые требования.

## Легенда статусов

- **ПОДТВЕРЖДЕНО** — устойчивое текущее требование/решение.
- **РАБОЧЕЕ_НАПРАВЛЕНИЕ** — текущий предпочтительный вариант, который ещё можно оспорить на архитектурном этапе.
- **УСТАРЕЛО** — историческое техническое или архитектурное решение; полезно как контекст, но не обязательно для новой версии.
- **ОТКРЫТО** — вопрос не решён.
- **ОТЛОЖЕНО** — осознанно перенесено за пределы текущих этапов; см. 06-future-questions.md.

## Легенда этапов

Поле **«Этап»** ссылается на [каноническую таблицу этапов](03-product-baseline.md#221-канонические-этапы-продукта) ([PQ-012](04-open-questions.threads/47_PQ-012_mvp-stage-scope/00_thread.md)): E0, первая пользовательская версия, E1, E2, E3, E4, интеграционный, Later. Дополнительно:

- **все этапы (сквозной принцип)** — правило действует с E0 и не привязано к одной функции;
- **—** — устаревший или отклонённый пункт, этапа нет;
- **— (процесс работы над проектом)** — требование к ведению документации, а не к продукту;

Этапы пунктов, не обсуждавшихся в PQ-012, проставлены 2026-11-08 по таблице этапов как механическое следствие; при расхождении приоритет у таблицы.

---

# A. Идентичность продукта и границы

### PROD-001 — AI Diary — персональная система памяти/дневник
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** все этапы (сквозной принцип)  
AI Diary должен помогать пользователю захватывать повседневные события, воспоминания, мысли, ссылки и media, а затем постепенно структурировать и обогащать этот материал.

### PROD-002 — Сначала захватить, структурировать потом
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** все этапы (сквозной принцип)  
Пользователь не должен сначала заполнять структуру и metadata, чтобы сохранить мысль. Структура может быть добавлена позже вручную или workflows/AI.

### PROD-003 — Минимизировать усилия на ведение дневника
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** все этапы (сквозной принцип)  
Продукт должен быть существенно проще традиционного «сесть и написать дневниковую запись».

### PROD-004 — AI Diary и ZoomAlboom — разные продукты
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** все этапы (сквозной принцип)  
AI Diary отвечает за содержание, события, смысл, связи и историю. ZoomAlboom — будущий визуально-пространственный слой и integration target.

### PROD-005 — Позиционирование как «personal memory system»
**Статус:** РАБОЧЕЕ_НАПРАВЛЕНИЕ  
**Этап:** —  
Исследование рынка и поздние обсуждения позволяют описывать продукт шире, чем therapy journal или PKM: система личной памяти, которая помогает захватывать, структурировать и исследовать собственную историю.

### PROD-006 — Несколько вертикалей поверх одного движка
**Статус:** РАБОЧЕЕ_НАПРАВЛЕНИЕ  
**Этап:** Later  
Ранее рассматривались Life Diary, Baby/Early Years Diary, Travel Diary как разные «линзы» над одной и той же базовой моделью.

### PROD-007 — Продукт должен оставаться полезным без AI
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** все этапы (сквозной принцип)  
Capture/read/edit не должны зависеть от доступности конкретной LLM или успешного AI-run.

---

# B. Capture / inbox

### CAP-001 — Захват должен быть низкофрикционным
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** все этапы (сквозной принцип)  
Сохранение мысли не должно требовать длинного UI-flow.

### CAP-002 — Голосовой capture — первоклассный сценарий
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** интеграционный  
Пользователь должен иметь возможность естественно диктовать длинный и неструктурированный материал.

### CAP-003 — У голосового capture должна быть явная граница commit
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** интеграционный  
Предпочтительный interaction: диктовка частями -> явное «сохранить» -> одна операция создания/коммита, а не серия неустойчивых create/update во время речи.

### CAP-004 — Разные capture-каналы должны сходиться в общую pipeline
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E0  
Calendar, Telegram, web, Android/native, import scripts и raw files не должны каждый писать финальные записи по собственной схеме.

### CAP-013 — Единый контракт CaptureItem
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E0  
Каждый source message/event нормализуется адаптером в отдельный CaptureItem (internal id, source, optional sourceId, receivedAt, optional sourceTimestamp, original text и/или media asset refs, source metadata) независимо от конечной Entry schema. Оригинал сохраняется; transcripts и AI outputs — отдельные derived artifacts с provenance. Повторная доставка того же source identity не порождает дубль; идентичные тексты разных сообщений считаются разными CaptureItems. Разрешено grouping нескольких CaptureItems в одну Entry вручную (без обязательного AI) или с optional AI-помощью. Ручной merge с доступными текстами открывает editable Draft; только successful Save отмечает исходные CaptureItems обработанными, отмена Draft оставляет их в Inbox. При ручном объединении показываем timestamps источников, а event date выбирает пользователь. В MVP один CaptureItem создаёт максимум одну Entry; split Entry и одного CaptureItem в несколько Entries отложен. Решение: [AQ-INT-004](04-open-questions.threads/41_AQ-INT-004_capture-item-contract/00_thread.md).

### CAP-005 — Google Calendar может быть внешним voice-friendly inbox
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** интеграционный  
Calendar полезен как очередь/адаптер для голосового ввода через ассистентов.

### CAP-006 — Google Calendar не является каноническим хранилищем
**Статус:** ПОДТВЕРЖДЕНО.  
**Этап:** все этапы (сквозной принцип)  

### CAP-007 — Raw input должен сохраняться после обработки
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E0  
Исходный текст/event/media не должен исчезать после создания структурированной entry.

### CAP-008 — Повторная обработка не должна создавать дубликаты
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E0  
Capture adapters и background workflows должны быть идемпотентными или duplicate-resistant.

### CAP-009 — Telegram как capture channel
**Статус:** ПОДТВЕРЖДЕНО (scope), реализация поэтапная  
**Этап:** интеграционный  
Telegram — поддерживаемый канал capture. Полный scope ТЗ включает сообщения с text, voice, media/assets (фото, видео, аудио, файлы/документы и другие доступные вложения), links и forwarded content. Подписи, source identity и provenance сохраняются там, где доступны. Оригинальный payload/asset reference должен быть связан с CaptureItem и не теряться после AI-нормализации; generic asset model — ASSET-001…009. Первый Telegram UX — личный диалог 1:1 с ботом для приватных дневниковых записей; сбор сообщений из групп и каналов не входит в MVP. Приём дневниковых CaptureItems разрешён только после явной отзываемой привязки Telegram user ID к authenticated AI Diary user через одноразовое подтверждение; посторонние отправители не попадают в Inbox. Username не использовать как устойчивую identity. Код привязки одноразовый и ограничен по времени; способ и TTL — при реализации. Бот даёт два отдельных уведомления: после успешного сохранения исходного CaptureItem в Inbox («Сохранено»), а затем после фактического завершения обработки («Обработано» / «Ошибка обработки»). Telegram-доставка сообщения сама по себе не считается подтверждением сохранения в AI Diary; уведомление о результате не означает автоматический запуск AI после каждого сообщения. Для серии Telegram-сообщений нужна явная граница commit/начала групповой обработки: кнопка «Готово» завершает capture session; одиночное сообщение тоже не запускает AI автоматически. Альтернативный целевой UX — отдельное короткое голосовое «готово» как команда завершения; механизм распознавания и очерёдность реализации уточняются, при сомнительном распознавании команда не должна случайно запускать обработку. Приём и подтверждение сохранения каждого исходного сообщения не зависят от завершения сессии. Незавершённые Telegram capture sessions должны отображаться в web Inbox отдельным списком/фильтром «Незавершённые рассказы» со счётчиком и возможностью открыть/продолжить/явно завершить серию; показывать число сообщений и время последней активности. Это сохранённые raw CaptureItems, а не Entry Draft, committed Entry или failed AI runs. Telegram capture session определяется явной цепочкой reply: сообщение Reply на CaptureItem незавершённой серии продолжает именно эту серию вне зависимости от прошедшего времени; обычное сообщение без Reply создаёт отдельную незавершённую серию, даже если сообщения идут подряд. Нельзя автоматически объединять или разделять CaptureItems на основании времени. Кнопка «Готово» относится к конкретной сессии; при нескольких открытых сериях не должно быть неявного выбора. Пробное UX-правило: отдельная команда «Готово» через Reply на сообщение открытой сессии завершает именно её; без Reply при нескольких незавершённых сериях бот предлагает выбрать сессию. Это правило требуется проверить в реальном использовании и при необходимости упростить. После долгой паузы можно напоминать о незавершённой сессии (задержка уточняется при реализации), но не запускать AI автоматически по тайм-ауту. В первом implementation slice приоритет text и voice. Остальные asset types входят в требования, но реализуются позднее; конкретная очередность не утверждена. Multi-message capture и dedup semantics — [AQ-INT-004](04-open-questions.threads/41_AQ-INT-004_capture-item-contract/00_thread.md). История решения: [AQ-INT-003](04-open-questions.threads/42_AQ-INT-003_telegram-scope/00_thread.md).

### CAP-010 — Web create/capture
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E2 ([PQ-012](04-open-questions.threads/47_PQ-012_mvp-stage-scope/00_thread.md), [таблица этапов](03-product-baseline.md#221-канонические-этапы-продукта))  
Ручное создание новой записи в web (S05) поставляется в E2 вместе с полноценным редактором и использует тот же EntryPanel, Draft и Save. E0 и первая пользовательская версия работают только с существующими entries.

### CAP-011 — Raw file drop / import
**Статус:** РАБОЧЕЕ_НАПРАВЛЕНИЕ  
**Этап:** Later  
File-first модель это поддерживает; нужно решить, насколько это пользовательская feature первого релиза.

### CAP-012 — Источник capture должен сохраняться в provenance
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E0  
Должно быть возможно понять, откуда появилась запись: Calendar, Telegram, web, import и т. п.

---

# C. Diary Entry и модель содержания

### ENTRY-001 — Entry — главный пользовательский объект
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E0  
Пользователь должен уметь просматривать, открывать, читать и редактировать entries.

### ENTRY-002 — Дата записи не равна времени технического создания
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E0  
Запись относится к содержательной дате/времени, которые могут отличаться от времени capture/process.

### ENTRY-003 — Стабильная идентичность записи
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E0  
Entry нужен стабильный ID, независимый от title/tag/path rename.

### ENTRY-004 — Человекочитаемое представление
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E0  
Текст дневника должен быть понятен вне приложения.

### ENTRY-005 — Машиночитаемая metadata
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E0  
Нужна структура для дат, статусов, tags, provenance, workflow state, integrations.

### ENTRY-006 — Редактирование не должно уничтожать историю
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** первая пользовательская версия  
Значимые user edits должны сохранять предыдущие состояния через revisions или эквивалентную механику.

### ENTRY-007 — Пользовательский текст имеет приоритет над AI
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E4  
AI не может молча переписать то, что пользователь уже отредактировал.

### ENTRY-008 — Явная неопределённость
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E0  
Приблизительная дата хранится как день с пометкой `approximate` и основанием (`uncertainties` — объекты `{field, kind, evidence}`); минимальная точность для Save — день; без основания — дата получения с пометкой `inferred` («выведено»), снимается при подтверждении пользователем ([FQ-05/SQ-08](AI-Diary-Functional-Spec-v0.1.threads/05_FQ-05_period-overlap/08_SQ-08_date-without-evidence/00_thread.md)); месяц/год без дня — Later ([FQ-05/SQ-07](AI-Diary-Functional-Spec-v0.1.threads/05_FQ-05_period-overlap/07_SQ-07_time-precision-serialization/00_thread.md), 2026-11-15).  
Если дата, grouping, person/place identity и т. п. неясны, система должна хранить неопределённость/review state вместо выдуманного факта.

### ENTRY-009 — Связь CaptureItems и Entries
**Статус:** ПОДТВЕРЖДЕНО для MVP, split отложен  
**Этап:** E0  
Несколько CaptureItems могут быть собраны в одну Entry, но один CaptureItem в MVP используется максимум для одной созданной Entry. Split одной Entry на несколько и разбор одного CaptureItem на несколько Entries не требуются сейчас и отложены до реального пользовательского сценария. Исходники и provenance сохраняются для будущего расширения. [AQ-INT-004](04-open-questions.threads/41_AQ-INT-004_capture-item-contract/00_thread.md), [FQ-ENTRY-001](06-future-questions.md#fq-entry-001--merge--split-entries).

### ENTRY-010 — Lifecycle Entry: ACTIVE / ARCHIVED / DELETED
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E2  
Для пользовательского lifecycle достаточно `ACTIVE`, `ARCHIVED`, `DELETED`. `ACTIVE` участвует в обычных browse/search/timeline; `ARCHIVED` сохраняется, но скрывается из обычного потока по умолчанию; `DELETED` — soft delete / trash и исключается из обычных представлений, не уничтожая историю. Постоянный `DRAFT`-status для Entry не нужен: незавершённый manual edit — operational working draft, непринятый AI output — Proposal.

### ENTRY-011 — Запись может иметь точное время или только дату
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E0  
From и to могут иметь разную точность; правила DST фиксированы; при разных поясах записи и пользователя день и часы записи берутся из её местного времени, порядок — по абсолютному моменту; смена пояса в настройках записи не двигает ([FQ-05/SQ-09](AI-Diary-Functional-Spec-v0.1.threads/05_FQ-05_period-overlap/09_SQ-09_timezone-comparison/00_thread.md)); запись только с датой и без To не превращается в 00:00 и попадает в фильтр по часам того же дня как возможное совпадение (SQ-06) ([FQ-05/SQ-07](AI-Diary-Functional-Spec-v0.1.threads/05_FQ-05_period-overlap/07_SQ-07_time-precision-serialization/00_thread.md)).  
Модель должна поддерживать day-level и timestamp/interval-level содержание.

### ENTRY-012 — Entry — стабильный контейнер, content versioned через Revision
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E0  
`Entry` хранит stable identity/lifecycle/current revision reference и технические timestamps. Состояние, которое должно восстанавливаться исторически — title, event date/start/end, text, tags, asset links и source/composition references — относится к `EntryRevision` или эквивалентному versioned snapshot. Конкретная физическая schema — архитектурная.

### ENTRY-013 — Происхождение записи: пользовательская или синтетическая
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E4  
У каждой Entry есть происхождение. Пользовательская — создана вручную или из захвата пользователя (Calendar, Telegram, голос), даже если AI нормализовал текст. Синтетическая — сгенерирована AI из других записей; у неё есть тип, сначала `digest`. Происхождение не меняется при последующих правках. В списке и поиске есть фильтр «Мои / Синтетические / Все» (по умолчанию «Все»); синтетические записи визуально отмечены.  
**Основание:** [PQ-016](04-open-questions.threads/54_PQ-016_digest-album-proposal/00_thread.md) (2026-11-08).

---

# D. Revisions и provenance

### REV-001 — Сохранять оригинал/raw state
**Статус:** ПОДТВЕРЖДЕНО.  
**Этап:** E0  

### REV-002 — Сохранять значимую историю изменений
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** первая пользовательская версия  
AI cleanup, user edit и другие трансформации должны быть различимы и инспектируемы.

### REV-003 — Provenance — first-class concern
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E0  
Для derived content должно быть понятно, из каких входов и каким процессом он получен.

### REV-004 — Workflow run должен быть трассируемым
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E4  
Минимум: workflow/version, prompt/version, входы, выходы, время; для LLM также provider/model.

### REV-005 — Формат хранения revisions
**Статус:** РАБОЧЕЕ_НАПРАВЛЕНИЕ  
**Этап:** E0  
File-first ветка использует отдельные revision files/folders. Сам принцип обязателен, on-disk форма — архитектурная.

### REV-006 — Revisions должны помогать разрешать конфликты
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** первая пользовательская версия  
Committed mutation должна знать base revision/domain version. Если current revision ушла вперёд, silent last-write-wins запрещён; изменение проходит compatibility/rebase/merge/conflict flow.


### REV-007 — Current Entry и History/Revisions различаются, но History видна на EntryScreen
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E2  
Current Entry остаётся главным состоянием EntryScreen. Под ней показывается компактная scrollable History/Revisions gallery/timeline revision snippets. Raw/original и полные revision details не обязаны постоянно занимать место рядом с текущим состоянием и доступны через history drill-down.

### REV-008 — Manual revision соответствует завершённой editing session
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** первая пользовательская версия  
Manual editing session начинается с первой фактической правки. Autosave внутри session не создаёт revisions. Ручной Draft создаёт manual revision только при явном Save; autosave/inactivity её не создают (уточнение 04.10, подтверждено 18.10). Apply подтверждённого AI proposal и Restore исторической версии самостоятельно создают новую Revision, без дополнительного Save. Не вводится эвристика «мелкое/крупное изменение».

### REV-009 — Последовательные manual revisions могут группироваться только визуально
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E2  
Подряд идущие manual revisions остаются отдельными revision records, но в History могут отображаться одним раскрываемым блоком. Это presentation rule и не меняет data model.

### REV-010 — Revision history линейная
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** первая пользовательская версия  
Для MVP не используется Git-подобное branching revision tree. Новые изменения продолжают одну линейную историю.

### REV-011 — Restore старой revision создаёт новую revision
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E2  
Restore не удаляет и не переписывает последующую историю. Snapshot выбранной старой revision копируется в новую revision поверх текущей. Новая revision сохраняет provenance-ссылку на источник, например `restoredFromRevisionId`.

### REV-012 — Применённая AI mutation существующей entry создаёт отдельную revision
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E4  
AI proposal до Apply не является revision. Любое **применённое** AI-действие, изменяющее существующую entry, создаёт отдельную committed revision и не перезаписывает предыдущую версию.

### REV-013 — Committed revisions immutable / append-only
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** первая пользовательская версия  
Committed revision уже является историческим фактом и не требует lifecycle status `pending/accepted/rejected`. Пользователь не удаляет отдельные revisions вручную. Undo/Restore создаёт новую revision с нужным snapshot/provenance, не уничтожая старую историю.

### REV-014 — Набор assets является частью revision state
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E2  
Историческая revision должна восстанавливать тот набор asset links, который был у записи в этот момент. На продуктовом уровне связь рассматривается как `EntryRevision ↔ Asset`; текущие assets Entry получаются из current revision.

### REV-015 — History compaction не входит в MVP
**Статус:** ОТЛОЖЕНО  
**Этап:** Later  
Если revision history станет слишком большой, future maintenance может создать synthetic full-state checkpoint и применять retention/archive policy к старым промежуточным revisions. Это не пользовательский delete/rollback. См. `FQ-REVISION-002`.

### REV-016 — Конфликт при ручном Save
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** первая пользовательская версия (упрощённо: заголовок и текст); полный вариант — E2  
Если при ручном Save текущая версия ушла вперёд от базы черновика, изменения в разных полях объединяются автоматически с заметным уведомлением; при изменении одного и того же поля открывается экран сравнения «Было / Сейчас / Мой черновик» на основе S07 с действиями «Сохранить мою версию», «Оставить текущую», «Поправить вручную». «Сохранить мою версию» создаёт новую Revision, текущая остаётся в истории; это не last-write-wins.  
**Основание:** [UI-Q16](AI-Diary-Screens-Spec-v0.1.threads/05_UI-Q16_manual-save-conflict/00_thread.md) (2026-11-08).

---

# E. Tags, catalogs и организация

### TAG-001 — Tags нужны для навигации и группировки
**Статус:** ПОДТВЕРЖДЕНО.  
**Этап:** E1  

### TAG-002 — Лучше немного полезных tags, чем агрессивный over-tagging
**Статус:** ПОДТВЕРЖДЕНО.  
**Этап:** E4  

### TAG-003 — User-created tags нельзя молча перезаписывать
**Статус:** ПОДТВЕРЖДЕНО.  
**Этап:** E3  

### TAG-004 — AI tag proposal должен быть объяснимым
**Статус:** РАБОЧЕЕ_НАПРАВЛЕНИЕ  
**Этап:** E4  
В текущих workflows используются reason + confidence и proposal-only mode.

### TAG-005 — Мягкие типы tags
**Статус:** РАБОЧЕЕ_НАПРАВЛЕНИЕ  
**Этап:** E3  
Например `topic`, `person`, `pet`, `place`, `event_cluster`, `project`, `activity`, `mood`, `system` без жёсткой онтологии.

### TAG-006 — Отдельные сущности People/Places
**Статус:** ОТКРЫТО  
**Этап:** Later  
Пока эти понятия можно выражать tags; richer catalogs могут появиться позже.

### TAG-007 — Сравнение обозначений тегов и границы hashtag в тексте
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** первая пользовательская версия (распознавание hashtag при правке); каталог — E3  
Имена и aliases сравниваются без учёта регистра; пробелы по краям и повторные внутри игнорируются; `ё` = `е`; дефис значим; эмодзи допустимы. Многословное имя пишется в тексте через `_` (`#Новый_год`). URL, адреса Markdown-ссылок и код исключаются из распознавания в первую очередь; в остальном тексте hashtag начинается в начале строки или после пробела или знака препинания, за `#` сразу буква, цифра или эмодзи; `C#`, `#` в ссылках и коде, одиночный `#` тегами не являются. Round-trip тег → текст → тег обязателен и покрыт тестами. Если нормализация находит разные существующие теги с одинаковым ключом сравнения, показывается отчёт о коллизиях, разрешение — явным merge/rename без автопереноса связей. Подробно — Functional Spec TAG-13, TAG-14.  
**Основание:** [FQ-04](AI-Diary-Functional-Spec-v0.1.threads/03_FQ-04_tag-aliases/00_thread.md) (2026-11-08).

---

# F. Media / Assets

### ASSET-001 — Entries могут ссылаться на фото, audio, video, links, files
**Статус:** ПОДТВЕРЖДЕНО.  
**Этап:** E0  

### ASSET-002 — Asset должен иметь отдельную идентичность
**Статус:** ПОДТВЕРЖДЕНО.  
**Этап:** E2  

### ASSET-003 — Оригиналы media нужно сохранять
**Статус:** ПОДТВЕРЖДЕНО.  
**Этап:** E2  

### ASSET-004 — Asset storage поддерживает managed и external originals
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E2  
Asset имеет storage-independent identity и authoritative original reference. Как минимум поддерживаются managed originals и external references. Managed media в первом MVP может храниться в user-owned Drive/file backend; external media может оставаться у внешнего provider/source без обязательного копирования. Конкретные provider-specific locator/storage детали скрываются adapter layer.

### ASSET-005 — Одна media сущность может быть связана с несколькими entries
**Статус:** ПОДТВЕРЖДЕНО.  
**Этап:** E2  

### ASSET-006 — Remove asset из Entry различает unlink и delete
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E2  
В edit UX снятие asset с Entry и удаление asset из библиотеки — разные операции. Если снимаемая связь единственная, предлагается удалить сам asset; если есть другие логические связи, снимается только текущая, без предложения глобального удаления в этом flow. Удаление — только по явному подтверждению и означает soft delete в Asset Trash, а не permanent delete; при отказе связь всё равно снимается, asset остаётся в библиотеке. Отдельный явный Global Delete из библиотеки сохраняет confirmation и предупреждение о затрагиваемых связях. Решение FQ-08, см. Functional Spec AST-03/AST-04.

### ASSET-007 — Минимальный Asset contract не зависит от storage provider
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E2  
Минимум: stable asset identity, kind, authoritative original mode/reference, basic technical metadata (mimeType, filename/title fallback, size и media dimensions/duration когда известны), provenance/source и createdAt. Checksum/hash для managed files допустим как optional implementation metadata.

### ASSET-008 — Previews и transcodes являются derivatives
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E2  
Thumbnail, preview, transcoded media, waveform и подобные представления не являются authoritative original. Они могут быть provider-supplied или храниться как отдельный rebuildable cache/derivative; их отсутствие не должно ломать Asset identity или original reference.

### ASSET-009 — Asset identity допускает shared media library
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E2  
Asset не должен быть жёстко owned одной Entry или только AI Diary. Модель должна позволять одному Asset использоваться AI Diary и позднее ZoomAlboom/другими consumers. Это не требует выделения отдельного Media Library service в MVP.


---

# G. Storage и владение данными

### DATA-001 — Данные должны быть переносимыми
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** все этапы (сквозной принцип)  
Дневник не должен превращаться в непрозрачную БД, из которой тяжело восстановить собственную историю.

### DATA-002 — Данные должны быть инспектируемыми вне приложения
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** все этапы (сквозной принцип)  
Human-readable text, explicit metadata и exportability — устойчивое требование.

### DATA-003 — Google Drive — первый желаемый storage backend новой версии
**Статус:** ПОДТВЕРЖДЕНО.  
**Этап:** E0  

### DATA-004 — Storage должен быть заменяемым
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** все этапы (сквозной принцип)  
Domain/client logic не должны быть напрямую завязаны на Drive-specific детали.

### DATA-005 — Основная storage abstraction — domain-level repository
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E0  
Application/domain код работает в терминах `Entry`, `Revision`, history/listing и других diary concepts, например `listEntries/getEntry/saveRevision/loadHistory`. Drive/files operations скрыты в нижнем storage adapter. Прямой low-level file access допустим для migration/import/repair/admin tooling, но не должен протекать в основной domain logic.

### DATA-006 — Files как canonical source of truth
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E0  
User-owned portable files являются canonical source of truth. Operational DB/index/cache допустимы как rebuildable derived layers и не должны содержать единственную копию существенных diary data. Concurrency, indexing, search, manual edits и multi-device behavior остаются архитектурными вопросами реализации этого принципа.

### DATA-007 — Первый MVP работает без database
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E0  
Первый MVP читает canonical Drive/files через отдельный data layer/repository abstraction. Persistent DB для diary content на старте не требуется.

### DATA-008 — Будущий index/cache — derived и rebuildable
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E1  
Архитектура должна позволять позже добавить derived index/cache для listing/filter/search/performance без изменения canonical ownership. Index не является source of truth и должен быть rebuildable из canonical files.

### DATA-017 — Canonical diary content не дублируется долговременно в server DB
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** все этапы (сквозной принцип)  
Canonical content и revisions остаются в user-owned storage. Operational state может временно содержать приватный content только там, где это необходимо для работы продукта; серверные копии должны быть минимизированы и иметь понятный lifecycle.

### DATA-009 — Нужны versioning формата и безопасные migrations
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E0  
Storage имеет одну общую `formatVersion`. Migration запускается как явная операция с backup/snapshot и maintenance/read-only lock: на время migration запрещены user edits и любые mutating workflows, включая legacy Calendar/Telegram/file-based writers. Migration переписывает только реально изменившиеся типы данных, затем проходит schema/integrity/data-loss validation; новая format version активируется только после успешной полной проверки. Пользователь получает migration report и может точечно открыть before/after для изменённых или проблемных объектов.

### DATA-010 — Нужны backup/export/restore semantics
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E0 — export через файлы и документ формата; Later — кнопка «Скачать архив»  
**Export:** для E0–E2 export — это сами canonical-файлы в Drive пользователя плюс документ «как читать свои данные без приложения» (формат, раскладка папок, где лежат revisions, assets и provenance). Отдельной функции экспорта нет. Кнопка «Скачать архив» с консистентным zip-снимком — Later ([FQ-EXPORT-001](06-future-questions.md#fq-export-001--скачать-архив-дневника)).  
**Backup/restore:** по [AQ-OPS-003](04-open-questions.threads/38_AQ-OPS-003_backup-restore-test/00_thread.md) — воспроизводимый restore test по команде в изолированном хранилище.  
**[Д, 07.12.2026] Backup/restore policy:** управляемые backup на Drive пользователя вне рабочего дерева; полные самостоятельные ZIP, retention только по количеству последних пригодных копий (настраиваемый N, default 7, минимум 1; без срока в днях), ротация после успешной проверки, автоматический backup включён (по умолчанию ежедневно при изменениях canonical данных), обе настройки изменяемы. Ручное создание независимо от расписания, snapshot перед migration, всегда защищены последняя пригодная копия и необходимый snapshot незавершённой migration; выключение расписания не удаляет backup. Пользователь может вручную удалить целые незащищённые управляемые копии; защищённые копии и рабочие данные не затрагиваются. Полный restore возвращает состояние выбранной даты, включая позднее удалённое содержимое. Полный контракт — [Functional Spec §4](AI-Diary-Functional-Spec-v0.1.md) и [FQ-08/SQ-07](AI-Diary-Functional-Spec-v0.1.threads/04_FQ-08_discard-uploads/07_SQ-07_backup-retention/00_thread.md).  
**Основание:** [PQ-013](04-open-questions.threads/50_PQ-013_data-exit/00_thread.md) (2026-11-08).

### DATA-011 — External canonical changes не должны приводить к silent overwrite
**Статус:** ПОДТВЕРЖДЕНО ДЛЯ MVP  
**Этап:** первая пользовательская версия  
Прямое внешнее редактирование Drive/files не является основным штатным write path, но при update существующей entry backend должен дешёво проверить storage metadata/version token. Валидное содержательное external change фиксируется как новая immutable revision с provenance; pending update после этого проходит rebase/merge/conflict относительно нового current state. Если изменился только storage marker без content change, новая revision не нужна. Invalid/unparseable external state не перезаписывается молча и переводится в review/recovery path. Постоянный Drive watcher для первого MVP не обязателен.


### DATA-012 — Незавершённое редактирование хранится как operational working draft
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** первая пользовательская версия  
**Физическое место:** Google Drive пользователя (техническая подпапка), а не серверная БД — по принципу хранения PRIV-011 ([AQ-SEC-001](04-open-questions.threads/49_AQ-SEC-001_content-protection/00_thread.md)).  
Для entry допускается один server-side current working draft как временное operational state. Он не является canonical revision. Canonical и operational storage могут физически совпадать на MVP, но их роли и lifecycle должны оставаться различимыми.

### DATA-013 — Нужны local recovery snapshots
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** первая пользовательская версия ([PQ-012](04-open-questions.threads/47_PQ-012_mvp-stage-scope/00_thread.md), [таблица этапов](03-product-baseline.md#221-канонические-этапы-продукта))  
Клиент хранит bounded local recovery snapshots для защиты от случайных пользовательских действий и кратких сбоев. MVP-default: до 5 snapshots, не более 30 секунд между recovery points, retention 24 часа после successful revision. Эти значения являются configurable policy constants. Local snapshots не входят в обычную revision history.

### DATA-014 — Один active mutation owner на entry
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** первая пользовательская версия ([PQ-012](04-open-questions.threads/47_PQ-012_mvp-stage-scope/00_thread.md), [таблица этапов](03-product-baseline.md#221-канонические-этапы-продукта))  
Для ручного редактирования и AI mutation используется lease-based модель: у entry в каждый момент один active mutation owner. Manual editing может перехватить lease у другой session или AI job; активная AI mutation не вытесняет пользователя.

### DATA-015 — AI mutation должна быть безопасна относительно новых revisions
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E4  
AI result привязан к base revision. Если entry изменилась, сначала выполняется deterministic compatibility check; AI revalidation используется только когда совместимость неочевидна. Текстовые mutation workflows по умолчанию не auto-merge при содержательных изменениях.

### DATA-016 — Working draft синхронизируется debounce + guaranteed flush
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** первая пользовательская версия  
Локальное working state синхронизируется на backend комбинированно: debounce после паузы во вводе плюс гарантированный flush при наличии unsynced changes. Обязательный flush выполняется перед Save и передачей lease. Auto-revision по таймеру нет (REV-008, PQ-004/FQ-01). Конкретные интервалы настраиваемы.

### DATA-018 — Commit требует актуального per-entry lease и base revision
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** первая пользовательская версия ([PQ-012](04-open-questions.threads/47_PQ-012_mvp-stage-scope/00_thread.md), [таблица этапов](03-product-baseline.md#221-канонические-этапы-продукта))  
Editing/mutation lease scoped на конкретную Entry: разные Entries могут редактироваться параллельно независимыми sessions. Потерявшая lease session не имеет права committed write, пока заново не получит lease и не синхронизируется со свежим server draft. Перед committed mutation backend проверяет и актуальное lease ownership, и `baseRevisionId`/эквивалентный domain version. Несовпадение base/current revision не приводит к overwrite; используется compatibility/rebase/merge/conflict path.

### DATA-019 — Canonical write использует storage-level conditional version check
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** первая пользовательская версия  
Storage adapter при физической canonical записи использует storage-native conditional token (`ETag`, generation/version token или эквивалент), если backend это поддерживает. Если token изменился между read/check и write, запись не перетирает новое состояние: backend перечитывает canonical state и запускает reconciliation/external-change flow. Точный provider-specific token является architecture/adapter detail.


---

# G2. Версионирование и синхронизация данных

Этот блок выделен отдельно намеренно: раньше эти требования были размазаны между revisions, storage, reliability и integration workflows, из-за чего легко было решить, что системного требования к versioning/sync нет.

### VER-001 — Версионность данных является first-class свойством системы
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** все этапы (сквозной принцип)  
Значимые изменения пользовательского и AI-производного содержимого не должны сводиться к destructive overwrite. Система должна сохранять достаточную историю, чтобы понять, что изменилось, кем/чем и в какой последовательности.

### VER-002 — Версии контента, формата и AI-конфигурации — разные виды versioning
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** все этапы (сквозной принцип)  
Не следует смешивать в один механизм:
- revisions пользовательских entries;
- версии file/schema format;
- версии prompts/workflows;
- version/model metadata конкретного AI run;
- версии integration/config при необходимости.

Для каждого вида должна быть явная идентичность и понятная семантика.

### VER-003 — Предыдущие значимые версии entry должны оставаться инспектируемыми и восстанавливаемыми
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E2  
Пользовательская правка, AI cleanup, merge/import и другие значимые изменения должны оставлять историю. Конкретный UI restore/diff может появиться не сразу, но данные для восстановления предыдущего состояния должны сохраняться.

### VER-004 — Формат canonical data должен быть версионирован и мигрируем
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E0  
Schema/file format должен иметь явную версию. Миграции не должны уничтожать оригинальные данные и должны позволять проверить/восстановить состояние при ошибке.

### VER-005 — Prompt/workflow version входит в provenance AI-результата
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E4  
Для существенного AI output должно быть возможно определить, какой workflow и какая версия prompt/config использовались.

### SYNC-001 — Один логический дневник должен синхронизироваться между клиентами
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E0  
Web, будущий Android/iOS и другие клиенты должны видеть одну логическую историю пользователя через общий backend/domain слой, а не поддерживать независимые несовместимые копии данных.

### SYNC-002 — Синхронизация не должна приводить к тихой потере конкурирующих изменений
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** первая пользовательская версия  
Если два клиента, пользователь и AI, либо backend и ручная правка storage изменили одну сущность параллельно, система должна обнаружить конфликт или создать совместимую revision history. Простое silent last-write-wins не является приемлемым default для значимых diary data.

### SYNC-003 — Для синхронизации нужны стабильная identity и версия состояния
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** первая пользовательская версия  
Сущности, участвующие в sync, должны иметь stable IDs и version/revision token либо эквивалент, позволяющий понять, какое состояние было прочитано и что изменилось после него.

### SYNC-004 — Retry должен быть безопасным
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E0  
Повтор после network/API failure не должен создавать дубликаты или повторно применять одну и ту же операцию. Sync/capture/background operations должны быть идемпотентными или duplicate-resistant.

### SYNC-005 — Canonical data, operational indexes и external projections синхронизируются по разным правилам
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** все этапы (сквозной принцип)  
Нужно различать:
- синхронизацию собственно diary data;
- rebuildable index/cache/DB projection;
- Google Calendar timeline projection;
- Calendar/Telegram capture state;
- backup/export.

Derived слой можно пересобрать; его рассинхронизация не должна менять каноническую историю.

### SYNC-006 — Изменения canonical storage должны обнаруживаться и согласовываться
**Статус:** ПОДТВЕРЖДЕНО — решено в [AQ-DATA-004](04-open-questions.threads/19_AQ-DATA-004_change-detection/00_thread.md); детали — DATA-011  
**Этап:** первая пользовательская версия  
Если Google Drive/file storage остаётся canonical или допускает ручные изменения, backend должен иметь механизм change detection/reconciliation. Конкретная технология (Drive Changes API, ETag, polling и т. п.) — архитектурный вопрос.

### SYNC-007 — Полный offline-first sync для новой web/backend версии пока не подтверждён
**Статус:** ПОДТВЕРЖДЕНО — решено в [PQ-002](04-open-questions.threads/03_PQ-002_offline-first/00_thread.md): MVP online-first, full offline sync отложен  
**Этап:** Later  
Обязательны защита от потери capture при плохой сети, safe retry и устойчивость к временной недоступности. Нужна ли полноценная offline editing + later merge model для всего web-клиента — отдельное решение.

### DATA-020 — Manual canonical file edits не являются обязательной MVP feature
**Статус:** ПОДТВЕРЖДЕНО / ОТЛОЖЕНО  
**Этап:** Later  
Canonical files должны оставаться readable/portable. Если валидное внешнее изменение content fields обнаружено, оно может быть импортировано как external manual edit и оформлено новой Entry revision. Изменения identity/system invariants или storage layout не должны silently приниматься и идут в validation/recovery. Отдельный UX/workflow для ручного редактирования canonical files не обязателен для MVP.



### DATA-021 — Core diary mutations проходят через backend/domain API
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** все этапы (сквозной принцип)  
Обычные clients и internal processes не пишут canonical diary data напрямую в provider-specific storage. Backend/domain layer является coordinator/mutation authority и применяет domain rules, leases, revisions, optimistic concurrency и reconciliation. Canonical durable state при этом остаётся в user-owned portable files; derived DB/index/cache не становятся authority.


# H. Web client

### WEB-001 — Нужен полноценный web-интерфейс
**Статус:** ПОДТВЕРЖДЕНО.  
**Этап:** E0  

### WEB-002 — Web должен адаптироваться под desktop и phone
**Статус:** ПОДТВЕРЖДЕНО.  
**Этап:** E0  

### WEB-003 — Пошаговый scope web
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E0 → первая пользовательская версия → E1 → E2 → E3 → E4 ([PQ-012](04-open-questions.threads/47_PQ-012_mvp-stage-scope/00_thread.md), [таблица этапов](03-product-baseline.md#221-канонические-этапы-продукта))  
Web поставляется этапами по [канонической таблице этапов](03-product-baseline.md#221-канонические-этапы-продукта): E0 — чтение существующих entries без DB/index; первая пользовательская версия — лёгкая правка заголовка и текста существующей записи; E1 — поиск, фильтры и Обзор; E2 — полный редактор, создание записи, history, архив/корзина, материалы; E3 — управление тегами; E4 — AI.

### WEB-004 — Нужны search/filter/navigation
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E1  
Минимум первого slice: текст, date/date range и tags. Status/source и другие filters можно добавить позже.

**[Д, 08.11.2026] Calendar date-range selection UX.** Обычный клик/тап по дню открывает Entry Browser с фильтром на один день; на mobile лонгтап задаёт начало периода, тап по второму дню — конец, диапазон подсвечивается, действия `Показать записи` / `Отмена`. Даты автоматически упорядочиваются при обратном выборе. На desktop `Shift + клик` выделяет период. Кнопка `Период` с явным выбором From/To остаётся на обеих платформах, в том числе для доступности. Drag/swipe-выделение на mobile не требуется. Контракт Browser/lifecycle/timezone/period-overlap не изменяется. Подробнее: [Screens Spec C06](AI-Diary-Screens-Spec-v0.1.md).

### WEB-005 — Web не должен быть единственным местом бизнес-логики
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** все этапы (сквозной принцип)  
Бизнес-логика должна быть доступна через backend/API, чтобы её могли использовать и будущие native clients.

### WEB-006 — Google Sites / Apps Script как основной UI
**Статус:** УСТАРЕЛО  
**Этап:** —  
Это был ранний shortcut для прототипа.

### WEB-007 — Frontend framework
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E0  
React + TypeScript + Vite, одностраничное приложение (SPA) к REST/OpenAPI API; TypeScript-клиент генерируется из OpenAPI; серверный рендеринг не используется. Web-клиент — обычный проект в репозитории; ChatGPT Sites — максимум одноразовый UX-прототип на вымышленных данных.  
**Основание:** [AQ-WEB-001](04-open-questions.threads/59_AQ-WEB-001_frontend-stack/00_thread.md), [AQ-WEB-006](04-open-questions.threads/60_AQ-WEB-006_sites-role/00_thread.md) (2026-11-08).

### WEB-008 — Frontend hosting
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E0  
Статическая сборка SPA отдаётся с Firebase Hosting; запросы `/api/*` перенаправляются rewrites на backend в Cloud Run, frontend и API на одном домене. Preview-каналы Firebase открыты по ссылке, поэтому в них только синтетические данные.  
**Основание:** решение Product Owner 2026-12-05, [delivery-planning-2026-11-16.md §8](../delivery-planning-2026-11-16.md#8-решения-product-owner-2026-12-05). Ранее (AQ-WEB-001, 2026-11-08): «тот же Cloud Run или статический хостинг Google, выбирается при реализации».

### WEB-009 — На телефоне допустим упрощённый layout
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E0  
Но базовый сценарий не должен ломаться. Паритет по этапам: на телефоне работает всё из E0–E2 — чтение, лёгкая правка, поиск и Обзор, полный редактор с созданием записи и прикреплением фото, история и Restore — и AI review по UI-Q06. Desktop-first: подробное сравнение версий бок о бок (на телефоне — упрощённое), workflow editor, массовые операции, debug/admin.  
**Основание:** [AQ-WEB-002](04-open-questions.threads/61_AQ-WEB-002_mobile-scope/00_thread.md) (2026-11-08).

### WEB-010 — EntryScreen отделён от переиспользуемого EntryPanel
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E0  
`EntryScreen` содержит navigation/actions, reusable EntryPanel, текущие Proposals и History/Revisions. Sources/Lineage и полная AI activity не занимают отдельные постоянные блоки основного экрана; историческая трассировка открывается через details конкретных revisions.

### WEB-011 — EntryPanel имеет общую структуру для view/edit/merge
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E0  
Минимальные области: Title; Event date + optional start/end; Text; Assets; Tags; вторичная read-only system metadata created/updated. Created/updated видны всегда, но визуально вторично: внизу secondary column на широкой panel и внизу panel на узкой; они не являются versioned content для revision diff. Title и Text редактируются в edit/result mode; date/start/end получают date/time controls; Tags и Assets получают add/remove actions. Add поддерживает выбор существующей сущности или создание новой (Asset Library/new asset; tag catalog/new tag). Base/Proposal в merge read-only, Result editable.

### WEB-012 — EntryPanel адаптируется по собственной ширине
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E0  
При достаточной ширине Text занимает основную content column, а Assets, Tags и secondary created/updated metadata показываются справа. При узкой panel эти секции переходят под Text. Правило зависит от ширины самой EntryPanel, а не только viewport, чтобы тот же component автоматически работал в обычном Entry detail и в узких `Base | Result | Proposal` колонках. Точные breakpoint/column ratios — UI implementation detail.

### WEB-013 — Provenance/Lineage открываются из revision details
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E2  
Sources/provenance/lineage считаются свойствами/trace metadata конкретной committed revision и показываются через History/Revisions: компактный indicator/details affordance, краткий tooltip/popover/hover view и optional `Подробнее`. Отдельный постоянный Sources/Lineage block на EntryScreen не нужен. Полную историческую AI activity также не нужно дублировать на основном экране; actionable AI state там представлен Proposals.

### WEB-014 — EntryScreen даёт запуск AI workflow/custom prompt
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E4  
На уровне EntryScreen пользователь может вручную запустить доступный workflow для текущей Entry либо разовый `Custom prompt / Ask AI`. Это screen-level action, а не часть reusable EntryPanel; UI использует заметную кнопку/menu `AI ▾` рядом с обычными действиями Entry (например Edit).

### WEB-015 — Dirty manual draft использует Save & Run перед Entry workflow
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E4  
Полноценные Entry workflows запускаются от committed revision. Если в manual editor есть unsaved changes, UI предлагает `Save & Run`: сначала working draft фиксируется как manual revision, затем эта revision становится base/input для AI run. AI workflow не работает скрытно по эфемерному draft.
### WEB-016 — Revision gallery открывает Previous vs Selected comparison
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E2  
На EntryScreen History/Revisions показывается как компактная scrollable gallery/timeline карточек/snippets revisions. Карточка должна позволять быстро понять тип/время и характер изменения. Выбор revision открывает read-only comparison: слева предыдущая revision, справа выбранная. Оба состояния переиспользуют EntryPanel/diff components; provenance/metadata изменения показывается отдельно. Это не proposal merge: в History обе стороны read-only.

### WEB-017 — Revision diff field-aware и не сравнивает provenance
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E2  
В Previous-vs-Selected comparison provenance/lineage/source/AI run/workflow/restoredFrom и другая trace metadata показываются отдельным details block и не участвуют в content diff. Для Tags и Assets added/removed состояния маркируются `+ / −`; порядок Assets незначим и reorder не считается изменением. Для Text желательно подсвечивать изменённые фрагменты; точный diff algorithm и visual style выбираются при реализации по читаемости.

### WEB-018 — Отдельный постоянный AI-note block не нужен
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E4  
EntryScreen не содержит отдельный постоянный `AI note / annotation` block. Actionable AI mutation представлена Proposal, применённое изменение — committed Revision, историческая причина и trace — provenance/AI run details, а non-mutating AI analysis может оставаться workflow result без отдельной постоянной секции EntryScreen.


---

### AI-PROVIDER-ADAPTER — Общий интерфейс LLM providers
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E4  
Kotlin/Ktor backend предоставляет минимальный provider-neutral adapter для text/structured outputs с нормализацией результата, usage/error metadata. Capabilities явно определяются per model/provider; уникальные функции доступны через optional extensions без чрезмерного унифицирования. API credentials остаются server-side; workflow layer не зависит от HTTP форматов OpenAI/Anthropic/Gemini. Можно начинать с одного provider adapter, сохраняя возможность добавления остальных. Выбор model/provider и запрет silent fallback определяются PQ-006. Решение: [AQ-AI-001](04-open-questions.threads/31_AQ-AI-001_provider-adapter/00_thread.md).

# I. Backend / API

### API-001 — Нужен отдельный backend API
**Статус:** ПОДТВЕРЖДЕНО.  
**Этап:** E0  

### API-002 — API должен быть client-agnostic
**Статус:** ПОДТВЕРЖДЕНО.  
**Этап:** E0  

### API-API-CONTRACT — REST + OpenAPI contract-first
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E0  
Основной client-agnostic API использует REST + JSON. Версионируемая OpenAPI-спецификация в repo является общим контрактом frontend/backend и развивается итерационно из согласованных user flows/use cases. Не нужно заранее проектировать все endpoints. Новые операции должны отражать уже принятые domain semantics revisions/base version, conflict handling, working drafts, durable asynchronous jobs, asset access и auth. Точные структуры конкретных endpoints разрабатываются при реализации сценариев. Решение: [AQ-API-003](04-open-questions.threads/27_AQ-API-003_api-style/00_thread.md).

### API-003 — Backend framework/language
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E0  
Основной backend — Kotlin/Ktor. Дополнительные Python workers/services допустимы позднее для отдельных AI/media/ML задач с обоснованной необходимостью; второй runtime не нужен для первого MVP. Любые canonical mutations проходят через общий domain/backend API. Решение: [AQ-API-001](04-open-questions.threads/26_AQ-API-001_backend-language-framework/00_thread.md).

### API-004 — Production runtime/hosting
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E0  
Для первого web/backend MVP выбирается Google Cloud Run ecosystem: Cloud Run Service для request-driven backend API и SSE, Cloud Run Jobs для run-to-completion background workloads, Cloud Scheduler для scheduled triggers. Выбор конкретного durable queue/task mechanism остаётся отдельным architecture decision.

### API-005 — Низкая стоимость и низкая операционная нагрузка
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E0  
Для личного проекта предпочтительны free/very-low-cost tiers, scale-to-zero там, где это уместно, и минимум постоянной DevOps-нагрузки. Редкие initial setup/admin действия допустимы вручную, если они понятны и документированы; routine deploy/update желательно воспроизводить из repo/scripts/CI без обязательного полного Infrastructure-as-Code на старте.

### API-006 — Нужны durable background jobs
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E0  
AI workflows, indexing, import, Calendar sync, migrations/backfills и другие долгие/ненадёжные операции не должны зависеть от lifetime пользовательского HTTP request или открытой browser session. Event-triggered, user-triggered и schedule-triggered workflows должны сходиться в durable job model; точные queue/retry/idempotency semantics определяются отдельно.

### API-006A — Queue-first mutations и вычисления
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** первая пользовательская версия (простая durable очередь без отдельного брокера) ([PQ-012](04-open-questions.threads/47_PQ-012_mvp-stage-scope/00_thread.md), [таблица этапов](03-product-baseline.md#221-канонические-этапы-продукта))  
Все изменения canonical diary state, включая Save, Apply/Restore, изменение тегов, выполняются через durable async command queue; фоновые вычисления, ingestion, AI workflows и indexing также исполняются асинхронно. Read/search queries не ставятся в очередь. Принятая команда и committed результат различаются: UI сообщает «Сохраняется» до подтверждения successful commit и отображает failures/conflicts явно. Autosave draft допускает coalescing/debounce вместо задачи на каждую клавишу. Конкретная queue provider, retry/idempotency и ordering semantics уточняются в AQ-OPS-002 и architecture design. Решение: [AQ-API-004](04-open-questions.threads/28_AQ-API-004_background-processing/00_thread.md).

### API-006B — Одно рабочее окружение для прототипа
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E0  
Для раннего прототипа используется одно deployed окружение без отдельного staging/test deployment. Локальный запуск допустим при разработке; потенциально разрушительные тесты выполняются на тестовых данных или при наличии backup. Дополнительные окружения создаются по конкретной необходимости. См. [AQ-API-005](04-open-questions.threads/29_AQ-API-005_environments/00_thread.md).

### API-007 — Monorepo с независимыми builds
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E0  
Один репозиторий содержит web, Kotlin/Ktor backend и docs; frontend/backend используют независимые builds/toolchains, а OpenAPI specification остаётся общим версионируемым контрактом. Не требуется сейчас общий Gradle root, обязательный Android build или единый release pipeline; CI/deploy components можно разделять по мере необходимости. Решение: [AQ-API-006](04-open-questions.threads/30_AQ-API-006_monorepo/00_thread.md).

### API-008 — Backend остаётся modular monolith с несколькими runtime roles
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E0  
Первый backend проектируется как одна codebase с общими domain/repository/workflow layers и отдельными runtime roles/entry points для API, worker/job execution и scheduled jobs. Бизнес-микросервисы вроде Entry/Tag/Calendar/AI services не вводятся без реальной нагрузки, security boundary или технологической причины.

### API-009 — Для открытого web UI достаточно SSE
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** первая пользовательская версия  
Для lightweight server-to-browser уведомлений о завершении/изменении background state используется SSE. WebSocket не нужен без отдельного bidirectional realtime use case. При закрытой странице push/Web Push не требуется; при следующем открытии клиент перечитывает актуальное authoritative state. Потеря SSE notification не должна означать потерю результата.

### API-010 — Основной backend stack — Kotlin/Ktor
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E0  
**Примечание:** до 2026-11-08 пункт ошибочно имел ID API-007 (дубль с Monorepo); по содержанию совпадает с API-003.  
Core backend AI Diary реализуется на Kotlin/Ktor и содержит domain/API logic, storage coordination, revisions, leases, concurrency/reconciliation и integrations. Python может добавляться позднее как специализированный worker/service/job для AI/ML/media/data задач, когда это оправдано конкретным use case; такие workers не обходят domain mutation rules и не становятся независимыми writers canonical diary state. Для MVP второй runtime не обязателен.

### API-011 — Контракт ошибок, повторов и миграций API
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E0  
Ошибки — RFC 9457 problem details с машинным `code`. Мутации — `POST` с `Idempotency-Key` (= operationId) → `202 Accepted` и ресурс операции; исход через SSE и `GET /operations/{id}`. `baseRevisionId` в изменениях; конфликт — `CONFLICT_BASE_CHANGED`, потеря lease — `LEASE_LOST`: если это видно при приёме команды — синхронный `409`, если при commit — завершение операции с тем же `code`. Повтор с тем же ключом и другим телом — `422 IDEMPOTENCY_KEY_REUSED`; `VALIDATION_FAILED` — `422`; закрытый список кодов — в OpenAPI. Клиент автоматически повторяет только `429/502/503/504` и сетевые ошибки, с backoff, jitter и тем же ключом. Индекс инвалидируется событием commit, полностью пересобирается при смене formatVersion и по команде. Во время миграции мутации получают `503 MAINTENANCE`, чтение работает.  
**Основание:** [FQ-09](AI-Diary-Functional-Spec-v0.1.threads/08_FQ-09_api-errors-index-migrations/00_thread.md) (2026-11-15).

---

# J. Authentication и Google integration

### AUTH-001 — Internal user identity независима от login provider
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E0  
AI Diary имеет собственный stable internal user/account ID. Google — первый login method для MVP, но Google account ID не должен быть единственным внутренним user identity. External login identities должны привязываться к internal user отдельно, чтобы позже можно было добавить другие способы входа без миграции основной user model.

### AUTH-002 — Login и доступ к Google API — разные вещи
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E0  
Нельзя путать app session/identity с Drive/Calendar OAuth scopes и refresh tokens.

### AUTH-003 — Минимально необходимые permissions/scopes
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E0  
Приложение должно просить только те Google permissions, которые реально нужны. Permissions выдаются incremental/per-feature: login отдельно, Drive consent при подключении хранилища дневника, Calendar consent только при включении Calendar features; предпочтительно без full-Drive access ([AQ-AUTH-002](04-open-questions.threads/14_AQ-AUTH-002_google-oauth/00_thread.md)).


### AUTH-006 — Backend получает доступ к Drive от имени пользователя
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E0  
Для user-owned Google Drive backend использует OAuth grant конкретного пользователя и действует от его имени. Service account + shared folder не является основным multi-user access pattern. Детали token storage, revocation, re-auth и scopes определяются отдельно.

### AUTH-004 — Конкретный auth service/framework не фиксируется заранее
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E0  
Backend (Kotlin/Ktor, AQ-API-001) и hosting (Cloud Run, AQ-API-002) уже выбраны; конкретный auth middleware (Firebase Auth, direct OIDC или другой) — implementation detail, выбирается при реализации P1. Продуктовый контракт важнее конкретного провайдера: internal user identity должна оставаться независимой от login method.

### AUTH-007 — Отключение Drive не теряет данные и команды
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E0  
При отключении Drive в настройках или отзыве доступа в аккаунте Google файлы в Drive, включая черновики, не трогаются. Команды в очереди получают статус «Нужен доступ к Drive» и выполняются после повторного подключения или отменяются пользователем, но не теряются молча. Derived индекс удаляется и перестраивается после повторного подключения. Внешний отзыв распознаётся по ошибке токена и показывается как «Доступ к Drive отозван — подключить снова».  
**Основание:** [PQ-013](04-open-questions.threads/50_PQ-013_data-exit/00_thread.md) (2026-11-08).

### AUTH-008 — Отключение Calendar останавливает интеграции, но не удаляет события
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** интеграционный  
При отключении Calendar импорт из Calendar Inbox и обновление Calendar Timeline останавливаются; уже созданные события в календаре остаются.  
**Основание:** [PQ-013](04-open-questions.threads/50_PQ-013_data-exit/00_thread.md) (2026-11-08).

### AUTH-009 — Удаление аккаунта AI Diary
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** не обсуждался — назначить по таблице этапов §22.1  
После явного подтверждения (например, ввода слова) сервер сразу удаляет всё своё: очередь, индекс, токены с отзывом grant в Google, учётную запись и настройки. Записи дневника в Drive этим действием никогда не удаляются. Опциональные галочки: «удалить также технические данные AI Diary из Drive» (только техническая подпапка, PRIV-011) и «удалить события Calendar Timeline».  
**Основание:** [PQ-013](04-open-questions.threads/50_PQ-013_data-exit/00_thread.md) (2026-11-08).

### AUTH-005 — Multi-user application с изолированными данными
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E0 — user-scoped изоляция всего operational/server-side state; Later — регистрация и онбординг других пользователей ([PQ-012](04-open-questions.threads/47_PQ-012_mvp-stage-scope/00_thread.md), [таблица этапов](03-product-baseline.md#221-канонические-этапы-продукта))  
AI Diary с самого начала проектируется как multi-user application: один backend/application может обслуживать нескольких авторизованных пользователей, у каждого свой логический дневник и изолированные данные.

Authenticated user context обязателен для shared operational/server-side state. Drafts, leases, jobs, proposals, indexes/cache, OAuth tokens, settings и AI run records должны быть user-scoped.

Explicit ownerId не обязан дублироваться внутри каждого canonical diary file, если ownership уже задаётся user-owned storage boundary. Sharing и сложные ACL между пользователями остаются отдельной future feature.

---

# K. AI / LLM subsystem

### AI-001 — AI является enhancement, а не blocker
**Статус:** ПОДТВЕРЖДЕНО.  
**Этап:** все этапы (сквозной принцип)  

### AI-002 — Нужна provider-independent abstraction
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E4  
Система должна уметь работать как минимум с OpenAI, Gemini и Anthropic/Claude без переписывания продукта под конкретный vendor API.

### AI-003 — Workflow и provider — разные уровни
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E4  
Workflow определяет задачу/контекст/валидацию; provider выполняет model call.

### AI-004 — Model/provider должен быть заменяемым
**Статус:** ПОДТВЕРЖДЕНО.  
**Этап:** E4  

### AI-005 — Prompt/version должны быть трассируемыми
**Статус:** ПОДТВЕРЖДЕНО.  
**Этап:** E4  

### AI-006 — Prompts не должны быть полностью hardcoded в UI
**Статус:** ПОДТВЕРЖДЕНО.  
**Этап:** E4  

### AI-007 — Нужен слой стабильных system/base contracts
**Статус:** РАБОЧЕЕ_НАПРАВЛЕНИЕ  
**Этап:** E4  
Например output schema, safety/behavioral rules, workflow contract.

### AI-008 — Пользователь должен иметь возможность задавать свои instructions/overrides
**Статус:** РАБОЧЕЕ_НАПРАВЛЕНИЕ.  
**Этап:** E4  

### AI-009 — Custom user workflows
**Статус:** РАБОЧЕЕ_НАПРАВЛЕНИЕ  
**Этап:** E4  
Например «проанализировать прогресс верховой езды за месяц».

### AI-010 — AI run должен сохранять достаточную трассировку и быть доступен для drill-down
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E4  
Run record — `runs/<runId>/run.json` в Drive, источник истины; в БД — пересобираемый индекс; хранение бессрочное; `run.json` создаётся со статусом «pending» до платного вызова; ошибка — код без текста провайдера ([AQ-AI-003](04-open-questions.threads/62_AQ-AI-003_run-records/00_thread.md), 2026-11-15).  
Пользователь должен из Entry/AI activity открыть детали конкретного run/result: workflow/prompt versions, provider/model, input/base revision, output/AIResult, proposals, validation, timestamps, auto/user outcome и resulting committed revisions; позже usage/cost.

### AI-011 — AI output не должен автоматически становиться истиной
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E4  
Для рискованных/семантически значимых трансформаций нужны proposal/review/accept semantics.

### AI-012 — Сравнение разных моделей на одном workflow
**Статус:** РАБОЧЕЕ_НАПРАВЛЕНИЕ  
**Этап:** Later  
Технически желательно, UI может появиться позже.


### AI-017 — Model preference имеет иерархию
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E4  
Выбор LLM model разрешается по иерархии: explicit task/run override → workflow preference → global user preference → system default. Global user preference является основным пользовательским сценарием; более локальные уровни используются как override.

### AI-018 — Provider отдельно не выбирается
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E4  
Пользователь выбирает конкретную LLM model; provider определяется выбранной моделью. Отдельная provider-настройка не требуется как самостоятельный пользовательский выбор.

### AI-019 — Silent fallback на другую model/provider не допускается
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E4  
Если preferred model недоступна, система не должна молча переключаться на другую модель/provider. Для такого fallback требуется явное согласие пользователя. Конкретный UX, retry и обработка deprecated models относятся к implementation policy.

### AI-013 — User AI context / memory
**Статус:** РАБОЧЕЕ_НАПРАВЛЕНИЕ  
**Этап:** Later  
Старые модели уже различали explicit preferences и learned context. Точная реализация позже.

### AI-014 — Provider не должен знать структуру Google Drive
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E4  
Context building и storage access выполняются внутри приложения/backend; provider получает подготовленный контекст, а не knowledge of diary storage internals.

### AI-015 — Pending AI proposals должны быть first-class state
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E4  
Для AI-изменений существующей entry результат до принятия пользователя является proposal, а не committed revision.

Proposal должен:

- переживать reload/session;
- иметь target/scope/base revision или эквивалентное base state;
- поддерживать Accept/Reject и supersede;
- становиться stale/conflicted при несовместимом изменении base state;
- не попадать в обычную revision history до Accept/Apply;
- иметь собственный lifecycle и различать application mode (`USER` / `AUTO`) без переноса этого lifecycle на committed revision.

Несколько proposals могут существовать параллельно; новый state может сделать ранее созданные proposals stale/conflicted.

### AI-016 — Auto-apply policy определяется per workflow/type of change
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E4  
Первая normalized entry может создаваться автоматически при сохранённом raw и явной uncertainty. Existing tags могут auto-apply при высокой уверенности; новые tags по умолчанию предлагаются. Точные confidence thresholds и policy для будущих metadata не являются blocking requirement для MVP.

### AI-020 — Proposal granularity определяется workflow
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E4  
Один AIResult может дать один или несколько proposals. Один proposal может быть простым или комплексным и затрагивать text, date, tags и другие поля одновременно. Core product model не заставляет разбивать каждое атомарное изменение в отдельный proposal.

### AI-021 — Proposal review имеет быстрый и подробный путь
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E4  
Бесконфликтный proposal на Entry card можно Apply/Reject или открыть подробно. Stale/conflicted proposal не имеет быстрого Apply. Detailed review использует `Base | Result | Proposal`: Base/Proposal read-only, Result editable; независимые изменения auto-merge, конфликты подсвечиваются локально, пользователь выбирает Current/Proposal/manual edit. Подтверждение Result создаёт одну committed revision; до этого merge result не входит в History.

### AI-022 — Inline AI editor assistance
**Статус:** ОТЛОЖЕНО ЗА ПРЕДЕЛЫ ПЕРВОЙ ВЕРСИИ.  
**Этап:** Later  
AI-помощь непосредственно в редакторе над выделением или рабочим черновиком отложена за пределы первой версии. Отдельные AI-запуски и проверка предложений сохраняются по действующим правилам.

### AI-023 — Workflow definitions являются user-owned versioned data
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E4  
User workflow/routine definitions хранятся рядом с diary data как canonical user-owned data. Backend предоставляет workflow engine/runtime и durable execution, но пользовательские definitions не должны существовать только в deployment/repo config. Решение: [AQ-AI-002](04-open-questions.threads/32_AQ-AI-002_workflow-definition/00_thread.md).

### AI-024 — Workflow versioning разделяет Draft и immutable published versions
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E4  
User workflow редактируется как Draft definition; новая immutable version создаётся только при явном Publish/Save version. Published history сохраняется, Restore создаёт новую version. Draft можно выполнить как Test run со snapshot и затем опубликовать именно протестированный snapshot; более новый current Draft при этом не теряется и rebases на новую published version. User workflow удаляется только soft-delete; permanent delete пока отсутствует.

System workflows имеют read-only immutable history, новые Runs автоматически используют latest, а UI может показывать changelog/diff. Любую historical system version можно Duplicate в самостоятельный user-owned workflow.

### AI-025 — Ad hoc Custom prompt не обязан становиться routine
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E4  
Одноразовый Custom prompt сохраняется как ephemeral execution snapshot внутри Run. Save as routine явно создаёт user-owned workflow из полного фактического execution setup, а не только текста prompt.

### AI-026 — Executable code отделён от workflow definition
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E4 ([PQ-012](04-open-questions.threads/47_PQ-012_mvp-stage-scope/00_thread.md), [таблица этапов](03-product-baseline.md#221-канонические-этапы-продукта))  
Reusable executors/scripts/tools являются отдельными versioned исполняемыми модулями. Workflow может ссылаться на совместимый executor contract, хранить default executor и при запуске заменять его на другой совместимый trusted вариант без новой workflow version. Trust выдаётся явно конкретной code version/hash один раз; изменение кода требует нового trust. Script может быть написан пользователем или предложен/создан AI, но AI не может молча активировать или доверить новую code version.

### AI-027 — Permissions оформляются через reusable capability profiles
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E4 ([PQ-012](04-open-questions.threads/47_PQ-012_mvp-stage-scope/00_thread.md), [таблица этапов](03-product-baseline.md#221-канонические-этапы-продукта))  
Доступ строится по least privilege. Workflow объявляет required/optional capability contract, а reusable capability profiles являются отдельными user-owned versioned сущностями и могут использоваться разными workflows. Workflow может иметь default profile; Run фиксирует фактически выбранную profile version и выданные permissions. Более широкий profile не даёт workflow неограниченного доступа вне объявленного contract.

### AI-028 — Run фиксирует фактические bindings и overrides
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E4  
Обычный Run не копирует полный immutable workflow definition: он ссылается на точные workflow/executor/capability-profile versions/hashes и сохраняет фактические model/runtime/launch overrides. Полный snapshot нужен для ephemeral/ad hoc runs и Test runs Draft definitions. Workflow defaults и launch-time overrides — разные уровни.

### AI-029 — MVP workflow — linear pipeline + simple conditions
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E4  
В MVP workflow представляет linear pipeline с простыми if/condition ветвлениями. Полноценные loops/iteration constructs не требуются до появления конкретного сценария. У шага есть error policy stop | skip | continue-with-warning; default — stop.

### AI-030 — Output contracts versioned, code validators reusable
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E4  
Проверка всегда выполняется на нашей стороне: структурная и поэлементная; невалидные элементы отбрасываются поштучно; одна автоматическая попытка исправления с учётом в бюджете (при исчерпанном бюджете — ожидание по OPS-004), затем видимая ошибка ([AQ-AI-007](04-open-questions.threads/63_AQ-AI-007_structured-outputs/00_thread.md), 2026-11-15).  
Output schema и declarative validation rules являются частью versioned workflow definition. Простые structural checks задаются декларативно; сложные validators с executable code реализуются отдельными trusted/versioned executors/tools. Архитектурная база: [07-ai-workflow-architecture.md](07-ai-workflow-architecture.md). Конкретный workflow editor UX вынесен в [AQ-AI-008](04-open-questions.threads/39_AQ-AI-008_workflow-editor-ux/00_thread.md).

### AI-031 — Workflow editor UX: vertical pipeline, Draft autosave and Publish confirmation
**Статус:** ПОДТВЕРЖДЕНО (AQ-AI-008, 08.11.2026)  
**Этап:** E4 ([PQ-012](04-open-questions.threads/47_PQ-012_mvp-stage-scope/00_thread.md), [таблица этапов](03-product-baseline.md#221-канонические-этапы-продукта))  
User workflow редактируется через вертикальный pipeline раскрываемых step cards с simple nested conditions, а не graph/node canvas. Новая routine открывается со scaffold из Workflow settings, Input/Trigger (eligibility и scope default), Processing pipeline, Output/Side effects и Application policy. Первый прототип имеет четыре типа step: AI, Executor/Tool, Condition, Validator; общие поля Type/Inputs/Config/Outputs/Error policy, auto-mapping при однозначности с ручным remap.

Workflow defaults: name, description, model, executor, capability profile. AI prompt редактируется inline с возможностью открыть полный editor с variables/output schema; modules/version/trust/capability requirements видны в карточке, подробный код/trust — отдельно. Untrusted module не блокирует Draft/Publish, но блокирует Run/Test до explicit trust конкретной версии. Simple declarative validators редактируются inline, code validators используют trusted executor.

Workflow Draft autosaves с возможностью закрыть editor и вернуться без Publish. Header содержит Draft/published-version status, Test run, Publish, History. Test run сохраняет snapshot, открывает Run Detail и позволяет Publish tested version. Validation feedback виден как summary и локально; Publish блокирует structural errors, а runtime readiness issues допускает опубликование с warning/not-ready. Отдельный read-only Preview не нужен: Publish показывает confirmation с version, steps, defaults и warnings. History хранит immutable published versions с Compare/Restore (system history — read-only и Duplicate). На mobile сохраняется вертикальный pipeline с full-width cards, sheets/full-screen secondary editors. Канонические детали: [AQ-AI-008 thread](04-open-questions.threads/39_AQ-AI-008_workflow-editor-ux/00_thread.md), [Screens Spec §15.6.1](AI-Diary-Screens-Spec-v0.1.md).

### AI-032 — Трекеры: живые и заданные пользователем
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E4  
Статистика динамики строится на сущности Tracker. AI предлагает трекеры по повторяющимся темам; пользователь может задать трекер сам, в том числе как цель на старте. Жизненный цикл: предложен → активен → на паузе / в архиве; история архивного трекера сохраняется. Если по трекеру перестают поступать данные, система спрашивает, продолжать ли его отслеживать. Большинство трекеров — журналы событий; числовая шкала, счётчик и свободный прогресс — дополнительные типы. Цели хранятся с периодом действия, и каждый период сравнивается с действовавшей тогда целью. Новый трекер можно заполнить задним числом по старым записям с пометкой «выведено AI». В первой версии доступны все четыре типа. AI предлагает новый трекер в недельном дайджесте после ~3 упоминаний темы за 2–3 недели, не больше 1–2 предложений в неделю. Вопрос «продолжать ли» задаётся после 3 периодов трекера без данных (число настраивается). Описание трекера версионируется; новые правила по умолчанию действуют только на новые записи, пересчёт истории — явная команда с оценкой стоимости.  
**Основание:** [PQ-015](04-open-questions.threads/53_PQ-015_trackers-questions/00_thread.md), [AQ-AI-010](04-open-questions.threads/57_AQ-AI-010_tracker-model-questions/00_thread.md) (2026-11-08).

### AI-033 — Вопросы по трекерам: сначала асинхронно
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E4  
На первом шаге вопрос по трекеру приходит уведомлением сразу при пробеле в его данных; пользователь отвечает голосовой заметкой, AI раскладывает ответ по трекерам. Вопросы не спрашивают о том, что уже есть в записях за период, и опциональны для трекера. Лимиты двух уровней: настройки пользователя (общий предел, время доставки) и трекера (период, срок актуальности вопроса); просроченный вопрос не задаётся. Явное «нет» закрывает вопрос за период, молчание — нет. Ответ — CaptureItem со ссылкой на заданные вопросы и интерпретируется с ними в контексте. Живой голосовой диалог — позже, поверх того же механизма. Навык для внешнего ассистента — AQ-AI-009.  
**Основание:** [PQ-015](04-open-questions.threads/53_PQ-015_trackers-questions/00_thread.md), [AQ-AI-010](04-open-questions.threads/57_AQ-AI-010_tracker-model-questions/00_thread.md) (2026-11-08).

### AI-034 — Дайджест — синтетическая запись через proposal
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** минимальный дайджест — параллельно E0 и первой версии ([PQ-019](04-open-questions.threads/57_PQ-019_digest-first-stage/00_thread.md)); полный, с трекерами — E4  
Регулярно (по умолчанию раз в неделю) AI создаёт proposal «Дайджест за период»: текстовое описание, отобранные медиа, динамика трекеров. Пользователь получает письмо со ссылкой на review в веб-клиенте. Accept (можно после правки) создаёт синтетическую Entry типа `digest` с event time = период, ссылками на исходные записи и медиа и provenance; Reject ничего не создаёт. Дальше это обычная Entry с revisions, архивом и корзиной; дайджесты проецируются в Calendar Timeline. Детали — AQ-AI-011.  
Пустая неделя (нет пользовательских записей): дайджест не создаётся, вместо него — короткое письмо из шаблона с предложением что-нибудь записать, без вызова AI ([AQ-AI-011/SQ-01](04-open-questions.threads/64_AQ-AI-011_digest-details/01_SQ-01_empty-week/00_thread.md)). Непринятый дайджест получает напоминания (число настраивается, по умолчанию 2) и по истечении настраиваемого срока устаревает: Entry не создаётся, proposal остаётся в истории и его можно принять позже ([AQ-AI-011/SQ-02](04-open-questions.threads/64_AQ-AI-011_digest-details/02_SQ-02_unaccepted-digest/00_thread.md)).  
**Основание:** [PQ-016](04-open-questions.threads/54_PQ-016_digest-album-proposal/00_thread.md) (2026-11-08), [AQ-AI-011](04-open-questions.threads/64_AQ-AI-011_digest-details/00_thread.md) (2026-11-15).

### AI-035 — Синтетические записи не искажают статистику; эпизод — по событию
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E4  
Счётчики Обзора, облако тегов и трекеры по умолчанию считают только пользовательские записи. Предложение эпизода/альбома приходит по событию, а не по расписанию: AI замечает эпизод (поездка, праздник, всплеск фото или записей, веха трекера) длиной от дня до нескольких месяцев; предложение появляется в ближайшем дайджесте или отдельным письмом, если эпизод крупный; пользователь принимает, правит границы или отклоняет. Эпизод пока derived-объект (FQ-ZOOMALBOOM-001).  
**Основание:** [PQ-016](04-open-questions.threads/54_PQ-016_digest-album-proposal/00_thread.md) (2026-11-08).


### AI-036 — Извлечение событий трекеров и сверка ревизий
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E4  
Разбор записей по трекерам — общая AI-рутина: один вызов на ревизию со всеми активными трекерами и структурированным результатом по каждому, с пределом числа трекеров в одном контексте. Синтетические записи не разбираются. Уверенные события записываются сразу с пометкой AI и правятся пользователем; неуверенные идут в proposal. Новая ревизия сверяется с уже извлечёнными событиями: совпадение хеша нормализованного текста — без вызова AI, только обновление ссылки на ревизию; небольшое изменение — модель получает текущие события и diff и возвращает только правки, неизменённые события сохраняют ID; заметное изменение — полный разбор и сверка по смыслу. События, поправленные или подтверждённые пользователем, AI молча не меняет — противоречие уходит в proposal. Разбор запускается после паузы в редактировании. Журнал событий — canonical-данные с provenance (ревизия-источник, версия правил, AI/пользователь). Файловый формат — при review file-format v1.  
**Основание:** [AQ-AI-010](04-open-questions.threads/57_AQ-AI-010_tracker-model-questions/00_thread.md) (2026-11-08).

### AI-037 — Первый продуктовый AI: два системных workflow в backend
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** минимальный дайджест — параллельно E0 и первой версии  
Продуктовый AI выполняется только в Kotlin backend: минимальный provider adapter (AQ-AI-001) и два системных workflow в коде, без workflow editor: извлечение структурированных данных из записи с валидацией (AQ-AI-007) и синтез текста дайджеста по готовым числам. Статистика считается кодом по извлечённым данным, а не моделью в тексте. В E4 извлечение расширяется до разбора по трекерам и сверки ревизий (AI-036). Действуют согласие на провайдера, AI-бюджет до первого платного вызова, run records в Drive, отсутствие текста в логах. AI-вызовы в Abacus-скриптах не добавляются.  
**Основание:** [AQ-AI-012](04-open-questions.threads/58_AQ-AI-012_ai-runtime-first-stage/00_thread.md), [PQ-019](04-open-questions.threads/57_PQ-019_digest-first-stage/00_thread.md) (2026-11-08).

### AI-038 — Прототип ценности дайджеста через внешнего ассистента
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** сейчас, до продуктового дайджеста  
Задача по расписанию в ассистенте пользователя раз в неделю читает записи в Drive и присылает дайджест письмом. В canonical-хранилище ничего не пишет. Это эксперимент для проверки ценности и формы дайджеста, а не часть продукта; выводы по нему оформляются отдельными решениями.  
**Основание:** [AQ-AI-012](04-open-questions.threads/58_AQ-AI-012_ai-runtime-first-stage/00_thread.md) (2026-11-08).

---

# L. Calendar / integrations

### INT-001 — Calendar inbox — adapter, не ядро
**Статус:** ПОДТВЕРЖДЕНО.  
**Этап:** интеграционный, параллельно P2 ([PQ-012](04-open-questions.threads/47_PQ-012_mvp-stage-scope/00_thread.md), [таблица этапов](03-product-baseline.md#221-канонические-этапы-продукта))  
Приоритет реализации: после общей CaptureItem/Inbox-to-Entry pipeline подключить Calendar Inbox **до Telegram**. Развивать уже имеющиеся скрипты переноса записей из Calendar в Google Drive после технической ревизии, приводя совместимые части к unified CaptureItem contract, сохранению raw/provenance и idempotent imports. Интеграция остаётся optional, не canonical storage и не core dependency; Calendar Timeline — отдельный этап. История: [AQ-INT-001](04-open-questions.threads/44_AQ-INT-001_calendar-inbox-priority/00_thread.md).

### INT-002 — Calendar timeline — derived projection
**Статус:** ПОДТВЕРЖДЕНО.  
**Этап:** интеграционный, параллельно P2 ([PQ-012](04-open-questions.threads/47_PQ-012_mvp-stage-scope/00_thread.md), [таблица этапов](03-product-baseline.md#221-канонические-этапы-продукта))  
Приоритет: реализовать Calendar Timeline Projection **рано, параллельно Calendar Inbox**, до готовности полноценного web UI, чтобы пользователь мог просматривать и визуально валидировать обработанные Entries через привычный календарь. Canonical Diary остаётся source of truth, projection односторонняя (Entry → Calendar), один Entry ↔ один event, существующий event обновляется при committed changes. Calendar Timeline используется только для просмотра/визуальной проверки, без возможностей редактировать, исправлять или подтверждать Entry через Calendar. Любые ручные изменения projected Calendar event не переносятся обратно в canonical Diary и могут быть перезаписаны следующей проекцией; write-back не входит в MVP. История: [AQ-INT-002](04-open-questions.threads/45_AQ-INT-002_calendar-timeline-priority/00_thread.md).

### INT-003 — Timeline projection можно перестроить из diary data
**Статус:** ПОДТВЕРЖДЕНО.  
**Этап:** интеграционный  

### INT-004 — Внешний sync state не должен засорять canonical entry
**Статус:** ПОДТВЕРЖДЕНО.  
**Этап:** интеграционный  

### INT-005 — Telegram adapter должен использовать общую capture boundary
**Статус:** ПОДТВЕРЖДЕНО — решено в [AQ-INT-003](04-open-questions.threads/42_AQ-INT-003_telegram-scope/00_thread.md) и [AQ-INT-004](04-open-questions.threads/41_AQ-INT-004_capture-item-contract/00_thread.md)  
**Этап:** интеграционный, после Calendar (P5) ([PQ-012](04-open-questions.threads/47_PQ-012_mvp-stage-scope/00_thread.md), [таблица этапов](03-product-baseline.md#221-канонические-этапы-продукта))  

### INT-006 — Интеграции должны быть заменяемыми
**Статус:** ПОДТВЕРЖДЕНО.  
**Этап:** интеграционный  

### INT-008 — Assistant-agnostic capture и будущий MCP adapter
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** Later — optional proof of concept (P7) ([PQ-012](04-open-questions.threads/47_PQ-012_mvp-stage-scope/00_thread.md), [таблица этапов](03-product-baseline.md#221-канонические-этапы-продукта))  
В первом работающем AI Diary ChatGPT/Gemini/Claude могут выступать внешними capture interfaces через общие supported transports, сначала Calendar Inbox (развитие существующих scripts), затем Telegram. Не требуются отдельные provider-specific assistant backends. Backend/domain API и CaptureItem contract проектируются так, чтобы можно было добавить remote MCP server как тонкий adapter без дублирования бизнес-логики. После базового API/Calendar pipeline предусмотрен ранний небольшой MCP proof of concept (save capture, finalize capture session, check status), но MCP не блокирует MVP. Нужны identity/auth, safe write controls и идемпотентность; конкретный client/plan/voice support каждого ассистента должен быть проверен, не предполагается универсальным. Решение: [AQ-INT-005](04-open-questions.threads/46_AQ-INT-005_assistant-integrations/00_thread.md).

### INT-009 — Ручная синхронизация с Calendar из web
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** интеграционный; в web — с первой web-версией после подключения Calendar  
Кнопка «Синхронизировать сейчас» есть в S11 → Calendar и на Обзоре (S02). Она ставит в общую очередь (API-006A) ту же команду, что и синхронизация по расписанию: импорт из Calendar Inbox, затем обновление Calendar Timeline. Расписание сохраняется. Повторное нажатие во время идущей синхронизации не запускает вторую, а показывает текущую; статус приходит по SSE (API-009). Рядом статус последнего запуска: когда, сколько импортировано, ошибки. Обзор показывает счётчик «ожидает импорта из календаря». Он вычисляется только при загрузке страницы (и после завершения запущенной синхронизации), без постоянного опроса календаря; может устаревать до перезагрузки. Без подключённого Calendar кнопка и счётчик скрыты.  
**Основание:** [PQ-017](04-open-questions.threads/55_PQ-017_web-calendar-sync/00_thread.md) (2026-11-08).

### INT-007 — Calendar projection обновляет существующий event на committed revision
**Статус:** ПОДТВЕРЖДЕНО.  
**Этап:** интеграционный  

Для одной diary entry должен существовать один Calendar event. При новой committed revision или другом изменении current state существующий event обновляется. Отдельные Calendar events для каждой revision не создаются; pending proposals не считаются current diary state.

---

# M. Search / navigation

### SEARCH-001 — Обычный текстовый поиск нужен, но не в самом первом MVP
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E1 ([PQ-012](04-open-questions.threads/47_PQ-012_mvp-stage-scope/00_thread.md), [таблица этапов](03-product-baseline.md#221-канонические-этапы-продукта))  
Search остаётся продуктовым требованием следующего этапа, но первый files-only MVP может стартовать без него.

### SEARCH-002 — Date/tag filters нужны после базового files-only MVP
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E1 ([PQ-012](04-open-questions.threads/47_PQ-012_mvp-stage-scope/00_thread.md), [таблица этапов](03-product-baseline.md#221-канонические-этапы-продукта))  
Date/date range и tags входят в ближайший следующий web slice вместе с index/search layer, а не блокируют самый первый MVP.

### SEARCH-003 — Semantic search / embeddings
**Статус:** ОТЛОЖЕНО НА БУДУЩЕЕ  
**Этап:** Later  
Semantic retrieval для cross-entry AI возможно в будущем; embeddings, vector DB и semantic query pipeline не входят в MVP. Оставить архитектурную точку расширения. Решение: [AQ-SEARCH-002](04-open-questions.threads/34_AQ-SEARCH-002_semantic-search-timing/00_thread.md).

### SEARCH-MVP-SEMANTICS — Простой поиск и фильтры
**Статус:** ПОДТВЕРЖДЕНО (следующий web slice после самого первого files-only MVP)  
**Этап:** E1  
Текстовый поиск по title/body без учёта регистра и фильтрация по tags, date range, source, status. Использовать штатный full-text index выбранной operational БД (SQLite FTS5, PostgreSQL FTS либо подходящий эквивалент), индекс rebuildable из canonical files. Без отдельного поискового сервиса; семантический/vector, нечёткий/синонимический поиск и гарантированная русская морфология не входят в этот этап. Решение: [AQ-SEARCH-001](04-open-questions.threads/33_AQ-SEARCH-001_mvp-search-semantics/00_thread.md).

### SEARCH-INDEX-UPDATE — Асинхронная индексация и восстановление
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E1  
После каждого successful canonical Save/commit в очередь направляется обновление derived search index. Поиск eventual consistent: небольшая задержка появления изменений допустима. Примерно раз в 12 часов автоматическая сверка canonical files/ревизий с indexed state выявляет пропущенные изменения, удалённые записи и запускает incremental reindex только по необходимости. Полный rebuild из canonical files поддерживается как recovery operation. Точная реализация и интервал настраиваются позже. Решения: [AQ-SEARCH-001](04-open-questions.threads/33_AQ-SEARCH-001_mvp-search-semantics/00_thread.md), [AQ-SEARCH-003](04-open-questions.threads/35_AQ-SEARCH-003_rebuild-semantics/00_thread.md).

### SEARCH-004 — Search index не обязан быть canonical
**Статус:** ПОДТВЕРЖДЕНО.  
**Этап:** E1  

---

# N. Reliability / operations

### OPS-001 — Ошибки workflow должны быть видимыми
**Статус:** ПОДТВЕРЖДЕНО.  
**Этап:** все этапы (сквозной принцип)  

### OPS-RUN-LOG — История всех запусков
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E0  
Для capture, sync, import и AI workflows сохраняются все запуски: run ID, время, этап, статус, число попыток, ошибка, модель (если применимо). Журнал ссылается на точные исходные и результирующие ревизии, а при отсутствии новой ревизии — на proposal/result. Полные личные данные по умолчанию не копируются; расширенная диагностика включается отдельно. Решение: [AQ-OPS-001](04-open-questions.threads/36_AQ-OPS-001_run-log/00_thread.md). Для AI-запусков журнал — `runs/<runId>/run.json` в Drive и пересобираемый индекс в БД ([AQ-AI-003](04-open-questions.threads/62_AQ-AI-003_run-records/00_thread.md), 2026-11-15).

### OPS-002 — Safe retries и пользовательская политика AI-повторов
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E0  
Технические retries должны сохранять identity операции и не приводить к повторному canonical commit; conscious rerun создаёт новый run. Для потенциально платных повторных AI вызовов нужна пользовательская настройка. Default — «экономия токенов»: при неопределённом исходе не выполнять повторный LLM вызов автоматически, предложить ручной повтор. Safe retries чтения, индексации и сохранения уже полученного результата допускаются отдельно. Число попыток, backoff, классификация ошибок и UI будут конкретизированы при реализации. Решение: [AQ-OPS-002](04-open-questions.threads/37_AQ-OPS-002_safe-retries/00_thread.md).

### OPS-003 — Воспроизводимое восстановление из canonical data
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E0  
Для backup/restore нужен воспроизводимый on-demand тест по документированным командам/скриптам из repo. В отдельном test location восстановить canonical entries, revisions, provenance, вложения, пересобрать derived indexes и проверить доступность записей через UI/API; действующие пользовательские данные не перезаписывать. Плановый автоматический restore drill пока не требуется. После restart backend возобновляет незавершённые safe technical jobs из durable queue/state; при неизвестном исходе платный AI call не повторяется автоматически в default cost-saving policy. Решение: [AQ-OPS-003](04-open-questions.threads/38_AQ-OPS-003_backup-restore-test/00_thread.md).

### OPS-004 — Cost guardrails
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** обязательный gate до первого платного AI-вызова — с минимальным дайджестом ([PQ-019](04-open-questions.threads/57_PQ-019_digest-first-stage/00_thread.md)); бюджет в настройках и уведомления — не позже E4  
В пользовательских настройках — месячный бюджет платных AI-вызовов, учёт расходов и предупреждения; при достижении бюджета новые платные AI-вызовы блокируются при dispatch из очереди. Задачи не удаляются, получают статус «Ожидает бюджета», отображаются пользователю с возможностью просмотра и отмены. При новом бюджетном периоде default — ручное возобновление; пользователь может включить автоматическое возобновление в настройках. Уже исполняющиеся вызовы не прерываются. Проверка/резервирование ориентировочной стоимости для параллельных работ минимизирует превышения, но абсолютный billing hard cap не гарантирует. Hosting, storage, logs/egress — облачные мониторинг и бюджетные предупреждения. Решение: [AQ-OPS-004](04-open-questions.threads/39_AQ-OPS-004_cost-guardrails/00_thread.md).

### OPS-005 — Полный observability stack enterprise-уровня
**Статус:** УСТАРЕЛО/НЕ ТРЕБУЕТСЯ СЕЙЧАС  
**Этап:** —  
Нужен достаточный debug/trace, но не overengineering.

### OPS-CI-CD — Полуавтоматические проверки и развёртывание
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E0  
На PR автоматически выполнять релевантные проверки web/backend (сборка, тесты, lint по мере наличия). Deploy в единственное рабочее окружение только по ручному запуску, без автоматической выкладки при merge. Secrets хранить вне Git (GitHub/Google Cloud mechanisms с ограниченными правами); предусмотреть документированный rollback. Конкретные workflows и проверки — при реализации. Решение: [AQ-OPS-005](04-open-questions.threads/40_AQ-OPS-005_ci-cd/00_thread.md).

### OPS-006 — Нужны structured application logs
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E0  
Backend, background jobs и integrations должны писать структурированные логи, достаточные для диагностики ошибок и восстановления хода операции. Минимально полезный контекст включает request/job/workflow identity, timestamps, operation/result/status, retries и error details. Логи не должны без необходимости содержать полный diary content, OAuth tokens, prompts/responses или другие sensitive data.

### OPS-008 — Метрики объёмов и задержек вместо заранее заданных лимитов
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E0  
Продуктовые лимиты объёмов, задержек и размера загрузки не вводятся до измерений. С E0 собираются метрики без содержимого записей: число записей и вложений, размеры файлов (медиана и максимум), время Save до «Сохранено», задержки и ошибки Drive API включая квоты, время перестройки индекса. Дизайн загрузки обходит ограничение Cloud Run в 32 MiB на HTTP/1-запрос (загрузка клиентом прямо в Drive или HTTP/2 end-to-end).  
**Основание:** [FQ-10](AI-Diary-Functional-Spec-v0.1.threads/09_FQ-10_volumes-limits/00_thread.md) (2026-11-15).

### OPS-007 — Product analytics отделены от operational logging
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** первая пользовательская версия — как можно раньше после E0 (решение пользователя 2026-11-08 в обсуждении ревью требований)  
Продуктовые события пользовательского поведения, например `entry_opened`, `workflow_started`, `proposal_applied`, являются отдельным telemetry layer и не должны смешиваться с backend/debug logs. Конкретный analytics provider, включая Firebase Analytics, не является обязательной частью архитектуры и может быть выбран позже отдельно для web/native clients. События не содержат текста записей и другого содержимого дневника (PRIV-010); privacy-safe настройки и согласие определяются до включения SDK.

---

# O. Offline и connectivity

### OFF-001 — Capture должен переживать плохую связь настолько, насколько практически возможно
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** все этапы (сквозной принцип)  
Это особенно заметно из голосовых сценариев на велосипеде/в дороге.

### OFF-002 — Полный offline-first для нового web/native
**Статус:** УСТАРЕЛО для MVP — решено в [PQ-002](04-open-questions.threads/03_PQ-002_offline-first/00_thread.md)  
**Этап:** Later  
Первый web/backend MVP — online-first. Full offline browsing/editing и conflict-aware offline sync отложены ([FQ-OFFLINE-001](06-future-questions.md#fq-offline-001--full-offline-editing-и-синхронизация-версий)); уже введённый текст и capture не должны тихо теряться при кратковременной потере сети. Архитектура не блокирует будущий offline-capable клиент.

### OFF-003 — Потеря сети не должна приводить к тихой потере уже введённого текста
**Статус:** ПОДТВЕРЖДЕНО.  
**Этап:** первая пользовательская версия  

---

# P. Privacy и data ownership

### PRIV-001 — Дневник — чувствительные пользовательские данные
**Статус:** ПОДТВЕРЖДЕНО.  
**Этап:** все этапы (сквозной принцип)  

### PRIV-002 — Пользователь должен понимать, когда данные отправляются внешнему LLM provider
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** минимальный дайджест — с первого внешнего AI-вызова, параллельно E0 и первой версии ([PQ-019](04-open-questions.threads/57_PQ-019_digest-first-stage/00_thread.md)); полностью — E4  
Перед первым использованием моделей провайдера пользователь даёт явное согласие на этого провайдера. Экран согласия показывает, какие данные уходят, имя провайдера, его условия хранения и обучения. Согласие отзывается в настройках; после отзыва запуски с моделями этого провайдера не диспатчатся и получают понятный статус. Новый провайдер или изменение его условий требуют нового согласия. Провайдер и модель видны при запуске, в статусе job и в деталях run.  
**Основание:** [AQ-AI-006](04-open-questions.threads/48_AQ-AI-006_sensitive-data-policy/00_thread.md) (2026-11-08).

### PRIV-003 — Архитектура должна минимизировать ненужную передачу diary data третьим сторонам
**Статус:** ПОДТВЕРЖДЕНО КАК ПРИНЦИП.  
**Этап:** все этапы (сквозной принцип)  

### PRIV-004 — Локальный/on-device AI обязателен
**Статус:** ОТКРЫТО  
**Этап:** Later  
Это интересное будущее направление, не требование первого релиза.

### PRIV-005 — Политика внешнего AI у каждого workflow
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E4  
У workflow есть уровень передачи данных внешнему AI: «полный текст» (заголовок, текст, теги, даты), «только метаданные» (теги, даты, тип, без заголовка и текста) или «внешний AI запрещён». Default для новых workflow — «полный текст»; пользователь может понизить уровень.  
**Основание:** [AQ-AI-006](04-open-questions.threads/48_AQ-AI-006_sensitive-data-policy/00_thread.md) (2026-11-08).

### PRIV-006 — AI run records не хранят текст по умолчанию; debug-копии очищаются явно
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** минимальный дайджест — с первого внешнего AI-вызова, параллельно E0 и первой версии ([PQ-019](04-open-questions.threads/57_PQ-019_digest-first-stage/00_thread.md)); полностью — E4  
AI run records по умолчанию хранят ссылки на Revision и хеш переданного контекста, а не копию текста. Полный prompt и ответ сохраняются только во включаемом debug-режиме и автоматически не удаляются; у пользователя есть явная команда очистки сохранённых debug-данных, рядом показываются их объём и количество. Debug-копии — серверные копии содержимого: на них распространяется защита operational state (AQ-SEC-001), и они удаляются вместе с аккаунтом (PQ-013). Текст записей не пишется в технические логи.  
**Основание:** [AQ-AI-006](04-open-questions.threads/48_AQ-AI-006_sensitive-data-policy/00_thread.md) (2026-11-08).

### PRIV-007 — Модели с обучением на данных — только с отдельным предупреждением
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** минимальный дайджест — с первого внешнего AI-вызова, параллельно E0 и первой версии ([PQ-019](04-open-questions.threads/57_PQ-019_digest-first-stage/00_thread.md)); полностью — E4  
Если условия провайдера или уровня API разрешают использовать присланные данные для обучения, такие модели доступны, но экран согласия явно предупреждает «этот провайдер может обучаться на ваших записях», и пользователь подтверждает это отдельно. Срок хранения запросов у провайдера показывается на экране согласия и не блокирует использование. Условия провайдеров проверяются при подключении провайдера и при их изменении.  
**Основание:** [AQ-AI-006](04-open-questions.threads/48_AQ-AI-006_sensitive-data-policy/00_thread.md) (2026-11-08).

### PRIV-008 — Содержимое записей передаётся модели как данные
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** минимальный дайджест — с первого внешнего AI-вызова, параллельно E0 и первой версии ([PQ-019](04-open-questions.threads/57_PQ-019_digest-first-stage/00_thread.md)); полностью — E4  
Текст записей, Telegram и Calendar передаётся модели в отделённом блоке данных, а не как инструкции workflow.  
**Основание:** [AQ-AI-006](04-open-questions.threads/48_AQ-AI-006_sensitive-data-policy/00_thread.md) (2026-11-08).

### PRIV-009 — AI-изменения, вызванные содержимым записи, не применяются автоматически к другим объектам
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E4  
Результат AI, вызванный содержимым одной записи, не может через auto-apply менять другие записи, workflow, executors, capability profiles или настройки; такие изменения возможны только через proposal и review. Уточняет auto-apply policy из PQ-005.  
**Основание:** [AQ-AI-006](04-open-questions.threads/48_AQ-AI-006_sensitive-data-policy/00_thread.md) (2026-11-08).

### PRIV-010 — Модель угроз и обязательный минимум защиты
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E0  
Google (Drive и Cloud) считаются доверенными. Защищаемся от утечки серверной БД, логов и бэкапов и от смешивания данных разных пользователей. Обязательный минимум: шифрование at rest средствами облака и TLS для всех соединений; содержимое дневника не попадает в логи и трассировки (проверяется тестом); у серверных копий содержимого есть явный срок жизни или явная очистка; есть тест изоляции данных пользователей. Шифрование полей приложением и end-to-end шифрование в MVP не входят ([FQ-SEC-001](06-future-questions.md#fq-sec-001--усиленное-шифрование-содержимого)).  
**Основание:** [AQ-SEC-001](04-open-questions.threads/49_AQ-SEC-001_content-protection/00_thread.md) (2026-11-08).

### PRIV-011 — Долговременные копии содержимого живут в Drive пользователя
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E0  
Drafts, AI run records, debug-копии prompt и ответа, proposals, routines и настройки хранятся в Google Drive пользователя в отдельной технической подпапке, не мешающей чтению дневника вне приложения (DATA-002). На сервере остаются только кратковременные данные (очередь команд), derived индекс, который можно перестроить, и OAuth tokens. Нагрузку на Drive API (квоты, задержки autosave) учитывает технический проект.  
**Основание:** [AQ-SEC-001](04-open-questions.threads/49_AQ-SEC-001_content-protection/00_thread.md) (2026-11-08).

### PRIV-012 — OAuth refresh tokens хранятся только зашифрованными
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** E0  
Refresh tokens Google хранятся только в зашифрованном виде в secret/KMS-хранилище облака и никогда в открытом виде в БД или логах. Конкретный механизм, revocation и re-auth остаются implementation details по AQ-AUTH-002.  
**Основание:** [AQ-SEC-001](04-open-questions.threads/49_AQ-SEC-001_content-protection/00_thread.md) (2026-11-08).

---

# Q. Sharing

### SHARE-001 — Selective sharing потенциально полезен
**Статус:** FUTURE / PARKED  
**Этап:** Later  
Market/PRD материалы связывали sharing с retention и семейными сценариями.

### SHARE-002 — Sharing обязателен для ближайшего MVP
**Статус:** НЕТ  
**Этап:** —  
Selective sharing не входит в обозримый MVP и не должен сейчас определять auth/data model. Возвращаемся к access/sharing requirements только при появлении реального near-term use case.

См. `06-future-questions.md / FQ-SHARING-001`.

---

# R. Наследие старого Android/Firebase проекта

### LEG-001 — Старый Android codebase определяет новую архитектуру
**Статус:** УСТАРЕЛО.  
**Этап:** —  

### LEG-002 — Старую доменную модель можно использовать как источник идей
**Статус:** ПОДТВЕРЖДЕНО.  
**Этап:** —  

### LEG-003 — Старый Android-клиент может позже стать native client нового API
**Статус:** ОТЛОЖЕНО — решено в [PQ-008](04-open-questions.threads/10_PQ-008_android-legacy/00_thread.md)  
**Этап:** Later  
Старый Android/Firebase codebase остаётся historical prototype и не развивается в текущем цикле. К native Android возвращаемся позже при реальной потребности, вместе с offline-first.

### LEG-004 — Firebase Data Connect migration не требуется
**Статус:** ЗАКРЫТО / НЕ ТРЕБУЕТСЯ  
**Этап:** —  
В старом Android/Firebase/Room проекте нет уникальных ценных пользовательских данных, требующих отдельного migration tooling. Если позже обнаружится исключение, оно оформляется как отдельный scoped import/migration task.

---

# S. Требования к процессу разработки

### DEV-001 — Требования должны быть отделены от архитектуры
**Статус:** ПОДТВЕРЖДЕНО.  
**Этап:** — (процесс работы над проектом)  

### DEV-002 — GitHub должен стать основным местом актуальной документации
**Статус:** ПОДТВЕРЖДЕНО.  
**Этап:** — (процесс работы над проектом)  

### DEV-003 — Требования и архитектура должны лежать отдельно
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** — (процесс работы над проектом)  
Например `docs/requirements/` и `docs/architecture/` с cross-links.

### DEV-004 — Спорные архитектурные решения желательно фиксировать ADR
**Статус:** РАБОЧЕЕ_НАПРАВЛЕНИЕ.  
**Этап:** — (процесс работы над проектом)  

### DEV-005 — Сначала baseline требований, потом архитектура
**Статус:** ПОДТВЕРЖДЕНО.  
**Этап:** — (процесс работы над проектом)  

### DEV-006 — В будущем архитектуру можно независимо прорабатывать несколькими coding/reasoning agents
**Статус:** РАБОЧЕЕ_НАПРАВЛЕНИЕ  
**Этап:** — (процесс работы над проектом)  
Это относится к следующей фазе, не к текущей инвентаризации.

---

# T. Старые технические решения, которые НЕ являются требованиями

Следующие вещи должны рассматриваться именно как исторические варианты, а не как обязательства:

- Firebase Data Connect;
- Firebase Storage;
- Room как source of truth;
- Cloud Functions;
- Google Sites;
- Apps Script как основной web runtime;
- FastAPI;
- React;
- конкретная DB;
- конкретный search engine.

Их можно выбрать снова, но только после архитектурного сравнения.

После архитектурного сравнения уже выбраны: Kotlin/Ktor ([AQ-API-001](04-open-questions.threads/26_AQ-API-001_backend-language-framework/00_thread.md), API-003), Google Cloud Run ([AQ-API-002](04-open-questions.threads/22_AQ-API-002_hosting-runtime/00_thread.md), API-004), REST + JSON с OpenAPI ([AQ-API-003](04-open-questions.threads/27_AQ-API-003_api-style/00_thread.md)). Frontend framework — открытый AQ-WEB-001.

## Legacy / migration

### LEGACY-001 — Старый Android codebase не является базой новой реализации
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** —  
Старое Android/Firebase приложение сохраняется как historical prototype/reference. Текущий web/backend MVP не должен зависеть от его архитектуры или требовать постепенной миграции кода.

### LEGACY-002 — Миграция старых Firebase/Room данных не требуется
**Статус:** ПОДТВЕРЖДЕНО  
**Этап:** —  
В старом Android/Firebase/Room нет уникальных ценных данных, требующих отдельного migration tooling. Native Android может быть спроектирован позже как новый клиент общего backend/API, когда появится реальная потребность, включая offline-first.


## Уточнение revision commit actions — 18.10.2026

Save фиксирует ручной Draft; Apply и Restore исторической версии сразу создают по одной новой committed Revision, без второго Save. Preview и Reject Revision не создают. FQ-01 закрыт: сохранены первая normalization raw и auto-apply existing tags по routine policy; изменение existing Entry создаёт Revision и trace, Draft Entries skip. [История FQ-01](04-open-questions.threads/04_PQ-004_raw-revisions-ux/01_FQ-01_revision-commit-actions/00_thread.md). Это уточняет прежнюю границу ручной editing session; история решений сохранена в PQ-004/FQ-01.


### AI auto-apply — подтверждение FQ-01 от 18.10.2026

Первая normalized Entry может создаваться автоматически из сохранённого raw с явной uncertainty; existing tags могут добавляться автоматически при высокой уверенности, если это разрешено routine policy. Изменение existing Entry создаёт новую committed Revision с trace routine/input/result; первая обработка создаёт первую committed Revision. Existing Entries с Draft пропускаются, ручной Draft AI не переписывает. Изменения текста existing Entry и создание новых тегов по умолчанию остаются proposals. Конкретные confidence thresholds не фиксируются.


## Уточнение 18.10.2026 — canonical merge тегов

Merge — операция каталога: oldTagId разрешается в survivingTagId через mergedInto redirect. Current Entry/Draft, поиск и счётчики используют canonical ID с дедупликацией; snapshots committed Revision и существующие Draft физически не переписываются, новые content Revision ради merge не создаются. Операция фиксируется в audit каталога. Следующий обычный Save может записать surviving ID; отдельной массовой миграции Entry нет. Type/color survivor и перенос aliases сохраняют ранее принятые правила.

**История:** [FQ-02](AI-Diary-Functional-Spec-v0.1.threads/01_FQ-02_tag-merge/00_thread.md). Коллизии aliases и подробное отображение historical labels остаются отдельными вопросами.


## Уточнение 18.10.2026 — неизвестный исход Save

Если подтверждение Save потеряно, приложение показывает «Проверяем сохранение» и после восстановления связи автоматически выясняет исход операции. При уже состоявшемся commit возвращается та же Revision; если commit не состоялся, безопасно повторяется та же операция с тем же operationId и зафиксированным snapshot. Повтор не создаёт дубликат и разрешён только при актуальных base/ownership checks, без отмены/замены операции. При conflict или потере права записи автоматический commit прекращается с понятным сообщением; введённые данные сохраняются. Неизвестный исход не выдаётся ни за успешное, ни за достоверно неуспешное сохранение.

**История:** [FQ-03](AI-Diary-Functional-Spec-v0.1.threads/02_FQ-03_reliable-save/00_thread.md). Физический commit/recovery protocol ещё обсуждается; принятие автоматического retry не означает утверждения конкретной файловой реализации.


## Уточнение 18.10.2026 — editor read-only во время Save

В первой версии после начала Save редактируемые поля этой Entry и повторный Save временно блокируются до определения результата операции. Просмотр, прокрутка и копирование текста доступны. При потерянном подтверждении действует автоматическая проверка/безопасный retry той же операции, статус «Проверяем сохранение»; редактор остаётся read-only. После подтверждённого успеха редактор доступен с сохранённым состоянием. После достоверного отказа без commit и без конфликта блокировка снимается, исходный Draft сохраняется для исправления/повтора. Conflict или утрата lease разрешаются соответствующим flow; сохранённый текст не очищается и право записи самовольно не восстанавливается. Продолжение ввода параллельно неподтверждённому Save в первую версию не включается.

**История:** [FQ-03](AI-Diary-Functional-Spec-v0.1.threads/02_FQ-03_reliable-save/00_thread.md). Выбор временной блокировки не определяет физический commit/recovery protocol; этот технический вопрос остаётся открытым.


## Уточнение 18.10.2026 — уникальность aliases

Один и тот же alias не может принадлежать двум самостоятельным активным canonical tags. Если alias уже занят, добавление его второму тегу отклоняется с указанием существующего тега; существующие теги автоматически не объединяются. Повторы aliases внутри одного canonical tag дедуплицируются. Merge redirect разрешается в survivor и не считается вторым самостоятельным владельцем alias.

**История:** [FQ-04](AI-Diary-Functional-Spec-v0.1.threads/03_FQ-04_tag-aliases/00_thread.md). Позднее 18.10 также принят запрет пересечений canonical name/alias между разными активными тегами; сравнение без учёта регистра также принято; резервирование обозначений удалённых тегов также принято; остальные правила Unicode/пробелов ещё открыты.


## Уточнение 18.10.2026 — names/aliases и границы scope

Canonical names и aliases образуют единое пространство уникальных обозначений между самостоятельными активными canonical tags. Нельзя создать отдельный тег с именем, уже занятым как name или alias другого тега, либо назначить ему такое имя/alias. При конфликте показывается существующий тег; запись дубликата отклоняется без автоматического merge, переноса обозначения или перепривязки Entry relations. Идея отдельного переноса имени/alias между тегами сохранена на будущее; в текущий scope такой сценарий не включён.

**История:** [FQ-04](AI-Diary-Functional-Spec-v0.1.threads/03_FQ-04_tag-aliases/00_thread.md). Transfer обозначения не требуется реализовывать сейчас и не означает автоматическую смену существующих relations по tagId.


## Уточнение 18.10.2026 — маркер снятого тега

При Save упоминания явно снятого через chip тега преобразуются из #name в #_name, включая употреблённые aliases, с сохранением написанного обозначения. Маркер #_name остаётся в тексте, чтобы такие места можно было найти Text search; он не является активным hashtag, не создаёт связь и не восстанавливает chip. Не считать #_name присутствующим активным упоминанием при нормализации linked tags; обычный Tag filter по-прежнему работает по tagId/relations. Преобразование затрагивает упоминания снятого тега, а не все символы # в документе; повторный Save не добавляет второй underscore. Если тег добавлен обратно до Save, его упоминания не помечаются как снятые. Дополнительный вопрос на каждом Save для этого преобразования не требуется.

**История:** [FQ-04](AI-Diary-Functional-Spec-v0.1.threads/03_FQ-04_tag-aliases/00_thread.md). Сам маркер не означает действующую связь и не является новым catalog tag.

## Уточнение 18.10.2026 — регистр names/aliases

Canonical names и aliases сравниваются без учёта регистра при проверке уникальности и lookup, включая autocomplete. Спорт, спорт и СПОРТ считаются одним обозначением; различие только в регистре не позволяет создать второй самостоятельный тег или занять его обозначение. Выбранное пользователем написание сохраняется для отображения, автоматическое приведение отображаемого текста к нижнему регистру не требуется. Это правило не меняет tagId и не переписывает существующий текст или immutable snapshots.

**История:** [FQ-04](AI-Diary-Functional-Spec-v0.1.threads/03_FQ-04_tag-aliases/00_thread.md). Обозначения удалённых тегов остаются занятыми; остальные правила Unicode/пробелов пока открыты.

## Уточнение 18.10.2026 — обозначения удалённых тегов

После soft delete тега его canonical name и aliases остаются занятыми за тем же tagId, в общем пространстве обозначений без учёта регистра. Нельзя создать другой тег или назначить ему name/alias, совпадающий с обозначением удалённого тега. При таком конфликте интерфейс показывает удалённый тег и предлагает явный Restore существующего тега вместо создания нового. Сам ввод имени не восстанавливает тег автоматически. До Restore сохраняется запрет новых links и исключение удалённого тега из обычных autocomplete/cloud; прежние tagId, relations и история сохраняются.

**История:** [FQ-04](AI-Diary-Functional-Spec-v0.1.threads/03_FQ-04_tag-aliases/00_thread.md). Отдельный перенос имени/alias между tagIds в текущий scope не добавляется.

## Уточнение 18.10.2026 — формат дописываемых hashtags

При Save недостающие упоминания связанных тегов дописываются в конец body одной строкой, hashtags разделяются одним пробелом. От непустого текста эта строка отделяется пустой строкой; отдельного заголовка Tags: нет. Уже имеющиеся canonical/alias упоминания остаются на своих местах и не дублируются. Если все связанные теги уже упомянуты, новая строка не добавляется; повторный Save не создаёт повторный suffix. В пустом body добавляется только строка hashtags, без ведущей пустой строки. Маркер #_name не считается активным упоминанием.

**История:** [FQ-04](AI-Diary-Functional-Spec-v0.1.threads/03_FQ-04_tag-aliases/00_thread.md). Это уточняет оформление уже принятого добавления linked hashtags в конец текста.

## Техническая проработка хранения и Save — 18.10.2026

По поручению пользователя подготовлены [проект формата v1](07-file-format-v1-draft.md), [Save/recovery design](08-save-recovery-design.md), core schema и пример before/register/after. Статус: **РАБОЧЕЕ_НАПРАВЛЕНИЕ / техническое предложение**, не новый утверждённый baseline и не выполненная migration. Предложены immutable snapshots + единая publication для Entry/catalog/operation result/consume Draft; Drive adapter требует integration spike. Уже принятые Save/Apply/Restore, retry, read-only editor и правила тегов сохраняются.

Решён [FQ-03/SQ-01: Save при незавершённом upload](AI-Diary-Functional-Spec-v0.1.threads/02_FQ-03_reliable-save/01_SQ-01_upload-before-save/00_thread.md): Save disabled до готовности всех оставленных вложений; состав attachments и upload state сохраняются в Draft. Retention/orphan cleanup, hashtag grammar и time semantics не закрываются техническим проектом; no-change manual Save согласован отдельно в SQ-02.

## Уточнение 18.10.2026 — вложения входят в durable Draft

Save недоступен, пока хотя бы одно оставленное вложение имеет неразрешённый статус: выбрано, загружается, проверяется, ошибка или требуется повторный выбор файла. Для продолжения нужно завершить загрузку/проверку, повторить её либо явно убрать вложение. Все оставленные attachments должны быть готовы к включению в Revision; для managed файла это подтверждённый original, для external — сохранённый валидный reference без обязательного скачивания original. Генерация thumbnail/preview не блокирует Save. До начала commit текст продолжает autosave в Draft.

Draft сохраняет весь состав вложений: связи с готовыми Asset, pending upload IDs, имена файлов, статусы и ссылки на durable upload/staging records. Успешно загруженные originals сохраняются в user-owned storage и остаются достижимыми из Draft до завершения Save или явного действия пользователя; уход со страницы и повторное открытие не должны терять вложения. Pending запись не исчезает при ошибке или перезапуске. Bytes, ещё не полученные хранилищем, не выдаются за durable: если продолжить upload автоматически нельзя, Draft сохраняет attachment intent и показывает «Выберите файл повторно». Удалять staging/original, на который ссылается актуальный Draft или незавершённая операция, нельзя.

**История:** [FQ-03/SQ-01](AI-Diary-Functional-Spec-v0.1.threads/02_FQ-03_reliable-save/01_SQ-01_upload-before-save/00_thread.md). Retention после Discard/orphan cleanup решён в FQ-08/[SQ-04](AI-Diary-Functional-Spec-v0.1.threads/04_FQ-08_discard-uploads/04_SQ-04_asset-trash-retention/00_thread.md) и [SQ-05](AI-Diary-Functional-Spec-v0.1.threads/04_FQ-08_discard-uploads/05_SQ-05_orphaned-partial-upload-cleanup/00_thread.md); физический commit protocol этим решением не утверждён.

## Уточнение 18.10.2026 — manual Save без изменения content

Manual Save, при котором итоговое сохраняемое content совпадает с текущей committed Revision, завершает эквивалентный Draft без новой Revision. Возвращается NO_CHANGE со ссылкой на существующую Revision; committedUpdatedAt и content History не меняются. Consume именно этого Draft и результат операции фиксируются durable с обычными ownership/base/idempotency checks. У новой Entry без Current первый успешный Save создаёт первую Revision. Согласованное создание Revision при Apply/Restore сохраняется.

Технически сравнивается итоговый snapshot Title/Text/EventTimeRange/канонические Tag relations/Asset links; служебные Draft/session timestamps не участвуют. Текст сравнивается точно, включая пробелы и регистр. **История:** [FQ-03/SQ-02](AI-Diary-Functional-Spec-v0.1.threads/02_FQ-03_reliable-save/02_SQ-02_no-change-save/00_thread.md).

## Уточнение 18.10.2026 — Asset после снятия связи / Discard

При снятии связи Asset с записью, в том числе при Discard добавлений Draft, применяется одно правило: если снимаемая связь единственная, предложить удалить сам Asset; если есть другие логические связи, снять только текущую без предложения глобального удаления в этом flow. Удаление — только по явному подтверждению и означает soft delete в Asset Trash, не permanent delete. При отказе от удаления связь всё равно снимается, Asset остаётся в библиотеке; при отсутствии Active Entry links он виден в Unlinked.

Проверяются логические потребители по разным entryId во всех lifecycle-состояниях, в других Draft и связанных незавершённых операциях; исторические references других Entries не теряются. Несколько Revision/Draft одной и той же Entry не считаются отдельными записями; historical link той же Entry сам по себе не запрещает предложить soft delete, поскольку история/links сохраняются. При Discard рассматриваются только связи, реально исчезающие относительно восстанавливаемой Current: Asset, остающийся в Current, не является кандидатом на удаление из-за Discard. Проверка актуальна перед выполнением; при новой чужой связи выполняется только unlink. Состояние Unlinked по Active-счётчику не используется как доказательство единственности. Незавершённая операция с неизвестным исходом сначала требует reconciliation.

**История:** [FQ-08 — снятие связи / Discard](AI-Diary-Functional-Spec-v0.1.threads/04_FQ-08_discard-uploads/00_thread.md). Готовые attachments получили policy; lifecycle после Restore согласован в SQ-01, внешние originals в SQ-02, Entry permanent-delete content в SQ-03, срок хранения Asset Trash в SQ-04. Для orphaned partial staging принят 7-дневный cleanup в SQ-05; late completion успешных upload callbacks решён в SQ-06 (сохранённый выбор Keep/soft-delete, по умолчанию Keep). Backup retention согласован в [SQ-07](AI-Diary-Functional-Spec-v0.1.threads/04_FQ-08_discard-uploads/07_SQ-07_backup-retention/00_thread.md); physical cleanup protocol и механизм backup/restore остаются техническими деталями. Ранее предложенные безусловные keep/Trash не приняты.

## Уточнение 08.11.2026 — неуспешные orphaned partial uploads

**Статус: ПОДТВЕРЖДЕНО.** Если Draft удалён/отброшен, upload не завершился успешно и временные staging/partial-upload файлы не удерживаются актуальным Draft, Entry, другой ссылкой или in-flight операцией, через **7 дней с утраты последней удерживающей связи** допустима их автоматическая очистка. Перед удалением — повторная проверка отсутствия потребителей и reconciliation неизвестных результатов. На готовые originals и Assets (включая Trash) правило не распространяется. Late completion после Discard решён в [FQ-08/SQ-06](AI-Diary-Functional-Spec-v0.1.threads/04_FQ-08_discard-uploads/06_SQ-06_late-upload-completion-after-discard/00_thread.md): восстановление Draft запрещено, готовый Asset сохраняется в Library либо направляется в Trash по ранее подтверждённому выбору пользователя, неизвестный выбор означает Keep. [FQ-08/SQ-05](AI-Diary-Functional-Spec-v0.1.threads/04_FQ-08_discard-uploads/05_SQ-05_orphaned-partial-upload-cleanup/00_thread.md).

## Уточнение 15.11.2026 — late completion после Discard

**Статус: ПОДТВЕРЖДЕНО.** Если upload успешно завершается после Discard/удаления Draft, отменённый Draft/Entry не восстанавливается. Готовый Asset следует сохранённому намерению пользователя: явно подтверждённое удаление → soft delete в Asset Trash только после проверки отсутствия других потребителей; Keep или неизвестное намерение → оставить в Library/Unlinked. Готовые originals нельзя удалять автоматически навсегда; 7-дневный cleanup касается только неуспешных partial/staging uploads. Неизвестные исходы Save/Discard сначала reconciled. [FQ-08/SQ-06](AI-Diary-Functional-Spec-v0.1.threads/04_FQ-08_discard-uploads/06_SQ-06_late-upload-completion-after-discard/00_thread.md).

## Уточнение 08.11.2026 — Asset Trash без автоматического срока удаления

**Статус: ПОДТВЕРЖДЕНО.** Готовые Asset после soft delete остаются в Asset Trash без автоматического permanent-delete таймера, пока пользователь явно не выберет `Delete permanently` для конкретного Asset или `Empty Trash`. До этого момента Asset может быть восстановлен; физическое удаление касается только managed copies/preview, но не внешних originals, а в исторических ссылках после permanent delete остаются tombstones/placeholders. Это правило не охватывает неоконченные/осиротевшие загрузки, временные staging/late callbacks и техническую политику их cleanup. [FQ-08/SQ-04](AI-Diary-Functional-Spec-v0.1.threads/04_FQ-08_discard-uploads/04_SQ-04_asset-trash-retention/00_thread.md).

## Уточнение 18.10.2026 — Restore Entry из Trash всегда в ACTIVE

Restore Entry из Trash всегда возвращает запись в ACTIVE, независимо от того, была она Active или Archived перед удалением. Сохраняются тот же entryId, Current/content history и существующий durable Draft. Операция меняет lifecycle/audit и не создаёт content Revision; это не Restore исторической Revision.

**История:** [FQ-08/SQ-01](AI-Diary-Functional-Spec-v0.1.threads/04_FQ-08_discard-uploads/01_SQ-01_restore-lifecycle/00_thread.md). Прежнее архивное состояние не возвращается автоматически. Остальные части FQ-08 см. ниже: Решены SQ-01…SQ-05: Asset Trash без автоматического срока (SQ-04), автоматическая очистка orphaned partial staging через 7 дней (SQ-05). Late completion решён в FQ-08/SQ-06; backup retention согласован в [SQ-07](AI-Diary-Functional-Spec-v0.1.threads/04_FQ-08_discard-uploads/07_SQ-07_backup-retention/00_thread.md); открыт physical cleanup protocol.

## Уточнение 18.10.2026 — overlap при фильтрации по периоду

Фильтр по периоду включает интервальную Entry, если хотя бы часть её EventTimeRange пересекается с выбранным периодом; не требуется попадание начала или всего интервала внутрь фильтра. Например, поездка 1–10 июля видна при фильтре 5–7 июля. Одна Entry показывается один раз, независимо от количества пересекающихся дней. Это общее правило date filter; выбор календаря и связанные выборки используют ту же semantics при неизменном lifecycle scope.

**История:** [FQ-05 — пересечение периодов](AI-Diary-Functional-Spec-v0.1.threads/05_FQ-05_period-overlap/00_thread.md). Остальные FQ-05 (границы/timezone/precision/uncertainty/отсутствующий To) остаются открытыми. **Обновление 15.11.2026:** точные границы, смешанная точность, DST и приблизительные даты закрыты в [FQ-05/SQ-07](AI-Diary-Functional-Spec-v0.1.threads/05_FQ-05_period-overlap/07_SQ-07_time-precision-serialization/00_thread.md); сравнение при разных поясах записи и пользователя — по местному времени записи, [FQ-05/SQ-09](AI-Diary-Functional-Spec-v0.1.threads/05_FQ-05_period-overlap/09_SQ-09_timezone-comparison/00_thread.md); текст выше — историческая запись.

## Уточнение 18.10.2026 — сортировка Updated учитывает Draft

Сортировка «По изменению» учитывает последние содержательные правки Draft ещё до Save: при текущем Draft используется его content updatedAt, без Draft — committedUpdatedAt Entry. Это производный effectiveUpdatedAt для сортировки, а не изменение committed metadata и не новая Revision. Повторный autosave неизменного содержимого, heartbeat и технический progress загрузки не поднимают Entry заново. После Discard/NO_CHANGE без Draft используется прежний committedUpdatedAt.

**История:** [FQ-06 — Updated sort](AI-Diary-Functional-Spec-v0.1.threads/06_FQ-06_updated-sort/00_thread.md). Принятое правило относится именно к Updated sort. Scope двух рабочих очередей Home согласован ниже; scope Total entries согласован отдельно ниже; scope периодных counters согласован ниже; timezone rolling days согласована ниже; полная модель review items остаётся открытой.

## Уточнение 18.10.2026 — lifecycle рабочих очередей Home

При включённом «Учитывать архивные» очереди «Черновики» / «Требует внимания» на Home включают ACTIVE и ARCHIVED Entries за всё время и исключают TRASH. Счётчик и список по клику используют одинаковые условия lifecycle и соответствующего признака; одна Entry считается один раз, независимо от числа review items.

На момент этого решения ACTIVE scope Home EntryList/TagCloud не менялся; позднее он заменён общей настройкой главной (FQ-06/SQ-07). Охват Total entries и остальных counters тогда решался отдельно; текущая общая настройка применяется ко всем. Архивирование в текущем ТЗ выполняется явным действием пользователя; автоматический перенос по возрасту не задан. Запись, история и имеющийся Draft сохраняются. **История:** [FQ-06/SQ-01](AI-Diary-Functional-Spec-v0.1.threads/06_FQ-06_updated-sort/01_SQ-01_home-queue-scope/00_thread.md).

## Уточнение 18.10.2026 — Total entries включает архив

При включённом «Учитывать архивные» «Всего записей» / Total entries на Home считает уникальные ACTIVE и ARCHIVED Entries за всё время, исключая TRASH. Переход по числу открывает список с теми же условиями lifecycle и без ограничения периода. Архивация не уменьшает этот показатель; число Revision одной Entry на него не влияет.

На момент этого решения ACTIVE scope Home EntryList/TagCloud не менялся; позднее он заменён общей настройкой главной (FQ-06/SQ-07). Периодные статистические counters согласованы отдельно ниже; полная модель review items остаётся открытой. **История:** [FQ-06/SQ-02](AI-Diary-Functional-Spec-v0.1.threads/06_FQ-06_updated-sort/02_SQ-02_total-entries-scope/00_thread.md).

## Уточнение 18.10.2026 — lifecycle периодной статистики Home

При включённом «Учитывать архивные» показатели Home «За 7 дней», «За 30 дней» и «С вложениями за 30 дней» включают уникальные ACTIVE и ARCHIVED Entries и исключают TRASH. Сохраняются соответствующие периоды Event date (сегодня + предыдущие 6 / 29 дней), принятое пересечение интервалов и условие Has assets у третьего показателя. Число и список по клику используют одинаковые условия; архивация не исключает запись из статистики периода.

На момент этого решения ACTIVE scope Home EntryList/TagCloud не менялся; позднее он заменён общей настройкой главной (FQ-06/SQ-07). Timezone границы rolling days и прочие аспекты FQ-05/FQ-06 этим решением не закрываются. **История:** [FQ-06/SQ-03](AI-Diary-Functional-Spec-v0.1.threads/06_FQ-06_updated-sort/03_SQ-03_period-counter-scope/00_thread.md).

## Уточнение 18.10.2026 — время события и default timezone

Основное отображение Entry использует местные дату и время события в его сохранённом часовом поясе. При ручном создании пояс события по умолчанию берётся из настроек пользователя, если он там задан; иначе сохраняется прежний fallback на пояс устройства. Явно выбранный пояс события имеет приоритет над default. Пояс сохраняется в EventTimeRange записи; последующая смена пользовательских настроек не пересчитывает и не переписывает её местные дату/время или timezone. Если время суток отсутствует, оно не подставляется.

Выбор основного отображения не утверждает физическую сериализацию instant/offset, обработку неоднозначного времени, отдельный UI пересчёта или правило группирования Calendar. Настройка rolling days обсуждается отдельно. **История:** [FQ-05/SQ-02](AI-Diary-Functional-Spec-v0.1.threads/05_FQ-05_period-overlap/02_SQ-02_event-time-display/00_thread.md). **Обновление 15.11.2026:** точные границы, смешанная точность, DST и приблизительные даты закрыты в [FQ-05/SQ-07](AI-Diary-Functional-Spec-v0.1.threads/05_FQ-05_period-overlap/07_SQ-07_time-precision-serialization/00_thread.md); сравнение при разных поясах записи и пользователя — по местному времени записи, [FQ-05/SQ-09](AI-Diary-Functional-Spec-v0.1.threads/05_FQ-05_period-overlap/09_SQ-09_timezone-comparison/00_thread.md); текст выше — историческая запись.

## Уточнение 18.10.2026 — Calendar по местным датам событий

Calendar относит Entry к местной дате события в сохранённой timezone самой записи. Событие «19 октября, 00:30, Токио» показывается на 19 октября, даже если в пользовательской timezone в этот момент ещё 18-е. Выбор дня/диапазона в Calendar открывает список с той же семантикой местных дат и принятым period overlap; индикатор и список используют одинаковый lifecycle scope. Смена пользовательской timezone не переносит сохранённые события между днями Calendar. Date-only сохраняется как дата без выдуманного времени.

Выбранный lifecycle scope не расширяется автоматически. Источник «сегодня» для rolling days, точные временные границы и mixed precision остаются отдельными аспектами FQ-05. **История:** [FQ-05/SQ-03](AI-Diary-Functional-Spec-v0.1.threads/05_FQ-05_period-overlap/03_SQ-03_calendar-event-date/00_thread.md). **Обновление 15.11.2026:** точные границы, смешанная точность, DST и приблизительные даты закрыты в [FQ-05/SQ-07](AI-Diary-Functional-Spec-v0.1.threads/05_FQ-05_period-overlap/07_SQ-07_time-precision-serialization/00_thread.md); сравнение при разных поясах записи и пользователя — по местному времени записи, [FQ-05/SQ-09](AI-Diary-Functional-Spec-v0.1.threads/05_FQ-05_period-overlap/09_SQ-09_timezone-comparison/00_thread.md); текст выше — историческая запись.

## Уточнение 18.10.2026 — timezone пользователя для «сегодня»

«Сегодня» и границы календарных rolling days Home определяются по сохранённому часовому поясу из настроек пользователя. При первоначальной настройке предлагается пояс устройства. Если обнаружено отличие пояса устройства от сохранённого пользовательского, приложение предлагает сменить настройку и применяет изменение только после подтверждения. Смена настройки может изменить текущее «сегодня» и период статистики, но не переписывает даты/время/timezone сохранённых событий и не переносит их между днями Calendar.

Периоды остаются «сегодня + 6 / 29 предыдущих дней»; число и список по клику используют одинаковый период. Точный layout настройки и частота повторного предложения смены зоны этим выбором не определены. **История:** [FQ-05/SQ-01](AI-Diary-Functional-Spec-v0.1.threads/05_FQ-05_period-overlap/01_SQ-01_rolling-day-timezone/00_thread.md).

## Уточнение 18.10.2026 — запись без окончания

Отсутствие To у Entry означает одиночное событие на указанную From дату/время, без автоматического продолжения до текущего дня или в будущее. Если указана только дата, дневной Calendar и связанный date filter относят запись к этой местной дате без выдуманного времени суток. Если задано время, опорой служит указанный момент без придуманной длительности. Это правило не меняет односторонние границы query filter.

Отдельное ongoing-состояние не вводится. Точные граничные и mixed-precision comparisons этим решением не утверждаются. **История:** [FQ-05/SQ-04](AI-Diary-Functional-Spec-v0.1.threads/05_FQ-05_period-overlap/04_SQ-04_missing-event-end/00_thread.md). **Обновление 15.11.2026:** точные границы, смешанная точность, DST и приблизительные даты закрыты в [FQ-05/SQ-07](AI-Diary-Functional-Spec-v0.1.threads/05_FQ-05_period-overlap/07_SQ-07_time-precision-serialization/00_thread.md); сравнение при разных поясах записи и пользователя — по местному времени записи, [FQ-05/SQ-09](AI-Diary-Functional-Spec-v0.1.threads/05_FQ-05_period-overlap/09_SQ-09_timezone-comparison/00_thread.md); текст выше — историческая запись.

## Уточнение 18.10.2026 — последний день date-only интервала включён

У интервала записи с From/To, заданными датами без времени, последний указанный день To включается целиком в пользовательском смысле. «Поездка 1–10 июля» видна и при выборе 10 июля. Date-only верхняя граница фильтра «по 10 июля» также включает весь указанный день. Сохранённые значения остаются date-only: фиктивные 00:00/23:59:59 в EventTimeRange не записываются.

Это правило не выбирает автоматически точные clock/mixed-precision/DST comparisons. **История:** [FQ-05/SQ-05](AI-Diary-Functional-Spec-v0.1.threads/05_FQ-05_period-overlap/05_SQ-05_date-only-end-inclusion/00_thread.md). **Обновление 15.11.2026:** точные границы, смешанная точность, DST и приблизительные даты закрыты в [FQ-05/SQ-07](AI-Diary-Functional-Spec-v0.1.threads/05_FQ-05_period-overlap/07_SQ-07_time-precision-serialization/00_thread.md); сравнение при разных поясах записи и пользователя — по местному времени записи, [FQ-05/SQ-09](AI-Diary-Functional-Spec-v0.1.threads/05_FQ-05_period-overlap/09_SQ-09_timezone-comparison/00_thread.md); текст выше — историческая запись.

## Уточнение 18.10.2026 — date-only запись в фильтре по часам

Запись с известной датой, но без времени суток, включается в фильтр по часам того же дня как возможное совпадение. Например, «18 октября» без времени попадает в «18 октября, 12:00–14:00». В результате сохраняется явная пометка «время не указано»; запись не получает выдуманные часы, длительность на весь день или новое content-значение.

Точная формализация разных timezone, mixed precision и DST этим решением не закрывается. **История:** [FQ-05/SQ-06](AI-Diary-Functional-Spec-v0.1.threads/05_FQ-05_period-overlap/06_SQ-06_date-only-clock-filter/00_thread.md). **Обновление 15.11.2026:** точные границы, смешанная точность, DST и приблизительные даты закрыты в [FQ-05/SQ-07](AI-Diary-Functional-Spec-v0.1.threads/05_FQ-05_period-overlap/07_SQ-07_time-precision-serialization/00_thread.md); сравнение при разных поясах записи и пользователя — по местному времени записи, [FQ-05/SQ-09](AI-Diary-Functional-Spec-v0.1.threads/05_FQ-05_period-overlap/09_SQ-09_timezone-comparison/00_thread.md); текст выше — историческая запись.

## Уточнение 18.10.2026 — визуальная важность AI-работы

**[Д, направление UX пользователя]** Пока AI-обработка ожидает запланированного запуска, выполняется или ожидает автоматического продолжения/повтора, её состояние показывается менее заметно, чем причины, требующие действия пользователя. Scope Needs attention согласован ниже: фоновая работа сама по себе не входит в очередь и счётчик.

Статусы/предупреждения для штатной работы, автоматического retry и остановки до действия пользователя предложены отдельно в экранном ТЗ §26.31. Scope очереди и счётчика согласован отдельным решением ниже; конкретные цвета и retry-policy остаются открытыми. **Обсуждение:** [FQ-06/SQ-04](AI-Diary-Functional-Spec-v0.1.threads/06_FQ-06_updated-sort/04_SQ-04_failed-ai-attention/00_thread.md).

## Уточнение 18.10.2026 — сводный статус параллельных AI runs на Entry

**Статус:** ПОДТВЕРЖДЕНО пользователем. Если над одной Entry одновременно выполняются несколько AI workflows, карточка показывает один ненавязчивый агрегированный статус, например «AI обрабатывает · 2 задачи». По клику раскрывается список отдельных runs с названием workflow, выбранной моделью, текущим состоянием/этапом и доступом к деталям запуска. Не показывать отдельный статус на карточке для каждого параллельного run. Технический worker не требуется выводить как «кто обрабатывает»; показываем понятные пользователю workflow и provider/model. Агрегированный статус штатной работы не добавляет запись в Needs attention; независимые актуальные проблемы, требующие действия, по-прежнему показываются отдельно. **Согласовано в разговоре 18.10.2026.**

## Уточнение 18.10.2026 — Needs attention требует пользователя

В очередь, фильтр и счётчик «Требует внимания» входят только актуальные причины, требующие действия пользователя, в том числе ошибка AI-обработки, после которой без пользователя продолжить нельзя. Ожидание запланированного запуска, выполняющаяся обработка и назначенный автоматический повтор сами по себе не добавляют Entry в Needs attention: они показываются спокойным статусом, а временная ошибка с автоповтором — мягким предупреждением. Независимые причины внимания, например открытый proposal или conflict, при этом сохраняются. Одна Entry считается один раз; старый уже разрешённый failed run сам по себе причиной не является.

По умолчанию lifecycle Home очереди — ACTIVE + ARCHIVED, без TRASH; при выключении общей настройки архива — только ACTIVE; число и список имеют одинаковый predicate. Возможность ручного снятия причины ошибки без повторного запуска согласована отдельным решением ниже. **История:** [FQ-06/SQ-04](AI-Diary-Functional-Spec-v0.1.threads/06_FQ-06_updated-sort/04_SQ-04_failed-ai-attention/00_thread.md).

## Уточнение 18.10.2026 — убрать конкретную ошибку AI из внимания

Пользователь может явно убрать из «Требует внимания» конкретную причину ошибки AI без успешного повторного запуска, если обработка больше не нужна. Снимается только эта причина; неуспешный Run и его история сохраняются и не помечаются успешными. Другие причины внимания Entry остаются; при отсутствии остальных причин Entry выходит из очереди и счётчика. Новая ошибка нового запуска может снова потребовать внимания и не наследует снятие прежней. Действие не удаляет Entry/историю, не создаёт content Revision, не выключает routine глобально и не отменяет выполняющийся job.

Снятие причины фиксируется как явное пользовательское решение; физическая структура resolution/audit относится к техническому проекту. **История:** [FQ-06/SQ-05](AI-Diary-Functional-Spec-v0.1.threads/06_FQ-06_updated-sort/05_SQ-05_dismiss-ai-error/00_thread.md).

## Уточнение 18.10.2026 — трёхпанельный review и «Принято частично»

Подробный review использует три панели: исходник Base — сохранённое состояние, на котором работал AI, только чтение; Result — редактируемый будущий итог; Proposal — исходное предложение AI, только чтение. В Result и Proposal подсвечиваются изменения относительно Base. Если пользователь принимает только часть предложения и подтверждает итоговый Result, proposal получает понятный статус «Принято частично» и закрывается целиком как разобранный. Создаётся одна committed Revision с подтверждённым Result, без дополнительного Save. Исходный Proposal и итоговый Result/Revision сохраняются в AI history; непринятые части не остаются pending и автоматически не превращаются в новые proposals. Причина внимания этого proposal снимается, остальные причины Entry сохраняются.

Точный storage outcome enum требует технической конкретизации; восстановление незавершённого review Result согласовано ниже; общий manual Apply/Restore Revision contract сохраняется. **История:** [FQ-07](AI-Diary-Functional-Spec-v0.1.threads/07_FQ-07_partial-proposal/00_thread.md).

## Уточнение 18.10.2026 — автосохранение прогресса AI review

Незавершённый Result подробного AI review автоматически сохраняется как черновик разбора и восстанавливается после выхода, reload и следующего сеанса — по тому же принципу, что Draft записи. Пока Apply не подтверждён, исходный proposal остаётся pending, Current Entry и committed History не меняются. При возвращении ручные правки Result сохраняются; если Current изменился, выполняется обычная проверка base/current и разрешение conflicts без silent overwrite. Черновик разбора не подменяет существующий WorkingDraft ручного редактирования.

При неприменённых изменениях сохраняется принцип явного выбора при уходе: применить, отбросить правки разбора или вернуться позже. Неприменённый Result не создаёт content Revision; точные file paths/schema и recovery относятся к техническому проекту. **История:** [FQ-07/SQ-01](AI-Diary-Functional-Spec-v0.1.threads/07_FQ-07_partial-proposal/01_SQ-01_review-draft-resume/00_thread.md).

## Уточнение 18.10.2026 — обычный повтор после ошибки AI

Достоверно failed AI Run без успешного результата не считается успешно already processed. Обычный повтор той же routineVersion/input Revision разрешён даже без изменения записи; обычный batch не пропускает запись только из-за такого failure. Неуспешный Run остаётся в истории. Для успешно выполненной обработки прежние already-processed правила сохраняются независимо от принятия/отклонения proposal; сознательный повтор успешной обработки использует Force rerun. Это правило не разрешает слепой повтор при неизвестном исходе и не меняет пользовательскую политику платных автоматических AI retries.

Queued/running работа не дублируется; неизвестный исход сначала требует определения результата. Уже принятое в [AQ-OPS-002](04-open-questions.threads/37_AQ-OPS-002_safe-retries/00_thread.md) разделение safe technical retry и potentially paid AI rerun сохраняется; текущий выбор определяет eligibility после failure, а не новый автоматический бюджет. **История:** [FQ-07/SQ-02](AI-Diary-Functional-Spec-v0.1.threads/07_FQ-07_partial-proposal/02_SQ-02_failed-run-retry/00_thread.md).

## Уточнение 18.10.2026 — готовые результаты при отмене batch

При отмене пакетной AI-обработки сохраняются уже успешно опубликованные результаты: pending proposals и разрешённые routine policy committed изменения. Оставшаяся работа останавливается по общему cancellation contract; отмена не выполняет массовый Undo/Reject уже готовых результатов. Pending proposal не становится применённым от сохранения после отмены. Отменённый job не получает право позднего commit; история batch различает завершённую и отменённую/неисполненную части.

Повторная eligibility отменённой/необработанной части, частично успешного отдельного Run и физическая commit/cancel граница требуют отдельной конкретизации. **История:** [FQ-07/SQ-03](AI-Diary-Functional-Spec-v0.1.threads/07_FQ-07_partial-proposal/03_SQ-03_batch-cancel-results/00_thread.md).

## Уточнение 18.10.2026 — продолжение отменённой части и полный повтор

После подтверждённой отмены пользователь может обычным повтором обработать отменённую/необработанную часть без успешного результата. Для того же выбранного набора и неизменных routineVersion/input Revision уже успешно обработанная часть пропускается; отмена без результата сама по себе не означает already processed. Сознательный полный повтор выбранного набора, включая уже успешную часть, доступен отдельным явным действием Force rerun. Общие eligibility/Draft/ownership checks сохраняются; прежняя queued/running работа не дублируется, неизвестный исход сначала требует reconciliation. История предыдущих запусков сохраняется.

Короткие названия двух действий ещё обсуждаются; физическая модель попыток и источник selection при повторе не утверждены. **История:** [FQ-07/SQ-04](AI-Diary-Functional-Spec-v0.1.threads/07_FQ-07_partial-proposal/04_SQ-04_interrupted-batch-retry/00_thread.md).

## Уточнение 18.10.2026 — исходный набор при продолжении/повторе batch

Продолжение и полный повтор конкретного batch используют исходный список Entry IDs этого запуска. Состав не пересчитывается заново по изменившемуся filter: новые совпадения автоматически не добавляются. Обработка актуальной выборки Browser запускается отдельным новым заданием. Обычные eligibility/Draft/lifecycle/ownership checks сохраняются; исходный список IDs не разрешает принудительно обрабатывать недоступную Entry. Этот выбор фиксирует состав записей, но не замораживает автоматически версии их content или routine.

Например, исходные 20 Entries не превращаются в 22 из-за появления новых совпадений filter. Версия Entry при новом пользовательском продолжении/повторе обсуждается отдельно; версии input уже выполняющегося Run этим решением не меняются. **История:** [FQ-07/SQ-05](AI-Diary-Functional-Spec-v0.1.threads/07_FQ-07_partial-proposal/05_SQ-05_batch-selection-snapshot/00_thread.md).

## Уточнение 18.10.2026 — актуальная версия Entry при новом продолжении/повторе

При новом явном пользовательском продолжении или полном повторе обработки существующих Entry берётся актуальная committed Revision каждой допущенной к обработке записи при фиксации input нового Run. Состав Entry IDs остаётся исходным. Несохранённый WorkingDraft не используется: действуют прежние Draft skip/Save guards. После фиксации input конкретного Run он не переключается на следующую Revision; технический retry той же операции сохраняет исходный input. Изменения Current после фиксации input обрабатываются прежними freshness/base/conflict checks.

Точное место input capture в очереди и версия самой routine при повторе требуют отдельной конкретизации; эти вопросы не решаются выбором актуальной версии Entry. **История:** [FQ-07/SQ-06](AI-Diary-Functional-Spec-v0.1.threads/07_FQ-07_partial-proposal/06_SQ-06_repeat-entry-version/00_thread.md).

## Уточнение 18.10.2026 — default scope Calendar Home

Calendar на Home по умолчанию учитывает ACTIVE и ARCHIVED Entries, исключая TRASH. Выделение дней и список по выбранному дню/диапазону используют одинаковый lifecycle scope. Календарь сохраняет местные даты событий и принятую period-overlap semantics; state badges и counts в ячейках не добавляются.

Первоначально область настройки уточнялась отдельно. Последующая реплика пользователя выбрала всю главную; актуальное правило приведено ниже. **История:** [FQ-06/SQ-07](AI-Diary-Functional-Spec-v0.1.threads/06_FQ-06_updated-sort/07_SQ-07_archive-visibility-setting/00_thread.md).

## Уточнение 18.10.2026 — единая настройка архива для всей главной

**[Д, 18.10.2026] Единая область главной.** Пользовательская настройка «Учитывать архивные» действует на всю главную: Calendar, все показатели Statistics (включая Total entries, Drafts и Needs attention), TagCloud и EntryList. По умолчанию включена: ACTIVE + ARCHIVED; при выключении — только ACTIVE. TRASH исключён всегда. Настройка сохраняется между посещениями. Индикация, числа, размер тегов и показ записей используют эту область; переходы в Browser передают тот же lifecycle-фильтр вместе с условиями выбранного виджета. Переключение пересчитывает всю главную согласованно. Это позднее решение заменяет прежнее Active-only ограничение Home TagCloud/EntryList; периоды, сортировка и лимит 7 записей сохраняются. [История FQ-06/SQ-07](AI-Diary-Functional-Spec-v0.1.threads/06_FQ-06_updated-sort/07_SQ-07_archive-visibility-setting/00_thread.md).

## Уточнение 18.10.2026 — лимит облака тегов главной

**[Д, 18.10.2026]** Облако главной первоначально показывает до 30 самых частых тегов. Частота — число уникальных связанных Entry за всё время в текущей области главной, с учётом настройки архива и текущих Draft; deleted tags исключены. Если подходящих тегов больше 30, «Показать все» раскрывает остальные в том же облаке; при 30 или менее показаны все без лишнего действия. Лимит ограничивает только отображаемые теги, не набор записей для подсчёта и не результат перехода по тегу. Размер по частоте и настраиваемый цвет сохраняются. [История UI-Q03](AI-Diary-Screens-Spec-v0.1.threads/01_UI-Q03_tag-cloud-limit/00_thread.md).

## Уточнение 18.10.2026 — внешние originals не удаляются

**[Д, 18.10.2026]** AI Diary не удаляет originals внешних Asset у сторонних провайдеров (например, Google Photos или внешний Drive-файл). Unlink, soft delete, permanent delete и Empty Trash действуют на связь/Asset внутри дневника и собственные управляемые копии. Физическое удаление допустимо только для managed originals и производных файлов в хранилище, которым управляет дневник, по уже принятой политике Trash/permanent delete. Само наличие ссылки, доступа к внешнему файлу или прав API не делает его managed. Если внешний файл отдельно импортирован, удаляется только импортированная managed-копия, внешний original сохраняется. Для external Asset после permanent delete сохраняется принятый минимальный tombstone/placeholder без preview; его внешнее существование не обещает Restore Asset внутри дневника. Команд удаления original у внешнего провайдера нет. [История FQ-08/SQ-02](AI-Diary-Functional-Spec-v0.1.threads/04_FQ-08_discard-uploads/02_SQ-02_external-original-delete/00_thread.md).

## Уточнение 18.10.2026 — окончательное удаление Entry и связанные Asset

**[Д, 18.10.2026] Окончательное удаление Entry.** «Удалить» переносит сохранённую запись в Trash вместе с Draft/history и допускает Restore; Archive — отдельное обратимое действие. Автоматического permanent-delete таймера нет. Только отдельное явно подтверждённое «Удалить навсегда» из Entry Trash удаляет всё содержимое этой Entry: Current, принадлежащие ей raw/исходные данные (медиафайлы подчиняются отдельному правилу Asset ниже), все revisions, Draft и review draft, предложения, сохранённые текстовые input/output AI и прочие содержащие её текст представления. В рабочем дневнике нет Undo/Restore отдельной записи после завершения; это удаление, не перенос в архив. Явное полное восстановление исторического backup — отдельная операция (SQ-07). Остаётся лишь минимальный технический след без текста/содержимого для целостности ссылок и идемпотентности. Общие определения routines, содержимое других Entries/общего batch и чужие источники не удаляются; собственные текстовые фрагменты этой Entry в общих производных структурах очищаются. Неизменяемость revisions при редактировании не запрещает их удаление в составе явного permanent delete всей Entry.

**Связанные Asset:** перед завершением учитываются все исчезающие связи этой Entry, включая Draft/history. Для Asset, у которого эта Entry была единственным логическим потребителем, предлагается отдельное «Удалить в корзину материалов» / «Оставить в библиотеке» по ранее принятой политике. Отказ сохраняет Asset и не отменяет удаление Entry. Если есть другие потребители (другие Entries во всех lifecycle-состояниях, их Draft/history или актуальные операции), удаляются лишь связи удаляемой Entry, сам Asset сохраняется. Подтверждение удаления Entry не является подтверждением удаления Asset; его permanent delete остаётся отдельной командой из Asset Trash. Внешние originals не удаляются. [История FQ-08/SQ-03](AI-Diary-Functional-Spec-v0.1.threads/04_FQ-08_discard-uploads/03_SQ-03_entry-permanent-delete-content/00_thread.md).

## Уточнение 18.10.2026 — запись без текста с готовыми материалами

**[Д, 18.10.2026] Запись только с материалами.** Entry можно сохранить без Title и Text при наличии хотя бы одного готового связанного Asset (например, фото, аудио или документа). Обязательный Event date и все остальные проверки Save сохраняются; все оставленные вложения должны иметь разрешённый готовый статус. AI-транскрипция или генерация описания не является обязательным условием такого Save. Пустые Title/Text не заполняются выдуманным содержимым; в UI используется отображаемый fallback названия без записи его как пользовательского title. Первый успешный Save создаёт обычную первую Revision этой Entry; материалы не превращаются в отдельный тип записи. [История UI-Q14](AI-Diary-Screens-Spec-v0.1.threads/02_UI-Q14_asset-only-entry/00_thread.md).

## Уточнение 18.10.2026 — Save требует заголовка, текста или материала

**[Д, 18.10.2026] Пустая Entry и manual Save.** Для manual Save требуется хотя бы одно содержательное поле Title/Text либо хотя бы одна связь с готовым Asset. Полностью пустой итоговый snapshot (без Title, Text и Asset links) не сохраняется как committed Revision: Save disabled с пояснением «Добавьте заголовок, текст или материал». Одних даты/тегов/служебных metadata недостаточно. Title/Text только из пробельных символов не считаются содержимым; проверка не обрезает и не переписывает пользовательский текст и не меняет точное content equality для NO_CHANGE. Создание/автосохранение Draft разрешено; уже введённые данные сохраняются по общим правилам, пустота сама по себе не вызывает автоматический Discard. Заголовок без body допустим; материалы без Title/Text допустимы по UI-Q14. Все остальные Event date, готовность всех оставленных attachments и ownership/base guards продолжают действовать. [История UI-Q15](AI-Diary-Screens-Spec-v0.1.threads/03_UI-Q15_empty-entry-save/00_thread.md).

## Уточнение 19.10.2026 — адаптивная проверка AI-предложения на телефоне

**[Д, 19.10.2026] Настраиваемый mobile AI review.** Три смысловые роли Base / Result / Proposal сохраняются при любой компоновке; широкий desktop использует три панели. Для телефона в S11 «Настройки → Отображение → Проверка AI» доступны два режима: **«Переключение»** — одна роль за раз через «Исходник / Результат / Предложение AI», при входе показан Result; **«Две панели»** — редактируемый Result и read-only область с переключателем «Исходник / Предложение AI». В двухпанельном режиме landscape располагает области рядом при достаточной ширине, portrait — одну над другой; при недостатке ширины используется вертикальная компоновка. Начальный режим — «Две панели» по предыдущему уточнению; пользователь может попробовать оба, выбор сохраняется между открытиями. Это предпочтение отображения, не content Entry/Revision. Result и Proposal показывают diff относительно Base; Current доступен при конфликте. Переключение режима, роли сравнения или ориентации продолжает тот же review draft без потери правок и без Apply/новой Revision; прежние autosave/resume, dirty и freshness guards действуют. Конкретные breakpoint/пропорции — реализация. [История UI-Q06](AI-Diary-Screens-Spec-v0.1.threads/04_UI-Q06_mobile-proposal-review/00_thread.md).

### Уточнение 08.11.2026 — форматирование Entry

Редактор первого релиза поддерживает жирный, курсив, списки и ссылки через кнопки. Текст записи хранится как Markdown; знание синтаксиса не требуется. Поддерживаемое форматирование сохраняется при повторном открытии, Save и Restore. [AQ-WEB-003](04-open-questions.threads/43_AQ-WEB-003_editor-semantics/00_thread.md).
