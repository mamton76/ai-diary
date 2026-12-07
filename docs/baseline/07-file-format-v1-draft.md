# AI Diary — проект файлового формата v1

**Дата:** 18.10.2026  
**Статус:** технический проект [П]. **2026-12-05 Product Owner принял его как проект для spike Drive-адаптера** (TASK-0002/S6); окончательное утверждение — после подписанного отчёта spike ST-01…ST-11 (08 §11). Не утверждённый baseline и не применённая migration.  
**Идентификатор примеров:** 1.0.0-draft.1. Наличие слова v1 в заголовке не меняет formatVersion существующего дневника.

## 1. Что уже принято и что предлагает этот документ

Принятые пользовательские правила остаются в [функциональном ТЗ](AI-Diary-Functional-Spec-v0.1.md). Здесь предлагается их физическое представление. [Протокол Save](08-save-recovery-design.md) описывает публикацию и recovery. [Проверяемый пример](examples/file-format-v1/save-with-new-tag.json) содержит состояния до и после Save.

| Основание | Уже принято | Предлагаемая конкретизация |
|---|---|---|
| INV-01, STO-01/02, AQ-DATA-001/009 | User-owned files — durable truth; backend — coordinator; первый срез без обязательной DB/search | JSON + Markdown + originals; восстанавливаемая карта актуальных объектов |
| INV-02/03/04, ENT-01–08 | Один durable Draft; immutable Revision; autosave без Revision и таймерного commit | Полные snapshots; независимые content и operational metadata |
| FQ-01 | Save/Apply/Restore сразу фиксируют Revision; два узких AI auto-apply случая сохраняются | Общий commit path с разными command kind |
| FQ-02 | Merge — catalog redirect, без переписывания history/Draft | Версионированный snapshot каталога с mergedInto |
| FQ-04 | Уникальность names/aliases без регистра, включая резервирование deleted labels; #_name; suffix | Pending tag definitions и unlink intent в Draft; validation при публикации |
| AQ-DATA-003/004 | Lease + base revision + provider condition где доступно; без silent overwrite | Fenced publication и внешние изменения через reconciliation |
| AQ-DATA-005/007 | Managed/external Assets; без media versioning; readable files | Asset identity отдельно от Entry; bytes вне content snapshots |
| AQ-DATA-006 | Общая версия storage, явные последовательные migrations | Один formatVersion; смена только через maintenance/backup/validation |

Исходный срез Git: c959b9bd15312dee1535e0e51cec54400ccc68e4, ветка docs/requirements-baseline. Проверены functional/screens specs и canonical решения AQ-DATA-001/002/003/004/005/006/007/009/010, FQ-01/02/03/04. Старые сводки про часовой auto-commit уступают решениям 04.10/18.10.

Приложенные File Storage Structure, File Storage Structure with calendar projection и Project Overview использованы как исходные эскизы папок/JSON/Markdown. Старый architecture_updated.md с Android/Firebase не считается выбранной архитектурой новой версии.

Новые layout, имена полей, способ публикации и алгоритмы ниже имеют статус **[П]**. Не считать этот документ выбором пользователя по открытым частям FQ-06/07/08; FQ-05 решён (SQ-01…SQ-09). Правила времени события (сериализация, границы, смешанная точность, пояса) приняты в FQ-05 и описаны в §4.1 и §13–18.

## 2. Представление данных

JSON — UTF-8, Markdown — UTF-8. JSON timestamps технических событий — RFC 3339 с offset/UTC. В примерах использован UTC; дата события не выводится из времени создания файла.

Stable IDs не зависят от title, имени тега, даты события и Drive file ID. Отдельно существуют entryId, revisionId, draftId, tagId, typeId, assetId, operationId. provider object ID принадлежит adapter layer.

Предлагаемый layout, а не требование создать все папки в E0:

~~~text
AI-Diary/
  _system/
    storage_manifest.json
    commits/                  # публикации и fencing, authoritative
    checkpoints/              # снимки карты ресурсов, опубликованные в цепочке
    operations/<operationId>/ # durable input и результаты попыток
    presets/
  _formats/                   # схемы поставляемого formatVersion
  entries/YYYY/MM/YYYY-MM-DD__<entryId>/
    ENTRY.json                # удобное текущее представление
    entry.md                  # удобный текущий committed текст
    states/<stateId>/ENTRY.json
    revisions/<revisionId>/
      revision.json
      text.md
    draft/
      DRAFT.json              # представление текущего durable Draft
      entry.md
      slots/<NNNNNN>/         # собственная цепочка автосейва записи, create-once
        DRAFT.json
        entry.md
    links/
  catalogs/
    tags/snapshots/<catalogVersion>/tags.json
    tags/tags.json            # удобное текущее представление
    tag-types/
    audit/
  assets/<assetId>/
    ASSET.json
    original/                 # только managed
  inbox/YYYY/MM/<captureId>/  # CaptureItem: CAPTURE.json, original, source metadata
  trackers/<trackerId>/
    versions/<version>.json
    events/<eventId>.json
  routines/
  runs/
  proposals/
  indexes/                    # derived, не обязательны на первом срезе
  exports/
  backups/
  migrations/
  trash/
~~~

**[Д, 16.11.2026]** Сохраняется раскладка живого дневника `entries/YYYY/MM/YYYY-MM-DD__<entryId>/`: год, месяц и дата — дата события на момент создания записи (без даты — дата создания), `entryId` стабилен. При исправлении даты события папка не переносится и не переименовывается; дата в имени — подсказка для навигации, актуальная дата — в Revision. Существующие папки не мигрируются ([07/Q-01](07-file-format-v1-draft.threads/01_entry-folder-layout/00_thread.md)). Пути в примере и схеме пока используют упрощённое `entries/entry_demo/`; обновляются в TASK-0002/S4. Archive/Trash в этом проекте меняют lifecycle, а не обязаны физически переносить папку во время Save.

### 2.1. Где находится актуальная истина

