# AI Diary — проект Save / commit / recovery

**Дата:** 18.10.2026  
**Статус:** техническое предложение [П]; не реализовано и не утверждает новые пользовательские правила. **2026-12-05 Product Owner принял его как проект для spike** (TASK-0002/S6); окончательное утверждение — после подписанного отчёта spike ST-01…ST-11 (§11).  
**Canonical discussion:** [FQ-03](AI-Diary-Functional-Spec-v0.1.threads/02_FQ-03_reliable-save/00_thread.md).  
**Данные и пример:** [формат v1](07-file-format-v1-draft.md), [JSON-сценарий](examples/file-format-v1/save-with-new-tag.json), [core schema](schemas/file-format-v1/core-record.schema.json).

## 1. Коротко о предлагаемом решении

Подготовить полные immutable snapshots, затем опубликовать **одну запись**, которая делает видимыми сразу новую Revision, нужные изменения каталога, результат операции и отсутствие сохранённого Draft. После этой публикации обновлять удобные текущие файлы и внешние проекции.

Это copy-on-write + publication record, а не последовательное изменение всех текущих файлов с надеждой на отсутствие сбоя. Журнал и snapshots находятся в user-owned files. Потеря backend cache/DB не уничтожает ни результат Save, ни возможность установить его исход.

Пользователь уже выбрал: временный read-only editor во время Save; automatic reconciliation после timeout; retry той же операции без новой Revision; без silent overwrite при конфликте/утрате owner. Эти требования не предлагаются на повторное подтверждение.

## 2. Что требуется от storage adapter

Domain repository предоставляет publishOnce(expectedHead, commitBytes), возвращающий PUBLISHED / HEAD_ADVANCED / UNKNOWN. Ни UI, ни domain не работают напрямую с Drive IDs.

Свойства primitive:

1. Публикуется целая небольшая JSON-запись либо не публикуется ничего.
2. Два writers одного next slot не могут опубликовать два разных результата.
3. Уже опубликованный slot immutable; retry не заменяет его bytes.
4. Unknown response разрешается чтением того же slot и проверкой bytes/hash.
5. После смены head старый delayed request не может перезаписать более новое состояние.
6. Читатели устанавливают опубликованный непрерывный префикс; отсутствие listing notification не равно отсутствию commit.

Простого check-then-write, in-process mutex или настройки Cloud Run на один instance недостаточно для обещания этих свойств во всех runtime roles/retries. Lease остаётся per Entry; serialization публикаций не блокирует редактирование разных Entries.

### 2.1. Предлагаемая реализация для первого Drive adapter

Выбранный для проработки кандидат — **append-only slots с заранее выделенным Drive file ID**, без предположения о недокументированном If-Match для media update.

- storage_manifest.json содержит genesis и binding первого пустого slot.
- Каждый commit содержит sequence, previous ref/hash, изменения объектов, nextSlot (logical path + заранее выделенный provider ID).
- Публикация slot выполняется create с **уже известным общим ID этого slot**, в одном multipart metadata+JSON content upload. Не создаём сначала пустой файл с тем же ID.
- Все contenders следующей позиции используют один ID из предыдущего commit, а не собственные новые ID.
- При успехе slot занят; при 409 читаем его и отличаем собственную публикацию от победившей чужой.
- Следующий writer использует nextSlot из победившего commit, пересчитывает preconditions на новом head и лишь затем пытается append.
- Имя файла и поиск по имени не являются create-if-absent примитивом.
- Candidate nextSlot ID выделяется до отправки publication. Неопубликованные pre-generated IDs не являются видимыми изменениями домена.
- Пока slot UNKNOWN, нельзя перескочить его и объявить свою операцию неуспешной. Читаем точный ID; отсутствие доступа/временная ошибка не трактуются как EMPTY.
- Если прочитан другой commit, прошлый delayed create получит occupied slot и не сможет повредить новый head. Тот же operationId в следующем slot разрешён только после replay и проверки, что он ещё не завершён.

Инициализация storage — отдельный однократный bootstrap под maintenance: создаётся один выбранный manifest/genesis и проверяется его identity. Две независимо созданные папки/manifest с одинаковым именем не объединяются автоматически. Если manifest/genesis неоднозначен или повреждён, mutations запрещены до reconciliation.

**[П, TASK-0002]** Тот же create-once примитив используется для собственной цепочки автосейва каждой записи (07 §5.1); общая цепочка не получает публикацию на каждый автосейв. Каждые N публикаций в цепочке публикуется checkpoint карты ресурсов (07 §2.1), чтобы холодный старт без кеша не перечитывал историю с genesis.

Для cold start можно кешировать проверенный checkpoint resource map, но безусловно доверять mutable HEAD.json нельзя. Актуальность проверяется чтением nextSlot по известному ID до подтверждённого хвоста; permission/network failures дают UNKNOWN. Старые commit records остаются источником восстановления checkpoint.

Предыдущий commit связывает logical path с provider ID. Для offline backup/export нужен полный набор commit records, referenced snapshots и manifest; при чтении локальной копии используются paths/hashes. Перенос на другой Drive/account требует явного rebind/bootstrap под maintenance с validation, новым storage incarnation и сохранением импортированной истории, а не слепого использования старых Drive IDs. Это часть future migration tooling, не runtime ручное редактирование manifest.

