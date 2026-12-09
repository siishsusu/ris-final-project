Run results/e4_r1/3inst/1  cores=6  (capacity 600% in docker units)

| Step rps | api1 | api2 | api3 | k6/other | nginx | primary | replica | rabbitmq | sum | host load1 |
|---|---|---|---|---|---|---|---|---|---|---|
| 800 | 53/94 | 54/97 | 53/79 | 57/115 | 19/31 | 36/51 | 7/14 | 13/96 | 290 | 3.5 |
| 900 | 33/74 | 35/86 | 37/93 | 38/167 | 11/21 | 22/42 | 4/12 | 7/70 | 187 | 3.7 |
| 1000 | 34/93 | 36/92 | 33/81 | 40/194 | 11/21 | 23/48 | 6/13 | 13/94 | 195 | 3.3 |
| 1100 | 60/83 | 66/109 | 67/99 | 76/244 | 21/23 | 44/54 | 8/15 | 9/87 | 349 | 5.1 |
| 1200 | 39/100 | 39/98 | 42/102 | 34/72 | 12/25 | 27/57 | 6/15 | 5/58 | 205 | 6.5 |
| 1300 | 41/108 | 42/109 | 42/105 | 33/67 | 12/25 | 26/59 | 5/15 | 16/76 | 217 | 9.1 |
| 1400 | 79/108 | 86/129 | 86/105 | 104/282 | 21/24 | 52/58 | 9/14 | 5/70 | 441 | 8.7 |

sum = total average CPU of the listed containers (docker %). If it is close to cores*100, the machine itself is the limit;
if one api* stays near 100% while the machine is not full, the Python process is the limit;
if primary is far above 100%, PostgreSQL is.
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
Run results/e4_r3/3inst/1  cores=6  (capacity 600% in docker units)

| Step rps | api1 | api2 | api3 | k6/other | nginx | primary | replica | rabbitmq | sum | host load1 |
|---|---|---|---|---|---|---|---|---|---|---|
| 800 | 51/86 | 53/79 | 50/84 | 54/109 | 18/19 | 35/43 | 7/13 | 4/53 | 272 | 3.6 |
| 900 | 37/103 | 35/88 | 37/105 | 43/150 | 11/20 | 24/44 | 4/7 | 8/78 | 200 | 3.8 |
| 1000 | 36/89 | 32/63 | 37/91 | 58/193 | 11/20 | 23/48 | 5/14 | 3/44 | 206 | 4.0 |
| 1100 | 66/100 | 72/109 | 71/114 | 67/229 | 22/24 | 47/58 | 9/16 | 13/90 | 367 | 4.0 |
| 1200 | 42/105 | 42/105 | 40/85 | 39/122 | 13/25 | 27/54 | 6/15 | 10/77 | 218 | 5.6 |
| 1300 | 47/108 | 45/108 | 46/106 | 48/191 | 14/25 | 30/63 | 7/16 | 5/43 | 242 | 6.7 |
| 1400 | 91/124 | 87/120 | 78/112 | 91/239 | 21/26 | 51/58 | 9/15 | 12/92 | 439 | 9.0 |

sum = total average CPU of the listed containers (docker %). If it is close to cores*100, the machine itself is the limit;
if one api* stays near 100% while the machine is not full, the Python process is the limit;
if primary is far above 100%, PostgreSQL is.
