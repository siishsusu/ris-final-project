##### 1 інстанс(и)
### Repeat 1inst/1

| Target | Actual RPS | % of target | Errors % | Dropped | read p95 | read p99 | sale p95 | sale p99 | read p95 vs first step | Stable |
|---|---|---|---|---|---|---|---|---|---|---|
| 200 | 200 | 100% | 0.00 | 0 | 3.0 | 4.8 | 5.1 | 9.2 | x1 | yes |
| 300 | 300 | 100% | 0.00 | 0 | 3.5 | 10.2 | 6.6 | 14.8 | x1 | yes |
| 400 | 400 | 100% | 0.00 | 0 | 5.9 | 22.7 | 8.6 | 31.9 | x2 | yes |
| 500 | 499 | 100% | 0.00 | 70 | 101.6 | 142.0 | 100.5 | 141.8 | x34 | yes |
| 600 | 495 | 83% | 0.00 | 6271 | 3155.6 | 3495.4 | 3080.1 | 3462.2 | x1058 | **NO** |

### Repeat 1inst/1

| Target | Actual RPS | % of target | Errors % | Dropped | read p95 | read p99 | sale p95 | sale p99 | read p95 vs first step | Stable |
|---|---|---|---|---|---|---|---|---|---|---|
| 200 | 200 | 100% | 0.00 | 0 | 2.9 | 4.4 | 4.9 | 8.7 | x1 | yes |
| 300 | 300 | 100% | 0.00 | 0 | 3.2 | 7.7 | 5.4 | 10.9 | x1 | yes |
| 400 | 400 | 100% | 0.00 | 0 | 6.2 | 28.6 | 8.7 | 32.0 | x2 | yes |
| 500 | 500 | 100% | 0.00 | 18 | 78.8 | 107.6 | 80.5 | 111.7 | x27 | yes |
| 600 | 484 | 81% | 0.00 | 6933 | 2974.1 | 3132.2 | 2986.5 | 3142.4 | x1028 | **NO** |

### Repeat 1inst/1

| Target | Actual RPS | % of target | Errors % | Dropped | read p95 | read p99 | sale p95 | sale p99 | read p95 vs first step | Stable |
|---|---|---|---|---|---|---|---|---|---|---|
| 200 | 200 | 100% | 0.00 | 0 | 3.3 | 6.5 | 6.1 | 17.0 | x1 | yes |
| 300 | 300 | 100% | 0.00 | 0 | 3.4 | 7.5 | 5.9 | 11.6 | x1 | yes |
| 400 | 400 | 100% | 0.00 | 0 | 6.0 | 22.3 | 8.8 | 28.6 | x2 | yes |
| 500 | 498 | 100% | 0.00 | 148 | 249.0 | 324.6 | 258.0 | 326.9 | x75 | yes |
| 600 | 470 | 78% | 0.00 | 7807 | 3118.6 | 4507.9 | 3113.5 | 4140.4 | x936 | **NO** |

### Verdict over all repeats

| Target | Runs | Stable in | Share |
|---|---|---|---|
| 200 | 3 | 3 | 100% |
| 300 | 3 | 3 | 100% |
| 400 | 3 | 3 | 100% |
| 500 | 3 | 3 | 100% |
| 600 | 3 | 0 | 0% |

- Stable in ALL runs up to: **500** rps (continuous from the lowest step).
- First step that was unstable in at least one run: **600**.
- First step unstable in ALL runs: **600**.
- Steps between the first two lines are a transition zone: report them as an interval, not as one number.
- Only compare steps run the same number of times; each step with fewer than 2 runs is unconfirmed.

##### 2 інстанс(и)
### Repeat 2inst/1

