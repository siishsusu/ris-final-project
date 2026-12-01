# BookFlow — інструкція із запуску та супроводу

## 1. Призначення

Цей документ описує:
- структуру проєкту та призначення основних файлів;
- запуск Docker-інфраструктури;
- ініціалізацію PostgreSQL і завантаження початкових даних;
- роботу з міграціями;
- генерацію нових CSV-датасетів;
- безпечне додавання даних до наявної БД;
- перевірку PostgreSQL primary/replica та Redis;
- базові команди діагностики.

Основний робочий каталог:

```bash
/mnt/c/UKMA/DIS/project/ris-final-project
```

Усі команди нижче виконуються з кореня проєкту, якщо не зазначено інше.

```bash
cd /mnt/c/UKMA/DIS/project/ris-final-project
```

---

## 2. Архітектура проєкту

BookFlow використовує Docker Compose для запуску сервісів.

| Сервіс | Призначення | Доступ |
|---|---|---|
| `postgres-primary` | Основна PostgreSQL БД, операції читання та запису | `localhost:5432` |
| `postgres-replica` | Асинхронна read replica для звітів | `localhost:5433` |
| `db-init` | Ініціалізація БД, міграції та початкові дані | Одноразовий контейнер |
| `redis` | Кешування даних | `redis:6379` усередині Docker-мережі |
| `api` | FastAPI застосунок | `localhost:8000` |

Усі сервіси підключені до Docker-мережі `bookflow-network`.

### Схема взаємодії

```text
                  API
                   |
          +--------+--------+
          |                 |
          v                 v
   PostgreSQL primary     Redis
      (read/write)        (cache)
          |
          | Streaming replication
          |
          v
   PostgreSQL replica
       (read-only)
```

Primary є основною базою даних. Replica отримує зміни через фізичну асинхронну реплікацію PostgreSQL.

Redis використовується як кеш, а не як основне сховище даних. Для поточної конфігурації вимкнено RDB та AOF persistence. Після перезапуску Redis кеш може бути порожнім — це очікувана поведінка.

---

## 3. Структура проєкту

Основні каталоги та файли:

```text
ris-final-project/
│
├── api/
│   ├── main.py
│   ├── database.py
│   ├── errors.py
│   ├── repository.py
│   ├── routers/
│   └── schemas/
│
├── data_base/
│   ├── __init__.py
│   ├── connection.py
│   ├── init_db.py
│   ├── schema.sql
│   ├── migrate.sql
│   └── migrations/
│       ├── 001_business_operations.sql
│       └── 002_role_privileges.sql
│
├── data_generation/
│   ├── generate_data.py
│   ├── generate_demand_events.py
│   ├── output/
│   ├── output_loadtest_50000/
│   └── output_safety_test/
│
├── docker/
│   ├── pg_hba.conf
│   └── replica-entrypoint.sh
│
├── docs/
│   ├── architecture.md
│   ├── database-design.md
│   ├── http-api.md
│   ├── test-design.md
│   ├── experiments.md
│   ├── future-design.md
│   ├── project-plan.md
│   ├── members/
│   └── diagrams/
│
├── loadtest/
├── tests/
│
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── .env
├── .env.example
├── README.md
└── CHECKLISTS.md
```

### Призначення основних частин

**`api/`**

FastAPI застосунок:
- HTTP endpoints;
- валідація запитів;
- робота з PostgreSQL;
- бізнес-помилки;
- інтеграція з іншими сервісами.

**`data_base/`**

Усе, що стосується структури та ініціалізації БД:
- `schema.sql` — базова структура таблиць та індексів;
- `migrate.sql` — SQL-файл, який використовується в базовому процесі ініціалізації;
- `migrations/` — версійні SQL-міграції;
- `init_db.py` — автоматизована ініціалізація БД, застосування міграцій і завантаження початкових даних.

**`data_generation/`**

Генератори початкових даних і тестових навантажень:
- `generate_data.py` — книги, локації, залишки та CSV для навантажувальних сценаріїв;
- `generate_demand_events.py` — історичні події попиту;
- `output/` — основні CSV-файли, які використовуються під час ініціалізації.

**`docker/`**

Конфігурація PostgreSQL:
- `pg_hba.conf` — правила доступу до PostgreSQL;
- `replica-entrypoint.sh` — створення та запуск фізичної репліки.

**`docs/`**

Документація архітектури, БД, API, тестів та розподілу роботи між учасниками.

