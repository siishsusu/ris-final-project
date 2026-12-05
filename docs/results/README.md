# Результати вимірювань (E1, E4)

Тека містить підсумки експериментів E1 (1/2/3 інстанси API при однаковому RPS) і E4 (сходинки навантаження), графіки, умови стенда й сирі виміри.

## Що де лежить

| Файл | Зміст |
|---|---|
| `report-section.md` | Текст розділу звіту: стенд, методика, результати, вузьке місце, обмеження, висновки |
| `slides.md` | Чернетка трьох слайдів |
| `e1-300-summary.md` | Таблиця E1 при 300 rps (9 прогонів) |
| `e1-600-summary.md` | Таблиця E1 при 600 rps (9 прогонів) |
| `e4-verdict.md` | Вердикт E4: 3 повтори по 7 сходинок, межа інтервалом |
| `bottleneck-r1.md` … `bottleneck-r3.md` | CPU контейнерів і `load1` хоста по сходинках E4 |
| `e1_300_e1.png`, `e1_600_e1.png`, `e4.png` | Графіки |
| `environment.txt` | Версії компонентів, хост, коміт, конфігурація Compose |
| `raw/` | Сирі виміри: `summary.json`, `meta.txt`, `reconcile.txt`, `upstream.txt`, `status_codes.txt`, `metrics.csv` |

## Як відтворити

Кожна серія починається зі свіжого середовища: у PowerShell `wsl --shutdown`, запустити Docker Desktop, відкрити новий термінал Ubuntu.

```bash
cd ~/ris-final-project
docker compose up -d postgres-primary redis postgres-replica
scripts/stand.sh 3
```

**E1 при 300 rps** (усі конфігурації, 3 повтори):
```bash
RATE=300 scripts/run_e1.sh
python3 scripts/list_runs.py results/e1
mv results/e1 results/e1_300
```

**E1 при 600 rps** (спочатку те, що не перевантажене, 1 інстанс останнім):
```bash
RATE=600 CONFIGS="3 2" scripts/run_e1.sh
mv results/e1 results/e1_600_a
RATE=600 CONFIGS="1" scripts/run_e1.sh
mv results/e1 results/e1_600_b

mkdir -p results/e1_600 && cp -r results/e1_600_a/* results/e1_600/ && cp -r results/e1_600_b/* results/e1_600/
mv results/e1_600 results/e1 && python3 scripts/summarize_e1.py && mv results/e1 results/e1_600
```

**E4** (три повтори, кожен після перезапуску середовища; `r` = 1, 2, 3):
```bash
INSTANCES=3 STEPS=800,900,1000,1100,1200,1300,1400 REPEATS=1 scripts/run_e4.sh
head -8 results/e4/3inst/summary.md        # ворота: сходинка 800 стійка, p95 менше 60 мс
r=1
mv results/e4 results/e4_r$r
cat results/e4_r$r/3inst/1/reconcile.txt    # PASS
```

**Збирання результатів:**
```bash
python3 scripts/summarize_e4.py results/e4_r1/3inst results/e4_r2/3inst results/e4_r3/3inst 60
python3 scripts/plot_results.py e4 results/e4_r1/3inst results/e4_r2/3inst results/e4_r3/3inst
python3 scripts/plot_results.py e1 results/e1_300 results/e1_600
for r in 1 2 3; do python3 scripts/bottleneck.py results/e4_r$r/3inst/1 60; done
```

## Як перевірити валідність результатів

З теки `docs/results`:

```bash
# 1. усі звірки запасів пройшли (порожній вивід = немає прогонів без PASS)
grep -L "PASS: stock reconciles" $(find raw -name reconcile.txt)

# 2. кількість прогонів із підсумком k6
find raw -name summary.json | wc -l

# 3. кеш вимкнено, пул = 12/N (рядки згруповано з лічильником)
grep -h -E "pool_per_instance|redis_url" $(find raw -name meta.txt) | sort | uniq -c

# 4. запити розподілені між інстансами майже порівну
for d in $(find raw -name upstream.txt); do echo "$d"; cat "$d"; done
```

Очікування: у пункті 3 `redis_url` порожній, а `DB_POOL_MAX` має значення 12, 6 і 4 для 1, 2 і 3 інстансів. Якщо в `raw/` лежать пробні каталоги, у пунктах 1–3 їх треба виключити (наприклад, обмежити `find` потрібними підкаталогами).

## Відомі обмеження

Повний перелік у розділі 6 `report-section.md`. Головне: усе працює на одному хості разом із генератором k6, CPU-таблиці `bottleneck-r*.md` мають непояснений періодичний візерунок по сходинках (використовувати лише якісно), E4 проведено тільки для 3 інстансів.