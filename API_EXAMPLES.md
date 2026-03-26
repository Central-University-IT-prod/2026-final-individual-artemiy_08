# LOTTY A/B Platform — примеры запросов (JSON + curl)

Базовый URL (локально, docker compose):

- `BASE_URL=http://localhost:80/api/v1`

Во всех защищённых ручках нужен JWT:

- `Authorization: Bearer <accessToken>`

Ниже примеры в двух форматах:

- **JSON**: тело запроса, которое удобно копировать в Swagger UI (Try it out)
- **curl**: готовая команда

---

## 0) Health / Ready

### GET `/health`

curl:

```bash
curl -fsS "http://localhost:80/api/v1/health"
```

### GET `/ready`

curl:

```bash
curl -fsS "http://localhost:80/api/v1/ready"
```

---

## 1) Auth

### POST `/login` (успех)

JSON:

```json
{
  "email": "admin@mail.ru",
  "password": "123123123aA!"
}
```

curl:

```bash
curl -sS -X POST "http://localhost:80/api/v1/login" \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@mail.ru","password":"123123123aA!"}'
```

### POST `/login` (ошибка: неверный пароль)

JSON:

```json
{
  "email": "admin@mail.ru",
  "password": "wrong"
}
```

---

## 2) Test-only: очистка БД (для тестов)

### POST `/test/reset-db` (ADMIN only)

Эндпоинт **выключен по умолчанию**. Чтобы включить его, при старте сервиса нужно:

- `ENABLE_TEST_ENDPOINTS=1`
- `TEST_RESET_TOKEN=<секрет>`

И передавать заголовок:

- `X-Test-Reset-Token: <секрет>`

curl (предполагается, что `TOKEN` уже получен через `/login`):

```bash
curl -sS -X POST "http://localhost:80/api/v1/test/reset-db" \
  -H "Authorization: Bearer $TOKEN" \
  -H "X-Test-Reset-Token: $TEST_RESET_TOKEN"
```

---

## 3) Users (ADMIN only)

### POST `/users` (создать пользователя)

JSON:

```json
{
  "email": "experimenter@test.com",
  "full_name": "Test Experimenter",
  "password": "TestPass123!",
  "role": "EXPERIMENTER"
}
```

curl:

```bash
curl -sS -X POST "http://localhost:80/api/v1/users" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"email":"experimenter@test.com","full_name":"Test Experimenter","password":"TestPass123!","role":"EXPERIMENTER"}'
```

### GET `/users?size=50&page=0`

curl:

```bash
curl -sS "http://localhost:80/api/v1/users?size=50&page=0" \
  -H "Authorization: Bearer $TOKEN"
```

### PATCH `/users/{id}/role` (сменить роль)

JSON:

```json
{
  "role": "VIEWER"
}
```

curl:

```bash
curl -sS -X PATCH "http://localhost:80/api/v1/users/<USER_UUID>/role" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"role":"VIEWER"}'
```

---

## 4) Feature Flags

### POST `/flags` (ADMIN only, string)

JSON:

```json
{
  "key": "test_button_color",
  "type": "string",
  "default": "green"
}
```

curl:

```bash
curl -sS -X POST "http://localhost:80/api/v1/flags" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"key":"test_button_color","type":"string","default":"green"}'
```

### POST `/flags` (ADMIN only, number)

JSON:

```json
{
  "key": "test_max_items",
  "type": "number",
  "default": 10
}
```

### POST `/flags` (ADMIN only, bool)

JSON:

```json
{
  "key": "test_feature_enabled",
  "type": "bool",
  "default": false
}
```

### GET `/flags?size=50&page=0`

curl:

```bash
curl -sS "http://localhost:80/api/v1/flags?size=50&page=0" \
  -H "Authorization: Bearer $TOKEN"
```

### GET `/flags/{key}`

curl:

```bash
curl -sS "http://localhost:80/api/v1/flags/test_button_color" \
  -H "Authorization: Bearer $TOKEN"
```

### PATCH `/flags/{key}/default` (ADMIN only)

JSON:

```json
{
  "default": "blue"
}
```

curl:

```bash
curl -sS -X PATCH "http://localhost:80/api/v1/flags/test_button_color/default" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"default":"blue"}'
```