Многофайловая запись не становится согласованной от того, что каждый файл валиден отдельно. Поэтому проект предлагает immutable snapshots + общую запись публикации:

- опубликованное состояние определяется последним валидным непрерывным префиксом commit chain;
- commit ссылается на полные snapshots изменённых объектов и их hashes;
- Entry state и catalog state, перечисленные в одном commit, становятся видимыми вместе;
- подготовленные файлы без публикации не являются committed Revision/активным catalog tag;
- ENTRY.json, entry.md, draft/DRAFT.json, draft/entry.md и tags.json по удобным стабильным путям — **materialized views**, которые можно восстановить из опубликованных snapshots;
- application repository всегда читает согласованный префикс публикаций, даже если materialized views ещё обновляются;
- **[П, TASK-0002]** автосейв Draft **не** идёт через общую цепочку: у каждой записи своя цепочка create-once слотов `draft/slots/NNNNNN/` (§5.1). Общая цепочка публикует только Create, Save, Apply, Restore, AI commit, Discard Draft, lifecycle, каталог, CaptureItem, внешние изменения и checkpoint;
- **[П, TASK-0002; N уточнён TASK-0005]** каждые N публикаций (**N = 50** — решение Product Owner D3 от 2026-12-06 по метрикам spike; при 1000 холодный старт без checkpoint занимал бы минуты) публикуется checkpoint: полная карта ресурсов на sequence N и binding следующего слота. Checkpoint описывает состояние **после** публикации с sequence N и ссылается на неё по hash (`publicationRef`) и на binding слота N+1; сам checkpoint записывается create-once в `_system/checkpoints/` и затем отмечается в цепочке более поздней публикацией вида CHECKPOINT — без обратной ссылки по hash из публикации N (иначе цикл hash). **[П, TASK-0005]** Отметка обязательна: checkpoint принимается только если в hash-цепочке есть его отметка с hash файла checkpoint; неотмеченный или с другим hash игнорируется (иначе подделанный checkpoint с верной ссылкой на публикацию N принимался бы). Сбой при создании checkpoint или отметки не меняет исход команды, ради которой он создавался. Холодный старт без кеша: взять checkpoint с наибольшим N, проверить, что публикация N существует и её hash совпадает с `publicationRef`, а все `resources` разрешаются по hash; затем replay от слота N+1 по `nextSlot` до хвоста. Не прошедший проверку checkpoint игнорируется, берётся предыдущий, в крайнем случае — genesis. Старые commit records не удаляются;
- standalone reader также должен учитывать commit chain. Просто открыть entry.md можно для чтения текста, но он может отставать от последней публикации.
- **[Д, 16.11.2026]** Удобная копия `entry.md` (и `draft/entry.md`) начинается с YAML-шапки: заголовок, дата и время события, пояс, теги текущими названиями; затем текст. `revisions/<id>/text.md` остаётся чистым текстом Revision; хеши и сравнение NO_CHANGE считаются по нему ([07/Q-02](07-file-format-v1-draft.threads/02_readable-entry-md/00_thread.md)).

Это **явное изменение старого эскиза**, где ENTRY.json и entry.md выглядели независимыми текущими canonical файлами. Authoritative данные остаются в user-owned storage, а не переезжают в backend DB. Принятие такой физической организации ещё не объявляется принятым baseline.

Materializer не является новым writer доменной истины. Только fenced materializer обновляет views; он записывает source publication sequence/hash. При отсутствии гарантии условной записи adapter не должен держать параллельные materializers одного view. Внешнее изменение view сохраняется для reconciliation до любых исправлений, а не затирается как обычный устаревший cache.

### 2.2. FileRef и проверка целостности

FileRef содержит path относительно storage root и SHA-256 **точных bytes**. Никакого неявного reformat JSON или смены line endings после вычисления hash. JSON request fingerprint вычисляется отдельным версионированным codec; это не произвольный stringify map.

Пример:

~~~json
{
  "path": "entries/entry_demo/revisions/rev_demo_2/revision.json",
  "sha256": "64 lowercase hexadecimal characters"
}
~~~

Это иллюстрация формы; реальные hashes находятся в JSON-примере. Запрещены absolute paths и выход через '..'. Обязательность существования target зависит от роли ссылки: current content и pending operation payload должны существовать; consumedDraftRef и вытесненные Draft refs в старых control records являются evidence об уже очищенном snapshot и не требуют бессрочного сохранения его текста. В Drive имя файла не считается уникальным ключом: adapter хранит/передаёт object locator и проверяет identity/hash. Поле nextSlot у publication дополнительно содержит provider binding для следующего create-once slot; оно durable, а не только cache.

## 3. Entry state

Entry state описывает identity и lifecycle, а содержимое берётся из Revision либо текущего Draft.

| Поле | Смысл |
|---|---|
| formatVersion, schema | Общая версия, entry-state |
| entryId, stateId | Identity Entry и конкретного immutable state |
| createdAt | Системное создание Entry, не event date |
| lifecycle | Предложенный enum ACTIVE / ARCHIVED / TRASH |
| currentRevisionId | null до первого Save |
| currentRevisionRef | FileRef либо null |
| committedUpdatedAt | Последний content commit; null до него; autosave не меняет |
| origin | `{kind: USER \| SYNTHETIC, syntheticType}`; у синтетической записи обязателен тип, например `digest` (AI-19, AI-034); задаётся при создании и не меняется |
| draftCursor | Binding слота цепочки Draft, с которого читается текущий Draft (§5.1), и `maxEpoch` — наибольшая эпоха, встреченная в цепочке до курсора (0, если не было); заменяет прежний draftRef |
| pendingOperationId | Текущая незавершённая commit-операция либо null |
| provenanceRefs | Raw/source references; не редактируются обычным Entry editor |

Title, eventTime, tagIds и assetIds не дублируются как самостоятельная истина в Entry state. API может собирать denormalized view для списка. Это устраняет случай, когда metadata Entry от одной версии, а текст — от другой.

