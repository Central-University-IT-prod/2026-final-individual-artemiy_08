# LOTTY A/B Platform — Документация продукта

[[_TOC_]]

---

## 1. Runbook запуска и проверки (B1)

### 1.1 Предусловия

| Категория       | Требование               | Примечание                            |
|-----------------|--------------------------|---------------------------------------|
| Docker Engine   | Версия 24+               | Должен поддерживать docker compose v2 |
| Docker Compose  | v2+ (docker compose CLI) | Оркестрация контейнеров               |
| Архитектура CPU | Поддержка linux/amd64    | Указан platform: linux/amd64          |
| Свободный порт  | 80                       | Пробрасывается 80:80                  |
| RAM             | ≥ 1–2 GB                 | Для Python API + PostgreSQL           |

Дополнительные внешние зависимости **не требуются**.

### 1.2 Переменные окружения

Все переменные задаются в `.env` файле, нужно `.env.example` -> `.env` и подставить необходимые значения:

| Переменная                           | Значение по умолчанию | Описание                                              |
|--------------------------------------|-----------------------|-------------------------------------------------------|
| `DB_HOST`                            | `postgres`            | Хост PostgreSQL                                       |
| `DB_PORT`                            | `5432`                | Порт PostgreSQL                                       |
| `DB_NAME`                            | `prod_final`          | Имя базы данных                                       |
| `DB_USER`                            | `postgres`            | Пользователь БД                                       |
| `DB_PASSWORD`                        | `postgres`            | Пароль БД                                             |
| `SECRET_KEY`                         | `secret_key`          | JWT ключ + соль для хэша                              |
| `ADMIN_EMAIL`                        | `admin@mail.ru`       | Email администратора (создаётся при первом запуске)   |
| `ADMIN_FULLNAME`                     | `Test Test`           | Полное имя администратора                             |
| `ADMIN_PASSWORD`                     | `123123123aA!`        | Пароль администратора                                 |
| `MAX_ACTIVE_EXPERIMENTS_PER_SUBJECT` | `10`                  | Макс. число активных экспериментов на одного субъекта |
| `SERIES_EXPERIMENT_LIMIT`            | `30`                  | Лимит серии экспериментов для cooldown                |
| `SERIES_LOOKBACK_DAYS`               | `30`                  | Период отсчёта серии (в днях)                         |
| `REST_COOLDOWN_DAYS`                 | `30`                  | Длительность «отдыха» после серии (в днях)            |
| `CHECK_INTERVAL_SECONDS`             | `30`                  | Интервал фоновой проверки guardrails (в секундах)     |

### 1.3 Команды запуска

```bash
# 1. Перейти в корень проекта
cd <путь_к_проекту>

# 2. Собрать и запустить
docker compose up -d --build

# 3. Проверка liveness (ожидается HTTP 200)
curl http://localhost:80/api/v1/health
# Ожидаемый ответ: {"status": "ok"}

# 4. Проверка readiness (ожидается HTTP 200 в течение 180 сек)
curl http://localhost:80/api/v1/ready
# Ожидаемый ответ: {"status": "ready"}
```

### 1.4 Порядок старта

1. Docker Compose запускает PostgreSQL и ждёт `pg_isready` (healthcheck).
2. Контейнер `api` стартует только после healthy-состояния PostgreSQL (`depends_on`).
3. `start.sh` выполняет `aerich init` / `aerich migrate` / `aerich upgrade` автоматически.
4. FastAPI стартует на порту `80` с `root_path=/api/v1`.
5. При старте создаётся admin-пользователь (если не существует).
6. Запускается фоновый `GuardrailChecker`.
7. `/ready` начинает отвечать `200` — система готова.

### 1.5 Остановка

```bash
docker compose down -v       # остановить + удалить данные (volumes)
```

---

## 2. Архитектура системы (B7)

### 2.1 Стек технологий

| Компонент       | Технология              | Обоснование                            |
|-----------------|-------------------------|----------------------------------------|
| Язык            | Python 3.12             | Быстрая разработка, богатая экосистема |
| Web-фреймворк   | FastAPI                 | Async, OpenAPI                         |
| ORM             | Tortoise ORM + asyncpg  | Async ORM для PostgreSQL               |
| Миграции        | Aerich                  | Автоматические миграции для Tortoise   |
| Аутентификация  | JWT (PyJWT)             | Stateless авторизация                  |
| DSL-парсер      | Lark (LALR)             | Таргетинг: парсинг правил участия      |
| Контейнеризация | Docker + Docker Compose | Воспроизводимость запуска              |
| БД              | PostgreSQL 16           | Надёжная реляционная СУБД              |

### 2.2 C4 Context — Уровень 1

![C4 Context Diagram](../assets/c4_context_L1.png)

> Диаграмма визуализирует основные акторы, границы платформы и взаимодействия.

### 2.3 C4 Container — Уровень 2

![C4 Container Diagram](../assets/c4_container_L2.png)

> Диаграмма визуализирует верхнеуровневую архитектуру взаимодействия контейнеров.

### 2.4 C4 Component — Уровень 3 (критичный путь decide → event → report/guardrail)

![C4 Component Diagram](../assets/c4_component_L3.png)

### 2.5 Карта репозитория (B7-8)