| Target | Actual RPS | % of target | Errors % | Dropped | read p95 | read p99 | sale p95 | sale p99 | read p95 vs first step | Stable |
|---|---|---|---|---|---|---|---|---|---|---|
| 400 | 400 | 100% | 0.00 | 0 | 3.5 | 7.5 | 5.9 | 10.9 | x1 | yes |
| 500 | 500 | 100% | 0.00 | 0 | 5.3 | 13.2 | 8.5 | 18.4 | x2 | yes |
| 600 | 597 | 100% | 0.00 | 167 | 28.2 | 205.2 | 32.2 | 215.5 | x8 | yes |
| 700 | 700 | 100% | 0.00 | 0 | 16.4 | 49.9 | 20.1 | 55.9 | x5 | yes |
| 800 | 800 | 100% | 0.00 | 26 | 51.8 | 96.3 | 53.9 | 99.6 | x15 | yes |
| 900 | 876 | 97% | 0.00 | 1410 | 1360.9 | 1930.8 | 1357.2 | 1929.5 | x385 | yes |
| 1000 | 700 | 70% | 0.00 | 18010 | 5226.0 | 7076.7 | 5237.1 | 7074.5 | x1478 | **NO** |

### Repeat 2inst/1

| Target | Actual RPS | % of target | Errors % | Dropped | read p95 | read p99 | sale p95 | sale p99 | read p95 vs first step | Stable |
|---|---|---|---|---|---|---|---|---|---|---|
| 400 | 400 | 100% | 0.00 | 0 | 3.5 | 7.2 | 6.2 | 13.8 | x1 | yes |
| 500 | 500 | 100% | 0.00 | 0 | 4.1 | 9.0 | 6.8 | 14.3 | x1 | yes |
| 600 | 600 | 100% | 0.00 | 0 | 5.6 | 15.3 | 8.3 | 20.4 | x2 | yes |
| 700 | 700 | 100% | 0.00 | 0 | 10.3 | 30.2 | 13.6 | 35.5 | x3 | yes |
| 800 | 798 | 100% | 0.00 | 103 | 46.7 | 125.0 | 52.6 | 138.9 | x13 | yes |
| 900 | 882 | 98% | 0.00 | 1092 | 1200.1 | 1484.6 | 1205.9 | 1485.6 | x343 | yes |
| 1000 | 872 | 87% | 0.00 | 7655 | 4681.3 | 5115.9 | 4704.1 | 5122.7 | x1336 | **NO** |

### Repeat 2inst/1

| Target | Actual RPS | % of target | Errors % | Dropped | read p95 | read p99 | sale p95 | sale p99 | read p95 vs first step | Stable |
|---|---|---|---|---|---|---|---|---|---|---|
| 400 | 400 | 100% | 0.00 | 0 | 3.6 | 8.1 | 9.8 | 15.2 | x1 | yes |
| 500 | 500 | 100% | 0.00 | 0 | 4.5 | 12.6 | 7.6 | 16.9 | x1 | yes |
| 600 | 600 | 100% | 0.00 | 0 | 6.4 | 21.2 | 9.2 | 26.8 | x2 | yes |
| 700 | 700 | 100% | 0.00 | 0 | 14.1 | 42.6 | 18.5 | 46.1 | x4 | yes |
| 800 | 799 | 100% | 0.00 | 32 | 43.8 | 100.1 | 46.3 | 101.5 | x12 | yes |
| 900 | 883 | 98% | 0.00 | 1013 | 1200.9 | 1411.3 | 1177.8 | 1411.2 | x333 | yes |
| 1000 | 873 | 87% | 0.00 | 7640 | 5302.5 | 5414.9 | 5305.1 | 5418.1 | x1470 | **NO** |

### Verdict over all repeats

| Target | Runs | Stable in | Share |
|---|---|---|---|
| 400 | 3 | 3 | 100% |
| 500 | 3 | 3 | 100% |
| 600 | 3 | 3 | 100% |
| 700 | 3 | 3 | 100% |
| 800 | 3 | 3 | 100% |
| 900 | 3 | 3 | 100% |
| 1000 | 3 | 0 | 0% |

- Stable in ALL runs up to: **900** rps (continuous from the lowest step).
- First step that was unstable in at least one run: **1000**.
- First step unstable in ALL runs: **1000**.
- Steps between the first two lines are a transition zone: report them as an interval, not as one number.
- Only compare steps run the same number of times; each step with fewer than 2 runs is unconfirmed.

##### 3 інстанс(и)
### Repeat 3inst/1