---

## 4. Налаштування середовища

### 4.1. Файл `.env`

У репозиторії є шаблон `.env.example`.

Для першого запуску:

```bash
cp .env.example .env
```

За потреби відредагувати `.env`:

```bash
nano .env
```

Основні змінні:

| Змінна | Призначення |
|---|---|
| `POSTGRES_PASSWORD` | Пароль адміністратора PostgreSQL |
| `APP_DATABASE` | Назва робочої БД |
| `APP_USER` | Користувач застосунку |
| `APP_PASSWORD` | Пароль користувача застосунку |
| `REPLICATION_USER` | Користувач реплікації |
| `REPLICATION_PASSWORD` | Пароль реплікації |
| `BOOK_COUNT` | Кількість книг для генератора |
| `DATA_SEED` | Seed генерації |
| `INVENTORY_MIN` | Мінімальний залишок |
| `INVENTORY_MAX` | Максимальний залишок |
| `HOT_STOCK` | Початковий залишок hot SKU |
| `E3_EVENTS` | Кількість подій для E3 |
| `OVERLOAD_EVENTS` | Кількість подій для mixed-навантаження |
| `REDIS_URL` | Адреса Redis для контейнерів |
| `REDIS_MAXMEMORY` | Максимальна пам'ять Redis |

Поточні параметри Redis:

```dotenv
REDIS_URL=redis://redis:6379/0
REDIS_MAXMEMORY=256mb
```

Важливо:
- `.env` містить локальні налаштування та паролі, його не потрібно комітити;
- `.env.example` містить лише шаблонні значення;
- усередині Docker-мережі PostgreSQL доступний за іменами `postgres-primary` і `postgres-replica`, а Redis — `redis`;
- `localhost` усередині контейнера означає сам контейнер, а не інший сервіс.

---

## 5. Перший запуск проєкту

### 5.1. Перевірка конфігурації

```bash
docker compose config --quiet
```

Якщо команда завершується без помилок, конфігурація Compose коректна.

Переглянути список сервісів:

```bash
docker compose config --services
```

### 5.2. Запуск PostgreSQL primary та Redis

```bash
docker compose up -d postgres-primary redis
```

Перевірити статус:

```bash
docker compose ps
```

### 5.3. Ініціалізація бази

Після запуску primary виконується `db-init`:

```bash
docker compose up db-init
```

Цей сервіс:
1. перевіряє наявність бази та користувачів;
2. створює базову структуру;
3. перевіряє CSV-файли;
4. завантажує початкові дані, якщо база ще не заповнена;
5. застосовує версійні міграції;
6. завантажує історичні події попиту, якщо вони ще не завантажені;
7. налаштовує необхідні права доступу.

Успішне завершення:

```text
Database initialization completed.
```

Контейнер `db-init` після цього має статус `Exited (0)`. Це нормально: він виконує одноразове завдання, а не постійно працює.

Переглянути журнал:

```bash
docker compose logs db-init
```

### 5.4. Запуск PostgreSQL replica

```bash
docker compose up -d postgres-replica
```

Replica створюється через `pg_basebackup`, після чого підключається до primary для streaming replication.

### 5.5. Запуск API

Після завершення роботи над API:

```bash
docker compose up -d --build api
```

API буде доступний за адресою:

```text
http://localhost:8000
```

Документація FastAPI:

```text
http://localhost:8000/docs
```

Health endpoint:

```bash
curl http://localhost:8000/health
```

Якщо API ще не інтегрований або його контейнер має статус `Created`, це не означає, що PostgreSQL чи Redis працюють неправильно.

### 5.6. Запуск усієї системи

Коли всі компоненти готові:

```bash
docker compose up --build -d
```

Перевірити всі контейнери:

```bash
docker compose ps -a
```

---

## 6. Перевірка сервісів

### 6.1. Загальний стан

```bash
docker compose ps -a
```

Очікуваний стан:

| Сервіс | Очікуваний статус |
|---|---|
| `postgres-primary` | Up (healthy) |
| `postgres-replica` | Up (healthy) |
| `redis` | Up (healthy) |
| `db-init` | Exited (0) |
| `api` | Up, коли API запущено |

### 6.2. Перевірка primary

```bash
docker compose exec postgres-primary \
    pg_isready -U postgres -d postgres
```

Підключення до робочої БД:

```bash
docker compose exec postgres-primary \
    psql -U bookflow -d bookflow
```