---

## 5) Event Types (ADMIN only)

### POST `/event-types` (exposure)

JSON:

```json
{
  "key": "exposure",
  "name": "Exposure",
  "required_fields": ["screen"],
  "validation_rules": null,
  "requires_exposure": false,
  "is_exposure": true
}
```

curl:

```bash
curl -sS -X POST "http://localhost:80/api/v1/event-types" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"key":"exposure","name":"Exposure","required_fields":["screen"],"validation_rules":null,"requires_exposure":false,"is_exposure":true}'
```

### POST `/event-types` (click, requires exposure)

JSON:

```json
{
  "key": "click",
  "name": "Click",
  "required_fields": ["screen", "element"],
  "validation_rules": null,
  "requires_exposure": true,
  "is_exposure": false
}
```

curl:

```bash
curl -sS -X POST "http://localhost:80/api/v1/event-types" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"key":"click","name":"Click","required_fields":["screen","element"],"validation_rules":null,"requires_exposure":true,"is_exposure":false}'
```

### GET `/event-types?include_archived=false`

curl:

```bash
curl -sS "http://localhost:80/api/v1/event-types?include_archived=false" \
  -H "Authorization: Bearer $TOKEN"
```

### GET `/event-types/{key}`

curl:

```bash
curl -sS "http://localhost:80/api/v1/event-types/click" \
  -H "Authorization: Bearer $TOKEN"
```

### PATCH `/event-types/{key}`

JSON:

```json
{
  "name": "Click (updated)",
  "required_fields": ["screen", "element"],
  "validation_rules": null,
  "requires_exposure": true,
  "is_exposure": false
}
```

curl:

```bash
curl -sS -X PATCH "http://localhost:80/api/v1/event-types/click" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"name":"Click (updated)","required_fields":["screen","element"],"validation_rules":null,"requires_exposure":true,"is_exposure":false}'
```

### POST `/event-types/{key}/archive`

curl:

```bash
curl -sS -X POST "http://localhost:80/api/v1/event-types/click/archive" \
  -H "Authorization: Bearer $TOKEN"
```

---

## 6) Metrics

### POST `/metrics` (ADMIN only, conversion_rate)

JSON:

```json
{
  "key": "click_conversion",
  "name": "Click conversion rate",
  "description": "Subjects with click / subjects with exposure",
  "event_type_key": "click",
  "aggregation": "conversion_rate",
  "value_field": null
}
```

curl:

```bash
curl -sS -X POST "http://localhost:80/api/v1/metrics" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"key":"click_conversion","name":"Click conversion rate","description":"Subjects with click / subjects with exposure","event_type_key":"click","aggregation":"conversion_rate","value_field":null}'
```

### POST `/metrics` (ADMIN only, error_rate)

JSON:

```json
{
  "key": "error_rate",
  "name": "Error rate",
  "description": "Subjects with error / total subjects",
  "event_type_key": "error",
  "aggregation": "error_rate",
  "value_field": null
}
```

curl:

```bash
curl -sS -X POST "http://localhost:80/api/v1/metrics" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"key":"error_rate","name":"Error rate","description":"Subjects with error / total subjects","event_type_key":"error","aggregation":"error_rate","value_field":null}'
```

### GET `/metrics?include_archived=false`

curl:

```bash
curl -sS "http://localhost:80/api/v1/metrics?include_archived=false" \
  -H "Authorization: Bearer $TOKEN"
```

### GET `/metrics/{key}`

curl:

```bash
curl -sS "http://localhost:80/api/v1/metrics/error_rate" \
  -H "Authorization: Bearer $TOKEN"
```

### PUT `/metrics/{key}` (ADMIN only)

JSON:

```json
{
  "name": "Error rate (updated)",
  "description": "Updated description",
  "event_type_key": "error",
  "aggregation": "error_rate",
  "value_field": null,
  "is_archived": false
}
```

curl:

```bash
curl -sS -X PUT "http://localhost:80/api/v1/metrics/error_rate" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"name":"Error rate (updated)","description":"Updated description","event_type_key":"error","aggregation":"error_rate","value_field":null,"is_archived":false}'
```