```
├── docker-compose.yml          ← Точка входа: запуск всей системы
├── Dockerfile                  ← Контейнер приложения (Python 3.12 Alpine)
├── requirements.txt            ← Зависимости Python
├── assets/
│   ├── c4_context_L1.png       ← C4 Context диаграмма (L1)
│   ├── c4_container_L2.png       ← C4 Container диаграмма (L2)
│   └── c4_component_L3.png       ← C4 Component диаграмма (L3)
└── src/
    ├── main.py                 ← FastAPI app: роутеры, health/ready, lifespan
    ├── manage.py               ← DI-контейнер: создание сервисов и репозиториев
    ├── start.sh                ← Entrypoint: миграции + запуск uvicorn
    ├── exceptions.py           ← Иерархия API-ошибок
    ├── pyproject.toml          ← Конфиг Aerich (миграции)
    ├── README.md               ← Архитектурная документация
    ├── .env.example            ← Пример переменных окружения
    │
    ├── api/                    ← HTTP-роутеры (тонкий слой)
    │   ├── __init__.py
    │   ├── decide.py           ← POST /decide — выдача значений флагов
    │   ├── events.py           ← POST /events — приём батча событий
    │   ├── event_types.py      ← CRUD типов событий (каталог)
    │   ├── experiments.py      ← CRUD эксперименты, жизненный цикл, ревью
    │   ├── flags.py            ← CRUD feature flags
    │   ├── guardrails.py       ← CRUD guardrails, история срабатываний
    │   ├── metrics.py          ← CRUD метрик (каталог)
    │   ├── reports.py          ← GET /reports/{id} — отчёты по экспериментам
    │   └── users.py            ← CRUD пользователей, назначение ролей, login
    │
    ├── services/               ← Бизнес-логика
    │   ├── DecisionService.py  ← Критичный: bucket-хеш, таргетинг, cooldown, idempotency
    │   ├── ExperimentService.py ← Жизненный цикл, ревью, валидации
    │   ├── EventService.py     ← Критичный: приём событий, дедуп, OOO-атрибуция
    │   ├── EventTypeService.py ← Управление каталогом типов событий
    │   ├── FeatureFlagService.py ← Управление флагами
    │   ├── GuardrailChecker.py ← ★ Критичный: фоновая проверка guardrails → автоматическая pause/rollback при превышении порогов
    │   ├── GuardrailService.py ← CRUD guardrails
    │   ├── MetricService.py    ← Управление каталогом метрик
    │   ├── ReportService.py    ← Критичный: отчёты, агрегация по вариантам
    │   └── UserService.py      ← Пользователи, аутентификация, хеширование
    │
    ├── core/                   ← Ядро / инфраструктура
    │   ├── config.py           ← Переменные окружения, Tortoise ORM конфиг
    │   ├── auth_helper.py      ← JWT-мидлвар, проверка ролей
    │   ├── jwt_service.py      ← Генерация/валидация JWT
    │   ├── password_hasher.py  ← Хеширование паролей (bcrypt)
    │   ├── error_handlers.py   ← Обработчики ошибок FastAPI
    │   ├── metric_aggregation.py ← ★ Единая функция подсчёта метрик
    │   ├── decision_index.py   ← Индекс решений для быстрой атрибуции
    │   ├── catalog_rules.py    ← Правила валидации из каталога событий
    │   ├── type_deserialize_value.py ← Десериализация значений флагов
    │   └── dsl/
    │       ├── grammar.txt     ← Lark-грамматика таргетинга
    │       ├── validator.py    ← Парсинг DSL → AST, валидация
    │       └── evaluate.py     ← Вычисление AST по атрибутам субъекта
    │
    ├── models/
    │   ├── __init__.py
    │   ├── db/                 ← Tortoise ORM модели (таблицы)
    │   │   ├── __init__.py
    │   │   ├── FeatureFlag.py  ← Флаг: key, default, type
    │   │   ├── Experiment.py   ← Эксперимент: uuid, flag, status, version, ...
    │   │   ├── Variant.py      ← Вариант: name, value, weight, is_control
    │   │   ├── Decision.py     ← Решение: decision_id, subject_id, flag_key, ...
    │   │   ├── Event.py        ← Событие: event_id, decision_id, type, timestamp
    │   │   ├── EventType.py    ← Тип события: key, required_fields, is_exposure, ...
    │   │   ├── Metric.py       ← Метрика: key, event_type, aggregation, ...
    │   │   ├── Guardrail.py    ← Guardrail-правило: metric_key, threshold, action, ...
    │   │   ├── GuardrailHistory.py ← Аудит срабатываний guardrails
    │   │   ├── User.py         ← Пользователь: email, role, approver_list, ...
    │   │   ├── ReviewHistory.py ← Аудит ревью: action, comment, created_at
    │   │   └── init_tortoise.py ← Инициализация Tortoise ORM
    │   └── schemas/            ← Pydantic-схемы (валидация входных данных)
    │       ├── CreateEventTypeRequest.py
    │       ├── CreateExperimentRequest.py
    │       ├── CreateFlagRequest.py
    │       ├── CreateGuardrailRequest.py
    │       ├── CreateMetricRequest.py
    │       ├── CreateUserRequest.py
    │       ├── DecideRequest.py
    │       ├── EventsBatchRequest.py
    │       ├── LoginRequest.py
    │       ├── OutcomeRequest.py
    │       ├── ReviewActionRequest.py
    │       ├── RoleUpdateRequest.py
    │       ├── UpdateEventTypeRequest.py
    │       ├── UpdateExperimentRequest.py
    │       ├── UpdateFlagDefaultRequest.py
    │       ├── UpdateGuardrailRequest.py
    │       └── UpdateMetricRequest.py
    │
    ├── repositories/           ← Слой доступа к данным (SQL-запросы)
    │   ├── DecisionRepository.py
    │   ├── EventRepository.py
    │   ├── EventTypeRepository.py
    │   ├── ExperimentRepository.py
    │   ├── FeatureFlagRepository.py
    │   ├── GuardrailRepository.py
    │   ├── GuardrailHistoryRepository.py
    │   ├── MetricRepository.py
    │   ├── ReviewHistoryRepository.py
    │   ├── UserRepository.py
    │   └── VariantRepository.py
    │
```

### 2.6 Границы модулей (B7-2)

| Модуль            | Ответственность                                                                                 |
|-------------------|-------------------------------------------------------------------------------------------------|
| `api/`            | HTTP-роутинг, валидация входа, авторизация                                                      |
| `services/`       | Бизнес-логика, оркестрация, правила                                                             |
| `repositories/`   | Доступ к данным (CRUD, SQL)                                                                     |
| `models/db/`      | Определение схемы БД (Tortoise)                                                                 |
| `models/schemas/` | Валидация HTTP-запросов (Pydantic)                                                              |
| `core/`           | Инфраструктурные компоненты: аутентификация, DSL, агрегация метрик, индексы, обработчики ошибок |

---

## 3. Модель данных — описание таблиц и полей

### 3.1 User (Пользователь)

| Поле                         | Тип                    | Обязательное | Описание                                            |
|------------------------------|------------------------|--------------|-----------------------------------------------------|
| `uuid`                       | UUID (PK)              | да           | Уникальный идентификатор пользователя               |
| `email`                      | CharField(254), unique | да           | Email для аутентификации                            |
| `full_name`                  | CharField(200)         | да           | Полное имя                                          |
| `password`                   | CharField(72)          | да           | Хеш пароля (bcrypt)                                 |
| `role`                       | CharField(32)          | да           | Роль: `ADMIN`, `EXPERIMENTER`, `APPROVER`, `VIEWER` |
| `approver_list`              | JSON, nullable         | нет          | Список UUID аппруверов (для Experimenter)           |
| `minimum_approval_threshold` | Int, nullable          | нет          | Минимальный порог одобрений                         |
| `is_active`                  | Boolean                | да           | Активен ли пользователь                             |
| `created_at`                 | Datetime               | да           | Дата создания (auto)                                |
| `updated_at`                 | Datetime               | да           | Дата обновления (auto)                              |

**Fallback-поведение аппрувер-групп (ТЗ п. 0.3):**
Если для Experimenter `approver_list` **не задан** (NULL):
- Одобрять могут **все пользователи с ролью ADMIN**.
- Минимальный порог одобрений: **1**.

### 3.2 FeatureFlag (Фича-флаг)

| Поле         | Тип                        | Обязательное | Описание                                         |
|--------------|----------------------------|--------------|--------------------------------------------------|
| `key`        | CharField(255), PK, unique | да           | Уникальный ключ флага (например, `button_color`) |
| `default`    | CharField(2000)            | да           | Значение по умолчанию (строковое представление)  |
| `type`       | CharField(500)             | да           | Тип значения: `string`, `number`, `bool`         |
| `created_at` | Datetime                   | да           | Дата создания (auto)                             |
| `updated_at` | Datetime                   | да           | Дата обновления (auto)                           |

### 3.3 Experiment (Эксперимент)

| Поле                    | Тип                       | Обязательное | Описание                                                                                              |
|-------------------------|---------------------------|--------------|-------------------------------------------------------------------------------------------------------|
| `uuid`                  | UUID (PK)                 | да           | Уникальный идентификатор эксперимента                                                                 |
| `flag`                  | FK → FeatureFlag          | да           | Ключ флага, который перекрывает эксперимент                                                           |
| `name`                  | CharField(255)            | да           | Человекочитаемое название                                                                             |
| `status`                | CharField(50)             | да           | Состояние: `draft`, `in_review`, `approved`, `running`, `paused`, `completed`, `archived`, `rejected` |
| `version`               | Int                       | да           | Версия конфигурации (стартует с 1)                                                                    |
| `priority`              | Int, default=100          | да           | Приоритет (для разрешения конфликтов, 1=высший)                                                       |
| `audience_share`        | Float                     | да           | Доля аудитории эксперимента (0…1)                                                                     |
| `targeting_rule`        | CharField(2000), nullable | нет          | DSL-правило таргетинга                                                                                |
| `primary_metric_key`    | CharField(255)            | да           | Ключ основной (целевой) метрики                                                                       |
| `metric_keys`           | JSON                      | да           | Массив ключей всех метрик эксперимента                                                                |
| `guardrail_metric_keys` | JSON                      | да           | Ключи метрик, используемых в guardrails                                                               |
| `owner_id`              | CharField(255)            | да           | UUID владельца (Experimenter)                                                                         |
| `result`                | CharField(255), nullable  | нет          | Исход: `rollout`, `rollback`, `no_effect`                                                             |
| `created_at`            | Datetime                  | да           | Дата создания (auto)                                                                                  |
| `updated_at`            | Datetime                  | да           | Дата обновления (auto)                                                                                |

**Индексы:** по `flag` и `status` — для быстрого поиска активных экспериментов.

### 3.4 Variant (Вариант)

