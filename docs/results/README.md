# Результати вимірювань (E1–E5)

Тека містить підсумки експериментів E1 (1/2/3 інстанси API при однаковому RPS), E2 (читання з Redis і без нього, свіжість кешу), E3 (одночасні продажі однієї книги) E4 (сходинки навантаження) і E5 (стійкість у часі, піки, відмови), графіки, умови стенда й сирі виміри.

## Що де лежить

| Файл | Зміст |
|---|---|
| `report-section.md` | Текст розділу звіту: стенд, методика, результати, вузьке місце, обмеження, висновки |
| `slides.md` | Чернетка трьох слайдів |
| `e1-300-summary.md` | Таблиця E1 при 300 rps (9 прогонів) |
| `e1-600-summary.md` | Таблиця E1 при 600 rps (9 прогонів) |
| `e2-summary.md` | Результати E2: кеш off/on (SQL на 1000 читань, влучання, p95/p99) і вимір свіжості після продажу |
| `e2_staleness.txt` | Сирий вивід виміру свіжості (5 прогонів, крок опитування 0.05 с) |
| `e3-summary.md` | Результати E3: коректність (A), ідемпотентність (B), затримка hot проти spread при 200, 250, 300 і 400 rps (C) |
| `e4-verdict.md` | Вердикт E4: 3 повтори по 7 сходинок, межа інтервалом |
| `e4-scaling.md` | E4 для 1, 2 і 3 інстансів: межі інтервалами, масштабування, межа за затримкою, якісні висновки з CPU |
| `e4_summary_1inst.txt`, `e4_summary_2inst.txt`, `e4_summary_3inst.txt`, `e4_scaling.txt` | Таблиці сходинок і вердикти по повторах для кожної конфігурації та зведений файл |
| `bottleneck-E4-N1.md`, `bottleneck-E4-N2.md`, `bottleneck-E4-N3.md` | CPU контейнерів і `load1` хоста по сходинках E4 для 1, 2 і 3 інстансів |
| `e5/e5-summary.md` | Результати E5: тривалий прогін (soak), пік навантаження, відмова Redis (`kill` і `pause`, причина затримки виміряна пробою DNS), зупинка одного API-інстанса |
| `bottleneck-r1.md` … `bottleneck-r3.md` | CPU контейнерів і `load1` хоста по сходинках E4 |
| `e1_300_e1.png`, `e1_600_e1.png` | Графіки E1 |
| `e2_cache.png` | Графік E2: p95 і p99 читання з кешем і без (кожен повтор точкою), частка влучань і свіжість |
| `e3_hot_sku.png` | Графік E3 (частина C): p95, p99 і фактичний RPS для hot і spread, кожен повтор точкою |
| `e4_1inst.png`, `e4_2inst.png`, `e4_3inst.png`, `e4.png` | Графіки E4: по конфігурації та спільний (усі 9 повторів, кожна лінія один повтор) |
| `environment.txt` | Версії компонентів, хост, коміт, конфігурація Compose |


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

**E2, свіжість після продажу** (кеш увімкнено, TTL 5 с; виконувати поза основним заміром; після циклу відновити запас `scripts/reset_inventory.sh`, бо цикл списує по одній одиниці):
```bash
docker ps --format '{{.Names}}' | grep -i redis       # назва контейнера Redis
RC="docker exec bookflow-redis redis-cli"             # підставте назву з виводу
$RC PING                                              # PONG
# qty4 це допоміжна функція, що читає залишок книги 1 для магазину 4 через Nginx; визначте її у цій самій сесії
for i in 1 2 3 4 5; do
  del=$($RC DEL bookflow:availability:v1:1)
  old=$(qty4)
  ttl=$($RC TTL bookflow:availability:v1:1)           # очікуємо близько 5; -2 означає, що ключ названо інакше або кеш вимкнено
  code=$(curl -s -o /dev/null -w "%{http_code}" -X POST localhost/sales -H 'Content-Type: application/json' \
         -H "Idempotency-Key: $(cat /proc/sys/kernel/random/uuid)" -d '{"store_id":4,"book_id":1,"qty":1}')
  t0=$(date +%s.%N); last_old=$t0
  while :; do cur=$(qty4); now=$(date +%s.%N); [ "$cur" != "$old" ] && break; last_old=$now; sleep 0.05; done
  awk -v a=$last_old -v b=$now -v t=$t0 -v i=$i -v c=$code -v o=$old -v n=$cur -v d=$del -v l=$ttl \
    'BEGIN{printf "прогін %d: DEL=%s, TTL після заповнення=%s, продаж=%s, було %s стало %s, останнє старе +%.2f с, перше нове +%.2f с\n", i, d, l, c, o, n, a-t, b-t}'
  sleep 6
done | tee results/e2_staleness.txt
```
`DEL=0` у виводі означає, що ключ уже протермінувався (пауза 6 с більша за TTL), це нормально. 