### 6.3. Перевірка replica

```bash
docker compose exec postgres-replica \
    psql -U bookflow -d bookflow \
    -c "SELECT pg_is_in_recovery();"
```

Очікуваний результат:

```text
t
```

Це означає, що сервер працює в режимі recovery як фізична репліка.

### 6.4. Перевірка стану реплікації на primary

```bash
docker compose exec postgres-primary \
    psql -U postgres -d postgres \
    -c "
        SELECT
            application_name,
            state,
            sync_state,
            sent_lsn,
            write_lsn,
            flush_lsn,
            replay_lsn
        FROM pg_stat_replication;
    "
```

Очікувано:
- `state = streaming`;
- `sync_state = async`.

Реплікація в проєкті асинхронна, тому невелика затримка між primary та replica можлива.

### 6.5. Перевірка Redis

```bash
docker compose exec redis redis-cli ping
```

Очікувано:

```text
PONG
```

Перевірка параметрів:

```bash
docker compose exec redis redis-cli CONFIG GET maxmemory
docker compose exec redis redis-cli CONFIG GET maxmemory-policy
docker compose exec redis redis-cli CONFIG GET appendonly
```

Поточна конфігурація:
- максимальна пам'ять — 256 MiB;
- eviction policy — `allkeys-lru`;
- AOF вимкнено;
- Redis не має окремого volume для збереження кешу.

---

## 7. Перевірка даних у PostgreSQL

Підключитися до primary:

```bash
docker compose exec postgres-primary \
    psql -U bookflow -d bookflow
```

Перевірити кількість основних записів:

```sql
SELECT
    (SELECT COUNT(*) FROM books) AS books,
    (SELECT COUNT(*) FROM locations) AS locations,
    (SELECT COUNT(*) FROM inventory) AS inventory_rows,
    (SELECT COUNT(*) FROM sales) AS sales;
```

Поточний початковий датасет:

| Таблиця / показник | Кількість |
|---|---:|
| Books | 20 000 |
| Locations | 10 |
| Inventory rows | 200 000 |
| Inventory copies | 4 498 591 |
| Sales | 0 на момент базової перевірки |
| Demand events | 50 000 |

У таблиці `locations`:
- 3 warehouses;
- 7 stores.

Перевірити розподіл локацій:

```sql
SELECT
    kind,
    COUNT(*) AS locations
FROM locations
GROUP BY kind
ORDER BY kind;
```

Перевірити залишки:

```sql
SELECT
    l.code,
    l.name,
    l.kind,
    COUNT(i.book_id) AS book_count,
    SUM(i.qty) AS total_stock
FROM locations l
LEFT JOIN inventory i ON i.location_id = l.id
GROUP BY l.id, l.code, l.name, l.kind
ORDER BY l.id;
```

Перевірити кількість історичних подій:

```sql
SELECT
    COUNT(*) AS event_count,
    COUNT(DISTINCT store_id) AS stores,
    COUNT(DISTINCT book_id) AS books,
    SUM(qty) AS total_demand
FROM demand_events;
```

---

## 8. Генерація початкових даних

Основний генератор:

```text
data_generation/generate_data.py
```

Він створює:
- `books.csv`;
- `locations.csv`;
- `inventory.csv`;
- `e3_hot_sku.csv`;
- `overload_mixed.csv`.

### 8.1. Перегляд параметрів

```bash
python data_generation/generate_data.py --help
```

Основні параметри:

| Параметр | Призначення |
|---|---|
| `--books` | Кількість книг |
| `--seed` | Seed генерації |
| `--inventory-min` | Мінімальний залишок |
| `--inventory-max` | Максимальний залишок |
| `--hot-stock` | Початковий залишок hot SKU |
| `--e3-events` | Кількість E3-подій |
| `--overload-events` | Кількість mixed-подій |
| `--output` | Каталог для CSV |

### 8.2. Приклад генерації окремого датасету

Щоб не перезаписати поточний базовий датасет, використовуй окремий каталог:

```bash
python data_generation/generate_data.py \
    --books 20000 \
    --seed 42 \
    --inventory-min 5 \
    --inventory-max 40 \
    --hot-stock 10 \
    --e3-events 10000 \
    --overload-events 50000 \
    --output data_generation/output_preview
```

Після генерації перевір файли:

```bash
ls -lh data_generation/output_preview
```

**Важливо:** генератор створює CSV-файли, але сам по собі не додає їхні записи до PostgreSQL.

