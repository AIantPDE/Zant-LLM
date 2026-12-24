# ZANT-LLM v6.92 · B1/C2 来源资格与行动账本审计器

状态：研究工具原型（synthetic-only）。此目录不替代 A1 历史生成器，不声称已对 1,728 条历史记录完成复算。

## 目的

将来源依赖、撤回/误报/拒答后的认识状态，以及行动费用/预算/问数上限放入一个确定性、可审计的账本。

- 来源依赖按显式 source_id、alias_of 和共同 upstream_ids 建图；共同上游意味着不能把记录当作独立来源。
- 报告、拒答、误报、撤回只产生审查状态；任何输入都不会自动晋级为已证事实。
- 成本、问数和停止原因分别计算；原行动与新共识分开保存。
- 不计算概率，不推断真实经济收益，不证明全局最优。

## 输入

Python 3.10+ 标准库。输入 JSON 顶层字段：
- budget_total：非负数
- question_cap：非负整数
- records：记录数组

每条记录至少有 record_id、event_type。来源事件还可包含 source_id、alias_of、upstream_ids；费用事件可包含 cost、question_count；行动记录可包含 original_action、consensus_action、stop_reason。

## 运行（Windows CMD）

在仓库根目录执行：

```cmd
cd /d research\v6.92\b1-c2-audit
python audit.py sample_synthetic.json audit_report.json
python -m unittest -v
```

## 输出解释

- dependency_groups：由显式别名或共同上游连通关系形成的来源组，不代表统计独立性证明。
- epistemic_review：WITHDRAWN / DISPUTED / REFUSED / UNRESOLVED / REVIEW_REQUIRED。不会输出 FACT_ESTABLISHED。
- budget_review：费用、余额、问数和是否超限。
- action_review：原行动、新共识、差异及停止原因分别呈现。
- limitations：强制保留的非主张。

## 限制

这是可复核的结构账本，不是原始业务结论引擎。必须先用历史源码和原始记录适配实际字段，再对历史数据运行。样例是明确标记的合成测试数据。不要放入敏感真实数据、Gold、凭据或生产数据。