**E2, основні прогони** (кеш off/on × набір 200 і 5000 ID, 3 повтори, порядок off/on чергується; близько 45 хв, комп'ютер не чіпати). Назви `pool200` і `pool5000` означають розмір набору ID (`ID_POOL`), а не пул з'єднань з БД. Спершу канарка, як для E3 (rps ≈ 600, read p95 менше 150 мс):
```bash
export AVAILABILITY_CACHE_TTL_SECONDS=5
CACHE=off scripts/stand.sh 3
RATE=600 REPEATS=1 CONFIGS="3" scripts/run_e1.sh && python3 scripts/list_runs.py results/e1
mv results/e1 results/canary_e2

PSQL="docker exec bookflow-primary psql -U postgres -d bookflow -qAt"
RC="docker exec bookflow-redis redis-cli"
sqlc()   { $PSQL -c "SELECT coalesce(idx_scan,0)+coalesce(seq_scan,0) FROM pg_stat_user_tables WHERE relname='books'"; }
redisc() { $RC INFO stats | tr -d '\r' | awk -F: '/^keyspace_hits/{h=$2} /^keyspace_misses/{m=$2} END{print h, m}'; }

RATE=800
run_e2() {   # cache(on|off)  розмір набору ID  повтор
  local cfg="cache$1_pool$2" R="results/e2/cache$1_pool$2/$3"
  $RC FLUSHALL >/dev/null
  scripts/wait_idle.sh
  sleep 15; local s0=$(sqlc); read h0 m0 <<<"$(redisc)"
  scripts/run_k6.sh e2 $cfg $3 read_only.js RATE=$RATE ID_POOL=$2
  sleep 15; local s1=$(sqlc); read h1 m1 <<<"$(redisc)"
  local reads=$(python3 -c "import json;print(json.load(open('$R/summary.json'))['metrics']['http_reqs']['count'])")
  echo "reads=$reads sql=$((s1-s0)) hits=$((h1-h0)) misses=$((m1-m0))" | tee $R/counters.txt
}

for r in 1 2 3; do
  order="off on"; [ $((r % 2)) -eq 0 ] && order="on off"
  for c in $order; do
    CACHE=$c scripts/stand.sh 3
    for pool in 200 5000; do run_e2 $c $pool $r; done
  done
done
```
**E2, межа окупності кешу** (додаткова серія, лише з кешем; базою слугують шість прогонів без кешу з основної серії; функції `run_e2`, `sqlc`, `redisc` і змінні мають бути визначені, як вище; близько години):
```bash
export AVAILABILITY_CACHE_TTL_SECONDS=5
for r in 1 2 3; do
  pools="500 1000 2000 3000 10000"; [ $((r % 2)) -eq 0 ] && pools="10000 3000 2000 1000 500"
  CACHE=on scripts/stand.sh 3
  for pool in $pools; do run_e2 on $pool $r; done
done
```
Зведення (`results/e2/report_boundary.txt`) будує Python-скрипт, який порівнює діапазон p95/p99 кожного розміру з діапазоном усіх шести прогонів без кешу; вердикт «швидше / в межах шуму / повільніше» залежить від того, чи перекриваються діапазони.

Перевірка лічильників: `hits + misses` приблизно дорівнює `reads`, а `sql` приблизно дорівнює `misses` (відхилення в межах 1–2 %). Паузи по 15 с потрібні, бо статистика PostgreSQL оновлюється із запізненням. SQL рахується за скануваннями таблиці `books` на primary, а не за лічильниками шару API. Лічильники охоплюють весь прогін разом з розігрівом.

**E3** (стенд із 3 інстансами, кеш вимкнено; усе в одній сесії терміналу, бо перевірку обліку треба зберегти одразу після кожного прогону):
```bash
export PSQL="docker exec bookflow-primary psql -U postgres -d bookflow -qAt"
CACHE=off scripts/stand.sh 3
RATE=600 REPEATS=1 CONFIGS="3" scripts/run_e1.sh        # канарка: rps ≈ 600, p95 менше 150 мс
mv results/e1 results/canary_e3

# частина A: 100 одночасних продажів, запас 10 (очікуємо 201=10 409=90 sale_rows=10 final_qty=0)
for r in 1 2 3; do
  scripts/reset_inventory.sh
  $PSQL -c "UPDATE inventory SET qty = 10 WHERE location_id = 4 AND book_id = 1;"
  scripts/run_k6.sh e3 A_correctness $r e3_hot_sku.js PART=A N=100 STORE_ID=4 BOOK_ID=1
  R=results/e3/A_correctness/$r; S=$(sed -n 's/^date_utc=//p' $R/meta.txt)
  { echo "201=$(grep -c 'E3 part=A status=201' $R/k6.log) 409=$(grep -c 'E3 part=A status=409' $R/k6.log)"
    $PSQL -c "SELECT 'sale_rows='||count(*) FROM sales WHERE location_id=4 AND book_id=1 AND created_at >= '$S'" \
          -c "SELECT 'final_qty='||qty FROM inventory WHERE location_id=4 AND book_id=1"; } | tee $R/check.txt
done

# частина B: 20 одночасних копій одного запиту з одним ключем (очікуємо один sale_id, sale_rows=1, запас менший на 1)
for r in 1 2 3; do
  scripts/reset_inventory.sh
  Q0=$($PSQL -c "SELECT qty FROM inventory WHERE location_id=4 AND book_id=1")
  scripts/run_k6.sh e3 B_idempotency $r e3_hot_sku.js PART=B COPIES=20 STORE_ID=4 BOOK_ID=1
  R=results/e3/B_idempotency/$r; S=$(sed -n 's/^date_utc=//p' $R/meta.txt)
  { echo "qty_before=$Q0"
    grep -o 'E3 part=B status=[0-9]* sale_id=[-0-9]*' $R/k6.log | sort | uniq -c
    $PSQL -c "SELECT 'sale_rows='||count(*) FROM sales WHERE location_id=4 AND book_id=1 AND created_at >= '$S'" \
          -c "SELECT 'qty_after='||qty FROM inventory WHERE location_id=4 AND book_id=1"; } | tee $R/check.txt
done

# частина C: spread проти hot при 200, 250, 300 і 400 rps (порядок варіантів чергується між повторами)
for RATE in 200 250 300 400; do
  for r in 1 2 3; do
    modes="spread hot"; [ $((r % 2)) -eq 0 ] && modes="hot spread"
    for mode in $modes; do
      scripts/reset_inventory.sh
      [ "$mode" = hot ] && $PSQL -c "UPDATE inventory SET qty = 1000000 WHERE location_id = 4 AND book_id = 1;"
      scripts/wait_idle.sh
      scripts/run_k6.sh e3 C_${mode}_$RATE $r e3_hot_sku.js PART=C MODE=$mode RATE=$RATE STORE_ID=4 BOOK_ID=1
      R=results/e3/C_${mode}_$RATE/$r
      if [ "$mode" = spread ]; then
        scripts/reconcile.sh $R | tee $R/reconcile.txt | tail -1
      else
        S=$(sed -n 's/^date_utc=//p' $R/meta.txt)
        { echo "201 in nginx: $(grep -c 'method=POST uri=/sales status=201' $R/nginx_access.log)"
          $PSQL -c "SELECT 'rows='||count(*) FROM sales WHERE location_id=4 AND book_id=1 AND created_at >= '$S'" \
                -c "SELECT 'qty='||qty FROM inventory WHERE location_id=4 AND book_id=1"; } | tee $R/check.txt
      fi
    done
  done
done
```
Прогін C займає близько 12–15 хв на кожне значення `RATE` (200, 250, 300, 400). Звірку обліку (`reconcile.sh` і запити для hot) не можна відтворити пізніше: вона дійсна лише одразу після свого прогону, до наступного `reset_inventory.sh`. Тому `check.txt` і `reconcile.txt` зберігаються в циклі. Зведення й таблицю C будуємо лише зі збережених файлів:
```bash
{ for r in 1 2 3; do echo "== A, повтор $r"; cat results/e3/A_correctness/$r/check.txt; done
  for r in 1 2 3; do echo "== B, повтор $r"; cat results/e3/B_idempotency/$r/check.txt; done
  for d in results/e3/C_*; do for r in 1 2 3; do echo "== $(basename $d) повтор $r"
    [ -f $d/$r/reconcile.txt ] && tail -1 $d/$r/reconcile.txt
    [ -f $d/$r/check.txt ] && cat $d/$r/check.txt; done; done; } | tee results/e3/report_data.txt
```
Таблицю затримок C (медіана і мін–макс по повторах, відношення hot/spread) будує Python-скрипт зі `summary.json`.

**E4 для 1 і 2 інстансів** (три повтори, кожен після перезапуску середовища; сходинки підібрано під межу кожної конфігурації; `N` = 1 або 2, `r` = 1, 2, 3):
```bash
CACHE=off scripts/stand.sh $N
# N=1: STEPS=200,300,400,500,600     N=2: STEPS=400,500,600,700,800,900,1000
INSTANCES=$N STEPS=<сходинки> REPEATS=1 scripts/run_e4.sh
head -8 results/e4/${N}inst/summary.md
mv results/e4 results/e4_${N}inst_r$r
cat results/e4_${N}inst_r$r/${N}inst/1/reconcile.txt    # PASS
```

**E4 для 3 інстансів** (три повтори, кожен після перезапуску середовища; `r` = 1, 2, 3):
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
python3 scripts/plot_results.py e2 results/e2 --summary results/e2-summary.md -o results/plots   # p95/p99 із summary.json, влучання й свіжість із e2-summary.md
python3 scripts/plot_results.py e3 results/e3 -o results/plots                                      # частина C із summary.json кожного повтору
for r in 1 2 3; do python3 scripts/bottleneck.py results/e4_r$r/3inst/1 60; done
```

**Збирання E4 для всіх конфігурацій** (каталоги 3 інстансів названо `e4_r$r/3inst`, а 1 і 2 інстансів `e4_${N}inst_r$r/${N}inst`):
```bash
dirs() { N=$1
  if [ "$N" = 3 ]; then echo results/e4_r1/3inst results/e4_r2/3inst results/e4_r3/3inst
  else echo results/e4_${N}inst_r1/${N}inst results/e4_${N}inst_r2/${N}inst results/e4_${N}inst_r3/${N}inst; fi; }
for N in 1 2 3; do
  python3 scripts/summarize_e4.py $(dirs $N) 60 | tee results/e4_summary_${N}inst.txt
  python3 scripts/plot_results.py e4 $(dirs $N); mv e4.png e4_${N}inst.png      # перейменувати до наступного N; якщо скрипт пише e4.png деінде, змініть шлях
  for d in $(dirs $N); do python3 scripts/bottleneck.py $d/1 60; done > bottleneck-E4-N$N.md
done
python3 scripts/plot_results.py e4 $(dirs 1) $(dirs 2) $(dirs 3)                 # спільний графік e4.png
for N in 1 2 3; do echo "##### $N інстанс(и)"; cat results/e4_summary_${N}inst.txt; echo; done > results/e4_scaling.txt
```

## E5: стійкість у часі, піки й відмови

Скрипти: `loadtest/e5_mixed.js` (профілі `PROFILE=steady` і `PROFILE=spike`, потік 80/20), `scripts/timeline.py` (хронологія з журналу Nginx: `timeline.py <nginx_access.log> [кошик, с] [events.txt]`). Функції `prep`, `check_mixed`, `dbsample`, `fault` і змінні (`STORES`, `POOL`) визначаються в сесії терміналу; їх код і димовий тест лежать у `e5/e5-summary.md` (розділ «Відтворення»). Перед кожним тестом: `CACHE=off scripts/stand.sh 3` (для Redis `CACHE=on`), `prep`, перевірка `cat /proc/loadavg | cut -d' ' -f1` (бажано менше 2).

```bash
# soak 40 хв при 800 rps
dbsample results/e5_soak_db.csv & SPID=$!
scripts/run_k6.sh e5 soak_800 1 e5_mixed.js PROFILE=steady RATE=800 WARMUP_S=60 DUR_S=2400 STORE_IDS=$STORES SALE_POOL=$POOL ID_POOL=$POOL
kill $SPID

# пік 300 -> 1400 -> 300 rps (3 повтори, кожен після scripts/stand.sh 3 і prep)
scripts/run_k6.sh e5 spike_300_1400 $r e5_mixed.js PROFILE=spike BASE_RATE=300 SPIKE_RATE=1400 BASE_S=120 SPIKE_S=60 REC_S=240 STORE_IDS=$STORES SALE_POOL=$POOL ID_POOL=$POOL

# Redis недоступний на 60 с, перший прогін (кеш on, лише читання, kill на 52-й секунді)
fault bookflow-redis 52 60 results/e5_redis_events.txt
scripts/run_k6.sh e5 redis_down 1 read_only.js RATE=800 ID_POOL=200 WARMUP_S=30 MEASURE_S=150

# один API-інстанс недоступний на 60 с
fault bookflow-api2 52 60 results/e5_api_events.txt
scripts/run_k6.sh e5 api_down 1 e5_mixed.js PROFILE=steady RATE=600 WARMUP_S=30 DUR_S=180 STORE_IDS=$STORES SALE_POOL=$POOL ID_POOL=$POOL
```
Після кожного прогону: `check_mixed results/e5/<тест>/<повтор> | tee .../check.txt` і `python3 scripts/timeline.py .../nginx_access.log 5 [events] | tee .../timeline.txt` (для soak кошик 300). Кошик 5 с нічого не робить, якщо в журналі Nginx немає поля `rt=` або `request_time=`.

**Проби Redis за режимом відмови.** Функція `fail_test <none|pause|kill> <rps> <повтор>` (код у `e5/e5-summary.md`, розділ «Відтворення») запускає читання з кешем (`read_only.js`, `ID_POOL=200`), через 60 с вводить відмову, ще через 60 с знімає її й будує кошики по 5 с скриптом `/tmp/buckets.py` (його варто покласти в `scripts/`). Результати лежать у `results/e2fail/<режим>_<темп>/<повтор>/` (назва каталогу історична):

```bash
CACHE=on scripts/stand.sh 3
fail_test none 300 1; fail_test pause 300 1; fail_test kill 300 1; fail_test kill 800 1

# причина затримки при kill: розв'язання імені redis (-i після docker exec обов'язковий)
docker kill bookflow-redis
docker exec -i bookflow-api1 python - <<'EOF2'
import socket, time
for i in range(3):
    t = time.time()
    try: socket.getaddrinfo("redis", 6379); print("DNS ок", f"{time.time()-t:.3f} с")
    except Exception as e: print("DNS:", type(e).__name__, f"{time.time()-t:.3f} с")
EOF2
docker start bookflow-redis
```
Очікування: при живому Redis розв'язання 0.0–0.02 с, при зупиненому `gaierror` за ≈3.3 с на виклик.

**Метрика пропущених ітерацій.** У скриптах E2, E3 і E5 `dropped_iterations{phase:...}` завжди 0, а загальний лічильник у `k6.log` (`grep dropped_iterations results/.../k6.log`) показує справжню кількість. Для цих експериментів пропуски беріть із загального лічильника.

<!-- ## Як перевірити валідність результатів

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

# 5. E3: hot-прогони, кількість рядків дорівнює кількості 201 в nginx і qty = 1000000 - rows
for f in $(find raw/e3 -path '*C_hot_*' -name check.txt); do echo "$f"; cat "$f"; done
```

Очікування: у пункті 3 `redis_url` порожній, а `DB_POOL_MAX` має значення 12, 6 і 4 для 1, 2 і 3 інстансів. -->

## Відомі обмеження

Повний перелік у розділі 6 `report-section.md`. Головне: усе працює на одному хості разом із генератором k6, CPU-таблиці `bottleneck-r*.md` мають непояснений періодичний візерунок по сходинках (використовувати лише якісно), E4 проведено для 1, 2 і 3 інстансів із різними діапазонами сходинок, тож межі порівнюються інтервалами, а не точними числами; сходинка вважається стійкою за виконанням щонайменше 95 % цілі, а не за затримкою, і затримка стає непридатною на сходинку-дві раніше (див. `e4-scaling.md`). Для E2: один темп (800 rps) і один TTL (5 с), межу окупності кешу виміряно по семи розмірах набору ID (200–10000) без перевірки переносності на інший темп; у конфігурації «кеш on, 200 ID» початковий прогін повтору 1 збігся з піком `load1` хоста 11.9 (p95 3141 мс, 668 rps) і його перепройдено поза чергуванням порядків (початковий у `results/e2_old`, причину піка не встановлено), свіжість виміряно на одній книзі. Для E3: три повтори на конфігурацію, перевірено 200, 250, 300 і 400 rps (при 250 один повтор hot із трьох зіпсований, при 300 стабільно гірший, тож поріг це перехідна зона між 200 і 300), при 400 rps на гарячій парі розкид між повторами дуже великий (p95 від 41 до 941 мс).