У новой Entry после Create уже есть identity/state и durable Draft, currentRevisionId=null. Create — публикация вида CREATE в общей цепочке: она создаёт Entry state с `origin` и `draftCursor` на первый слот цепочки Draft; сам первый Draft пишется уже в цепочку записи. Нулевая фиктивная Revision не создаётся. Lifecycle/audit mutation создаёт новый Entry state, но не content Revision. Restore из Trash не равен Restore Revision. **[Д, 18.10]** Restore из Trash всегда устанавливает lifecycle=ACTIVE, включая ранее Archived; currentRevisionId/ref, history и draftCursor (текущий Draft) сохраняются. Предыдущее состояние может оставаться в audit, но не определяет target Restore. [FQ-08/SQ-01](AI-Diary-Functional-Spec-v0.1.threads/04_FQ-08_discard-uploads/01_SQ-01_restore-lifecycle/00_thread.md). Permanent-delete policy остаётся FQ-08.

## 4. Полный content snapshot и Revision

Content содержит:

| Поле | Представление |
|---|---|
| title | string, пустой title допускается |
| eventTime | from, optional to, timeZone; без подстановки полуночи |
| textRef | FileRef на text.md / entry.md |
| tagIds | Unique IDs; связи задаются ими, не текстовыми hashtags |
| assetIds | Unique Asset IDs; без копирования media bytes |

Revision дополнительно содержит revisionId, entryId, sequence, previousRevisionId, operationId, origin и provenance. Origin — USER_SAVE / AI_APPLY / HISTORY_RESTORE / AI_INITIAL_NORMALIZATION / AI_EXISTING_TAGS / EXTERNAL_FILE_CHANGE. У Restore есть restoredFromRevisionId; previousRevisionId указывает на Current перед Restore, поэтому история остаётся линейной.

Revision snapshot immutable. sequence присваивается при согласовании с актуальным Current. Подготовленный candidate не попадает в History до публикации; при неудаче он не считается дополнительной Revision.

Исторические tagIds сохраняются. Current lookup разрешает mergedInto и дедуплицирует canonical IDs; физический snapshot не меняется. Как именно показывать исторические tag labels/color — отдельная ещё открытая policy, не выводить её из текущего tags.json.

### 4.1. Время

Предлагаемый сохранительный codec:

~~~json
{
  "from": {"date": "2026-10-18", "time": null},
  "to": null,
  "timeZone": "Europe/Belgrade",
  "uncertainties": []
}
~~~

Draft может иметь from=null; ручной Save требует корректной from.date. Неизвестная дата raw/AI input сохраняется как uncertainty с исходными evidence, а не выдуманной датой. **[Д, 15.11]** `uncertainties` — список объектов `{field, kind, evidence}`; минимальная точность для Save — день, приблизительная дата помечается `kind: approximate` ([FQ-05/SQ-07](AI-Diary-Functional-Spec-v0.1.threads/05_FQ-05_period-overlap/07_SQ-07_time-precision-serialization/00_thread.md)). Отдельные instant/offset поля не хранятся; сравнение при разных поясах — по местной дате и времени записи, сортировка — по моменту, вычисленному из `date`, `time` и `timeZone` ([FQ-05/SQ-09](AI-Diary-Functional-Spec-v0.1.threads/05_FQ-05_period-overlap/09_SQ-09_timezone-comparison/00_thread.md)). Validation policy первой normalization: минимальная точность — день, приблизительность — `approximate` с непустым evidence; если основания нет — местная дата получения с `kind: inferred` и evidence, называющим источник ([FQ-05/SQ-08](AI-Diary-Functional-Spec-v0.1.threads/05_FQ-05_period-overlap/08_SQ-08_date-without-evidence/00_thread.md)) ([FQ-05/SQ-07](AI-Diary-Functional-Spec-v0.1.threads/05_FQ-05_period-overlap/07_SQ-07_time-precision-serialization/00_thread.md)). **[Д, 18.10]** Фильтр по периоду включает интервальную Entry, если хотя бы часть её EventTimeRange пересекается с выбранным периодом; не требуется попадание начала или всего интервала внутрь фильтра. Например, поездка 1–10 июля видна при фильтре 5–7 июля. Одна Entry показывается один раз, независимо от количества пересекающихся дней. Это общее правило date filter; выбор календаря и связанные выборки используют ту же semantics при неизменном lifecycle scope. [FQ-05 — пересечение периодов](AI-Diary-Functional-Spec-v0.1.threads/05_FQ-05_period-overlap/00_thread.md). Mixed precision, включение последнего дня, DST, отсутствующий To и uncertain dates закрыты в SQ-04…SQ-07 ([FQ-05/SQ-07](AI-Diary-Functional-Spec-v0.1.threads/05_FQ-05_period-overlap/07_SQ-07_time-precision-serialization/00_thread.md)); интеграция календаря использует эти правила и не угадывает значения.

## 5. Durable Draft

Draft — полный snapshot с тем же content shape; максимальная текущая логическая копия одна на Entry.

Дополнительные поля:

- draftId, draftVersion (монотонный номер flush), baseRevisionId;
- updatedAt самого Draft, sessionId и mutationEpoch;
- pendingTags: новые определения с уже выделенными stable tagId, name, aliases, optional typeId, color;
- tagEditIntents: какие tagIds явно сняты через chip и какие обозначения были известны при снятии; re-add до Save отменяет intent;
- pendingUploads: durable upload IDs, filename, status и uploadRef на состояние upload/staging отдельно от готовых assetIds;
- nextSlot: binding следующего create-once слота цепочки Draft этой записи (§5.1);
- storageStatus здесь не заменяет факт успешной публикации Draft.

tagIds Draft могут ссылаться на pendingTags того же Draft. Таких тегов ещё нет в активном каталоге. При Save сохраняются те же выделенные IDs, но только после проверки namespace и успешного совместного commit. Конфликт не приводит к silent rebind на чужой tagId.

### 5.1. Autosave и crash consistency

**[П, пересмотрено в TASK-0002]** Автосейв публикует цельный snapshot в **собственную цепочку записи**, а не в общую цепочку дневника:

1. подготовить `draft/slots/NNNNNN/entry.md`, затем `DRAFT.json` со ссылкой на него по hash и с `nextSlot` — binding следующего слота;
2. create-once `DRAFT.json` по заранее выделенному file ID, как в общей цепочке (08 §2.1): два конкурирующих автосейва одной записи не могут занять один слот;
3. текущий Draft — последний **действительный снимок**, если идти от `draftCursor` Entry state по `nextSlot` (маркеры и устаревшие слоты пропускаются — правило ниже).

Entry state при автосейве не меняется; committedUpdatedAt/currentRevisionId остаются прежними. Save, Apply и Discard «потребляют» конкретный слот в общей публикации: `draftCursor` переносится на `nextSlot` потреблённого Draft, поэтому он перестаёт быть текущим. Слот, записанный после этого с устаревшим baseRevisionId или mutationEpoch, — конфликт, а не новый Draft поверх Save. Ownership/epoch проверяется при записи каждого слота.

Почему так: при общей цепочке каждый сброс автосейва — отдельный create в Drive, сериализованный со всеми изменениями дневника. Это тысячи мелких commit-файлов, задержка Drive API на каждом автосейве и конкуренция разных записей за один слот. Проверяется adapter spike и метриками OPS-008.

**[П, подтверждено spike TASK-0005]** Граница между старыми и новыми автосейвами задаётся **маркерами в самой цепочке Draft**, а не номером слота, записанным в общей публикации (у цепочек нет общего порядка, а внутри цепочки Draft порядок задаёт create-once):

- при захвате записи (LEASE) новый владелец пишет в цепочку Draft маркер `{marker: LEASE, epoch}`. Слот старой эпохи действителен, если стоит до маркера новой; после — устаревший. Старая сессия, увидев маркер впереди, получает Conflict и не пишет: подтверждённый автосейв не теряется молча;
- после зафиксированного Save в цепочку пишется маркер `{marker: SAVED, rev}`. Снимок, записанный во время Save (до маркера) с baseRevisionId предыдущей ревизии, **явно перебазируется** на новую ревизию — набранный текст не теряется. Снимок на старой базе после маркера — Conflict («сохранено, перечитайте»);
- если процесс умер, не записав маркер, его пишет следующий автосейв или Save этой эпохи; `draftCursor` несёт наибольшую эпоху, встреченную до него, чтобы устаревание сохранялось после Save;
- автосейв проверяет маркеры и после обхода цепочки Draft перечитывает общее состояние: если ревизия сменилась, проверка повторяется.

**Формат [П, TASK-0005 по ревью S7].** Слот цепочки Draft — либо снимок `draft`, либо запись `draft-marker` (`$defs.draftMarker` в [core-record.schema.json](schemas/file-format-v1/core-record.schema.json)): `marker` = LEASE | SAVED, `mutationEpoch`, `revisionId` (обязателен для SAVED, null для LEASE), `writtenAt`, `nextSlot`; содержимого снимка в маркере нет. Курсор — `$defs.draftCursor` с обязательным `maxEpoch`. **Правило текущего Draft:** идти от курсора; маркер SAVED только запоминает свою ревизию; любой другой слот с `mutationEpoch` меньше наибольшей уже встреченной эпохи (начиная с `draftCursor.maxEpoch`) устарел; маркер LEASE поднимает эту эпоху; снимок годится, если его `baseRevisionId` — текущая ревизия, либо предыдущая, а маркер SAVED текущей ещё не встречен; текущий Draft — последний годный снимок. Сценарии правила — [draft-chain-cases.json](examples/file-format-v1/draft-chain-cases.json); пример Save содержит маркер SAVED после публикации; всё проверяется `tools/format-check/check_format.py`. Формат JSON Python-spike (поля `epoch`, `baseRev`) — упрощение эксперимента, не этот формат.

Стоимость (spike, ST-11): +1 файл на Save и +1 на захват записи. Подробности и тесты — [TASK-0005 findings](../agent-team/tasks/active/TASK-0005_drive-adapter-spike/evidence/findings.md).

Слоты до `draftCursor` и вытесненные слоты можно очищать, если на них не ссылается незавершённая операция; долго не сохраняемый Draft можно сжать CONTROL-публикацией, переносящей `draftCursor` на последний слот. Приложение не предлагает autosave history, и старые Draft payload не сохраняются как постоянный архив. Короткие leftovers после crash — GC/recovery, а не функция истории.

Rebuild сначала вычисляет актуальную карту объектов из общей цепочки (от checkpoint), затем для каждой записи находит текущий Draft по её цепочке слотов. Обязательная история Revision и текущий Draft при этом сохраняются.

Локальные bounded recovery snapshots остаются отдельной страховкой по STO-05 и не становятся серверной history.

### 5.2. Нормализация hashtags

Нормализатор получает замороженные content + pendingTags + unlink intents + catalog version + parserVersion. Он:

1. сохраняет произвольно набранные hashtags текстом без создания связей;
2. переводит распознанные mentions явно снятого тега в #_name, включая aliases и исходное написание;
3. исключает #_name из активных mentions и autocomplete;
4. проверяет remaining linked IDs с учётом catalog redirects;
5. дописывает только отсутствующие mentions одной строкой через пробел в конце, после пустой строки у непустого body;
6. повторное применение к тому же состоянию не меняет текст снова.

Удаление hashtag при оставшемся chip не снимает relation. Перестановка/переименование уже написанных mentions не выполняется. Правила сравнения обозначений и грамматика hashtag mentions приняты в FQ-04 (TAG-14, 08.11.2026); точная реализация распознавания (Unicode case-fold, regex, parserVersion) — техническая детализация с тестами. В примере используются однословные однозначные имена.

## 6. Каталог Tags / Types

Предлагается один полный JSON snapshot каталога на catalogVersion; aliases входят в Tag, отдельный aliases.json при наличии — derived lookup. Это исключает две независимые authoritative копии aliases.

