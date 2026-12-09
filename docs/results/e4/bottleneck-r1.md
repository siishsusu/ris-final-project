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
