# Q-One Core

<!-- problem:start -->
Q-One Core records a decision protocol on the local machine: options, a pre-recommendation baseline, the human choice, and a later outcome, in an append-only hash-chained JSONL ledger.
It does not give life advice, it does not treat a score as a model of a person, and it does not execute or automate consequential decisions.
Run `python3 -m qone_core` offline (`init` through `verify` and `report`); this repository does not send the ledger anywhere.
<!-- problem:end -->

<!-- package-identity: q-one-core 0.4.1 -->

Package `q-one-core` version `0.4.1`. The console script `qone` is the same program as `python -m qone_core` after a local install. [CI](https://github.com/aidless/q-one-core/actions/workflows/checks.yml) runs the offline smoke, `pytest`, and `scripts/check_drift.py` (see `.github/workflows/checks.yml`).

**中文文档：[README.zh-CN.md](README.zh-CN.md)**（完整中文版）

> Research entry points: [multi-discipline synthesis blueprint](docs/SYNTHESIS.md) · v0.2 connects to the full personal application; [usage entry and acceptance](https://github.com/aidless/q-one-life).

## STATUS: WORK-IN-PROGRESS

This repository is not grade A. It is a local protocol and audit ledger with development tests and frozen synthetic experiments. It has no external validation study.

Remaining gaps:

- No external validation study, preregistered human trial, or independent replication of personal benefit.
- No user counts, PyPI download counts, or GitHub star counts are stated, because this repository does not publish them.
- `verify` detects a broken hash chain. It does not detect a rehashed suffix, a truncated valid prefix, or two forked copies. See [FAILURE_MODES.md](FAILURE_MODES.md).
- `DecisionService` enforces product transitions inside the writer lock. `Ledger.append` and the CLI do not. See [Writers](#writers).
- A baseline is whatever the writer appended. The ledger cannot show that it was chosen before a person saw a recommendation.
- The life-kernel, calibration, recency, and two-scale sections below are synthetic or frozen research records. They do not authorize an automatic recommendation.

中文研究入口：[多学科融合蓝图](docs/SYNTHESIS_BLUEPRINT.zh-CN.md)。个人应用入口在姊妹仓库 [q-one-life](https://github.com/aidless/q-one-life)。本仓库不代替那个应用，也不声称已经测得真实个人决策收益。

## Offline demo

The core ledger uses the Python 3.10+ standard library only. From a fresh clone, with no network and no install:

```bash
python3 scripts/offline_smoke.py
```

That script creates a temporary ledger from `examples/decision.json`, appends one baseline, recommendation, human choice, and outcome, then runs `verify` and `report`. It does not download packages. One run on the machine used to prepare this change finished in under a second. That timing is a single observation, not a benchmark, and it is inside a 15-minute fresh-clone budget.

The same commands by hand. `create` prints the decision id. Substitute that id for `D-YYYYMMDD-xxxxxx`. The id shape is `D-` + UTC `YYYYMMDD` + `-` + 6 hex characters (`new_decision_id` in `src/qone_core/models.py`). `examples/decision.json` has no `decision_id`, so each `create` mints a new one. Edit the example deadline before using the file for a real decision; the deadline in the file is illustrative.

<!-- cli-demo:start -->
```bash
export PYTHONPATH=src
python3 -m qone_core --data-dir .qone-data init
python3 -m qone_core --data-dir .qone-data create --file examples/decision.json
python3 -m qone_core --data-dir .qone-data baseline --decision D-YYYYMMDD-xxxxxx --option draft --note "human baseline"
python3 -m qone_core --data-dir .qone-data recommend --decision D-YYYYMMDD-xxxxxx --option draft --confidence 0.82 --success-probability 0.70 --rationale "The criterion rewards an early reviewable artifact." --source "local-rule-v0.1"
python3 -m qone_core --data-dir .qone-data decide --decision D-YYYYMMDD-xxxxxx --option draft --by human
python3 -m qone_core --data-dir .qone-data resolve --decision D-YYYYMMDD-xxxxxx --success yes --notes "A reviewable draft was ready."
python3 -m qone_core --data-dir .qone-data verify
python3 -m qone_core --data-dir .qone-data report
```
<!-- cli-demo:end -->

`.qone-data/` is gitignored. Do not commit it.

Development tests need pytest. The adaptive experiments also need NumPy and SciPy. Those extras are not part of the offline ledger path, and installing them may use the network:

```bash
python3 -m pip install -e ".[dev]"
python3 -m pytest -q
```

After that install, `qone` and `python3 -m qone_core` call `qone_core.cli:main`.

## Writers

`DecisionService` (`src/qone_core/service.py`) is the product API. Each transition calls `Ledger.transact`, which holds the writer lock, verifies the chain, checks the projected state, and appends one event. `decide` stores `decided_by` as `human`.

`Ledger.append` (`src/qone_core/ledger.py`) is a trusted-import primitive. It verifies the chain and appends the payload it is given. It does not check baselines, gates, or allowed transitions. A caller can record a recommendation with no baseline, or a second baseline that replaces the first in the projection.

The CLI (`src/qone_core/cli.py`) is not `DecisionService`. It checks some transitions, then calls `Ledger.append`. Those checks sit outside the writer lock, and `append` does not repeat them. `decide --by` stores the string it is given. Neither writer executes the chosen option. `check_recommendation` blocks only a missing baseline; other gate reasons are recorded and the recommendation is still stored.

Limits of the hash chain, the append bypass, and baseline gaming are in [FAILURE_MODES.md](FAILURE_MODES.md).

## The three repositories

| Repository | Responsibility | Data boundary |
| --- | --- | --- |
| `q-one-core` | Decision schema, append-only ledger, safety gates, reports | Local JSONL; no provider credentials |
| `q-one-agent` | Model/tool adapters, retrieval, routing, evidence capture | Reads/writes the core protocol through an adapter |
| `q-one-life` | Personal ontology, reviews, local UI and integrations | User-owned private data; export is explicit |

These repositories are internal packages of one Q-One application, not three independent product implementations. This repository does not claim that the sister repositories have been validated with users.

### Verified on 2026-11-10 (fresh venv, `pip install -e .`)

```text
$ qone --data-dir .qone-demo init
initialized .qone-demo/ledger.jsonl (0 events)
$ qone --data-dir .qone-demo create --file examples/decision.json
D-20261110-6a4e5d
$ qone ... baseline / recommend / decide / resolve    (each prints one confirmation line)
$ qone --data-dir .qone-demo verify
verified 5 events
$ qone --data-dir .qone-demo report
ledger events: 5
decisions: 1 (1 resolved) / baselines: 1 / recommendations: 1 / human decisions: 1
recommendation adoption: 1.0
evidence status: descriptive_with_outcomes
calibration n: 1  calibration excluded: 0
brier score: 0.09
observed success rate: 1.0
```

## Results

| Check | Number | Command (2026-11-10) |
|---|---|---|
| CI test suite | **92 passed + 4 subtests** (Python 3.12, offline) | `pip install ".[adaptive]" pytest && python -m pytest -q` |
| Quickstart end-to-end | 5-event ledger verifies clean; report emits `descriptive_with_outcomes`, Brier 0.09 on the single resolved toy outcome | the `qone` sequence above |

The Brier 0.09 comes from one toy decision resolved as success against a 0.70
success probability — it demonstrates the scoring path, not calibration skill.

## Protocol properties

- Every event is one JSON object on one line.
- Each event contains a sequence number, UTC timestamp, previous hash, and SHA-256 hash of its canonical content.
- On the `DecisionService` path, a recommendation requires a recorded baseline and leaves the final choice to a human. `Ledger.append` does not enforce that order. See [Writers](#writers).
- Confidence and success probability are separate fields. Confidence describes how strongly the recorded recommendation prefers its option; success probability describes the predicted chance of meeting the declared criterion.
- Reports label their evidence status and only compute Brier score when a probability and a binary outcome are both present for the option the human selected.

See [docs/PROTOCOL.md](docs/PROTOCOL.md) for the event contract and [docs/RESEARCH_PLAN.md](docs/RESEARCH_PLAN.md) for the first measurement plan. The research plan is a plan, not a completed study.

## 复算（可复现）

```bash
# 1) 单元测试：需要包可导入（qone_core）
python3 -m venv .venv
.venv/bin/pip install -e . pytest numpy scipy
.venv/bin/python -m pytest tests/ -q     # 期望：92 passed (+4 subtests)

# 2) 各评测/复现脚本（合成回放与工件审计）
python3 scripts/evaluate_life_kernel.py           # 0.3 人生决策内核
python3 scripts/evaluate_calibration.py           # 0.4 校准影子评测
python3 scripts/evaluate_recency.py               # 非平稳预测研究
python3 scripts/evaluate_two_scale.py             # 双时间尺度研究
python3 scripts/evaluate_evidence_gate.py         # 0.4.1 证据资格门
python3 scripts/verify_predictive_artifact.py     # 工件审计（核算预测分母/逐条评分）
```

> 若重算结果与 README 各节不符，先 `git diff` 检查 `src/` 与 `artifacts/` 是否被改动，不要直接改结论数字。所有评测采用**合成回放**（`artifacts/` 内逐条证据 JSON），不代表真实人生收益——见下方「证据资格门 0.4.1」与各评测限制。

## Evidence boundary

The ledger is an audit and measurement mechanism. It is not a clinical instrument, a financial adviser, a psychological diagnosis, or proof that life outcomes can be reduced to one scalar. Any personal calibration result must be treated as descriptive until there is enough frozen data, a defined protocol, and an independent review. This repository does not contain that review.

Do not commit personal decision logs, API keys, model outputs containing private data, or raw exports. The default data directory `.qone-data/` is ignored by Git.

## Contributing

Read [CONTRIBUTING.md](CONTRIBUTING.md), keep protocol changes versioned, preserve failed or unknown outcomes, and describe evidence limits in pull requests. This project is released under the MIT License.

## Life-decision kernel 0.3

Adds personal state with measurement semantics, a goal tree, value ordering,
resource accounts, delayed scenarios, multi-objective comparison, and a
Bayesian change predictor that learns from pre-/post-action observations.
Currently validated on **synthetic replay only** — it does not represent
real-life benefit.

- [Kernel documentation](docs/LIFE_KERNEL.zh-CN.md)
- [Advanced technical blueprint and integration conditions](docs/ADVANCED_ROADMAP.zh-CN.md)
- [Per-item synthetic-replay evidence](docs/evidence/adaptive-synthetic.json)
- [Runnable model example](examples/adaptive.synthetic.json)

Install the predictive components with `pip install '.[adaptive]'`;
reproduce with `python scripts/evaluate_life_kernel.py`.

## Online-calibration shadow evaluation 0.4

Adds delayed-outcome calibration credentials, calibration candidates grouped
by action composition, and frozen stable/abrupt controls. The candidate
**failed every adoption condition and stays in shadow evaluation**; the
intervals used for automatic recommendations are unchanged.

[Experiment and adoption decision](docs/CALIBRATION_EVALUATION.zh-CN.md) · [frozen protocol and per-item evidence](artifacts/calibration-evaluation/v1/) · [official-source probes](literature/calibration-source-probes.json)

## Non-stationary forecasting research: calendar-recency candidate

Adds an independent prototype that forgets by outcome time, plus frozen
controls for mean/noise shifts, irregular observations, and delayed outcomes.
The candidate **failed the adoption conditions on both the stable and the
sparse scenarios**; the full failure results are retained and the
auto-recommendation kernel stays on the previous version.

[Evaluation results, limits, reproduction](docs/RECENCY_EVALUATION.zh-CN.md) · [protocol and per-item evidence](artifacts/recency-evaluation/v1/) · [official-source probes](literature/recency-source-probes.json)

## Two-timescale research: long-run structure vs short-term drift

Adds an independent prototype that preserves action/context structure and
projects short-term drift along calendar time, with historical reconstruction
of late-arriving outcomes; plus an artifact-audit tool that accounts the
prediction denominator, per-item scoring, and adoption decisions. The
candidate **failed all stable/change counterexamples and remains
research-only**.

[Frozen evaluation and limits](docs/TWO_SCALE_EVALUATION.zh-CN.md) · [inputs, sources and per-item evidence](artifacts/two-scale-evaluation/v1/) · [official-source probes](literature/two-scale-source-probes.json)

## Evidence eligibility gate 0.4.1

Training and replay now exclude unresolved conflicts at the same data point,
explicitly superseded older observations, and pre-action references that were
not current when the action started; exclusion reasons and the
`available_n/trainable_n/excluded_n` counts are retained. Conflicts registered
in the future do not rewrite predictions already issued, and the kernel
continues to refuse recommendations when samples are too few.

[Rules, frozen counterexamples and limits](docs/EVIDENCE_GATE.zh-CN.md) · [protocol, baselines and candidates](artifacts/evidence-gate/v1/) · [source probes](literature/evidence-gate-source-probes.json)

## 验收标准与复算

本仓判为合格的条件是 `python3 eval/run_cases.py` 通过率必须为 100%（20/20），且 `make eval` 退出码必须为 0；任何一条失败即判为不合格。

题库 `eval/cases.jsonl` 共 20 条，每条都是**真调本仓 API 或真读本仓数据文件**（不 mock），期望值现算自当前源码。

| axis | 条数 | 判什么 |
| --- | --- | --- |
| models/decision | 3 | `validate_decision` 的 2–8 选项约束、选项 id 唯一性、`examples/decision.json` 真解析 |
| models/recommendation | 2 | `confidence` 值域校验、`auto_eligible` 恒为 `False`（协议不允许自动执行） |
| gate | 2 | `check_recommendation` 的拦截原因串：低置信+校准不足、无 baseline |
| ledger/chain | 2 | `canonical_json` 键排序与紧凑分隔符、落盘后篡改事件必须 `LedgerError` |
| ledger/project | 1 | `project_events` 对 `decision_created → baseline_recorded → human_decision` 投影出的 status |
| report/calibration | 3 | `wilson_interval` 下界、`brier_score`、`recommended_option_not_selected` 排除计数 |
| life/model | 2 | `schema_version` 校验、`canonical_measured_value` 规范化后的字符串下界 |
| life/state | 2 | 区间观察下的三值判定（`unknown`）、`snapshot` 在 as_of 下的 known 计数 |
| life/scenario | 1 | `dominates` 严格更优语义 |
| life/adaptive | 1 | `AdaptiveKernel` 设计矩阵特征名数量 |
| life/calibration | 1 | `DelayedACI` 在 12 条 issued→observed 后的 `status/calibration_n` |

三条复算命令（均在仓库根执行）：

```bash
python3 eval/run_cases.py             # 必须 20/20；任一失败非 0 退出
python3 eval/run_cases.py --selftest  # 必须 19/20（QOC-01 变红），证明这套题会失败
make eval                             # pytest 92 passed + 题库 20/20，退出码 0
```

**复算说明**：`--save` 会把逐条 `status/actual/axis` 与按 axis 汇总写入 `eval/run-report.json`，改完源码后重跑 `python3 eval/run_cases.py --save` 即可复算本节的每个数字；`--json` 输出机器可读结果。题库里的期望值全部来自 `examples/*.json` 真数据与真实返回值，没有任何手写常量来自猜测。

**失败归因**（`--selftest` 实跑样例，按 axis 汇总）：

```
失败归因（按 axis）：
  models/decision: 1 条 —— QOC-01
```

失败时的定位顺序：`models/*` 先查协议校验（选项数/id 唯一/值域），`gate` 查拦截原因与阈值顺序，`ledger/*` 查链哈希与投影状态，`report/*` 查校准排除口径，`life/*` 查三值判定与 as_of 截断。若整片 axis 同时红，先怀疑 `src/qone_core` 被另一份副本（如 `build/lib/qone_core`）抢了导入路径，再怀疑逻辑回归。