Tag: tagId, name, aliases[], optional typeId, color, state (ACTIVE / DELETED / MERGED), mergedInto, createdAt, updatedAt. У MERGED обязательно mergedInto, у остальных null. Deleted labels резервируются без учёта регистра.

Все Create/Rename/Alias/Restore/Merge и pending Create при Save проверяются против актуального snapshot каталога внутри публикации. Две Entries могут готовиться параллельно; collision двух новых обозначений разрешается до публикации второго, без автоматического merge/rebinding.

Merge:

- survivor сохраняет type/color;
- name/aliases old переносятся с дедупликацией;
- old остаётся redirect;
- циклы запрещены; resolver обязан обнаруживать повреждение;
- при цепочке redirects допустимо разрешение до конечного survivor, без перезаписи history/Draft;
- audit — authoritative событие каталога;
- catalog mutation не создаёт content Revision связанных Entries.

Сравнение без регистра принято. Конкретный Unicode case-fold codec и нормализация пробелов должны получить parser/normalization version перед runtime implementation; не подменять их текущим locale устройства.

TagType — пользовательский объект со stable typeId, не фиксированный system enum. Какие изменения/удаления Type допускаются при использовании, здесь не добавляется.

## 7. Assets и uploads

Asset: assetId, kind, name/filename, description, mimeType, size/dimensions/duration если известны, createdAt, provenance, lifecycle, original.

original.mode:

- MANAGED: provider-independent object reference на original bytes в user-owned storage;
- EXTERNAL: provider/URL/external locator; bytes могут оставаться у провайдера.

Preview/thumbnail — derived. Нет ожидания их генерации ради text Save. Внешняя недоступность не даёт права удалить original или считать внешний URL управляемой копией.

Entry Revision хранит assetIds. Asset metadata меняется отдельно; media versioning не вводится. Permanent delete сохраняет tombstone и удаляет managed bytes/preview по принятой policy. История Entry не обещает восстановить удалённые bytes.

**[Д, 18.10.2026, [FQ-03/SQ-01](AI-Diary-Functional-Spec-v0.1.threads/02_FQ-03_reliable-save/01_SQ-01_upload-before-save/00_thread.md)]** Save недоступен, пока хотя бы одно оставленное вложение имеет неразрешённый статус: выбрано, загружается, проверяется, ошибка или требуется повторный выбор файла. Для продолжения нужно завершить загрузку/проверку, повторить её либо явно убрать вложение. Все оставленные attachments должны быть готовы к включению в Revision; для managed файла это подтверждённый original, для external — сохранённый валидный reference без обязательного скачивания original. Генерация thumbnail/preview не блокирует Save. До начала commit текст продолжает autosave в Draft.

Draft сохраняет весь состав вложений: связи с готовыми Asset, pending upload IDs, имена файлов, статусы и ссылки на durable upload/staging records. Успешно загруженные originals сохраняются в user-owned storage и остаются достижимыми из Draft до завершения Save или явного действия пользователя; уход со страницы и повторное открытие не должны терять вложения. Pending запись не исчезает при ошибке или перезапуске. Bytes, ещё не полученные хранилищем, не выдаются за durable: если продолжить upload автоматически нельзя, Draft сохраняет attachment intent и показывает «Выберите файл повторно». Удалять staging/original, на который ссылается актуальный Draft или незавершённая операция, нельзя.

**[П, физическое представление]** pendingUploads содержит uploadId, filename, status (SELECTED / UPLOADING / VERIFYING / FAILED / NEEDS_FILE) и uploadRef на durable upload record. upload record связывает uploadId, Entry/Draft, original staging locator, доступные metadata и подтверждённый progress. Resume credentials не включаются в переносимый JSON как открытые секреты. После готовности original и публикации Asset reference очередной согласованный snapshot Draft переносит intent в content.assetIds; это не content Revision. Callback upload не перезаписывает более новый текст/Draft и проверяет актуальную связь с Draft/ownership. Для готового Asset после Discard применяется принятое условное предложение soft delete, описанное ниже; cleanup orphaned partial upload — через 7 дней после утраты последней удерживающей связи (FQ-08/[SQ-05](AI-Diary-Functional-Spec-v0.1.threads/04_FQ-08_discard-uploads/05_SQ-05_orphaned-partial-upload-cleanup/00_thread.md)); late completion после Discard — по [SQ-06](AI-Diary-Functional-Spec-v0.1.threads/04_FQ-08_discard-uploads/06_SQ-06_late-upload-completion-after-discard/00_thread.md): Draft не восстанавливается, к готовому Asset применяется сохранённый выбор пользователя из Discard.

**[Д, 18.10]** При снятии связи Asset с записью, в том числе при Discard добавлений Draft, применяется одно правило: если снимаемая связь единственная, предложить удалить сам Asset; если есть другие логические связи, снять только текущую без предложения глобального удаления в этом flow. Удаление — только по явному подтверждению и означает soft delete в Asset Trash, не permanent delete. При отказе от удаления связь всё равно снимается, Asset остаётся в библиотеке; при отсутствии Active Entry links он виден в Unlinked.

Проверяются логические потребители по разным entryId во всех lifecycle-состояниях, в других Draft и связанных незавершённых операциях; исторические references других Entries не теряются. Несколько Revision/Draft одной и той же Entry не считаются отдельными записями; historical link той же Entry сам по себе не запрещает предложить soft delete, поскольку история/links сохраняются. При Discard рассматриваются только связи, реально исчезающие относительно восстанавливаемой Current: Asset, остающийся в Current, не является кандидатом на удаление из-за Discard. Проверка актуальна перед выполнением; при новой чужой связи выполняется только unlink. Состояние Unlinked по Active-счётчику не используется как доказательство единственности. Незавершённая операция с неизвестным исходом сначала требует reconciliation.

