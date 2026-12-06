Run results/e4_r2/3inst/1  cores=6  (capacity 600% in docker units)

| Step rps | api1 | api2 | api3 | k6/other | nginx | primary | replica | rabbitmq | sum | host load1 |
|---|---|---|---|---|---|---|---|---|---|---|
| 800 | 49/85 | 52/85 | 46/77 | 65/124 | 17/19 | 34/43 | 7/13 | 7/92 | 277 | 3.7 |
| 900 | 35/94 | 33/82 | 36/104 | 36/143 | 10/19 | 22/44 | 3/7 | 6/77 | 183 | 4.1 |
| 1000 | 35/92 | 36/91 | 36/94 | 30/60 | 11/23 | 24/62 | 5/21 | 10/73 | 187 | 4.7 |
| 1100 | 67/93 | 65/95 | 73/112 | 81/213 | 21/24 | 49/61 | 8/16 | 10/63 | 374 | 4.9 |
| 1200 | 48/107 | 43/102 | 42/100 | 57/241 | 13/25 | 29/56 | 5/16 | 12/81 | 250 | 6.3 |
| 1300 | 45/99 | 46/108 | 45/109 | 38/138 | 13/25 | 28/59 | 5/16 | 5/60 | 225 | 10.1 |
| 1400 | 93/119 | 82/119 | 81/115 | 72/209 | 21/26 | 52/62 | 8/16 | 12/85 | 421 | 9.6 |

sum = total average CPU of the listed containers (docker %). If it is close to cores*100, the machine itself is the limit;
if one api* stays near 100% while the machine is not full, the Python process is the limit;
if primary is far above 100%, PostgreSQL is.