Это **архитектурный вывод из документированного create/retry behavior**. **[TASK-0005]** Проверен на настоящем Drive adapter spike: 8 писателей × 1000 раундов в один слот — ровно одна публикация на слот, остальные 409, дублей нет (§13). Вариант с CAS одного root manifest короче, но для Drive v3 media update подтверждённая CAS-гарантия в проверенной reference не установлена; не выдаём её за существующую возможность. Если другой adapter имеет проверенный CAS, он может публиковать эквивалентный head с теми же domain guarantees.

### 2.2. Что подтверждено источниками, а что ещё проверить

Официальные материалы проверены 18.10.2026:

| Факт / основание | Источник | Следствие для проекта |
|---|---|---|
| Pre-generated file IDs допускают retry после timeout; успешный повтор получает 409 без дубликата; это не для обычных Workspace documents | [Drive uploads](https://developers.google.com/workspace/drive/api/guides/manage-uploads#use_a_pre-generated_id_to_upload_files), [generateIds](https://developers.google.com/workspace/drive/api/reference/rest/v3/files/generateIds) | Publication — обычный JSON blob с известным file ID |
| Batch разбирается на отдельные calls, порядок исполнения не гарантируется; media uploads не поддерживаются batch | [Drive performance / batch](https://developers.google.com/workspace/drive/api/guides/performance#batch_requests) | Batch не используется как atomic Save |
| files.update меняет metadata/content; просмотренная reference не описывает If-Match precondition | [files.update](https://developers.google.com/workspace/drive/api/reference/rest/v3/files/update) | Отсутствие описания не доказывает невозможность CAS; capability надо отдельно проверять |
| Cloud Run может иметь разные instances/revisions; runtime координация не равна file commit guarantee | [Cloud Run autoscaling](https://docs.cloud.google.com/run/docs/about-instance-autoscaling) | Не опираемся только на локальный Mutex API process |

**Обязательный adapter spike до mutating release**, не вопрос пользователю: два конкурирующих multipart create одного pre-generated ID; потеря ответа; read after timeout; crash во время upload; schema/hash verification получившегося blob; 403/404 distinction при OAuth revoke; ID bindings при backup/rebind. Если возможно существование видимого неполного slot без безопасного восстановления, этот candidate не проходит gate и mutating release блокируется до другого проверенного primitive. Чужой/повреждённый существующий slot нельзя PATCH-нуть как способ исправить конкуренцию.

Не было доступа к low-level Drive test harness в этом проходе; реальный дневник не изменялся.

## 3. Публикуемые объекты и concurrency

Commit содержит изменения resource map: resourceKey, before (expected FileRef/null), after (новый полный snapshot/null). Для примера: entry:entry_demo, catalog:tags, operation:op_save_demo. Resource map восстанавливается replay; DB-проекция не является единственной копией карты.

Одной публикацией Save:

- Entry state: currentRevisionId/ref → новая Revision; committedUpdatedAt → assigned server timestamp; draftCursor → nextSlot потреблённого Draft (Draft перестаёт быть текущим); pendingOperationId → null.
- Catalog state: включить новые pendingTags, если они есть.
- Operation result: COMMITTED, тот же operationId/input fingerprint и revisionId/ref.
- При Apply — durable proposal resolution с revisionId; при Restore — provenance restoredFromRevisionId.
- Lease/ownership changes, когда нужны, проходят тот же publication boundary, а не независимое blind update.

References на требуемые live snapshots заранее проверены по hash. Если required payload недоступен, это STORAGE_INCOMPLETE/recovery, а не тихое отображение половины commit. Committed история не считается потерянной из-за отставшего entry.md.

### 3.1. Fencing и catalog collisions

Entry owner имеет session/job ID и mutationEpoch. При takeover/cancel/revoke epoch меняется через публикацию. Writer проверяет одновременно:

- актуальный owner/epoch;
- baseRevisionId=currentRevisionId;
- текущий Draft — последний слот цепочки записи от `draftCursor` (07 §5.1) — имеет draftId/draftVersion из frozen input;
- pendingOperationId соответствует операции;
- operation не завершена и не отменена;
- текущий catalog snapshot допускает изменения;
- assets и schema удовлетворяют выбранным preconditions.

Проверка и append относятся к одному expected global head. Любая публикация между ними займёт этот slot, старый create не перезапишет победителя. После HEAD_ADVANCED нужно перечитать/replay и проверить всё заново. Нельзя просто послать прежний commit в новый slot.

Expiry timestamp позволяет инициировать revoke/takeover; новый owner не появляется только от изменения часов. Revocation и Save конкурируют в одной цепочке: выигравшая публикация определяет порядок. После опубликованного revoke старая epoch не может commit в следующий slot. Проверка timestamps не заменяет этот fencing.

Глобальный короткий append нужен для линейного согласования shared catalog; не вводится global editing lease. Параллельные Draft разных Entries допустимы. При высокой нагрузке chain/latency может потребовать иной adapter, checkpoint или шардирование; это implementation capacity question FQ-10.

При совпадении нового name/alias с чужим active/deleted владельцем — validation conflict с указанием тега, Draft остаётся. Нет silent reuse, rename, transfer или merge. Redirect dedupe существующих IDs допустим по принятому FQ-02.

## 4. Идентичность операции

operationId создаётся один раз на явное действие и сохраняется клиентом до отправки. Retry использует тот же ID.

Durable operation input включает command kind, entryId, baseRevisionId, draftId/version либо source proposal/restore ID, input snapshot refs/hash, parserVersion и owner epoch. Payload для Save фиксируется **после** финального flush Draft. Изменить тело под тем же operationId нельзя.

- same operationId + same fingerprint + published result → вернуть тот же result, даже если Entry уже имеет более новую Revision;
- same operationId + different fingerprint → IDEMPOTENCY_MISMATCH, никакого commit;
- operation ещё открыта → status/recovery той же операции;
- новая осознанная попытка с изменёнными данными после definite failure → новый operationId;
- operation ID не равен HTTP request ID и не пересоздаётся при reconnect.

Операционные retry metadata не меняют исходный input fingerprint. Snapshot нормализованного текста после подготовки также фиксируется; повтор после timeout не запускает заново произвольную AI обработку и не меняет текст из-за новой catalog spelling policy.

## 5. Save по шагам

| Шаг | Durable действие | Что видно пользователю |
|---|---|---|
| 0. Preflight | Проверить валидность полей/lease и готовность всех оставленных attachments; финальный flush полного Draft со связями/intent | Draft ещё не committed; незавершённые вложения держат Save disabled |
| 1. Register | Подготовить operation input; опубликовать pendingOperationId + durable operation PREPARING при совпавших draft/version/base/epoch | Saving; поля и повтор Save read-only |
| 2. Prepare | Нормализовать hashtags; подготовить immutable Revision JSON/text, новый catalog snapshot при pendingTags, новый Entry state и result receipt | Старый committed Current + Draft, без половины новой версии |
| 3. Revalidate | Прочитать актуальный head, проверить owner/base/draft/catalog/assets, все hashes | Saving / conflict при нарушении условий |
| 4. Publish | create-once одного next slot с совместными after refs | Новая версия становится committed целиком |
| 5. Confirm | Прочитать publication/result и вернуть revisionId той же операции | Saved; редактор доступен |
| 6. Materialize | Обновить удобные current files, убрать только consumed Draft payload, вызвать derived consumers | Save уже состоялся; отдельная проекция может отставать |

Register — тоже публикация, но не content Revision. Если клиент закрылся до Register, новый backend ничего не обещает о неотправленных правках; local recovery и ранее подтверждённый durable Draft остаются. Не обозначать browser-only ввод как durable.

Prepared candidates в operation refs сами по себе не меняют Current/catalog. Повторная подготовка после конкурентного catalog change использует новый candidate ID только при необходимой technical revalidation; внешний ответ Save всё равно один committed revisionId. Текст зафиксированного input не меняется молча.

**[Д, 18.10.2026]** Manual Save, при котором итоговое сохраняемое content совпадает с текущей committed Revision, завершает эквивалентный Draft без новой Revision. Возвращается NO_CHANGE со ссылкой на существующую Revision; committedUpdatedAt и content History не меняются. Consume именно этого Draft и результат операции фиксируются durable с обычными ownership/base/idempotency checks. У новой Entry без Current первый успешный Save создаёт первую Revision. Согласованное создание Revision при Apply/Restore сохраняется. [FQ-03/SQ-02](AI-Diary-Functional-Spec-v0.1.threads/02_FQ-03_reliable-save/02_SQ-02_no-change-save/00_thread.md). Техническая ветка NO_CHANGE описана ниже.

## 6. Что происходит после сбоя

| Момент | Доказательство исхода | Восстановление |
|---|---|---|
| До Register | Операция отсутствует в опубликованной карте | Current прежний, подтверждённый Draft доступен; повтор с тем же ID допустим после checks |
| Register опубликован, ответ потерян | pendingOperationId и operation input в chain | Найти ту же операцию; оставить editor read-only |
| Upload candidate оборвался | Нет финальной publication; hashes неполны | Не считать Revision committed; восстановить кандидаты из frozen input либо definite failure с сохранением Draft |
| Часть Revision/catalog files записана | Файлы staged, но map не переключена | Current/catalog остаются прежними; retry той же операции |
| Другой tag/Entry/lease commit занял slot | Слот содержит другой operation/hash | Replay; перепроверить preconditions; safe retry или conflict, без overwrite |
| Publication request timeout | Исход UNKNOWN | Читать точный slot ID и chain/result; не объявлять fail только по timeout |
| Publication прошла, response потерян | В map есть COMMITTED operation result | Вернуть ту же Revision; новая не создаётся |
| Publish прошёл, Draft files не удалены | draftCursor Entry state уже за потреблённым слотом, consumed draftVersion в result | Не показывать старый Draft; idempotent physical cleanup |
| Пользователь создал новый Draft после success | Новый draftId/version опубликован | Старый cleanup не удаляет его; удаляется конкретный consumed snapshot |
| Current уже стал более новым | Исторический receipt operationId остаётся | Вернуть исходный revisionId, не менять Current назад |
| Owner/base отозван до final publication | Новый head с epoch/base mismatch | Stop, записать conflict/failed result безопасной публикацией, сохранить Draft |
| Drive/OAuth недоступен | Доказательства commit нет | Storage unavailable / Checking save, local copy доступна для чтения/копирования; нет ложного успеха |
| Slot или snapshot повреждён внешним writer | Schema/hash/chain violation | Остановить дальнейшие mutations storage, recovery/reconciliation; не пропускать дыру |

Definite failure возможен, когда незавершённые publication attempts fenced: спорный slot занят известной записью, включая cancel/failure, а результат операции отсутствует. Один временный 404 или отсутствие файла в list не доказывает, что delayed create больше не завершится. При cancel выигрывает либо commit, либо cancel, в установленном chain порядке; уже совершившийся commit нельзя объявить отменённым.

Сбой после публикации не откатывается удалением committed файлов. После definite failure может быть удалён только неопубликованный staging; Draft и пользовательские originals не уничтожаются.

## 7. Cleanup, Draft и GC

Успех логически consume Draft **в том же commit**, где меняется currentRevisionId. Удаление draft directory по стабильному пути не является commit point.

Cleanup перечисляет конкретные object IDs/paths consumed snapshot, сверяется с текущими refs и pending operations, не удаляет достижимый новый Draft. Отложенный materializer/cleanup не имеет права blind-write поверх новой generation. После сбоя replay восстанавливает current Draft без сканирования случайных старых папок как активных.

Reachability включает: Current, обязательную Revision history, текущие Draft всех Entries, pending operations, raw/provenance и необходимые audit/results. Старые committed Revision payload не собираются как мусор. Неопубликованные candidates могут очищаться только после fencing всех возможных late publication requests. Одного возраста файла недостаточно.

Draft autosave generation хранится только пока актуальна или нужна незавершённой операции; не создаётся постоянная server autosave-history. Orphaned partial staging очищается через 7 дней ([SQ-05](AI-Diary-Functional-Spec-v0.1.threads/04_FQ-08_discard-uploads/05_SQ-05_orphaned-partial-upload-cleanup/00_thread.md)); Asset Trash без автоматического срока ([SQ-04](AI-Diary-Functional-Spec-v0.1.threads/04_FQ-08_discard-uploads/04_SQ-04_asset-trash-retention/00_thread.md)). Retention operation receipts, tombstones и permanent-delete records остаётся открытой частью FQ-08. Автоматическое destructive GC готовых пользовательских originals не вводится.

## 8. Проекции, background work и long-running jobs

Уже принято, что Calendar Timeline и индексы derived. Проект рекомендует: success Save зависит от durable canonical publication, не от Calendar, search index или thumbnail. Ошибка проекции не превращает состоявшийся commit в failed Save. Она имеет собственный retry/status.

Очередь может быть operational, но её потеря не должна навсегда потерять доставку. Consumer восстанавливает pending work сравнением canonical publication/version с собственным checkpoint; idempotency key содержит storage incarnation, consumer, entryId и targetRevisionId. Для Calendar при нескольких Revision до синхронизации можно проектировать доставку актуального Current; exact integration contract/lifecycle mapping — INT-03; инвалидация и rebuild индексов — FQ-09.

После restart recovery сканирует незавершённые operation refs из опубликованной map. Не рассчитывать, что background callback продолжится в умершем HTTP container. Очередь — queue-first по AQ-API-004, конкретный provider выбирается при реализации; HTTP-контракт — REST + OpenAPI (AQ-API-003) и контракт ошибок FQ-09.

## 9. Другие commands и внешние изменения

- Apply публикует result Revision и resolution proposal вместе. Retry не применяет proposal повторно.
- Restore historical создаёт новый snapshot с previousRevisionId=Current и restoredFromRevisionId=selected. Более поздняя история сохраняется.
- AI_INITIAL_NORMALIZATION и AI_EXISTING_TAGS используют тот же commit path с policy/trace; existing Entry с Draft пропускается. Внешний LLM ответ не обходит lease/base.
- Merge каталога — catalog/audit publication без content Revision Entries.
- Lifecycle operation — новый Entry state/audit, без content Revision. **[Д, 18.10]** Restore Entry из Trash всегда устанавливает ACTIVE, включая прежние Archived; сохраняет identity, Current/history и Draft. Прежний lifecycle не используется как target Restore. [FQ-08/SQ-01](AI-Diary-Functional-Spec-v0.1.threads/04_FQ-08_discard-uploads/01_SQ-01_restore-lifecycle/00_thread.md).
- External file change — сохранить bytes/evidence, schema validate, затем новая Revision или recovery. Не принимать ручные identity/system pointer правки автоматически.

Пока старые Calendar/Telegram pipelines пишут напрямую, общий протокол не обеспечивает атомарность их конкурентных записей. Targeted storage v1 подключается под maintenance после остановки/перевода writers либо сохраняется для read-only пилота. Это deployment/migration constraint; текущие рабочие pipelines не переписываются автоматически данным документационным коммитом.

## 10. Вопросы пользователю, по очереди

### SQ-01 — решён: вложения в Draft и Save до готовности

[FQ-03/SQ-01](AI-Diary-Functional-Spec-v0.1.threads/02_FQ-03_reliable-save/01_SQ-01_upload-before-save/00_thread.md).

**[Д, 18.10.2026]** Save недоступен, пока хотя бы одно оставленное вложение имеет неразрешённый статус: выбрано, загружается, проверяется, ошибка или требуется повторный выбор файла. Для продолжения нужно завершить загрузку/проверку, повторить её либо явно убрать вложение. Все оставленные attachments должны быть готовы к включению в Revision; для managed файла это подтверждённый original, для external — сохранённый валидный reference без обязательного скачивания original. Генерация thumbnail/preview не блокирует Save. До начала commit текст продолжает autosave в Draft.

Draft сохраняет весь состав вложений: связи с готовыми Asset, pending upload IDs, имена файлов, статусы и ссылки на durable upload/staging records. Успешно загруженные originals сохраняются в user-owned storage и остаются достижимыми из Draft до завершения Save или явного действия пользователя; уход со страницы и повторное открытие не должны терять вложения. Pending запись не исчезает при ошибке или перезапуске. Bytes, ещё не полученные хранилищем, не выдаются за durable: если продолжить upload автоматически нельзя, Draft сохраняет attachment intent и показывает «Выберите файл повторно». Удалять staging/original, на который ссылается актуальный Draft или незавершённая операция, нельзя.

Альтернатива сохранить готовую часть сейчас не выбрана. Условие готовности вложений проверяется и в UI, и backend preflight, затем перед публикацией. Успешный upload не создаёт Revision и не должен незаметно менять уже committed content. Lost Save response/read-only editor остаются отдельным уже принятым flow.

### SQ-02 — решён: manual Save без изменения content

**[Д, 18.10.2026]** Manual Save, при котором итоговое сохраняемое content совпадает с текущей committed Revision, завершает эквивалентный Draft без новой Revision. Возвращается NO_CHANGE со ссылкой на существующую Revision; committedUpdatedAt и content History не меняются. Consume именно этого Draft и результат операции фиксируются durable с обычными ownership/base/idempotency checks. У новой Entry без Current первый успешный Save создаёт первую Revision. Согласованное создание Revision при Apply/Restore сохраняется.

Перед сравнением проверяются актуальные lease/base, готовность вложений и выполняется принятая нормализация mentions. Сравниваются title и итоговый text точно, EventTimeRange со всеми сохранёнными датами/временем/точностью/timezone, набор canonical tagIds после разрешения redirects и набор assetIds. Порядок IDs не является изменением содержимого в текущей версии без ручной сортировки вложений. Текстовые пробелы, переносы строк и регистр не игнорируются; case-insensitive lookup тегов не означает case-insensitive сравнение текста. Служебные draftId/draftVersion/updatedAt, session/lease/operation metadata, file paths и Drive IDs в content equality не участвуют. Сами media bytes заново не сравниваются: Entry меняет ссылки по assetId, а Asset metadata/original имеют отдельный контракт.

**[П, реализация]** Для первого варианта достаточно прямого equality сравнения подготовленного content projection. Сравнивается фактический текст по textRef, а не путь/Revision ID JSON-файла. Full-file hash включает служебные поля и не является content equality. Cached content hash можно добавить позднее как ускорение; совпадение hash не отменяет checks и точное сравнение. Контракт сериализации времени/parser version должен оставаться явным.

NO_CHANGE публикует новый Entry state с прежней Current/committedUpdatedAt и без consumed Draft, плюс terminal operation receipt со ссылкой на существующую Revision. Не создаёт Revision/catalog snapshot без реальных catalog изменений, не обновляет Calendar как новую версию. Все base/ownership checks выполняются перед этой веткой, иначе возвращается conflict.

| Различие | Итог manual Save |
|---|---|
| Поправили текст и вернули исходный; весь content совпал | NO_CHANGE, без новой Revision |
| Добавили один пробел или изменили регистр текста | Новая Revision |
| Изменилась timezone или точность event time | Новая Revision |
| Изменился только Draft.updatedAt/session/путь к text snapshot | NO_CHANGE при прочем совпадении |
| Порядок tagIds/assetIds изменился, набор тот же | NO_CHANGE при прочем совпадении |
| Изменился набор связанных тегов или материалов | Новая Revision |
| Catalog merge дал тот же canonical набор, текст прежний | NO_CHANGE при прочем совпадении |
| Current отсутствует | Первая Revision при успешном Save |

**История:** [FQ-03/SQ-02](AI-Diary-Functional-Spec-v0.1.threads/02_FQ-03_reliable-save/02_SQ-02_no-change-save/00_thread.md).

### Что не нужно выбирать пользователю сейчас

JSON layout, FileRef/hashes, operation ID, fencing, слот публикации, восстановление views и adapter spike — техническая проработка. Реальные ограничения/изменения пользовательского поведения выносятся отдельно. Правила FQ-04 приняты (TAG-14); точная реализация распознавания (Unicode, regex, parser) и её тесты — техническая детализация. FQ-05 решён (SQ-01…SQ-09), late completion — [SQ-06](AI-Diary-Functional-Spec-v0.1.threads/04_FQ-08_discard-uploads/06_SQ-06_late-upload-completion-after-discard/00_thread.md). Открытыми остаются части FQ-08: physical cleanup protocol и backup retention; этот проект их не закрывает.

## 11. Проверки перед реализацией

**Проверка комплекта 18.10.2026:** JSON Schema Draft 2020-12 прошла schema validation; 16 JSON records в 19 виртуальных файлах валидны; 33 FileRef/hashes совпали с точными bytes. Replay трёх фаз проверил Current/Draft/catalog/operation outcome; namespace/redirects, previous Revision и стабильный retry result согласованы. Негативные fixtures с duplicate tagIds, неверным hash и устаревшим before condition отклоняются проверкой примера. Это проверка спецификации и fixture, а не работающего backend.

Документационный комплект имеет core JSON Schema и пример before/prepared/after. Проверяется schema, точные hashes, foreign refs, previous revision chain, pending new tag → canonical tag, consumed Draft, операция → та же Revision, отсутствие new tag в before.

**Обновление 16.11.2026 (TASK-0002):** пример пересобран под раскладку `entries/YYYY/MM/YYYY-MM-DD__<entryId>/` и цепочку слотов Draft; проверка воспроизводима: `python3 tools/format-check/check_format.py` (схема, hashes, цепочка, replay трёх фаз, 8 негативных случаев).

Это **не runtime тест Drive** и не доказательство distributed safety.

**[П, TASK-0002 по ревью PR #13]** Что доказывает и чего не доказывает CI. `tools/format-check/check_format.py` и workflow `file-format-check.yml` проверяют только внутреннюю согласованность проекта: схему, hashes, непрерывность цепочки и replay примера. Они **не** доказывают, что Google Drive обеспечивает create-once публикацию, что конкурирующие записи, повторы, обрывы сети и восстановление работают. Поэтому 07 и 08 остаются проектом [П], а изменение реального дневника backend'ом запрещено, пока приёмочные тесты ниже не пройдены и их результат не подписан Product Owner.

**Приёмочные тесты adapter spike и failure injection.** Выполняются на отдельном тестовом Drive-хранилище с синтетическими данными, не на дневнике. Каждый тест — автоматический, с логом и итогом в отчёте spike.

| ID | Что проверяем | Критерий прохождения |
|---|---|---|
| ST-01 | Create-once по заранее выделенному file ID (§2.2): N параллельных писателей в один слот общей цепочки | ровно один успех, остальные получают отказ «слот занят» и идут дальше по цепочке; после 1000 прогонов нет двух публикаций с одним sequence |
| ST-02 | То же для цепочки автосейва одной записи (07 §5.1) | ровно один слот на версию; проигравший автосейв повторяется в следующий слот без потери текста |
| ST-03 | Failure injection на каждом шаге таблицы §6: обрыв процесса и сети до, во время и после create | после перезапуска recovery приходит к одному из двух исходов — операция опубликована или безопасно не опубликована; Draft, история и outcome операции не потеряны |
| ST-04 | Две Entries одновременно создают одинаковые canonical name/alias | один победитель, второй — conflict с сохранённым Draft |
| ST-05 | Takeover/cancel между validate и publish | старый request не может дописать после fence |
| ST-06 | Повтор Save/Apply/Restore после потери ответа и после следующего успешного Save | повтор возвращает тот же outcome, дубля нет |
| ST-07 | Удалить derived map/cache и rebuild; холодный старт от checkpoint и от genesis | состояние совпадает с исходным; checkpoint с неверным hash игнорируется |
| ST-08 | Crash после consume Draft, затем новый Draft и поздний cleanup | новый Draft не удалён, старый не возвращается текущим |
| ST-09 | Внешняя правка JSON/Markdown, revoked OAuth, неполный backup/rebind | внешняя правка обнаружена и не принята молча; при отзыве доступа запись блокируется без порчи данных |
| ST-10 | Retention/permanent delete | удалённые media bytes не возвращаются из staged copies и audit snapshots. **[TASK-0005]** отложен до дизайна FQ-08 решением Product Owner (D1, 2026-12-06); destructive-операции запрещены до него |
| ST-11 | Нагрузка и метрики (OPS-008): задержка автосейва и Save, число файлов за типичный месяц, квоты Drive API, загрузка файла > 32 MiB в обход Cloud Run | цифры записаны в отчёт; Product Owner решает, приемлемы ли они. **[TASK-0005]** Save p50 3–7 с, p95 до ~9 с в зависимости от сети — пока приемлемо (D2, 2026-12-06) |

**Кто отвечает.** Spike — отдельная задача команды: номер выдаётся через общий реестр задач (TASK-0003), исполнитель назначается при её постановке. Код тестов и отчёт пишет исполнитель; второй агент проверяет, что тесты действительно воспроизводят сбои из таблицы; Product Owner подписывает отчёт. Только после подписи статус 07/08 меняется с [П] на утверждённый, и только после этого backend может менять реальный дневник.

Открытые gate: adapter spike, parser/time validators и destructive retention design по применимости. SQ-01 по вложениям и SQ-02 по NO_CHANGE закрыты. До их закрытия документ пригоден для review и декомпозиции, но не обещает готовый production commit protocol.

## 12. Уточнение 18.10.2026 — Discard / unlink готового Asset

При снятии связи Asset с записью, в том числе при Discard добавлений Draft, применяется одно правило: если снимаемая связь единственная, предложить удалить сам Asset; если есть другие логические связи, снять только текущую без предложения глобального удаления в этом flow. Удаление — только по явному подтверждению и означает soft delete в Asset Trash, не permanent delete. При отказе от удаления связь всё равно снимается, Asset остаётся в библиотеке; при отсутствии Active Entry links он виден в Unlinked.

Проверяются логические потребители по разным entryId во всех lifecycle-состояниях, в других Draft и связанных незавершённых операциях; исторические references других Entries не теряются. Несколько Revision/Draft одной и той же Entry не считаются отдельными записями; historical link той же Entry сам по себе не запрещает предложить soft delete, поскольку история/links сохраняются. При Discard рассматриваются только связи, реально исчезающие относительно восстанавливаемой Current: Asset, остающийся в Current, не является кандидатом на удаление из-за Discard. Проверка актуальна перед выполнением; при новой чужой связи выполняется только unlink. Состояние Unlinked по Active-счётчику не используется как доказательство единственности. Незавершённая операция с неизвестным исходом сначала требует reconciliation.

**[П, физический протокол]** Discard и действие над Asset используют согласованный mutation/revalidation path; сначала выясняется unknown Save, затем проверяются disappearing relations и остальные потребители. Durable результат выбора привязан к конкретным Draft/assetIds; retry не повторяет диалог и не удаляет другой Asset. Исчезновение Draft не разрешает позднему callback восстановить отменённую Entry. Soft delete не удаляет media bytes; permanent deletion остаётся отдельной явной операцией из Trash. Судьба upload, закончившегося после уже состоявшегося Discard, решена в [SQ-06](AI-Diary-Functional-Spec-v0.1.threads/04_FQ-08_discard-uploads/06_SQ-06_late-upload-completion-after-discard/00_thread.md). **История:** [FQ-08 — снятие связи / Discard](AI-Diary-Functional-Spec-v0.1.threads/04_FQ-08_discard-uploads/00_thread.md).

## 13. Уточнения по итогам adapter spike (TASK-0005)

**Статус:** [П, подтверждено spike] — внесено решением Product Owner D5 (2026-12-07); раздел станет утверждённым вместе со всем документом после подписи отчёта spike (D7). Отчёт: [result.md](../agent-team/tasks/active/TASK-0005_drive-adapter-spike/result.md), подробно: [findings.md](../agent-team/tasks/active/TASK-0005_drive-adapter-spike/evidence/findings.md), прогоны: `evidence/run-*.md`. Последний полный прогон на тестовом Drive — 46 PASS, 0 FAIL (ST-10 отложен).

### 13.1. Что spike добавил в протокол

1. **Кеш проверенного состояния обязателен.** Без него каждая команда перечитывала историю (Save ~15,6 с). Процесс держит проверенное состояние и голову цепочки и дочитывает только хвост; публикация строится на кеше, а отставший кеш обнаруживает create-once (проигранный слот → перечитать). Отказ проверки, принятый на кеше, перепроверяется на свежем состоянии.
2. **Маркеры в цепочке Draft** (LEASE и SAVED) — граница перехвата и Save; правки, набранные во время Save, перебазируются; автосейв на устаревшей эпохе или базе — Conflict, а не тихая потеря (07 §5.1).
3. **Идемпотентность (уточнение §4):** клиент хранит пару (operationId, fingerprint) до отправки. Вызов с тем же ID без fingerprint — только запрос статуса, ничего не публикует. Тот же ID с другим fingerprint — IDEMPOTENCY_MISMATCH, в том числе когда две попытки впервые регистрируют один ID одновременно (fingerprint сравнивается и после проигранной регистрации). Продолжить или провалить PREPARING-операцию может только её сессия (записана в Register) или текущий владелец записи.
4. **Checkpoint** принимается только с отметкой в hash-цепочке; N = 50 (07 §2.1). Сбой checkpoint не меняет исход команды; повтор захвата записи текущим владельцем не поднимает эпоху.
5. **Холодный старт** сверяет число файлов слотов цепочки с её головой (после перечитывания хвоста): удалённый средний слот — остановка, а не «история короче».

### 13.2. Известные ограничения и требования к production-адаптеру (D4)

Решение Product Owner 2026-12-07, [тред D4](../agent-team/tasks/active/TASK-0005_drive-adapter-spike/discussion/threads/01_d4-known-limitations.md). Модель угроз — случайная порча, синхронизаторы и чужие приложения; злоумышленник с доступом к Drive пользователя — вне модели.

| | Ограничение | Решение |
|---|---|---|
| Л1 | Удаление **последнего** файла цепочки неотличимо от «ещё не записан» — тихо пропадает последняя публикация; подмена содержимого последнего файла при тех же sequence/previous/nextSlot не видна обходу | **Gate перед записью backend'ом в реальный дневник:** «второй свидетель» в operational DB (ниже) и проверка корзины Drive (файл цепочки в корзине — тревога) |
| Л2 | Работающий процесс не видит внешней правки старых файлов до холодной проверки | Требование: полная проверка цепочки при старте процесса и периодически (вместе со сверкой индекса) |
| Л3 | Hash-цепочка — целостность, не подлинность: цепочку можно переписать целиком | Принятый риск; пересмотреть при общем доступе к папке дневника |

**Второй свидетель [П, уточнено по ревью S7].**

- Хранит **последнюю подтверждённую голову** общей цепочки: sequence, hash записи и binding `nextSlot`, — и такую же голову цепочки Draft каждой записи начиная с её `draftCursor` (очистка слотов до курсора — законна и тревогой не считается). Плюс копии байтов публикаций после последнего checkpoint — для восстановления.
- **Сравнение — по hash, а не по длине.** Цепочка в Drive должна содержать голову свидетеля как предка: запись с тем же sequence и тем же hash и binding. Длиннее — проверить предка и продвинуть свидетеля. Тот же sequence с другим hash, или короче, — тревога.
- **Порядок записи:** свидетель продвигается durable **после** подтверждённой публикации и **до** ответа клиенту COMMITTED. Если процесс упал между ними — свидетель отстаёт, Drive длиннее, предок совпадает — тревоги нет, повтор той же операции вернёт COMMITTED. Если DB недоступна — клиент получает «сохранение подтверждается», а не COMMITTED.
- **Неясный доступ** (403/5xx/тайм-ауты при проверке) — состояние UNKNOWN: запись приостановлена, проверка повторяется; выход «принять текущее состояние» в UNKNOWN не предлагается — нельзя принимать то, что не прочитано.
- Отставание или потеря самой operational DB тревогой не считается: свидетель заново строится от проверенной цепочки Drive.

**Реакция на тревогу — «мягкая остановка» (решение PO D4).** Блокируется только запись в затронутый дневник; чтение и локальный черновик клиента остаются. Порядок выхода:

1. **Автоматически:** вернуть файл из корзины Drive (тот же file ID, байты сверяются с hash). **Подтверждено ST-13 (run 7):** файл в корзине виден нашему приложению (`trashed=true` при scope `drive.file`), читается как обычно, create в тот же ID даёт 409 (create-once сохраняется), восстановление из корзины возвращает те же байты. Поэтому обход цепочки файла в корзине не замечает — обнаружение только листингом `trashed=true` в проверке свидетеля.
2. **Безвозвратно удалённый слот в тот же ID не восстановить.** ST-13 (run 7): create с ID безвозвратно удалённого файла Drive отклоняет (HTTP 400). Следствия: (а) в **цепочке Draft** записи — новая публикация в общей цепочке переводит `draftCursor` на новую цепочку слотов, восстанавливая текущий Draft из копии; запись продолжает работать, остальные не затронуты; (б) в **общей цепочке** нельзя продолжать: следующий слот после пропавшей головы привязан к мёртвому ID — запись в дневник возобновляется только через новую инкарнацию (шаг 4). Пока файл в корзине (обычно 30 дней), работает шаг 1.
3. **Решение владельца — пропал хвост цепочки Draft, или сам файл цел, но владелец решил не восстанавливать его содержимое:** «принять текущее состояние Drive» — показать, что теряется, сохранить отчёт о тревоге, сбросить свидетеля на голову Drive, возобновить запись; файлы ревизий не удаляются, потерянный текст можно вернуть обычным Save.
4. **Решение владельца — разрыв или подмена в середине, или восстановить ID нельзя:** сброс свидетеля разрыв hash/`nextSlot` не чинит. Выход — **новая инкарнация хранилища** (08 §2.1, rebind/bootstrap под maintenance), которую владелец запускает сам в интерфейсе: новый manifest/genesis, в который импортируется вся проверяемая история — префикс до разрыва и все достижимые и проверяемые записи после него (по копиям из DB и файлам Drive); то, что проверить нельзя, остаётся в карантинной папке и не удаляется. Ничего достижимого молча не отбрасывается; владелец видит список затронутых записей до подтверждения.

У каждой тревоги есть выход без разработчика (шаги 3 или 4); шаг 4 тяжелее, но всегда возможен.

**Приёмочные тесты production-адаптера (дополнительно к ST-01…ST-11):** тот же sequence с другим hash головы → тревога; падение между публикацией и записью свидетеля → без тревоги, повтор возвращает COMMITTED; удаление последнего слота в корзину → обнаружено листингом и восстановлено автоматически; безвозвратное удаление слота Draft → новая цепочка Draft без остановки остальных записей; безвозвратное удаление головы общей цепочки → новая инкарнация; разрыв в середине → новая инкарнация сохраняет все проверяемые записи; неясный доступ → UNKNOWN без предложения «принять»; тревога в цепочке Draft одной записи не блокирует остальные записи.

### 13.3. Чего spike не доказывает

Spike — упрощённый Python-эксперимент (нет APPLY/RESTORE/NO_CHANGE, каталог упрощён, один аккаунт и регион). Production-адаптер должен заново пройти ST-01…ST-11 (кроме отложенного ST-10) и механизмы §13.2 до записи в реальный дневник.