Soft delete сохраняет metadata/tombstone и исторические references; физические original bytes не стираются этим выбором. Файлы актуальных Draft/операций защищены до разрешения соответствующего flow. Cleanup неполных staging — 7 дней ([SQ-05](AI-Diary-Functional-Spec-v0.1.threads/04_FQ-08_discard-uploads/05_SQ-05_orphaned-partial-upload-cleanup/00_thread.md)); Asset Trash без автоматического срока ([SQ-04](AI-Diary-Functional-Spec-v0.1.threads/04_FQ-08_discard-uploads/04_SQ-04_asset-trash-retention/00_thread.md)); late completion — [SQ-06](AI-Diary-Functional-Spec-v0.1.threads/04_FQ-08_discard-uploads/06_SQ-06_late-upload-completion-after-discard/00_thread.md); отсутствие Active links не разрешает destructive GC. **История:** [FQ-08 — снятие связи / Discard](AI-Diary-Functional-Spec-v0.1.threads/04_FQ-08_discard-uploads/00_thread.md).

## 8. Raw / AI / audit / integrations

| Объект | Предложенное размещение и обязательный смысл |
|---|---|
| CaptureItem (CAP-013) | `inbox/YYYY/MM/<captureId>/CAPTURE.json`: source, sourceId, idempotencyKey (повторная доставка того же source identity не создаёт дубль), receivedAt, sourceTimestamp, ссылка на оригинал и source metadata, состояние обработки INBOX / PROCESSED с entryId и operationId. Оригинал неизменяем; PROCESSED выставляется только успешным Save; один CaptureItem — максимум одна Entry. Не обязан быть нулевой committed Revision |
| Routine | routines/<routineId>/versions/...; system presets отдельно; exact schema FQ-07 |
| Run / AIResult | runs/<runId>/run.json — источник истины: input Revision и хеш контекста, routine/version или system workflow id, model/provider фактически использованные, параметры, validation, status, ошибка без содержимого записей, время, токены и стоимость; AIResult — отдельный файл рядом; debug/ — только при включённом debug; failed/non-mutating тоже сохраняются; индекс в БД пересобирается из этих файлов ([AQ-AI-003](04-open-questions.threads/62_AQ-AI-003_run-records/00_thread.md)) |
| Proposal | proposals/<proposalId>/proposal.json: kind (DIGEST / ENTRY_CHANGE / TRACKER_EVENTS), runId, baseRevisionId, resultRef, status OPEN / ACCEPTED / PARTIALLY_ACCEPTED / REJECTED / EXPIRED, remindersSent, expiresAt, durable resolution. Устаревший дайджест можно принять позже (AQ-AI-011/SQ-02) |
| Tracker (AQ-AI-010) | `trackers/<trackerId>/versions/<n>.json`: тип (журнал событий, шкала, счётчик, прогресс), lifecycle, период, цель, инструкции разбора, политика вопросов; новая версия не пересчитывает историю автоматически |
| Tracker event (AI-036) | `trackers/<trackerId>/events/<eventId>.json`: canonical-данные с provenance — версия трекера, значение, дата в поясе, origin AI / USER, подтверждено ли, confidence, источник (entryId + revisionId) или ответ на вопрос, runId, состояние ACTIVE / SUPERSEDED / DELETED; сверка ревизий сохраняет eventId |
| Apply receipt | Ссылка operationId → созданная Revision; proposal resolution публикуется вместе с Revision |
| Catalog/lifecycle audit | Snapshot/small event в той же публикации, без лишней content Revision |
| Calendar projection | Derived mapping/checkpoint, повторяемая доставка committed Current |
| Query/index/cache | Derived, при удалении восстанавливаются; первый MVP может обходиться без них |

### 8.1. Входы операций (operationInput)

**[П, TASK-0005/S6]** Вход операции фиксируется один раз до публикации и не меняется под тем же operationId (08 §4). Три вида с общими `schema: operation-input`, `operationId`, `kind`:

| Вид | kind | Чем согласуется | Что публикует |
|---|---|---|---|
| Содержимое Entry | SAVE, APPLY, RESTORE, AI_INITIAL_NORMALIZATION, AI_EXISTING_TAGS, DISCARD_DRAFT | lease записи (`mutationEpoch`), `baseRevisionId`, замороженный Draft | Revision или NO_CHANGE (§11) |
| Каталог тегов | TAG_CREATE, TAG_RENAME, TAG_SET_ALIASES, TAG_SET_STYLE, TAG_DELETE, TAG_RESTORE, TAG_MERGE | `baseCatalogVersion` + повторная проверка уникальности имён и aliases на актуальной голове цепочки (§6); lease записи не нужен | новый snapshot каталога и audit, без content Revision записей |
| Lifecycle записи | ARCHIVE, UNARCHIVE, TRASH, RESTORE_FROM_TRASH | `baseStateId`, ожидаемый `expectedLifecycle`, `mutationEpoch`; нет незавершённой операции над записью | новый Entry state и audit, без content Revision |

Для каталога `normalizationVersion` фиксирует версию правил сравнения имён (case-fold, пробелы), чтобы повтор не дал другой результат из-за смены правил. TAG_MERGE требует `mergeIntoTagId`, остальные виды — `null`. RESTORE_FROM_TRASH всегда даёт ACTIVE (FQ-08/SQ-01). Permanent delete сюда не входит: открытая часть FQ-08. Примеры: `examples/file-format-v1/records/operation-input-catalog-merge.json`, `operation-input-lifecycle-trash.json`.

Не создавать пользовательский факт только в operational DB. Job queue execution bookkeeping может жить отдельно, но вход/результат/решение пользователя и committed provenance должны восстанавливаться из storage.

Глобальный publication journal не должен случайно хранить удалённые media bytes или полные копии transient Draft навсегда. Политики permanent delete/retention старых object snapshots и audit требуют отдельной FQ-08 проработки до реализации destructive commands.

## 9. Обновление старых эскизов