| Поле         | Тип                      | Обязательное | Описание                                    |
|--------------|--------------------------|--------------|---------------------------------------------|
| `uuid`       | UUID (PK)                | да           | Уникальный идентификатор варианта           |
| `experiment` | FK → Experiment, CASCADE | да           | Привязка к эксперименту                     |
| `name`       | CharField(255)           | да           | Имя варианта (A, B, control, …)             |
| `value`      | CharField(500)           | да           | Значение варианта (строковое представление) |
| `weight`     | Float                    | да           | Вес варианта (доля трафика)                 |
| `is_control` | Boolean                  | да           | Признак контрольного варианта               |

**Валидации:**
- Ровно **один** вариант должен быть `is_control = true`.
- Сумма `weight` всех вариантов = `audience_share` эксперимента.
- Имена вариантов уникальны внутри эксперимента.

### 3.5 Decision (Решение выдачи)

| Поле            | Тип                      | Обязательное | Описание                                         |
|-----------------|--------------------------|--------------|--------------------------------------------------|
| `decision_id`   | CharField(255), PK       | да           | Уникальный идентификатор решения (UUID)          |
| `subject_id`    | CharField(255)           | да           | Идентификатор субъекта (пользователь/устройство) |
| `request_id`    | CharField(255), nullable | нет          | Идемпотентный ключ запроса (для дедупликации)    |
| `request_hash`  | CharField(64), nullable  | нет          | SHA-256 хеш тела запроса (для идемпотентности)   |
| `flag_key`      | CharField(255)           | да           | Ключ флага                                       |
| `value`         | JSON                     | да           | Итоговое значение, выданное продукту             |
| `experiment_id` | CharField(255), nullable | нет          | UUID эксперимента (NULL если default)            |
| `variant_name`  | CharField(255), nullable | нет          | Имя выбранного варианта (NULL если default)      |
| `created_at`    | Datetime                 | да           | Время решения (auto)                             |

### 3.6 EventType (Тип события — каталог)

| Поле                | Тип                       | Обязательное | Описание                                                         |
|---------------------|---------------------------|--------------|------------------------------------------------------------------|
| `key`               | CharField(255), PK        | да           | Уникальный ключ типа (например, `exposure`, `click`, `purchase`) |
| `name`              | CharField(255)            | да           | Человекочитаемое название                                        |
| `required_fields`   | JSON                      | да           | Массив обязательных полей в `properties`                         |
| `validation_rules`  | CharField(2000), nullable | нет          | Дополнительные правила валидации                                 |
| `requires_exposure` | Boolean                   | да           | Событие учитывается только при наличии exposure                  |
| `is_exposure`       | Boolean, default=false    | да           | Является ли событие фактом показа (exposure)                     |
| `is_archived`       | Boolean, default=false    | да           | Архивирован ли тип                                               |
| `created_at`        | Datetime                  | да           | Дата создания (auto)                                             |
| `updated_at`        | Datetime                  | да           | Дата обновления (auto)                                           |

### 3.7 Event (Событие)

| Поле          | Тип                | Обязательное | Описание                                                        |
|---------------|--------------------|--------------|-----------------------------------------------------------------|
| `event_id`    | CharField(255), PK | да           | Уникальный идентификатор события (клиентский, для дедупликации) |
| `decision_id` | CharField(255)     | да           | Ссылка на decision — связь с показом                            |
| `type`        | FK → EventType     | да           | Тип события из каталога                                         |
| `timestamp`   | Datetime           | да           | Клиентское время события                                        |
| `properties`  | JSON, nullable     | нет          | Дополнительные поля + `_attribution` (системное)                |

**Поле `_attribution` в properties (системная метаинформация):**

| Статус         | Описание                                     |
|----------------|----------------------------------------------|
| `source_event` | Событие само является exposure (факт показа) |
| `not_required` | Тип события не требует exposure              |
| `pending`      | Ожидание exposure (OOO, окно 7 дней)         |
| `attributed`   | Exposure найдена, событие атрибутировано     |
| `expired`      | Окно ожидания истекло, exposure не найдена   |

### 3.8 Metric (Метрика — каталог)

| Поле          | Тип                       | Обязательное | Описание                                    |
|---------------|---------------------------|--------------|---------------------------------------------|
| `key`         | CharField(255), PK        | да           | Уникальный ключ метрики                     |
| `name`        | CharField(255)            | да           | Название метрики                            |
| `description` | CharField(1000), nullable | нет          | Описание назначения метрики                 |
| `event_type`  | FK → EventType            | да           | По какому типу событий считается            |
| `aggregation` | CharField(50)             | да           | Алгоритм агрегации (см. ниже)               |
| `value_field` | CharField(255), nullable  | нет          | Поле из `properties` для числовых агрегатов |
| `is_archived` | Boolean, default=false    | да           | Архивирована ли метрика                     |
| `created_at`  | Datetime                  | да           | Дата создания (auto)                        |
| `updated_at`  | Datetime                  | да           | Дата обновления (auto)                      |

**Поддерживаемые алгоритмы агрегации:**

| Алгоритм          | Описание                                    | Требует `value_field` |
|-------------------|---------------------------------------------|-----------------------|
| `count`           | Число событий                               | нет                   |
| `unique_subjects` | Уникальные субъекты с событием              | нет                   |
| `conversion_rate` | Субъекты с событием / субъекты с exposure   | нет                   |
| `error_rate`      | Субъекты с событием / все субъекты варианта | нет                   |
| `sum_value`       | Сумма `value_field`                         | да                    |
| `avg_value`       | Среднее `value_field`                       | да                    |
| `p50_value`       | Медиана `value_field`                       | да                    |
| `p95_value`       | 95-й перцентиль `value_field`               | да                    |
| `min_value`       | Минимум `value_field`                       | да                    |
| `max_value`       | Максимум `value_field`                      | да                    |

### 3.9 Guardrail (Правило безопасности)

| Поле             | Тип             | Обязательное | Описание                         |
|------------------|-----------------|--------------|----------------------------------|
| `uuid`           | UUID (PK)       | да           | Уникальный идентификатор         |
| `experiment`     | FK → Experiment | да           | Привязка к эксперименту          |
| `metric_key`     | CharField(255)  | да           | Ключ метрики из каталога         |
| `threshold`      | Float           | да           | Порог срабатывания               |
| `window_minutes` | Int             | да           | Окно наблюдения в минутах        |
| `action`         | CharField(50)   | да           | Действие: `pause` или `rollback` |
| `created_at`     | Datetime        | да           | Дата создания (auto)             |
| `updated_at`     | Datetime        | да           | Дата обновления (auto)           |

### 3.10 GuardrailHistory (Аудит срабатываний)

| Поле             | Тип                      | Обязательное | Описание                        |
|------------------|--------------------------|--------------|---------------------------------|
| `uuid`           | UUID (PK)                | да           | Уникальный идентификатор записи |
| `guardrail`      | FK → Guardrail, nullable | нет          | Ссылка на правило               |
| `experiment`     | FK → Experiment          | да           | Ссылка на эксперимент           |
| `metric_key`     | CharField(255)           | да           | Ключ метрики                    |
| `threshold`      | Float                    | да           | Порог на момент срабатывания    |
| `window_minutes` | Int                      | да           | Окно на момент срабатывания     |
| `action`         | CharField(50)            | да           | Выполненное действие            |
| `metric_value`   | Float                    | да           | Фактическое значение метрики    |
| `triggered_at`   | Datetime                 | да           | Время срабатывания              |

### 3.11 ReviewHistory (Аудит ревью)

| Поле         | Тип                       | Обязательное | Описание                                                                                               |
|--------------|---------------------------|--------------|--------------------------------------------------------------------------------------------------------|
| `uuid`       | UUID (PK)                 | да           | Уникальный идентификатор                                                                               |
| `experiment` | FK → Experiment           | да           | Ссылка на эксперимент                                                                                  |
| `reviewer`   | FK → User                 | да           | Кто выполнил действие                                                                                  |
| `action`     | CharField(50)             | да           | Действие: `submit`, `approve`, `reject`, `complete:rollout`, `complete:rollback`, `complete:no_effect` |
| `comment`    | CharField(2000), nullable | нет          | Комментарий/обоснование                                                                                |
| `created_at` | Datetime                  | да           | Время действия (auto)                                                                                  |

---

