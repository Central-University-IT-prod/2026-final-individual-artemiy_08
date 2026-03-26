# LOTTY A/B Platform - Tavern Test Suite

Комплексный набор автоматизированных тестов для LOTTY A/B Platform, покрывающий все критерии из документации.

## Структура тестов

```
tests/tavern/
├── config.yaml                              # Конфигурация и тестовые данные
├── test_01_health_and_auth.tavern.yaml      # Health checks и аутентификация (B9-1, B9-2)
├── test_02_users.tavern.yaml                # Управление пользователями (B3-5)
├── test_03_feature_flags.tavern.yaml        # Feature flags (B2-1, B1-5)
├── test_04_event_types_and_metrics.tavern.yaml  # Типы событий и метрики (B4-1, B4-2)
├── test_05_experiments_lifecycle.tavern.yaml    # Жизненный цикл экспериментов (B3-1..B3-5)
├── test_06_decide_api.tavern.yaml           # Decide API (B2-1..B2-5)
├── test_07_events.tavern.yaml               # События и атрибуция (B4-1..B4-5)
├── test_08_guardrails_and_reports.tavern.yaml   # Guardrails и отчеты (B5-1..B5-5, B6-1..B6-3)
└── test_09_integration_happy_path.tavern.yaml   # Сквозной сценарий (B1-5)
```

## Покрытие критериев

### Обязательные критерии (B1-B10)

Можно ознакомиться в - [покрытие тестов](TEST_COVERAGE.md)

## Предусловия

1. **Docker и Docker Compose** установлены и запущены.
2. Система LOTTY A/B Platform поднимается по `docker compose up -d` в корне репозитория.
3. Перед запуском тестов необходимо в [конфиге](config.yaml) поле timestamp установить на текущее время (UTC(MSK - 3))
4. если тесты запускаются через докер необходимо перезапустить контейнер приложения с корня репозитория (docker compose up -d --build) для того, чтобы приложение подхватило новый конфиг 
5. Проверка теста [test_08](test_08_guardrails_and_reports.tavern.yaml) занимает длительное время > 35 секунд, так как там заложен таймер для проверки того, что guardrails действительно срабатывают 

## Запуск системы

```bash
docker compose up -d --build
```

## Запуск тестов

### Рекомендуемый способ — через Docker

Все Tavern‑тесты уже установлены внутри образа `api`, поэтому проще всего запускать их так:

```bash
# ВАЖНО: эндпоинт /api/v1/test/reset-db выключен по умолчанию.
# Для прогона тестов его нужно включить env-переменными и пересобрать/перезапустить api.
#
# PowerShell:
#   $env:ENABLE_TEST_ENDPOINTS="1"
#   $env:TEST_RESET_TOKEN="local-test-reset-token"
#
# Bash:
#   export ENABLE_TEST_ENDPOINTS=1
#   export TEST_RESET_TOKEN=local-test-reset-token
#
# docker compose up -d --build

# Запуск всех тестов
docker compose exec api pytest tests/tavern -v

# Запуск конкретного тестового файла
docker compose exec api pytest tests/tavern/test_05_experiments_lifecycle.tavern.yaml -v
```

### Локальный запуск (опционально)

Если нужно запускать Tavern локально без Docker:

```bash
python -m venv venv
venv\Scripts\activate
source venv/bin/activate

pip install -r tests/tavern/requirements.txt

cd tests/tavern
pytest -v
```

## Конфигурация

Все конфигурационные параметры находятся в `config.yaml`:

### Изменение базового URL

```yaml
variables:
  api_base_url: http://localhost:80/api/v1
```

### Изменение учетных данных администратора

```yaml
variables:
  admin_email: admin@mail.ru
  admin_password: "123123123aA!"
```

### Изменение тестовых данных

Все тестовые данные (флаги, эксперименты, события, метрики) настраиваются в секции `variables` файла `config.yaml`.

## Порядок выполнения тестов

Тесты спроектированы для последовательного выполнения:

1. **test_01** - Проверка здоровья системы и аутентификация
2. **test_02** - Создание тестовых пользователей
3. **test_03** - Создание feature flags
4. **test_04** - Создание типов событий и метрик
5. **test_05** - Тестирование жизненного цикла экспериментов
6. **test_06** - Тестирование Decide API
7. **test_07** - Тестирование приема событий
8. **test_08** - Тестирование guardrails и отчетов
9. **test_09** - Полный интеграционный сценарий

## Негативные тесты

Каждый тестовый файл включает негативные сценарии:

- Невалидные данные
- Отсутствующие обязательные поля
- Попытки несанкционированного доступа
- Конфликты и недопустимые переходы состояний
- Граничные случаи

## Очистка после тестов

```bash
# Остановка и удаление контейнеров с данными
docker compose down -v
```