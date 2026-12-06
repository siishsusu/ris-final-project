# Результати вимірювань (E1, E3, E4)

Тека містить підсумки експериментів E1 (1/2/3 інстанси API при однаковому RPS), E3 (одночасні продажі однієї книги) і E4 (сходинки навантаження), графіки, умови стенда й сирі виміри.

## Що де лежить

| Файл | Зміст |
|---|---|
| `report-section.md` | Текст розділу звіту: стенд, методика, результати, вузьке місце, обмеження, висновки |
| `e1/e1-300-summary.md` | Таблиця E1 при 300 rps (9 прогонів) |
| `e1/e1-600-summary.md` | Таблиця E1 при 600 rps (9 прогонів) |
| `e3/e3-summary.md` | Результати E3: коректність (A), ідемпотентність (B), затримка hot проти spread при 200 і 400 rps (C) |
| `e4/e4-verdict.md` | Вердикт E4: 3 повтори по 7 сходинок, межа інтервалом |
| `e4/e4-scaling.md` | E4 для 1, 2 і 3 інстансів: межі інтервалами, масштабування, межа за затримкою, якісні висновки з CPU |
| `e4/e4_summary_1inst.txt`, `e4/e4_summary_2inst.txt`, `e4/e4_summary_3inst.txt`, `e4/e4_scaling.txt` | Таблиці сходинок і вердикти по повторах для кожної конфігурації та зведений файл |
| `e4/bottleneck-E4-N1.md`, `e4/bottleneck-E4-N2.md`, `e4/bottleneck-E4-N3.md` | CPU контейнерів і `load1` хоста по сходинках E4 для 1, 2 і 3 інстансів |
| `e4/bottleneck-r1.md`, `e4/bottleneck-r2.md` `e4/bottleneck-r3.md` | CPU контейнерів і `load1` хоста по сходинках E4 |
| `e1/e1_300_e1.png`, `e1/e1_600_e1.png` | Графіки E1 |
| `e4/e4_1inst.png`, `e4/e4_2inst.png`, `e4/e4_3inst.png`, `e4/e4.png` | Графіки E4: по конфігурації та спільний (усі 9 повторів, кожна лінія один повтор) |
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
Таблицю затримок C (медіана і мін–макс по повторах, відношення hot/spread) будує Python-скрипт зі `summary.json`; його вивід збережено в `raw/e3/report_table_C.txt`.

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

# 5. E3: hot-прогони, кількість рядків дорівнює кількості 201 в nginx і qty = 1000000 - rows
for f in $(find raw/e3 -path '*C_hot_*' -name check.txt); do echo "$f"; cat "$f"; done
```

Очікування: у пункті 3 `redis_url` порожній, а `DB_POOL_MAX` має значення 12, 6 і 4 для 1, 2 і 3 інстансів. Для E3 пункт 1 охоплює лише spread-прогони, бо для hot запас пари змінено й звірка проти CSV не застосовується; їх перевіряє пункт 5.

## Відомі обмеження

Повний перелік у розділі 6 `report-section.md`. Головне: усе працює на одному хості разом із генератором k6, CPU-таблиці `bottleneck-r*.md` мають періодичний візерунок по сходинках, E4 проведено для 1, 2 і 3 інстансів із різними діапазонами сходинок, тож межі порівнюються інтервалами; сходинка вважається стійкою за виконанням щонайменше 95 % цілі, а не за затримкою, і затримка стає непридатною на сходинку-дві раніше (див. `e4-scaling.md`). Для E3: три повтори на конфігурацію, перевірено 200, 250, 300 і 400 rps (при 250 один повтор hot із трьох зіпсований, при 300 стабільно гірший, тож поріг це перехідна зона між 200 і 300), при 400 rps на гарячій парі розкид між повторами дуже великий (p95 від 41 до 941 мс), а механізм (блокування рядка) прямо не виміряно.