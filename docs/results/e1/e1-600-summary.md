| Config | Repeats | RPS | read p95 ms | read p99 ms | sale p95 ms | sale p99 ms | 5xx | transport err | 409 | other 4xx | dropped |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1inst | 3 | 502.0 (496.7-512.4) | 2793.82 (2698.35-2807.64) | 2874.33 (2755.46-2947.44) | 2796.68 (2699.01-2812.31) | 2874.00 (2754.93-2951.12) | 0 | 0 | 0 | 0 | 17334 |
| 2inst | 3 | 600.0 (600.0-600.0) | 10.29 (5.37-40.04) | 51.51 (16.08-124.50) | 13.30 (8.12-44.35) | 58.80 (19.27-135.05) | 0 | 0 | 0 | 0 | 0 |
| 3inst | 3 | 600.0 (600.0-600.0) | 4.97 (4.79-8.23) | 11.64 (11.16-34.00) | 8.05 (7.31-11.75) | 18.47 (16.86-43.80) | 0 | 0 | 0 | 0 | 0 |

Cells are median (min-max) over repeats; error columns are sums over repeats. Non-zero 409 means stock ran out: the comparison is not clean.
