# 五问审计 — q-one-core（fq-a17，2026-12-05 00:45–01:15，HEAD b9b1aeb）

前置：工作树干净（`git status --short` 空）；`python3 -m pytest tests -q` → **79 passed in 15.64s**。本轮**未改任何代码**，只读+实测；测量时全机 loadavg 23.85（16 核，别的会话在跑活），下面所有 ms 数是**上界**，同机重复 n=800 两次得 13.25 / 13.96 ms（首发 10.96 ms）→ 方差约 25%。

## 1. 性能 ×100 —— 不采纳（10× 需索引，违背"小本地协议"定位）

实测（`Ledger.append` 单进程，fsync 每写一次）：

| n（账本事件数） | 总耗时 | **每次 append** |
|---|---|---|
| 100 | 0.43 s | 4.31 ms |
| 400 | 2.81 s | 7.03 ms |
| 800 | 8.77 s（首测）/ 10.60 / 11.17 s（复测） | 10.96 / 13.25 / 13.96 ms |
| 1600 | 41.6 s | **26.01 ms** |

- 每次 append 都 `_read_unlocked` + `_verify_events` 全账本（`ledger.py:118-120`）→ 成本随 n 线性增长，累计 O(n²)。
- 成本归因（n=800，`_verify_events` 打桩成 no-op）：8.30 ms vs 10.96 ms → **校验只占 ~25%**，75% 是「读全文件 + 每行 json.loads + `project_events` 重建状态」。所以"增量校验缓存"最多 1.3×，10× 得引入索引/增量投影，与 README「deliberately starts with a small, local protocol」冲突。
- `verify(1600)` 单次 37.34 ms；**但 `build_report` 会读两遍**（见 3.1），1600 事件时 `build_report` = 60.0 ms。
- 裁决：**不采纳**。个人账本 n≤1000 时 4–14 ms/append 可接受；10×/100× 的代价是放弃「每次操作全量校验」的完整性保证，属于**换保障**不是优化。真正的性能问题是 3.1 的重复读（2×），可无损修。

## 2. 删一半代码、功能不变 —— 不采纳

`src/` 2001 行（life/adaptive 460、life/model 280、cli 253、life/scenario 205、ledger 181、models 142、report 134、life/calibration 148…）。没有重复实现：`service` 是产品层事务、`ledger` 是低层原语（README 已明说 `Ledger.append` 不强制产品转移）；`report` 的排除逻辑逐条对应"不能用别的行动的结果标本次预测"的语义，删了就是改口径。
裁决：**不采纳**，可删项全是保障本身。

## 3. 边界与漏洞 —— 采纳（1 条真缺陷：report 非一致快照）

### 3.1 `build_report` 读两遍账本：2× 开销 + 撕裂快照（最有价值）

`report.py:23` `states = list(ledger.project_all().values())`（内部 `events()` → 加锁+全量校验），`report.py:80` 又 `ledger.verify()`（**第二次加锁、第二次全量读**）。

实测（1600 事件的账本，计数子类记录 `_read_unlocked` 调用）：

```text
build_report(1600 events): 60.0 ms, full ledger reads = 2, ledger_events=1600
```

- 成本：两遍各 37 ms 级校验 → report 直接翻倍。
- **一致性**：两次读在两个独立 `flock` 临界区里，中间若有写入（并发 CLI 或另一进程），`ledger_events` 与 `decisions/calibration` 来自不同快照 → 报告自相矛盾（事件数比决策明细多/少），且这种报告是用户拿去判断"我的预测准不准"的。
- 修法（3 行，安全）：`events = ledger.events()` 一次；`states = list(Ledger.project_events(events).values())`；`"ledger_events": len(events)`。RED 测试：计数子类断言 `_read_unlocked` 只被调用 1 次（当前 2 次）。
- 未改原因：改 `report.py` 需同步 README:72「79 passed」口径（新加测试点会变 80），本轮按"零文档漂移"原则只记录；属于下轮一条明确的 5 分钟改动。

