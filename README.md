# GPU inventory and inference latency · two acceptance tests

[По-русски](README.ru.md) · [Worked GPU example in Russian](articles/gpu.ru.md) · [Two-page brief (PDF)](J64-Lab.pdf) · [Source data](data/)

Four successful GPU reports can omit a required device. Two more timeouts can turn a red p95 chart green. These examples show both failures on synthetic data and include controls that should pass.

**Scope** — these are checks on prepared results. They perform no hardware attestation, identity verification or hardware benchmarks. All device names and timings are fictional. The policy thresholds belong to these examples.

## Run locally

Download and extract the files. Open `index.html` in a browser to change the inputs. Select EN for English. The interactive examples are self-contained and run offline.

For the reproducible checks, run the following in the extracted folder with Python 3.10 or later. No third-party packages, network, GPU or accounts are needed.

~~~sh
python3 -B replay.py
python3 -B -m unittest -v
python3 -B replay.py --json
~~~

The first command compares the computed output with [reference.json](reference.json) and exits with an error on a mismatch. The second runs the [tests](test_replay.py). The third prints the complete matching output. The CSV examples use UTF-8. [replay.py](replay.py) resolves them relative to its own location.

## 1 · Which GPU was checked twice?

The approved list in this example is G0–G3 and switch SW0. Every listed device needs one PASS. A duplicate, an unexpected device or FAIL blocks acceptance. If a record is simply missing, wait for the missing evidence. Neither BLOCK nor HOLD permits acceptance.

In [gpu.csv](data/gpu.csv), case G2 contains G0, G1, G2, G2 and SW0. Counting successful GPU rows gives four. Comparing IDs finds the repeated G2 and the missing G3. Case G3 has four distinct GPUs, but G4 takes the place of G3. Only G1 passes among the seven input cases. Case labels and device IDs occupy different columns.

The extended test enumerates four ordered slots with replacement from five GPU labels. SW0 always passes. Of the 625 sequences, 24 match the expected inventory. The other 601 split into 232 with repeats of expected labels only, 96 with an unexpected label and no repeat, and 273 with both issues. These totals describe the constructed input space. They cannot estimate a real failure rate.

## 2 · Two timeouts move p95 across a gap

The [four runs](data/latency.csv) have 100 request IDs each. A1 and A2 are passing controls. Start from B2 with 94 replies at 155 ms and six at 240 ms. Replace the last zero to six slow replies with recorded timeouts at 1,000 ms. The final row below is B1.

| Timeouts | Completions | Nearest rank | p95 (ms) | Within 200 ms |
|---:|---:|---:|---:|---:|
| 0 | 100 | 95 | 240 | 94 / 100 |
| 1 | 99 | 95 | 240 | 94 / 100 |
| 2 | 98 | 94 | 155 | 94 / 100 |
| 6 | 94 | 90 | 155 | 94 / 100 |

Sort completed durations. Use position `ceil(0.95 × completions)`, starting at one. With two timeouts the selected reply moves from the first slow response to the last fast response. The count of timely replies stays at 94. All seven variants fail the target of 95 timely replies per 100 sent. The other two limits are p95 ≤ 200 ms and at most one timeout.

A missing ID produces HOLD for that run. A recorded timeout has an ID, outcome `timeout` and an empty duration. Duplicate request IDs are invalid. When no replies complete, p95 is undefined.

## Provenance and citation

The two CSV files come unchanged from the [J64 Lab 1.0 download](https://j64.ru/materials/j64-lab-1.0.zip). Its [GPU inventory](https://j64.ru/en/lab/gpu-coverage) and [inference latency](https://j64.ru/en/lab/inference-latency) methods define the original 7 + 4 cases. This companion adds the exhaustive enumeration, seven timeout settings and an interactive view. Its own version is recorded in [CITATION.cff](CITATION.cff).

To cite a result, identify the dataset, the case or sweep parameters and the companion version. State that the data are synthetic.

## Cross-check against the published program

Optionally save the original Lab 1.0 ZIP beside this file, keeping it zipped, and run

~~~sh
python3 -B compare_lab.py j64-lab-1.0.zip
~~~

[compare_lab.py](compare_lab.py) accepts only the pinned archive below. It runs that archive's Python program in a temporary directory with the two relevant CSV files. It compares all 11 original cases, checks each of 625 generated device sequences and checks seven variants of the B2 fixture. The comparison includes issue lists, missing IDs, ranks and counts. All inputs stay local.

Lab 1.0 ZIP SHA-256

~~~text
1fbb9016d794916f4627539e333fc773e10af9433939cee20e80079017f9136f
~~~
