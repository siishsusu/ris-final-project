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