### POST `/metrics/{key}/archive` (ADMIN only)

curl:

```bash
curl -sS -X POST "http://localhost:80/api/v1/metrics/error_rate/archive" \
  -H "Authorization: Bearer $TOKEN"
```

---

## 7) Experiments

### POST `/experiments` (EXPERIMENTER only)

JSON:

```json
{
  "flag_key": "test_button_color",
  "name": "Button color experiment",
  "priority": 100,
  "audience_share": 0.5,
  "targeting_rule": "country IN ['RU','KZ'] AND platform == 'ios'",
  "primary_metric_key": "click_conversion",
  "metric_keys": ["click_conversion"],
  "variants": [
    {"name": "A", "value": "green", "weight": 0.25, "is_control": true},
    {"name": "B", "value": "blue",  "weight": 0.25, "is_control": false}
  ],
  "guardrails": []
}
```

curl:

```bash
curl -sS -X POST "http://localhost:80/api/v1/experiments" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"flag_key":"test_button_color","name":"Button color experiment","priority":100,"audience_share":0.5,"targeting_rule":"country IN ['\''RU'\'','\''KZ'\''] AND platform == '\''ios'\''","primary_metric_key":"click_conversion","metric_keys":["click_conversion"],"variants":[{"name":"A","value":"green","weight":0.25,"is_control":true},{"name":"B","value":"blue","weight":0.25,"is_control":false}],"guardrails":[]}'
```

### GET `/experiments?size=50&page=0`

curl:

```bash
curl -sS "http://localhost:80/api/v1/experiments?size=50&page=0" \
  -H "Authorization: Bearer $TOKEN"
```

### GET `/experiments/{id}`

curl:

```bash
curl -sS "http://localhost:80/api/v1/experiments/<EXP_UUID>" \
  -H "Authorization: Bearer $TOKEN"
```

### PUT `/experiments/{id}` (обновление в draft)

JSON:

```json
{
  "name": "Button color experiment (v2)",
  "priority": 90,
  "audience_share": 0.6,
  "targeting_rule": "country IN ['RU','KZ'] AND platform == 'ios'",
  "primary_metric_key": "click_conversion",
  "metric_keys": ["click_conversion"],
  "variants": [
    {"name": "A", "value": "green", "weight": 0.3, "is_control": true},
    {"name": "B", "value": "blue",  "weight": 0.3, "is_control": false}
  ],
  "guardrails": []
}
```

curl:

```bash
curl -sS -X PUT "http://localhost:80/api/v1/experiments/<EXP_UUID>" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"name":"Button color experiment (v2)","priority":90,"audience_share":0.6,"targeting_rule":"country IN ['\''RU'\'','\''KZ'\''] AND platform == '\''ios'\''","primary_metric_key":"click_conversion","metric_keys":["click_conversion"],"variants":[{"name":"A","value":"green","weight":0.3,"is_control":true},{"name":"B","value":"blue","weight":0.3,"is_control":false}],"guardrails":[]}'
```

### POST `/experiments/{id}/submit`

curl:

```bash
curl -sS -X POST "http://localhost:80/api/v1/experiments/<EXP_UUID>/submit" \
  -H "Authorization: Bearer $TOKEN"
```

### POST `/experiments/{id}/approve` (APPROVER/ADMIN)

JSON:

```json
{
  "comment": "Looks good"
}
```

### POST `/experiments/{id}/reject` (APPROVER/ADMIN)

JSON:

```json
{
  "comment": "Need fixes"
}
```

### POST `/experiments/{id}/reset` (owner или ADMIN; только из rejected)

curl:

```bash
curl -sS -X POST "http://localhost:80/api/v1/experiments/<EXP_UUID>/reset" \
  -H "Authorization: Bearer $TOKEN"
```

### POST `/experiments/{id}/start`

curl:

```bash
curl -sS -X POST "http://localhost:80/api/v1/experiments/<EXP_UUID>/start" \
  -H "Authorization: Bearer $TOKEN"
```

### POST `/experiments/{id}/pause`

curl:

```bash
curl -sS -X POST "http://localhost:80/api/v1/experiments/<EXP_UUID>/pause" \
  -H "Authorization: Bearer $TOKEN"
```