## 4. Ключевые архитектурные решения (B7-4)

### ADR-1: Детерминированная раздача трафика (SHA-256 bucket)

- **Решение:** Вариант для субъекта выбирается через `SHA256(subject_id | experiment_id | version | salt)` → нормализация в `[0, 1)`.
- **Почему:** Обеспечивает stickiness (один субъект всегда получает один вариант при неизменной конфигурации) и детерминизм без хранения маппинга.
- **Риск:** Коллизии SHA-256 теоретически возможны, но на практике пренебрежимо малы (2^-128).
- **Файл:** `services/DecisionService.py` → `_bucket()`, `_select_variant_by_bucket()`.

### ADR-2: Защита от постоянного участия в экспериментах (cooldown)

- **Решение:** Трёхуровневая защита:
  1. **MAX_ACTIVE_EXPERIMENTS_PER_SUBJECT** (по умолчанию 10) — лимит одновременных экспериментов.
  2. **SERIES_EXPERIMENT_LIMIT** (30) — после N уникальных экспериментов за SERIES_LOOKBACK_DAYS дней включается cooldown.
  3. **REST_COOLDOWN_DAYS** (30) — длительность «отдыха» после серии.
- **Приоритезация:** Эксперименты с меньшим `priority` (1 = высший) назначаются первыми.
- **Файл:** `services/DecisionService.py` → `_is_rest_cooldown_active()`, сортировка candidates по priority.

### ADR-3: Идемпотентность Decide API

- **Решение:** Клиент может передать `request_id`. При повторном вызове с тем же `request_id` + `subject_id` возвращается ранее сохранённый результат. Дополнительно вычисляется `request_hash` (SHA-256 от payload) для обнаружения изменения тела запроса.
- **Риск:** Если клиент не передаёт `request_id`, дедупликация не работает — каждый вызов создаёт новые решения.
- **Файл:** `services/DecisionService.py` → `decide()`, `_build_request_hash()`.

### ADR-4: Out-of-order атрибуция событий

- **Решение:** При приёме событий система устанавливает `_attribution.status = "pending"` с окном ожидания 7 дней. При каждом батче событий система переоценивает атрибуцию (`_reconcile_out_of_order_attribution`): если exposure-событие нашлось — `attributed`, если окно истекло — `expired`.
- **Почему:** Сетевые задержки/ретраи приводят к приходу click/conversion раньше exposure.
- **Файл:** `services/EventService.py` → `_reconcile_out_of_order_attribution()`.

### ADR-5: Единая логика агрегации метрик

- **Решение:** Функция `aggregate_metric()` используется **и** в `ReportService` (отчёты), **и** в `GuardrailChecker` (фоновая проверка). Гарантирует идентичный подсчёт.
- **Файл:** `core/metric_aggregation.py`.

### ADR-6: Guardrail — фоновый цикл

- **Решение:** `GuardrailChecker` запускается как asyncio.Task в lifespan FastAPI, проверяет все guardrails запущенных экспериментов каждые `CHECK_INTERVAL_SECONDS` (по умолчанию 30 сек).
- **Риск:** При большом числе экспериментов/событий цикл может занять > 30 сек.
- **Файл:** `services/GuardrailChecker.py`.

### ADR-7: Единственность активного эксперимента на флаг

- **Решение:** При `start` и `resume` проверяется: существует ли другой эксперимент в статусе `running` или `paused` для того же флага. Если да — ConflictError.
- **Файл:** `services/ExperimentService.py` → `start_experiment()`, `resume_experiment()`.

### ADR-8: DSL таргетинга на Lark (LALR)

- **Решение:** Грамматика описана в `grammar.txt`. Парсер строит AST, `evaluate.py` вычисляет его по атрибутам субъекта.
- **Поддержка:** `AND`, `OR`, `NOT`, `==`, `!=`, `>`, `>=`, `<`, `<=`, `IN`, `NOT IN`. Типы: string, number, bool, date (YYYY-MM-DD).
- **Правило:** Если у субъекта отсутствует атрибут → результат сравнения `false`.
- **Файл:** `core/dsl/grammar.txt`, `core/dsl/validator.py`, `core/dsl/evaluate.py`.

---

## 5. Роли и права доступа

### 5.1 Матрица ролей

| Действие               |       ADMIN       | EXPERIMENTER |     APPROVER      | VIEWER |
|------------------------|:-----------------:|:------------:|:-----------------:|:------:|
| CRUD пользователей     |         ✅         |      ❌       |         ❌         |   ❌    |
| Назначение ролей       |         ✅         |      ❌       |         ❌         |   ❌    |
| CRUD feature flags     |         ✅         |      ❌       |         ❌         |   ❌    |
| CRUD типов событий     |         ✅         |      ❌       |         ❌         |   ❌    |
| CRUD метрик            |         ✅         |      ❌       |         ❌         |   ❌    |
| Создание эксперимента  |         ❌         |      ✅       |         ❌         |   ❌    |
| Отправка на ревью      |         ❌         | ✅ (владелец) |         ❌         |   ❌    |
| Одобрение/отклонение   | ✅ (если в группе) |      ❌       | ✅ (если в группе) |   ❌    |
| Просмотр экспериментов |         ✅         |      ✅       |         ✅         |   ✅    |
| Просмотр отчётов       |         ✅         |      ✅       |         ✅         |   ✅    |

### 5.2 Процесс ревью

![Review_Process](../assets/review_process.png)

---

## 6. Жизненный цикл эксперимента

### 6.1 Диаграмма состояний

![Schema_of_state](../assets/state_schema.png)

### 6.2 «Заморозка» после старта (ТЗ п. 2.3.2)

После перехода в `running` или `paused` **запрещено** изменять:
- варианты, веса, долю аудитории, targeting_rule
- любые параметры, влияющие на раздачу

Редактирование возможно **только** в статусе `draft`.

### 6.3 Завершение эксперимента (ТЗ п. 2.6)

| Исход          | Код         | Описание                                      |
|----------------|-------------|-----------------------------------------------|
| Rollout winner | `rollout`   | Выбран победитель, фиксируется обоснование    |
| Rollback       | `rollback`  | Откат к default/control, фиксируется причина  |
| No effect      | `no_effect` | Эффект не обнаружен, обязательный комментарий |

При завершении **обязателен** комментарий (`OutcomeRequest.comment`, min_length=1).

---

## 7. Runtime Decide — логика выдачи (ТЗ п. 3)

### 7.1 Входные данные

```json
{
  "subject_id": "u-042",
  "subject_attributes": {"country": "RU", "app_version": "2.1.0", "platform": "ios"},
  "flag_keys": ["button_color", "search_algo"],
  "request_id": "req-abc-123"
}
```

### 7.2 Алгоритм принятия решения

Для каждого `flag_key`:

1. **Флаг не найден** → `NotFoundError`.
2. **Нет active эксперимента** (status=running) на этот флаг → `default`.
3. **Таргетинг не пройден** (targeting_rule → false) → `default`.
4. **Субъект не в аудитории** (`bucket >= audience_share`) → `default`.
5. **Cooldown активен** (серия > SERIES_EXPERIMENT_LIMIT) → `default`.
6. **Лимит одновременных экспериментов** (> MAX_ACTIVE_EXPERIMENTS_PER_SUBJECT) → `default`.
7. **Вариант выбран** → значение варианта + experiment_id + variant_name.

### 7.3 Выходные данные

```json
{
  "decisions": [
    {
      "decision_id": "d-550e8400-...",
      "subject_id": "u-042",
      "request_id": "req-abc-123",
      "flag_key": "button_color",
      "value": "blue",
      "experiment_id": "exp-123...",
      "variant_name": "B"
    },
    {
      "decision_id": "d-660f9500-...",
      "subject_id": "u-042",
      "request_id": "req-abc-123",
      "flag_key": "search_algo",
      "value": "default_v2",
      "experiment_id": null,
      "variant_name": null
    }
  ]
}
```

### 7.4 Свойства качества