Він також не є механізмом оновлення наявних записів. Перед генерацією в основний каталог `data_generation/output/` перевір, чи не перезапишеш потрібні CSV.

### 8.3. Історичні події попиту

Окремий генератор:

```text
data_generation/generate_demand_events.py
```

Він створює історичний датасет для `demand_events`, який використовується функцією аналізу дефіциту.

Переглянути доступні аргументи:

```bash
python data_generation/generate_demand_events.py --help
```

Поточний датасет містить 50 000 подій за 168-годинне вікно. Для відтворення результатів експериментів потрібно зберігати seed і часову точку `as_of` з метаданих генерації.

---

## 9. Як додати нові дані до вже заповненої БД

Це важливий момент.

**Повторний запуск `db-init` не є способом додавання нових даних.**

Ініціалізація перевіряє, чи вже є початкові дані. Якщо основні таблиці заповнені, вона зберігає наявні записи та пропускає повторний імпорт. Аналогічно перевіряється наявність історичних demand events.

Тому потрібно розрізняти три операції:

1. Генерація CSV — створює файли.
2. Ініціалізація — створює структуру та завантажує початковий набір у порожню БД.
3. Інкрементальне завантаження — додає нові записи до вже наявної БД.

### 9.1. Додавання записів через SQL

Для невеликої кількості нових записів можна використовувати транзакцію:

```sql
BEGIN;

INSERT INTO books (
    isbn,
    title,
    author,
    category,
    publication_year
)
VALUES (
    '9780000000001',
    'Example Book',
    'Example Author',
    'Fiction',
    2025
);

COMMIT;
```

Якщо потрібно скасувати зміни до `COMMIT`:

```sql
ROLLBACK;
```

Для `inventory` потрібно використовувати наявні `book_id` та `location_id` і не допускати від'ємних залишків.

### 9.2. Масове завантаження CSV

Для великих наборів даних рекомендований процес:

1. Згенерувати CSV в окремому каталозі.
2. Перевірити заголовки, кількість рядків, типи та зовнішні ключі.
3. Завантажити дані в staging table.
4. Перевірити дублікати та конфлікти.
5. Перенести валідні записи до основних таблиць транзакційно.
6. Звірити кількість завантажених рядків.
7. Перевірити primary та replica.

Для завантаження CSV через `psql` можна використовувати `\copy`:

```sql
CREATE TEMP TABLE books_staging (
    id BIGINT,
    isbn TEXT,
    title TEXT,
    author TEXT,
    category TEXT,
    publication_year INTEGER
);
```

Потім у `psql`:

```text
\copy books_staging FROM 'data_generation/output_preview/books.csv' WITH (FORMAT csv, HEADER true)
```

Це лише приклад staging-етапу. Перед перенесенням у `books` потрібно перевірити унікальність ISBN, відповідність схеми та політику генерації ID. Не варто напряму копіювати згенеровані `id` в основну таблицю без перевірки sequence та конфліктів.

Для повторюваного імпорту краще створити окремий Python import-скрипт, який:
- підключається до `bookflow`;
- завантажує CSV;
- перевіряє дані;
- виконує `INSERT` у транзакції;
- обробляє конфлікти;
- записує підсумок імпорту.

---

## 10. Робота з міграціями

Міграції розташовані в:

```text
data_base/migrations/
```

Поточні файли:

```text
001_business_operations.sql
002_role_privileges.sql
```

Міграції застосовуються через:

```text
data_base/init_db.py
```

Система міграцій:
- визначає SQL-файли за версіями;
- застосовує їх у порядку;
- зберігає версію та checksum у `schema_migrations`;
- пропускає вже застосовану міграцію, якщо checksum збігається;
- повідомляє про невідповідність checksum.

### Як додати нову міграцію

Наприклад:

```text
data_base/migrations/003_add_new_feature.sql
```

Правила:
1. Не змінювати вже застосовані міграції.
2. Для змін створювати новий SQL-файл з наступним номером.
3. Перед запуском перевірити SQL на тестовій БД.
4. Не змінювати checksum старої міграції.
5. Застосовувати міграцію через `db-init`.

Після зміни міграції:

```bash
docker compose build db-init
docker compose up db-init
```

Після успішного завершення перевірити структуру та права доступу.

Не потрібно видаляти PostgreSQL volumes для застосування нової міграції.

---

## 11. Підключення до БД з локального середовища