### POST `/experiments/{id}/resume`

curl:

```bash
curl -sS -X POST "http://localhost:80/api/v1/experiments/<EXP_UUID>/resume" \
  -H "Authorization: Bearer $TOKEN"
```

### POST `/experiments/{id}/complete`

JSON:

```json
{
  "outcome": "rollout",
  "comment": "Variant B wins"
}
```

### POST `/experiments/{id}/archive`

curl:

```bash
curl -sS -X POST "http://localhost:80/api/v1/experiments/<EXP_UUID>/archive" \
  -H "Authorization: Bearer $TOKEN"
```

---

## 8) Decide

### POST `/decide`

JSON:

```json
{
  "subject_id": "u-001",
  "subject_attributes": {
    "country": "RU",
    "platform": "ios",
    "app_version": "2.1.0"
  },
  "flag_keys": ["test_button_color"],
  "request_id": "req-001"
}
```

curl:

```bash
curl -sS -X POST "http://localhost:80/api/v1/decide" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"subject_id":"u-001","subject_attributes":{"country":"RU","platform":"ios","app_version":"2.1.0"},"flag_keys":["test_button_color"],"request_id":"req-001"}'
```

---

## 9) Events

### POST `/events` (батч: exposure + click)

JSON:

```json
{
  "events": [
    {
      "event_id": "evt-exposure-001",
      "decision_id": "<DECISION_ID>",
      "type": "exposure",
      "timestamp": "2026-02-23T10:00:00Z",
      "properties": {"screen": "checkout"}
    },
    {
      "event_id": "evt-click-001",
      "decision_id": "<DECISION_ID>",
      "type": "click",
      "timestamp": "2026-02-23T10:01:00Z",
      "properties": {"screen": "checkout", "element": "buy_button"}
    }
  ]
}
```

### POST `/events` (ошибка: невалидный timestamp)

JSON:

```json
{
  "events": [
    {
      "event_id": "evt-bad-ts-001",
      "decision_id": "<DECISION_ID>",
      "type": "click",
      "timestamp": "not-a-date",
      "properties": {"screen": "checkout", "element": "buy_button"}
    }
  ]
}
```

---

## 10) Reports

### GET `/reports/{experiment_id}?from=...&to=...`

curl:

```bash
curl -sS "http://localhost:80/api/v1/reports/<EXP_UUID>?from=2026-02-01T00:00:00Z&to=2026-02-28T23:59:59Z" \
  -H "Authorization: Bearer $TOKEN"
```

---

## 11) Guardrails

### POST `/guardrails` (создать)

JSON:

```json
{
  "experiment_id": "<EXP_UUID>",
  "metric_key": "error_rate",
  "threshold": 0.1,
  "window_minutes": 5,
  "action": "pause"
}
```

### GET `/guardrails/{id}`

curl:

```bash
curl -sS "http://localhost:80/api/v1/guardrails/<GUARDRAIL_UUID>" \
  -H "Authorization: Bearer $TOKEN"
```

### PUT `/guardrails/{id}` (обновить)

JSON:

```json
{
  "metric_key": "error_rate",
  "threshold": 0.15,
  "window_minutes": 10,
  "action": "rollback"
}
```

### DELETE `/guardrails/{id}`

curl:

```bash
curl -sS -X DELETE "http://localhost:80/api/v1/guardrails/<GUARDRAIL_UUID>" \
  -H "Authorization: Bearer $TOKEN"
```

### GET `/guardrails/experiment/{experiment_id}`

curl:

```bash
curl -sS "http://localhost:80/api/v1/guardrails/experiment/<EXP_UUID>" \
  -H "Authorization: Bearer $TOKEN"
```

### GET `/guardrails/experiment/{experiment_id}/history`

curl:

```bash
curl -sS "http://localhost:80/api/v1/guardrails/experiment/<EXP_UUID>/history" \
  -H "Authorization: Bearer $TOKEN"
```

### GET `/guardrails/{guardrail_id}/history`

curl:

```bash
curl -sS "http://localhost:80/api/v1/guardrails/<GUARDRAIL_UUID>/history" \
  -H "Authorization: Bearer $TOKEN"
```