| Свойство            | Реализация                                                                                                               |
|---------------------|--------------------------------------------------------------------------------------------------------------------------|
| **Детерминизм**     | `SHA256(subject_id\|experiment_id\|version\|salt)` → bucket. Один запрос = один ответ при неизменной конфигурации        |
| **Stickiness**      | Bucket зависит от `version` эксперимента — при неизменной конфигурации субъект всегда попадает в тот же вариант          |
| **Идемпотентность** | При повторном `request_id` + `subject_id` возвращается ранее сохранённый результат; несовпадение payload → ConflictError |

---

## 8. События и атрибуция

### 8.1 Приём событий

**Эндпоинт:** `POST /api/v1/events`

```json
{
  "events": [
    {
      "event_id": "evt-001",
      "decision_id": "d-550e8400-...",
      "type": "exposure",
      "timestamp": "2026-02-22T10:00:00Z",
      "properties": {"screen": "checkout"}
    },
    {
      "event_id": "evt-002",
      "decision_id": "d-550e8400-...",
      "type": "click",
      "timestamp": "2026-02-22T10:01:00Z",
      "properties": {"screen": "checkout", "element": "buy_button"}
    }
  ]
}
```

### 8.2 Ответ

```json
{
  "accepted": 2,
  "duplicates": 0,
  "rejected": 0,
  "errors": []
}
```

### 8.3 Валидация (B4-1, B4-2)

| Проверка                    | Код ошибки                | Условие                                            |
|-----------------------------|---------------------------|----------------------------------------------------|
| Обязательные системные поля | `MISSING_REQUIRED_FIELDS` | Нет `event_id`, `decision_id`, `type`, `timestamp` |
| Формат timestamp            | `INVALID_TIMESTAMP`       | Не ISO 8601 / RFC 3339                             |
| Тип properties              | `INVALID_PROPERTIES`      | `properties` не dict                               |
| Неизвестный тип события     | `UNKNOWN_EVENT_TYPE`      | `type` не найден в каталоге                        |
| Архивированный тип          | `EVENT_TYPE_ARCHIVED`     | Тип события архивирован                            |
| Несуществующий decision     | `DECISION_NOT_FOUND`      | `decision_id` не найден                            |
| Обязательные поля каталога  | `MISSING_REQUIRED_FIELDS` | Нет полей из `required_fields` типа                |
| Правила валидации каталога  | (из `validation_rules`)   | `catalog_rules.validate()`                         |

### 8.4 Дедупликация (B4-3)

- **По `event_id`** (PK) — повторное событие с тем же `event_id` считается дубликатом.
- Дедупликация внутри батча: `seen_in_batch` set.
- Дедупликация по БД: `get_existing_event_ids()`.

### 8.5 Атрибуция (B4-4, B4-5)

- Каждое событие связано с `decision_id` → привязка к показу.
- Если `EventType.requires_exposure = true` — конверсия учитывается в отчёте **только** при наличии exposure-события для того же `decision_id`.
- **Out-of-order:** если exposure приходит позже — при следующем батче `_reconcile_out_of_order_attribution` переоценивает статус pending → attributed.
- **Окно:** 7 дней (REORDER_WINDOW_DAYS). После истечения: `pending` → `expired`.

---

## 9. Отчёты

### 9.1 Эндпоинт

`GET /api/v1/reports/{experiment_id}?from=2026-02-01T00:00:00Z&to=2026-02-22T00:00:00Z`

### 9.2 Структура ответа

```json
{
  "experiment_id": "exp-123...",
  "primary_metric_key": "click_conversion",
  "period": {
    "from": "2026-02-01T00:00:00+00:00",
    "to": "2026-02-22T00:00:00+00:00"
  },
  "overall": {
    "metrics": [
      {
        "key": "click_conversion",
        "name": "Конверсия по кликам",
        "is_primary": true,
        "value": 0.125,
        "context": {
          "aggregation": "conversion_rate",
          "unit": "rate",
          "event_type_key": "click",
          "requires_attribution": true,
          "value_field": null,
          "window": {"from": "...", "to": "..."}
        },
        "dynamics": [
          {"from": "2026-02-01T00:00:00+00:00", "to": "2026-02-02T00:00:00+00:00", "value": 0.1},
          {"from": "2026-02-02T00:00:00+00:00", "to": "2026-02-03T00:00:00+00:00", "value": 0.15}
        ]
      }
    ]
  },
  "variants": [
    {
      "variant": "A",
      "is_control": true,
      "metrics": ["..."]
    },
    {
      "variant": "B",
      "is_control": false,
      "metrics": ["..."]
    }
  ]
}
```

### 9.3 Ключевые свойства

- **Фильтр по периоду** (B6-1): `from` (включительно), `to` (не включительно).
- **Разрез по вариантам** (B6-2): метрики считаются для каждого варианта отдельно + overall.
- **Динамика**: посуточные бакеты в пределах окна.
- **Атрибуция:** события с `requires_attribution` учитываются **только** если `_attribution.status` ∈ {`attributed`, `source_event`}.

---

## 10. Guardrails — автоматическая защита

### 10.1 Конфигурация

| Параметр         | Описание                                                       |
|------------------|----------------------------------------------------------------|
| `metric_key`     | Ключ метрики из каталога (B5-1)                                |
| `threshold`      | Порог срабатывания (B5-2)                                      |
| `window_minutes` | Окно наблюдения в минутах                                      |
| `action`         | `pause` — поставить на паузу; `rollback` — откатить к контролю |

### 10.2 Механизм проверки (B5-3)

1. `GuardrailChecker` работает в фоне каждые `CHECK_INTERVAL_SECONDS` сек.
2. Для каждого эксперимента в статусе `running`:
   - Собираются все решения (decisions) эксперимента.
   - Для каждого guardrail загружается соответствующая метрика из каталога.
   - Пересчитывается значение метрики за `window_minutes`.
   - Если `value > threshold` → guardrail **сработал**.
3. Используется **та же** функция `aggregate_metric()`, что и в отчётах.

### 10.3 Действия при срабатывании (B5-4)

| Действие | Что происходит |
|---|---|
| `pause` | `experiment.status → paused`. Прекращается выдача варианта. |
| `rollback` | `experiment.status → paused` + `experiment.result → rollback`. Эксперимент завершается. |

### 10.4 Аудит (B5-5)

При каждом срабатывании создаётся запись в `GuardrailHistory`:
- `metric_key` — какая метрика
- `threshold` — какой порог
- `window_minutes` — какое окно
- `action` — что было сделано
- `metric_value` — фактическое значение на момент срабатывания
- `triggered_at` — время срабатывания

**Эндпоинты для просмотра:**
- `GET /api/v1/guardrails/experiment/{experiment_id}/history`
- `GET /api/v1/guardrails/{guardrail_id}/history`

---

## 11. Защита пользователя от постоянного участия (ТЗ п. 3.6, B5-6)

### 11.1 Механизм

```
┌──────────────────────────────────────────────────────────┐
│  1. MAX_ACTIVE_EXPERIMENTS_PER_SUBJECT = 10              │
│     → Субъект участвует максимум в 10 экспериментах      │
│       одновременно. Лишние → default.                    │
│                                                          │
│  2. SERIES_EXPERIMENT_LIMIT = 30                         │
│     → Если за SERIES_LOOKBACK_DAYS (30) дней субъект     │
│       участвовал в ≥30 уникальных экспериментах →        │
│       включается cooldown.                               │
│                                                          │
│  3. REST_COOLDOWN_DAYS = 30                              │
│     → Во время cooldown субъект получает ТОЛЬКО default  │
│       для новых экспериментов. Уже назначенные — в силе. │
│                                                          │
│  4. Приоритет (priority)                                 │
│     → При лимите: эксперименты с меньшим priority        │
│       (1 = самый важный) назначаются первыми.            │
└──────────────────────────────────────────────────────────┘
```

### 11.2 Риски

- Cooldown параметры настраиваются через переменные окружения — при изменении требуется перезапуск.
- Если субъект уже получил решение для эксперимента — повторный вызов вернёт то же решение (idempotent), поэтому cooldown применяется **только** к новым назначениям.

---

## 12. Таргетинг DSL

### 12.1 Поддерживаемый синтаксис

```
country IN ['RU', 'KZ'] AND app_version >= '1.6.0' AND platform == 'ios'
(purchase.amount > 1000 AND currency = 'RUB') OR is_new_user = true
NOT (country == 'US')
```

