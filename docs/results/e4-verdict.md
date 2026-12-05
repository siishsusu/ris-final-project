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
