Run results/e4_2inst_r1/2inst/1  cores=6  (capacity 600% in docker units)

| Step rps | api1 | api2 | k6/other | nginx | primary | replica | rabbitmq | sum | host load1 |
|---|---|---|---|---|---|---|---|---|---|
| 400 | 30/51 | 33/64 | 27/42 | 8/9 | 17/22 | 4/11 | 9/54 | 129 | 1.6 |
| 500 | 30/97 | 28/75 | 32/127 | 7/11 | 16/39 | 4/10 | 11/78 | 127 | 1.4 |
| 600 | 29/73 | 29/72 | 22/34 | 7/13 | 16/28 | 4/11 | 13/77 | 119 | 1.5 |
| 700 | 59/85 | 61/91 | 50/138 | 15/17 | 31/48 | 7/20 | 10/87 | 232 | 2.1 |
| 800 | 41/105 | 43/109 | 28/46 | 10/17 | 21/42 | 6/14 | 6/80 | 154 | 2.3 |
| 900 | 42/114 | 41/107 | 43/209 | 10/18 | 21/43 | 4/13 | 8/64 | 169 | 3.5 |
| 1000 | 77/105 | 78/114 | 49/55 | 18/19 | 37/49 | 7/14 | 7/96 | 273 | 3.3 |

sum = total average CPU of the listed containers (docker %). If it is close to cores*100, the machine itself is the limit;
if one api* stays near 100% while the machine is not full, the Python process is the limit;
if primary is far above 100%, PostgreSQL is.
Run results/e4_2inst_r2/2inst/1  cores=6  (capacity 600% in docker units)

| Step rps | api1 | api2 | k6/other | nginx | primary | replica | rabbitmq | sum | host load1 |
|---|---|---|---|---|---|---|---|---|---|
| 400 | 29/57 | 30/50 | 27/50 | 8/10 | 17/23 | 4/9 | 6/72 | 121 | 2.6 |
| 500 | 28/76 | 29/67 | 25/96 | 7/12 | 15/29 | 4/11 | 5/75 | 114 | 1.9 |
| 600 | 26/54 | 28/53 | 28/115 | 7/14 | 15/29 | 4/10 | 10/100 | 118 | 1.8 |
| 700 | 50/87 | 46/84 | 52/168 | 13/17 | 26/32 | 6/12 | 8/75 | 199 | 3.0 |
| 800 | 35/89 | 35/89 | 36/151 | 8/15 | 18/34 | 4/12 | 13/88 | 150 | 3.8 |
| 900 | 40/104 | 40/104 | 29/48 | 10/17 | 18/38 | 4/12 | 5/70 | 146 | 4.0 |
| 1000 | 74/95 | 76/111 | 63/249 | 18/20 | 36/46 | 7/14 | 9/97 | 285 | 4.1 |

sum = total average CPU of the listed containers (docker %). If it is close to cores*100, the machine itself is the limit;
if one api* stays near 100% while the machine is not full, the Python process is the limit;
if primary is far above 100%, PostgreSQL is.
Run results/e4_2inst_r3/2inst/1  cores=6  (capacity 600% in docker units)

| Step rps | api1 | api2 | k6/other | nginx | primary | replica | rabbitmq | sum | host load1 |
|---|---|---|---|---|---|---|---|---|---|
| 400 | 31/70 | 34/75 | 27/46 | 8/10 | 17/24 | 5/10 | 8/73 | 130 | 2.1 |
| 500 | 32/82 | 30/82 | 26/110 | 7/11 | 14/24 | 3/7 | 7/78 | 118 | 1.4 |
| 600 | 29/71 | 25/43 | 27/125 | 7/12 | 15/28 | 4/10 | 7/82 | 114 | 1.6 |
| 700 | 50/92 | 49/89 | 57/223 | 13/14 | 28/34 | 6/12 | 14/104 | 217 | 2.0 |
| 800 | 42/95 | 37/93 | 38/230 | 9/17 | 19/46 | 5/14 | 6/41 | 156 | 2.9 |
| 900 | 39/109 | 35/67 | 41/283 | 9/16 | 18/37 | 4/12 | 11/82 | 156 | 3.5 |
| 1000 | 73/139 | 71/107 | 64/281 | 17/20 | 35/45 | 7/14 | 12/107 | 278 | 3.9 |

sum = total average CPU of the listed containers (docker %). If it is close to cores*100, the machine itself is the limit;
if one api* stays near 100% while the machine is not full, the Python process is the limit;
if primary is far above 100%, PostgreSQL is.