| Операция   | Оператор             |
|------------|----------------------|
| Логические | `AND`, `OR`, `NOT`   |
| Равенство  | `=`, `==`, `!=`      |
| Сравнение  | `>`, `>=`, `<`, `<=` |
| Вхождение  | `IN`, `NOT IN`       |

| Тип значений | Формат                           |
|--------------|----------------------------------|
| Строка       | `'value'` (в одинарных кавычках) |
| Число        | `42`, `3.14`, `-1`               |
| Булев        | `true`, `false`                  |
| Дата         | `2026-02-22` (YYYY-MM-DD)        |

### 12.2 Правило отсутствующего атрибута

Если у субъекта **нет** нужного атрибута → результат сравнения = **false** (субъект не проходит условие).

---

## 13. API Reference — краткий справочник

### 13.1 Аутентификация

```bash
# Логин — получение JWT
POST /api/v1/login
Body: {"email": "admin@mail.ru", "password": "123123123aA!"}
Response: {"accessToken": "eyJ...", "expiresIn": 3600, "user": {...}}

# В последующих запросах:
Authorization: Bearer <accessToken>
```

### 13.2 Пользователи (Admin only)

| Метод   | Путь                           | Описание             |
|---------|--------------------------------|----------------------|
| `POST`  | `/api/v1/users`                | Создать пользователя |
| `GET`   | `/api/v1/users?size=50&page=0` | Список пользователей |
| `PATCH` | `/api/v1/users/{id}/role`      | Изменить роль        |

### 13.3 Feature Flags (Admin only)

| Метод   | Путь                           | Описание                       |
|---------|--------------------------------|--------------------------------|
| `POST`  | `/api/v1/flags`                | Создать флаг                   |
| `GET`   | `/api/v1/flags?size=50&page=0` | Список флагов                  |
| `GET`   | `/api/v1/flags/{key}`          | Детали флага                   |
| `PATCH` | `/api/v1/flags/{key}/default`  | Обновить значение по умолчанию |

### 13.4 Эксперименты

| Метод  | Путь                                 | Роль           | Описание                      |
|--------|--------------------------------------|----------------|-------------------------------|
| `POST` | `/api/v1/experiments`                | EXPERIMENTER   | Создать эксперимент           |
| `GET`  | `/api/v1/experiments?size=50&page=0` | any auth       | Список экспериментов          |
| `GET`  | `/api/v1/experiments/{id}`           | any auth       | Детали эксперимента           |
| `PUT`  | `/api/v1/experiments/{id}`           | any auth       | Обновить (только draft)       |
| `POST` | `/api/v1/experiments/{id}/submit`    | owner          | Отправить на ревью            |
| `POST` | `/api/v1/experiments/{id}/approve`   | APPROVER/ADMIN | Одобрить                      |
| `POST` | `/api/v1/experiments/{id}/reject`    | APPROVER/ADMIN | Отклонить                     |
| `POST` | `/api/v1/experiments/{id}/start`     | any auth       | Запустить (из approved)       |
| `POST` | `/api/v1/experiments/{id}/pause`     | any auth       | Поставить на паузу            |
| `POST` | `/api/v1/experiments/{id}/resume`    | any auth       | Возобновить                   |
| `POST` | `/api/v1/experiments/{id}/complete`  | any auth       | Завершить (outcome + comment) |
| `POST` | `/api/v1/experiments/{id}/archive`   | any auth       | Архивировать                  |

### 13.5 Decide

| Метод  | Путь             | Описание                              |
|--------|------------------|---------------------------------------|
| `POST` | `/api/v1/decide` | Получить значения флагов для субъекта |

### 13.6 События

| Метод   | Путь                                | Роль     | Описание               |
|---------|-------------------------------------|----------|------------------------|
| `POST`  | `/api/v1/events`                    | any auth | Отправить батч событий |
| `POST`  | `/api/v1/event-types`               | ADMIN    | Создать тип события    |
| `GET`   | `/api/v1/event-types`               | ADMIN    | Список типов событий   |
| `GET`   | `/api/v1/event-types/{key}`         | ADMIN    | Детали типа события    |
| `PATCH` | `/api/v1/event-types/{key}`         | ADMIN    | Обновить тип события   |
| `POST`  | `/api/v1/event-types/{key}/archive` | ADMIN    | Архивировать тип       |

### 13.7 Отчёты и метрики

| Метод  | Путь                                              | Роль     | Описание              |
|--------|---------------------------------------------------|----------|-----------------------|
| `GET`  | `/api/v1/reports/{experiment_id}?from=...&to=...` | any auth | Отчёт по эксперименту |
| `POST` | `/api/v1/metrics`                                 | ADMIN    | Создать метрику       |
| `GET`  | `/api/v1/metrics`                                 | any auth | Список метрик         |
| `GET`  | `/api/v1/metrics/{key}`                           | any auth | Детали метрики        |
| `PUT`  | `/api/v1/metrics/{key}`                           | ADMIN    | Обновить метрику      |
| `POST` | `/api/v1/metrics/{key}/archive`                   | ADMIN    | Архивировать метрику  |

### 13.8 Guardrails

| Метод    | Путь                                         | Описание                       |
|----------|----------------------------------------------|--------------------------------|
| `POST`   | `/api/v1/guardrails`                         | Создать guardrail              |
| `GET`    | `/api/v1/guardrails/{id}`                    | Детали guardrail               |
| `PUT`    | `/api/v1/guardrails/{id}`                    | Обновить guardrail             |
| `DELETE` | `/api/v1/guardrails/{id}`                    | Удалить guardrail              |
| `GET`    | `/api/v1/guardrails/experiment/{id}`         | Список guardrails эксперимента |
| `GET`    | `/api/v1/guardrails/experiment/{id}/history` | История срабатываний           |
| `GET`    | `/api/v1/guardrails/{id}/history`            | История конкретного guardrail  |

### 13.9 Health/Ready

| Метод | Путь             | Описание                                                                           |
|-------|------------------|------------------------------------------------------------------------------------|
| `GET` | `/api/v1/health` | Liveness: `{"status": "ok"}` → HTTP 200                                            |
| `GET` | `/api/v1/ready`  | Readiness: `{"status": "ready"}` → HTTP 200 / `{"status": "not_ready"}` → HTTP 503 |

---

## 14. Наблюдаемость и эксплуатационная готовность (B9)

### 14.1 Health / Readiness (B9-1, B9-2)

| Эндпоинт                        | Поведение                                                                 | Код |
|---------------------------------|---------------------------------------------------------------------------|-----|
| `/api/v1/health`                | Процесс жив, FastAPI обслуживает запросы                                  | 200 |
| `/api/v1/ready`                 | БД подключена, миграции применены, admin создан, GuardrailChecker запущен | 200 |
| `/api/v1/ready` (до готовности) | Зависимости не готовы                                                     | 503 |

`/ready` переходит в `200` **после** инициализации Tortoise ORM + первого запуска → `_is_ready = True`. По docker-compose healthcheck — в течение нескольких секунд после старта контейнера (< 180 сек).

### 14.2 Структурированные логи (B9-4)

Система использует Python `logging` со стабильным форматом. Примеры из `GuardrailChecker`:

```
INFO:guardrail_checker:GuardrailChecker started (interval=30s)
DEBUG:guardrail_checker:Guardrail abc-123: metric=error_rate value=0.150000 threshold=0.100000
WARNING:guardrail_checker:Guardrail TRIGGERED: experiment=exp-456 metric=error_rate value=0.150000 > threshold=0.100000 → action=pause
INFO:guardrail_checker:Experiment exp-456 paused by guardrail abc-123
```

Поля: уровень, модуль, experiment_id, metric, value, threshold, action.

### 14.3 Метрики (B9-3)

Продуктовые метрики доступны через API:
- Счётчик принятых/отклонённых/дубликатов событий — ответ `POST /events`.
- Количество решений — `GET /reports/{id}` показывает breakdowns.
- Guardrail triggers — `GET /guardrails/experiment/{id}/history`.
- Общее состояние — `GET /experiments` с фильтром по статусу.

