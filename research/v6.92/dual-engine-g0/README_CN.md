# ZANT-LLM v6.92｜G0 双引擎计算原型

状态：代码原型已提交；必须在目标 Windows 机器上执行测试后，才能认定 Windows/GPU 实测通过。

## 架构

- CPU：确定性参考实现、基线结果、审计和 SHA-256。
- GPU：可选 PyTorch CUDA 批量计算路径。
- 交叉验证：相同输入比较 CPU 与 CUDA 的 selected_cost、minimum_cost、regret、within_budget。
- CUDA 不可用时，auto 回退 CPU；显式选择 cuda 时不得静默回退。

## 当前计算内核

给定二维矩阵 `costs[scenario, action]`、每个场景的选定行动索引 `chosen_actions` 和预算 `budgets`，计算：
- 选定行动成本；
- 每个场景的最低候选成本；
- regret = selected_cost - minimum_cost；
- selected_cost 是否在预算内。

这是 G0 的并行数值内核，不是事实判断、来源独立性证明或全局最优策略求解器。

## Windows CMD（Python 3.10）

在仓库根目录：

```cmd
cd /d research\v6.92\dual-engine-g0
python -m unittest -v
python engine.py --backend auto --scenarios 4096 --actions 32 --verify-parity
python engine.py --backend cuda --scenarios 4096 --actions 32 --verify-parity
```

第二条命令在 CUDA 不可用时会明确失败，不会假装完成 GPU 测试。

## 依赖

- CPU 基线：Python 3.10+ 标准库，无第三方依赖。
- CUDA 后端：PyTorch CUDA build，需与实际驱动、CUDA runtime 和 GPU 架构兼容。
- 本原型不安装、不升级、不替换用户现有 PyTorch。

## 验收规则

1. CPU 单元测试通过。
2. CUDA 不可用时明确报告 `CUDA_UNAVAILABLE`。
3. CUDA 可用时必须实际执行 CUDA kernel，并记录设备名称、torch 版本、CUDA runtime、峰值显存。
4. CPU/GPU 浮点结果按配置容差比较；布尔预算结果必须完全一致。
5. 记录实际后端、执行时间、输入摘要和输出摘要。
6. 不把 Linux 运行结果称为 Windows 实机结果。

## 安全与研究边界

仅使用确定性合成成本矩阵。无模型加载、推理、训练、Gold、敏感真实数据、生产调用或权限变更。G3/WP5/R16/FULL R1 状态不受此原型改变。GPU compute prototype 不等于模型准入。