| Старый пример | Актуальное требование / проект |
|---|---|
| status=processed у Entry | Lifecycle отдельно; processing принадлежит Run/Proposal |
| rawRevisionId как обязательная Revision 000 | Raw/provenance отдельно; первая committed Revision возникает по разрешённому commit path |
| Title/time/tags как независимая копия в ENTRY.json | Content в полном Draft/Revision; Entry state ссылается на него |
| Alias map и tag aliases как две истины | Один snapshot каталога; lookup derived |
| Номер папки raw/AI/user определяет смысл | Stable revisionId + origin/provenance; линейный sequence |
| Revision по часу бездействия | Отменено; autosave только Draft |
| Draft только в backend operational state | Durable полный Draft в пользовательских файлах |
| Удобные текущие файлы можно обновлять по очереди | В предлагаемом протоколе публикация определяет coherent state, views восстанавливаются |

Старые приложенные документы не изменяются и не удаляются этим проектом.

## 10. Границы готовности

**Статус по ревью PR #13:** зелёная проверка `tools/format-check` подтверждает только внутреннюю согласованность схемы, примера и цепочки; безопасность изменения реальных данных доказывают только приёмочные тесты spike ST-01…ST-11 (08 §11). До их прохождения и подписи Product Owner документ остаётся проектом [П].

Собран конкретный проект core records и Save-пример; это не полный production schema registry всего продукта. Машинная схема проверяет Entry/Draft/Revision/TagCatalog/Operation/Publication, а также (TASK-0002) CaptureItem, Asset, Proposal, Run, Tracker, Tracker event и Checkpoint. Проверка комплекта: `python3 tools/format-check/check_format.py` — схема, hashes, цепочка, replay фаз и негативные случаи. Limits, auth, API endpoints и destructive lifecycle contracts требуют своих завершённых спецификаций; operationInput описан для трёх групп команд (§8.1): над содержимым Entry, над каталогом тегов и lifecycle записи.

Перед первым настоящим storage v1: закрыть пользовательские вопросы, проверить Drive publication primitive, дописать domain validators, провести failure injection и migration dry run на копии. Существующий storage не мигрируется этим коммитом.

## 11. Manual Save с результатом NO_CHANGE — решение 18.10.2026

Manual Save, при котором итоговое сохраняемое content совпадает с текущей committed Revision, завершает эквивалентный Draft без новой Revision. Возвращается NO_CHANGE со ссылкой на существующую Revision; committedUpdatedAt и content History не меняются. Consume именно этого Draft и результат операции фиксируются durable с обычными ownership/base/idempotency checks. У новой Entry без Current первый успешный Save создаёт первую Revision. Согласованное создание Revision при Apply/Restore сохраняется.

Перед сравнением проверяются актуальные lease/base, готовность вложений и выполняется принятая нормализация mentions. Сравниваются title и итоговый text точно, EventTimeRange со всеми сохранёнными датами/временем/точностью/timezone, набор canonical tagIds после разрешения redirects и набор assetIds. Порядок IDs не является изменением содержимого в текущей версии без ручной сортировки вложений. Текстовые пробелы, переносы строк и регистр не игнорируются; case-insensitive lookup тегов не означает case-insensitive сравнение текста. Служебные draftId/draftVersion/updatedAt, session/lease/operation metadata, file paths и Drive IDs в content equality не участвуют. Сами media bytes заново не сравниваются: Entry меняет ссылки по assetId, а Asset metadata/original имеют отдельный контракт.

**[П, формат receipt]** Operation.status=NO_CHANGE; result.revisionId/revisionRef указывают на уже существующую Current, consumedDraftRef — на завершаемый snapshot. Новый Entry state имеет прежние currentRevisionId/ref и committedUpdatedAt, `draftCursor` на `nextSlot` потреблённого Draft и pendingOperationId=null. Общая publication записывает Entry state + operation receipt; новый Revision payload и лишний catalog tag не создаются. Это служебная публикация, а не content Revision. Повтор возвращает исходный результат, даже если позднее появилась новая Current. **История:** [FQ-03/SQ-02](AI-Diary-Functional-Spec-v0.1.threads/02_FQ-03_reliable-save/02_SQ-02_no-change-save/00_thread.md).

## 12. Updated sort и Draft — решение 18.10.2026

Сортировка «По изменению» учитывает последние содержательные правки Draft ещё до Save: при текущем Draft используется его content updatedAt, без Draft — committedUpdatedAt Entry. Это производный effectiveUpdatedAt для сортировки, а не изменение committed metadata и не новая Revision. Повторный autosave неизменного содержимого, heartbeat и технический progress загрузки не поднимают Entry заново. После Discard/NO_CHANGE без Draft используется прежний committedUpdatedAt.

**[П, реализация]** Draft.updatedAt используется как время последней принятой содержательной правки; timestamps прогресса upload/heartbeat сохраняются отдельно в operational records. effectiveUpdatedAt вычисляется из current Entry/Draft, не является второй authoritative копией committedUpdatedAt. Для новой Entry берётся Draft.updatedAt, до первой правки возможен createdAt. Локальный несинхронизированный ввод не выдаётся за обновлённый durable Draft. **История:** [FQ-06 — Updated sort](AI-Diary-Functional-Spec-v0.1.threads/06_FQ-06_updated-sort/00_thread.md).

## 13. Собственная timezone события и default — решение 18.10.2026

Основное отображение Entry использует местные дату и время события в его сохранённом часовом поясе. При ручном создании пояс события по умолчанию берётся из настроек пользователя, если он там задан; иначе сохраняется прежний fallback на пояс устройства. Явно выбранный пояс события имеет приоритет над default. Пояс сохраняется в EventTimeRange записи; последующая смена пользовательских настроек не пересчитывает и не переписывает её местные дату/время или timezone. Если время суток отсутствует, оно не подставляется.

**[П, конкретизация формата]** eventTime.timeZone сохраняет выбранную для Entry зону; это значение не должно быть динамической ссылкой на текущие user preferences. Смена preference сама по себе не мигрирует eventTime старых snapshots и не создаёт content Revision. Уже сохранённый Draft также не получает новый default поверх выбранной зоны. DST-disambiguation решена в [FQ-05/SQ-07](AI-Diary-Functional-Spec-v0.1.threads/05_FQ-05_period-overlap/07_SQ-07_time-precision-serialization/00_thread.md); calendar bucketing принят в SQ-03, сравнение при разных поясах — по местному времени записи, [FQ-05/SQ-09](AI-Diary-Functional-Spec-v0.1.threads/05_FQ-05_period-overlap/09_SQ-09_timezone-comparison/00_thread.md); отдельные instant/offset поля в schema не добавляются — моменты вычисляются из местных значений и пояса. **История:** [FQ-05/SQ-02](AI-Diary-Functional-Spec-v0.1.threads/05_FQ-05_period-overlap/02_SQ-02_event-time-display/00_thread.md).