Якщо потрібно підключитися з WSL або клієнта на Windows:

| Параметр | Primary | Replica |
|---|---|---|
| Host | `localhost` | `localhost` |
| Port | `5432` | `5433` |
| Database | `bookflow` | `bookflow` |
| User | `bookflow` | `bookflow` |
| Password | `APP_PASSWORD` | `APP_PASSWORD` |

Усередині Docker-контейнерів потрібно використовувати:

```text
postgresql://bookflow:<APP_PASSWORD>@postgres-primary:5432/bookflow
```

Для звітів:

```text
postgresql://bookflow:<APP_PASSWORD>@postgres-replica:5432/bookflow
```

Для Redis:

```text
redis://redis:6379/0
```

Не вставляти реальні паролі в документацію, Git або скриншоти.

---

## 12. Логи та діагностика

### Перегляд усіх сервісів

```bash
docker compose ps -a
```

### Логи PostgreSQL primary

```bash
docker compose logs --tail=100 postgres-primary
```

### Логи replica

```bash
docker compose logs --tail=100 postgres-replica
```

### Логи ініціалізації

```bash
docker compose logs db-init
```

### Логи Redis

```bash
docker compose logs --tail=100 redis
```

### Логи API

```bash
docker compose logs -f api
```

### Перевірка конфігурації Compose

```bash
docker compose config --quiet
```

### Перевірка контейнерів

```bash
docker compose ps -a
```

Якщо replica не запускається:
1. Перевірити логи `postgres-primary`.
2. Перевірити логи `postgres-replica`.
3. Переконатися, що `db-init` завершився з кодом `0`.
4. Перевірити `REPLICATION_USER` та `REPLICATION_PASSWORD`.
5. Перевірити, чи replica підключається до `postgres-primary`.

Не видаляти volume репліки без розуміння причини помилки та узгодження з командою.

---

## 13. Зупинка та перезапуск

Зупинити сервіси:

```bash
docker compose stop
```

Запустити знову:

```bash
docker compose start
```

Перезапустити окремий сервіс:

```bash
docker compose restart redis
```

Перебудувати та запустити API:

```bash
docker compose up -d --build api
```

Зупинити й видалити контейнери та мережу, зберігши named volumes:

```bash
docker compose down
```

**Заборонена для звичайного використання команда:**

```bash
docker compose down -v
```

Параметр `-v` видаляє named volumes, зокрема `postgres_primary_data` і `postgres_replica_data`. Це може призвести до втрати БД та необхідності повної повторної ініціалізації.

Не видаляти volumes PostgreSQL для звичайного перезапуску, оновлення API або застосування міграцій.

---

## 14. Поточний стан інфраструктури

На момент підготовки цієї інструкції перевірено:

- PostgreSQL 16 primary — працює;
- PostgreSQL 16 replica — працює;
- асинхронна streaming replication — перевірена;
- `db-init` — успішно завершив ініціалізацію;
- базова схема та міграції — застосовані;
- початковий набір даних — завантажений;
- Redis 7 — працює, healthcheck успішний;
- Redis `PING` повертає `PONG`;
- Redis maxmemory — 256 MiB;
- Redis eviction policy — `allkeys-lru`;
- Redis persistence вимкнено.

Redis-інфраструктура готова. Інтеграція Redis-клієнта, кешування availability, TTL та fallback на PostgreSQL має бути реалізована на рівні API.

RabbitMQ, Nginx та моніторинг не входять до поточної конфігурації `docker-compose.yml`; їх не слід вважати розгорнутими лише на підставі цієї інструкції.

---

## 15. Рекомендований порядок дій для нового учасника

1. Отримати репозиторій.
2. Перейти до каталогу проєкту.
3. Створити `.env` на основі `.env.example`.
4. Перевірити `docker compose config --quiet`.
5. Запустити `postgres-primary` і `redis`.
6. Запустити `db-init` та перевірити його логи.
7. Запустити `postgres-replica`.
8. Перевірити стан реплікації.
9. Перевірити кількість записів у таблицях.
10. Запустити API після завершення його інтеграції.
11. Перед зміною схеми створити нову міграцію.
12. Перед додаванням даних перевірити CSV та використати контрольований імпорт.

**Головне правило:** не видаляти PostgreSQL volumes і не перегенеровувати основний датасет без окремого погодження. Для експериментів використовувати окремі каталоги CSV та тестові бази даних.
