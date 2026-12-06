Run results/e4_1inst_r1/1inst/1  cores=6  (capacity 600% in docker units)

| Step rps | api1 | k6/other | nginx | primary | replica | rabbitmq | sum | host load1 |
|---|---|---|---|---|---|---|---|---|
| 200 | 32/55 | 16/25 | 4/6 | 10/14 | 3/8 | 10/85 | 75 | 1.7 |
| 300 | 31/66 | 21/51 | 5/7 | 9/17 | 3/9 | 7/71 | 75 | 1.4 |
| 400 | 37/101 | 21/91 | 5/8 | 10/19 | 3/8 | 12/112 | 88 | 1.8 |
| 500 | 58/93 | 32/126 | 8/9 | 16/23 | 4/9 | 10/63 | 127 | 1.5 |
| 600 | 51/114 | 22/35 | 7/11 | 15/30 | 4/13 | 6/87 | 104 | 1.3 |

sum = total average CPU of the listed containers (docker %). If it is close to cores*100, the machine itself is the limit;
if one api* stays near 100% while the machine is not full, the Python process is the limit;
if primary is far above 100%, PostgreSQL is.
Run results/e4_1inst_r2/1inst/1  cores=6  (capacity 600% in docker units)

| Step rps | api1 | k6/other | nginx | primary | replica | rabbitmq | sum | host load1 |
|---|---|---|---|---|---|---|---|---|
| 200 | 34/61 | 18/34 | 4/5 | 10/14 | 4/8 | 10/74 | 79 | 1.5 |
| 300 | 31/64 | 21/62 | 4/8 | 10/24 | 3/7 | 5/67 | 75 | 1.2 |
| 400 | 33/76 | 15/24 | 4/7 | 11/23 | 3/9 | 11/87 | 77 | 1.4 |
| 500 | 61/105 | 27/31 | 8/10 | 18/27 | 5/9 | 7/53 | 126 | 1.3 |
| 600 | 48/94 | 22/38 | 7/11 | 14/26 | 4/10 | 6/84 | 100 | 1.3 |

sum = total average CPU of the listed containers (docker %). If it is close to cores*100, the machine itself is the limit;
if one api* stays near 100% while the machine is not full, the Python process is the limit;
if primary is far above 100%, PostgreSQL is.
Run results/e4_1inst_r3/1inst/1  cores=6  (capacity 600% in docker units)

| Step rps | api1 | k6/other | nginx | primary | replica | rabbitmq | sum | host load1 |
|---|---|---|---|---|---|---|---|---|
| 200 | 33/55 | 18/33 | 5/6 | 10/20 | 3/7 | 9/80 | 78 | 1.2 |
| 300 | 32/67 | 17/36 | 4/7 | 10/18 | 3/8 | 5/57 | 71 | 1.0 |
| 400 | 35/73 | 20/81 | 5/7 | 10/19 | 2/6 | 10/74 | 82 | 1.2 |
| 500 | 60/85 | 37/107 | 8/10 | 17/24 | 5/9 | 8/77 | 134 | 1.3 |
| 600 | 62/138 | 23/38 | 7/11 | 15/32 | 5/11 | 3/44 | 114 | 1.4 |

sum = total average CPU of the listed containers (docker %). If it is close to cores*100, the machine itself is the limit;
if one api* stays near 100% while the machine is not full, the Python process is the limit;
if primary is far above 100%, PostgreSQL is.