### 14.4 Нагрузка и рост данных (B9-6)

| Механизм          | Описание                                                  |
|-------------------|-----------------------------------------------------------|
| Пагинация         | Все списочные эндпоинты поддерживают `size` + `page`      |
| Connection pool   | `minsize=5, maxsize=10` для asyncpg                       |
| Batch insert      | Событие и решения вставляются батчем                      |
| Архивирование     | Типы событий и метрики — `is_archived` фильтрация         |
| Статус-фильтрация | Guardrails проверяются только для `running` экспериментов |

### 14.5 Меры эффективности хранения/чтения (B9-7)

| Путь             | Оптимизация                                                  |
|------------------|--------------------------------------------------------------|
| `Experiment`     | Индексы по `flag` и `status` (Meta.indexes)                  |
| `Event`          | PK по `event_id` — быстрый lookup при дедупликации           |
| `Decision`       | PK по `decision_id` — O(1) lookup                            |
| `FeatureFlag`    | PK по `key` — прямой доступ                                  |
| GuardrailChecker | Загрузка guardrails только `running` экспериментов           |
| Reports          | Фильтрация событий по `decision_ids + type_key + time range` |

---

## 15. Тестирование (B8)

### 15.1 Запуск тестов в Docker

Рекомендуемый способ — запускать все тесты **внутри контейнера `api`**, чтобы окружение совпадало с боевым:

```bash
docker compose up -d --build

docker compose exec api pytest tests/tavern -v
```

`/api/v1/test/reset-db` используется только тестами и **выключен по умолчанию**. Для прогона Tavern‑тестов включи его через env:

```bash
# Bash
export ENABLE_TEST_ENDPOINTS=1
export TEST_RESET_TOKEN=local-test-reset-token

docker compose up -d --build
docker compose exec api pytest tests/tavern -v
```

### 15.3 Тестовые наборы и покрытие

![Coverage_report](../assets/report.png)

С более детальной информацией о тестах и покрытии можно ознакомиться в:
[тестовая документация](../tests/tavern/TEST_COVERAGE.md)

---

## 16. Инженерная дисциплина (B10)

### 16.1 Линтинг (B10-1)

```bash
# Ruff (Python linter)
ruff check src/
```

### 16.2 Форматирование (B10-2)

```bash
# Ruff formatter
ruff format src/
```

---

## 17. Ключевые ограничения и упрощения (B7-9)

| #  | Ограничение                         | Где проявляется                                                         | Риск                                                                                               |
|----|-------------------------------------|-------------------------------------------------------------------------|----------------------------------------------------------------------------------------------------|
| 1  | Единственный инстанс API            | `docker-compose.yml` — один контейнер `api`                             | При падении — полная недоступность. В продакшене нужен replicas/LB.                                |
| 2  | Guardrails не real-time             | Проверка каждые 30 сек (CHECK_INTERVAL_SECONDS)                         | Деградация может длиться до 30 сек до обнаружения.                                                 |
| 3  | OOO-атрибуция при каждом батче      | `_reconcile_out_of_order_attribution`                                   | При большом объёме событий — потенциальная нагрузка на БД.                                         |
| 4  | Cooldown параметры — env vars       | Настройка требует перезапуска                                           | Нет hot reload конфигурации.                                                                       |
| 5  | Нет горизонтального масштабирования | Один контейнер, один GuardrailChecker                                   | Дублирование guardrail-проверок при нескольких инстансах (нет leader election).                    |
| 6  | Нет rate limiting                   | API не имеет rate limit                                                 | Возможен abuse / DoS.                                                                              |
| 7  | Нет pagination для событий          | `POST /events` принимает батч любого размера                            | Большие батчи могут OOM. На практике Pydantic ограничивает.                                        |
| 8  | Простая аутентификация              | JWT без refresh token                                                   | Token expiry = 3600 сек, после — перелогин.                                                        |
| 9  | Нет конфликтных доменов             | Конфликт решается только на уровне «один активный эксперимент на флаг»  | Конфликты "на поверхности" (разные флаги, один экран) не отслеживаются — это ТЗ часть C (допфича). |
| 10 | Метрики не кешируются               | Отчёты считаются на лету из БД                                          | При большом объёме данных — медленные отчёты.                                                      |
| 11 | Версионирование экспериментов       | `version` инкрементируется, но предыдущие конфигурации перезаписываются | Полная история версий с diff не реализована (только version counter + ReviewHistory).              |

---

## 18. Демо-сценарии

### 18.1 Happy-Path (B1-5): Полный сквозной сценарий
happy-path прогоняется в [тест_е09](../tests/tavern/test_09_integration_happy_path.tavern.yaml)

```
1. POST /login → получить токен
2. POST /flags → создать флаг button_color (type=string, default=green)
3. POST /event-types → создать exposure (is_exposure=true)
4. POST /event-types → создать click (requires_exposure=true)
5. POST /metrics → создать click_conversion (conversion_rate по click)
6. POST /experiments → создать эксперимент на button_color (A=green ctrl, B=blue)
7. POST /experiments/{id}/submit → на ревью
8. POST /experiments/{id}/approve → одобрить
9. POST /experiments/{id}/start → запустить
10. POST /decide → получить variant для субъекта
11. POST /events → отправить exposure
12. POST /events → отправить click
13. GET /reports/{id}?from=...&to=... → увидеть метрики по вариантам
14. POST /experiments/{id}/complete → завершить с rollout + обоснование
```

### 18.3 Guardrail сценарий

Сценарий проверяется в [test_08](../tests/tavern/test_08_guardrails_and_reports.tavern.yaml)

```
1. Создать метрику error_rate
2. Создать guardrail: metric_key=error_rate, threshold=0.1, window_minutes=5, action=pause
3. Запустить эксперимент
4. Отправить события: exposure для 10 субъектов, error для 2 субъектов (20% > 10%)
5. Подождать 30 сек (CHECK_INTERVAL_SECONDS)
6. GET /experiments/{id} → status = paused
7. GET /guardrails/experiment/{id}/history → запись с metric_value, threshold, action
```

---

## 19. Матрица соответствия задание-критерий-реализация