## 14. Calendar и местная дата события — решение 18.10.2026

Calendar относит Entry к местной дате события в сохранённой timezone самой записи. Событие «19 октября, 00:30, Токио» показывается на 19 октября, даже если в пользовательской timezone в этот момент ещё 18-е. Выбор дня/диапазона в Calendar открывает список с той же семантикой местных дат и принятым period overlap; индикатор и список используют одинаковый lifecycle scope. Смена пользовательской timezone не переносит сохранённые события между днями Calendar. Date-only сохраняется как дата без выдуманного времени.

**[П, реализация]** Производная календарная проекция должна сохранять собственные местные event dates с timezone каждой Entry; смена user preferences не переписывает source snapshots. Внутренние поля индекса/ключи группирования и точная mixed-precision/граничная semantics ещё не утверждены. Сравнение точных моментов в других явно временных запросах не подменяется этим правилом дневного Calendar. **История:** [FQ-05/SQ-03](AI-Diary-Functional-Spec-v0.1.threads/05_FQ-05_period-overlap/03_SQ-03_calendar-event-date/00_thread.md).

## 15. Timezone пользователя для rolling days — решение 18.10.2026

«Сегодня» и границы календарных rolling days Home определяются по сохранённому часовому поясу из настроек пользователя. При первоначальной настройке предлагается пояс устройства. Если обнаружено отличие пояса устройства от сохранённого пользовательского, приложение предлагает сменить настройку и применяет изменение только после подтверждения. Смена настройки может изменить текущее «сегодня» и период статистики, но не переписывает даты/время/timezone сохранённых событий и не переносит их между днями Calendar.

**[П, реализация]** User preference хранится отдельно от eventTime.timeZone snapshots. Изменение preference не является content edit всех Entries и не создаёт их Revision. Границы выбранного rolling period должны передаваться одинаково в count и query. Физическая schema/preferences path и остальная time-policy пока не утверждены. **История:** [FQ-05/SQ-01](AI-Diary-Functional-Spec-v0.1.threads/05_FQ-05_period-overlap/01_SQ-01_rolling-day-timezone/00_thread.md).

## 16. Entry без To — решение 18.10.2026

Отсутствие To у Entry означает одиночное событие на указанную From дату/время, без автоматического продолжения до текущего дня или в будущее. Если указана только дата, дневной Calendar и связанный date filter относят запись к этой местной дате без выдуманного времени суток. Если задано время, опорой служит указанный момент без придуманной длительности. Это правило не меняет односторонние границы query filter.

**[П, конкретизация формата]** Optional eventTime.to сохраняется отсутствующим/null по schema; derived queries не интерпретируют это как +infinity/now. Подставлять To=From или искусственный timestamp в source не требуется. Query filter без верхней границы остаётся другим объектом со своим прежним контрактом. Date-only/clock comparisons и включение последнего дня формализованы в SQ-05…SQ-07. **История:** [FQ-05/SQ-04](AI-Diary-Functional-Spec-v0.1.threads/05_FQ-05_period-overlap/04_SQ-04_missing-event-end/00_thread.md).

## 17. Включение date-only окончания — решение 18.10.2026

У интервала записи с From/To, заданными датами без времени, последний указанный день To включается целиком в пользовательском смысле. «Поездка 1–10 июля» видна и при выборе 10 июля. Date-only верхняя граница фильтра «по 10 июля» также включает весь указанный день. Сохранённые значения остаются date-only: фиктивные 00:00/23:59:59 в EventTimeRange не записываются.

**[П, реализация]** Внутренний алгоритм может строить производную исключающую верхнюю границу следующего календарного дня; это не требование менять сохранённый To или прибавлять фиксированные 24 часа к точному моменту. Local-day bounds, DST и mixed precision формализованы в [FQ-05/SQ-07](AI-Diary-Functional-Spec-v0.1.threads/05_FQ-05_period-overlap/07_SQ-07_time-precision-serialization/00_thread.md). Показ inclusive To в UI и optional date-only fields схемы сохраняются. **История:** [FQ-05/SQ-05](AI-Diary-Functional-Spec-v0.1.threads/05_FQ-05_period-overlap/05_SQ-05_date-only-end-inclusion/00_thread.md).

## 18. Date-only запись и clock filter — решение 18.10.2026

Запись с известной датой, но без времени суток, включается в фильтр по часам того же дня как возможное совпадение. Например, «18 октября» без времени попадает в «18 октября, 12:00–14:00». В результате сохраняется явная пометка «время не указано»; запись не получает выдуманные часы, длительность на весь день или новое content-значение.

**[П, реализация]** Возможное пересечение — derived query semantics, а не изменение source date/time precision. Count и результат query должны учитывать такой случай одинаково. Граничные точки, смешанные границы и DST формализованы в [FQ-05/SQ-07](AI-Diary-Functional-Spec-v0.1.threads/05_FQ-05_period-overlap/07_SQ-07_time-precision-serialization/00_thread.md), сравнение разных timezone — по местному времени записи, [FQ-05/SQ-09](AI-Diary-Functional-Spec-v0.1.threads/05_FQ-05_period-overlap/09_SQ-09_timezone-comparison/00_thread.md); schema не дополняется фиктивным временем, а date-only запись без To сопоставляется с фильтром по часам как возможное совпадение. **История:** [FQ-05/SQ-06](AI-Diary-Functional-Spec-v0.1.threads/05_FQ-05_period-overlap/06_SQ-06_date-only-clock-filter/00_thread.md).