### 3.2 崩溃撕裂的最后一行会让账本不可用且无修复命令（fail-closed 正确，但没有出路）

截掉账本最后 25 字节（模拟断电半写）：

```text
LedgerError: invalid JSON at ledger line 4          # 直接抛
$ qone --data-dir ... report  → rc=2，stderr: error: invalid JSON at ledger line 4
help 子命令全集：{init,create,baseline,recommend,decide,resolve,abandon,show,verify,report}
```

- 判定：fail-closed 是**对的**（篡改必须被发现），但 CLI 没有 `repair`/`--truncate-torn-tail`，一条半行就让整个账本（其余全部历史）读不出来，只能手工编辑 JSONL——而手工编辑恰恰是这套哈希链最想阻止的事。
- 建议：`qone repair --truncate-torn-tail`（只在最后一行 JSON 非法且其前缀与 `prev_hash` 衔接时允许，且必须打印被丢弃行的 hex），或 `qone export --until-seq N` 救出已验前缀。

### 3.3 查证为"没问题"的（省复审）

- **跨进程并发安全**（正面证据）：两个进程各 40 次 `append` 到同一账本，0.4 s 完成，`verify()` = 80，链完整（`ledger.py:50-60` `flock` + 每次 append 在锁内读→写）。
- **退出码**：撕裂账本上 `report`/`verify` 均 rc=2 并写 stderr（不是假绿）。
- **数值边界**：`models.py:37-45 _probability` 用 `0<=x<=1` 拒 NaN（`not (0<=nan<=1)` 为真），`models.py:43-45` `isfinite` 拒 ±inf；`models.py:54-57` 成本同样查 `isfinite`——**core 做对了，q-one-agent 的 `Option.from_dict` 没做**（见 q-one-agent 审计 3.2），两个仓库口径不一致。
- **状态机**：无 baseline 不能 recommend、不可逆/高风险无理由不能 decide、resolve 只能从 decided —— 均由 `service.py:39-84` + 现有测试覆盖。

## 4. 假设无限时间重审方案 —— 采纳（一条）

- **"一次读、一次验证、多次使用"**：现在 `report`/`create`（`service.py:37` 在 transact 后又 `ledger.get()`）都在一个用户操作里重复全量读。把「快照（events）+ 投影」做成一个值对象，所有读取命令复用它，同时消灭 3.1 的撕裂快照。
- 次之：`repair/export` 的救援通道（3.2），以及给 `verify` 加 `--from-seq N`（当前只能全量）。
- 第三：把 append 的 O(n) 归因写进 README 的 Results（现在只写"每次写 fsync"），避免用户以为 n=10k 还很快。

## 5. 顶级工程师打磨一遍 —— 不采纳（本轮无改动）

文档数字自洽（README:72 `79 passed + 4 subtests (13.1 s)` vs 本机 `79 passed in 15.64s`，差异是机器负载，不构成漂移）；CLI 帮助、`init` 幂等、错误文案都是人话。没有需要"顺手改"的低垂果实——唯一真缺陷 3.1 需要连带改 README 计数口径，留作下轮。

## 验证（本机原文）

```text
$ python3 -m pytest tests -q
79 passed in 15.64s
$ PYTHONPATH=src python3 -m qone_core --data-dir /tmp/qc_qs init|create|baseline|recommend|decide|report
initialized /tmp/qc_qs/ledger.jsonl (0 events) … recommendation adoption: 1.0 … brier score: None
$ # 两进程各 40 次 append → verify() = 80，链完整
```

## 待办

1. `build_report` 单快照（3.1）：3 行 + 计数型 RED 测试；顺带 README:72 的 79→80 与 `make eval` 注释同步。
2. `qone repair --truncate-torn-tail` / `export --until-seq`（3.2），必须带约束与丢弃行证据。
3. `service.create` 复用 transact 返回的状态，别再 `ledger.get()` 全量重读。
4. `verify --from-seq N` + README 补 O(n) 成本归因（n=100/400/800/1600 四个实测点）。