| ID задания | ID критерия | Проблема/риск                                    | Где реализовано                                                   | Как проверяется                                        | Какие данные нужны                                           | Статус |
|------------|-------------|--------------------------------------------------|-------------------------------------------------------------------|--------------------------------------------------------|--------------------------------------------------------------|--------|
| 3.7        | B1-1        | Отсутствие предусловий → жюри не может запустить | Раздел 1 README, `docker-compose.yml`                             | Прочитать README § 1.1–1.2                             | —                                                            | ✅      |
| 3.7        | B1-2        | Нет команд → неоднозначный запуск                | README § 1.3, `docker-compose.yml`                                | `docker compose up --build -d`                         | Docker, свободный порт 80                                    | ✅      |
| 3.7        | B1-3        | Скрытые шаги → жюри не может воспроизвести       | `start.sh`, `docker-compose.yml`                                  | Только `docker compose up --build -d`                  | —                                                            | ✅      |
| 3.7        | B1-4        | Сервис не стартует                               | `main.py` lifespan, healthcheck                                   | `curl /api/v1/health` → 200                            | —                                                            | ✅      |
| A/B1-5     | B1-5        | Сквозной путь не работает                        | `api/decide.py → services/ → api/events.py → api/reports.py`      | Сценарий § 18.1                                        | Тестовые данные § 18.1                                       | ✅      |
| 1.3        | B2-1        | default не возвращается без эксперимента         | `services/DecisionService.py` → `_build_default_resolution()`     | `POST /decide` для флага без эксперимента              | Флаг `button_color`, default=`green`, субъект `u-001`        | ✅      |
| 2.7        | B2-2        | Пользователь вне таргетинга получает вариант     | `services/DecisionService.py` → `_is_targeting_match()`           | `POST /decide` с атрибутами не проходящими правило     | Эксперимент с `targeting_rule`, субъект без нужного атрибута | ✅      |
| 3.4        | B2-3        | При применимости возвращается default            | `services/DecisionService.py` → `_select_variant_by_bucket()`     | `POST /decide` для субъекта в аудитории                | Эксперимент running, субъект в аудитории                     | ✅      |
| 3.5.1      | B2-4        | Результат меняется без изменений                 | `services/DecisionService.py` → `_bucket()` (SHA-256)             | Повторный `POST /decide` с теми же данными             | Тот же субъект, те же условия                                | ✅      |
| 2.2        | B2-5        | Распределение не соответствует весам             | `services/DecisionService.py` → `_select_variant_by_bucket()`     | 1000+ вызовов decide с разными subject_id              | Эксперимент с 2 вариантами (50%/50%)                         | ✅      |
| 2.5        | B3-1        | Переход draft→in_review не работает              | `services/ExperimentService.py` → `submit_for_review()`           | `POST /experiments/{id}/submit`                        | Draft эксперимент, user = owner                              | ✅      |
| 2.4        | B3-2        | in_review→approved не работает                   | `services/ExperimentService.py` → `approve_experiment()`          | `POST /experiments/{id}/approve` N раз                 | Аппруверы, threshold                                         | ✅      |
| 2.4        | B3-3        | Запуск без одобрений                             | `services/ExperimentService.py` → `start_experiment()`            | `POST /experiments/{id}/start` из in_review → 409      | Не одобренный эксперимент                                    | ✅      |
| 2.5        | B3-4        | Запрещённые переходы                             | `services/ExperimentService.py` → каждый метод                    | `POST /experiments/{id}/start` из draft → 409          | Эксперимент в draft                                          | ✅      |
| 0.3        | B3-5        | Не-аппрувер может одобрить                       | `services/ExperimentService.py` → `_get_approver_policy()`        | `POST /approve` от VIEWER → 403                        | VIEWER пользователь                                          | ✅      |
| 4.2        | B4-1        | Невалидные типы принимаются                      | `services/EventService.py` → `_validate_events()`                 | `POST /events` с невалидным timestamp → rejected       | Событие с `timestamp: "not-a-date"`                          | ✅      |
| 4.2        | B4-2        | Неполное событие принимается                     | `services/EventService.py` → `_missing_required_fields()`         | `POST /events` без required_fields → rejected          | Тип с required_fields, событие без них                       | ✅      |
| 4.3        | B4-3        | Дубликат учитывается дважды                      | `services/EventService.py` → `get_existing_event_ids()`           | `POST /events` с тем же event_id → duplicates:1        | Два события с одним event_id                                 | ✅      |
| 4.4.1      | B4-4        | Экспозиция не связана с decision                 | `models/db/Event.py` → `decision_id` обязателен                   | `POST /events` с exposure, проверить decision_id       | Exposure + валидный decision_id                              | ✅      |
| 4.4.1      | B4-5        | Конверсия без exposure учитывается               | `services/ReportService.py` → `_is_attributed()`                  | Отчёт: click без exposure → value=0                    | Click-событие без exposure для того же decision              | ✅      |
| 6.2        | B5-1        | metric_key не задан                              | `models/db/Guardrail.py` → `metric_key` not null                  | `POST /guardrails` → metric_key обязателен             | —                                                            | ✅      |
| 6.2        | B5-2        | threshold не задан                               | `models/db/Guardrail.py` → `threshold` not null                   | `POST /guardrails` → threshold обязателен              | —                                                            | ✅      |
| 6.3        | B5-3        | Превышение не обнаруживается                     | `services/GuardrailChecker.py` → `_check_experiment_guardrails()` | Сценарий § 18.3                                        | Метрика + события с деградацией                              | ✅      |
| 6.4        | B5-4        | Действие не выполняется                          | `services/GuardrailChecker.py` → `_execute_action()`              | Проверить status после trigger                         | error_rate > threshold                                       | ✅      |
| 6.5        | B5-5        | Срабатывание не в аудите                         | `GuardrailHistory` + `guardrail_history_repo.create()`            | `GET /guardrails/experiment/{id}/history`              | —                                                            | ✅      |
| 3.6        | B5-6        | Нет ограничения участия                          | `services/DecisionService.py` → cooldown + MAX_ACTIVE             | `POST /decide` 100+ раз, проверить что часть → default | Субъект с > 10 экспериментов                                 | ✅      |
| 5.2        | B6-1        | Фильтр периода не работает                       | `api/reports.py` → `from`, `to` query params                      | `GET /reports/{id}?from=...&to=...` с разными окнами   | Эксперимент с событиями в разных периодах                    | ✅      |
| 5.3        | B6-2        | Нет разреза по вариантам                         | `services/ReportService.py` → `variant_results`                   | Проверить variants[] в ответе                          | Эксперимент с 2+ вариантами                                  | ✅      |
| 5.4        | B6-3        | Метрики не в отчёте                              | `services/ReportService.py` → `metric_keys` из эксперимента       | Проверить metrics[] в ответе                           | Эксперимент с metric_keys                                    | ✅      |
| 2.6        | B6-4        | Исход нельзя зафиксировать                       | `api/experiments.py` → `complete_experiment()`                    | `POST /experiments/{id}/complete` → outcome            | rollout/rollback/no_effect                                   | ✅      |
| 2.6        | B6-5        | Решение без обоснования                          | `OutcomeRequest` → `comment` min_length=1                         | complete без comment → 422                             | —                                                            | ✅      |
| —          | B7-1        | Нейминг неоднозначен                             | Все модули, эндпоинты, поля                                       | Ревью кода                                             | —                                                            | ✅      |
| —          | B7-2        | Границы модулей размыты                          | README § 2.6                                                      | Ревью структуры                                        | —                                                            | ✅      |
| —          | B7-3        | Матрица не заполнена                             | README § 19                                                       | Ревью матрицы                                          | —                                                            | ✅      |
| —          | B7-4        | Решения не зафиксированы                         | README § 4 (ADR-1..8)                                             | Ревью ADRs                                             | —                                                            | ✅      |
| —          | B7-5        | Нет C4 Context                                   | README § 2.2                                                      | Ревью диаграммы                                        | —                                                            | ✅      |
| —          | B7-6        | Нет C4 Container                                 | README § 2.3                                                      | Ревью диаграммы                                        | —                                                            | ✅      |
| —          | B7-7        | Нет C4 Component для критичного пути             | README § 2.4                                                      | Ревью диаграммы                                        | —                                                            | ✅      |
| —          | B7-8        | Нет карты репозитория                            | README § 2.5                                                      | Ревью карты                                            | —                                                            | ✅      |
| —          | B7-9        | Ограничения не зафиксированы                     | README § 17                                                       | Ревью таблицы                                          | —                                                            | ✅      |
| —          | B8-1        | Нет негативных тестов                            | `tests/`                                                          | Запуск тестов                                          | —                                                            | ✅      |
| —          | B8-2        | Нет интеграционных тестов                        | `tests/`                                                          | Запуск тестов                                          | —                                                            | ✅      |
| —          | B8-4        | Нет отчёта по тестированию                       | README § 15                                                       | `pytest --cov`                                         | —                                                            | ✅      |
| 3.7        | B9-1        | /ready не работает                               | `main.py` → `ready()`                                             | `curl /api/v1/ready` → 200                             | —                                                            | ✅      |
| 3.7        | B9-2        | /health не работает                              | `main.py` → `health()`                                            | `curl /api/v1/health` → 200                            | —                                                            | ✅      |
| —          | B9-3        | Нет метрик                                       | API ответы, guardrail history                                     | Демо                                                   | —                                                            | ✅      |
| —          | B9-4        | Логи неструктурированные                         | `logging` модуль во всех сервисах                                 | Демо: docker logs                                      | —                                                            | ✅      |
| —          | B9-6        | Нет учёта нагрузки                               | README § 14.4                                                     | Ревью                                                  | —                                                            | ✅      |
| —          | B9-7        | Нет оптимизации                                  | README § 14.5, индексы в моделях                                  | Ревью                                                  | —                                                            | ✅      |
| —          | B10-1       | Нет линтинга                                     | `ruff check src/`                                                 | Запуск команды                                         | —                                                            | ✅      |
| —          | B10-2       | Нет форматирования                               | `ruff format src/`                                                | Запуск команды                                         | —                                                            | ✅      |

---