# Reproducing the software benchmarks

Run from the repository root with Python 3.11 or newer. These measurements describe host software. The ASIC clock and layout are unchanged.

## Compiler

```sh
git show v1.0.0:pinseq.py > /tmp/pinseq_baseline.py
python3 benchmarks/compiler.py /tmp/pinseq_baseline.py
```

The benchmark imports the specified baseline, so use a trusted checkout. It compares complete emitted words or rejection messages before timing. The 6,580 comparisons include all sequences of length zero through six over four events, repetition limits, conditional waits, invalid words and the timed batches. Repeated inputs count each time.

The original search checked every candidate period. The new search links positions with equal first events. It can skip any period whose first word differs, and stop when even the body plus one LOOP cannot improve the current cost. Both searches consider eligible periods in ascending order and keep the first minimum.

| Batch | Calls | v1.0.0 | Indexed | Ratio |
| --- | ---: | ---: | ---: | ---: |
| Synthetic mixed waveforms including overflow | 500 | 319.06 ms | 21.04 ms | 15.16× |
| Same 32-period square wave | 100 | 58.40 ms | 13.65 ms | 4.28× |
| 64 distinct events per call | 512 | 181.02 ms | 9.63 ms | 18.81× |

One local CPython 3.12.16 run, median of seven batches with alternating order. Timings exclude input generation. Machine load, input distribution and interpreter affect the ratios.

## Selecting 61–64 word programs

```sh
python3 benchmarks/selection.py
python3 ml/boundary.py --exact
python3 ml/boundary.py --rtl
```

[Per-seed counts](selection.csv) use ten seeds separate from the original three. Each method gets 100 picks per seed from the same 1,200 unseen candidates. Both learned methods use the same 600 training examples per seed. The edge rule uses one plus the number of distinct adjacent pairs, with no training. See [verification](../docs/verification.md#compiler-test-selection) for the generator and score.

| Method | Hits per 1,000 | Yield |
| --- | ---: | ---: |
| Random | 97 | 9.7% |
| Distinct events | 232 | 23.2% |
| 15-NN | 600 | 60.0% |
| Edge rule | 664 | 66.4% |
| Learned size error | 798 | 79.8% |

The trained selector improved yield by 13.4 percentage points over the edge rule. The benchmark excludes training cost from the pick budget. It measures concentration of near-full images under one generator. It does not establish more defects detected, faster end-to-end verification or performance on real bus traffic.