| Target | Actual RPS | % of target | Errors % | Dropped | read p95 | read p99 | sale p95 | sale p99 | read p95 vs first step | Stable |
|---|---|---|---|---|---|---|---|---|---|---|
| 800 | 797 | 100% | 0.00 | 171 | 44.9 | 129.7 | 54.5 | 133.9 | x1 | yes |
| 900 | 900 | 100% | 0.00 | 0 | 18.4 | 73.1 | 22.2 | 73.9 | x0 | yes |
| 1000 | 996 | 100% | 0.00 | 218 | 57.6 | 160.9 | 59.9 | 171.0 | x1 | yes |
| 1100 | 1096 | 100% | 0.00 | 252 | 106.4 | 220.0 | 110.2 | 218.2 | x2 | yes |
| 1200 | 1137 | 95% | 0.00 | 3795 | 3315.2 | 3741.2 | 3270.4 | 3740.0 | x74 | **NO** |
| 1300 | 1124 | 86% | 0.00 | 10560 | 7514.6 | 8161.0 | 7528.4 | 8174.9 | x167 | **NO** |
| 1400 | 1119 | 80% | 0.00 | 16873 | 4659.9 | 5452.0 | 4652.5 | 5444.5 | x104 | **NO** |

### Repeat 3inst/1

| Target | Actual RPS | % of target | Errors % | Dropped | read p95 | read p99 | sale p95 | sale p99 | read p95 vs first step | Stable |
|---|---|---|---|---|---|---|---|---|---|---|
| 800 | 800 | 100% | 0.00 | 0 | 12.3 | 43.2 | 15.5 | 48.5 | x1 | yes |
| 900 | 900 | 100% | 0.00 | 17 | 37.7 | 99.0 | 41.1 | 104.4 | x3 | yes |
| 1000 | 996 | 100% | 0.00 | 240 | 65.3 | 199.9 | 69.7 | 207.7 | x5 | yes |
| 1100 | 1087 | 99% | 0.00 | 775 | 402.5 | 569.9 | 405.1 | 577.8 | x33 | yes |
| 1200 | 1146 | 95% | 0.00 | 3245 | 2687.2 | 3268.0 | 2672.4 | 3268.8 | x219 | yes |
| 1300 | 1107 | 85% | 0.00 | 11584 | 4601.6 | 5049.8 | 4605.4 | 5051.4 | x375 | **NO** |
| 1400 | 1116 | 80% | 0.00 | 17021 | 5966.1 | 6676.0 | 5987.5 | 6678.6 | x486 | **NO** |

### Repeat 3inst/1

| Target | Actual RPS | % of target | Errors % | Dropped | read p95 | read p99 | sale p95 | sale p99 | read p95 vs first step | Stable |
|---|---|---|---|---|---|---|---|---|---|---|
| 800 | 800 | 100% | 0.00 | 13 | 10.9 | 45.9 | 13.9 | 40.3 | x1 | yes |
| 900 | 900 | 100% | 0.00 | 1 | 19.0 | 65.8 | 21.6 | 63.7 | x2 | yes |
| 1000 | 998 | 100% | 0.00 | 144 | 77.7 | 160.1 | 85.4 | 161.5 | x7 | yes |
| 1100 | 1094 | 99% | 0.00 | 388 | 158.6 | 320.0 | 149.7 | 316.9 | x15 | yes |
| 1200 | 1153 | 96% | 0.00 | 2812 | 1282.6 | 1821.9 | 1258.8 | 1823.3 | x118 | yes |
| 1300 | 1137 | 87% | 0.00 | 9764 | 7278.3 | 8525.7 | 7288.9 | 8526.0 | x667 | **NO** |
| 1400 | 1143 | 82% | 0.00 | 15430 | 4390.4 | 5140.0 | 4414.6 | 5146.4 | x403 | **NO** |

### Verdict over all repeats

| Target | Runs | Stable in | Share |
|---|---|---|---|
| 800 | 3 | 3 | 100% |
| 900 | 3 | 3 | 100% |
| 1000 | 3 | 3 | 100% |
| 1100 | 3 | 3 | 100% |
| 1200 | 3 | 2 | 67% |
| 1300 | 3 | 0 | 0% |
| 1400 | 3 | 0 | 0% |

- Stable in ALL runs up to: **1100** rps (continuous from the lowest step).
- First step that was unstable in at least one run: **1200**.
- First step unstable in ALL runs: **1300**.
- Steps between the first two lines are a transition zone: report them as an interval, not as one number.
- Only compare steps run the same number of times; each step with fewer than 2 runs is unconfirmed.

