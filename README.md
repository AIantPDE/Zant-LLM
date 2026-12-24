# Zant-LLM v6.92 · 跨期取证与决策研究台

**当多种解释都符合现有证据时，下一步查什么？如果新证据不可靠，原来的决策还能成立吗？**

Zant-LLM 的 CPU 研究版用合成经济案例比较不同取证路径。你可以修改假设、模拟误报与取证失败、撤回一份报告，再查看哪些解释仍然成立、哪些行动仍然最优，以及为此付出了多少取证费用。

[中文使用说明](research/v6.92/cpu-policy/README_CN.md) · [English guide](research/v6.92/cpu-policy/README.md) · [工作台源码](research/v6.92/cpu-policy/) · [示例数据](research/v6.92/cpu-policy/policy.json) · [下载分支 ZIP](https://github.com/AIantPDE/Zant-LLM/archive/refs/heads/v6.92-cpu-policy.zip)

| 运行环境 | 计算方式 | 数据与记录 |
| --- | --- | --- |
| Python 3.10+ · 标准库 | 本机 CPU · 有理数计算 | 合成案例 · JSON 分支回放 |

## 先看一个例子

三个月的累计回款在 **54–56 万元**之间。这个总额无法说明前两个月谁回款更多，而两种复核方案的教学损失恰好取决于这个差值。

打开工作台，选择 **三期应收 · 误报与失败并存**，点击 **一键连续演示**。本例初始预算为 12，允许一个来源误报、一次查询失败。下表的预算和遗憾使用教学分，与回款金额分开计算。

| 操作 | 余额 | 当前共同最优 | 立即停止时的最小最大遗憾 |
| --- | ---: | --- | ---: |
| 初始状态 | 12 | 无 | 32 |
| 首期登记报告 ≤ 20 | 10 | 无 | 32 |
| 对账记录报告 ≥ 20 | 7 | 无 | 32 |
| 流水摘录查询失败 | 4 | 无 | 32 |
| 独立复核报告 ≤ 20 | 0 | 后期复核 | 0 |
| 撤回独立复核 | 0 | 无 | 32 |

**为什么撤回后判断会改变？** 保留独立复核时，即使允许一次误报，首期回款也不能高于 20 万元。撤回后，首期高于或低于 20 万元都可能成立。两种方案各有更优的情形，已付费用仍然保留。恰好等于 20 万元时，两种方案并列最优。

把预算从 12 改成 11 再试一次。你可以比较“某条路径可能查清”和“每条允许的路径都能查清”之间的差别。

## 快速启动

工作台位于 [`research/v6.92/cpu-policy/`](research/v6.92/cpu-policy/)。使用 ZIP 时先解压，进入包含本 README 的仓库根目录。已安装 Git 的用户也可以选择克隆当前分支。

```sh
git clone --single-branch --branch v6.92-cpu-policy https://github.com/AIantPDE/Zant-LLM.git
cd Zant-LLM
```

### Windows · 命令提示符 CMD

在仓库根目录执行以下命令。脚本优先使用当前用户的 Python 3.10，其次使用 Windows Python 启动器。

```cmd
cd /d "research\v6.92\cpu-policy"
call RUN.cmd && call START.cmd
```

### Linux / macOS

```sh
cd research/v6.92/cpu-policy
python3 -I -B -S -X utf8 check.py && python3 -I -B -S -X utf8 main.py
```

检查通过后，浏览器会打开本机页面。若没有自动打开，请复制终端打印的完整地址。地址只供自己使用。关闭页面前点击 **保存复算包**，再在终端按 `Ctrl+C` 停止服务。

## 三种决策目标

| 你想回答的问题 | 工作台如何计算 |
| --- | --- |
| 再查一次值得吗？ | 在剩余预算内，比较立即停止与继续取证的最坏总损失。总损失包含未来费用和最终遗憾。 |
| 至少花多少才能确定行动？ | 找到一条策略，使每条允许的结果路径最终都存在一个对所有剩余情形最优的行动。 |
| 能否确定唯一解释？ | 检查能否保证一个解释覆盖全部可行情形，同时排除其余解释。 |

遗憾是某个方案的损失与同一情形下最低损失的差。**即使无法确定唯一解释，也可能已经有共同最优行动。** 停止取证也可能源于预算或来源限制。

## 五个研究模块

| 模块 | 适合研究的问题 | 可复算样例 |
| --- | --- | --- |
| [跨期多阶段决策](research/v6.92/cpu-policy/policy.py) | 误报、失败与预算如何改变下一问 | [三期应收](research/v6.92/cpu-policy/POLICY_SAMPLE.json) |
| [跨期单步分析](research/v6.92/cpu-policy/cross.py) | 哪份证据能改变行动，哪份只能缩小区间 | [跨期分支](research/v6.92/cpu-policy/CROSS_SAMPLE.json) |
| [二维经济约束](research/v6.92/cpu-policy/economy.py) | 回款与核销有哪些可行组合，撤回哪个条件会改变判断 | [经济条件](research/v6.92/cpu-policy/ECON_SAMPLE.json) |
| [多值取证](research/v6.92/cpu-policy/frontier.py) | 最少改变多少份独立记录才会使结论反转 | [多值案例](research/v6.92/cpu-policy/MULTI_EXAMPLE.json) |
| [二元动态取证](research/v6.92/cpu-policy/lab.py) | 来源失败后如何改问，撤回后如何保留费用 | [动态记录](research/v6.92/cpu-policy/DYNAMIC.json) |

## 如何复核

在主工作台点击 **复算全部版本**，或在工作台目录中执行以下命令。将文件名换成自己导出的主工作台 JSON 路径，即可核对自己的记录。其他模块请使用各自的回放格式。

```cmd
python -I -B -S -X utf8 policy_test.py POLICY_SAMPLE.json
```

- [检查入口](research/v6.92/cpu-policy/check.py) 校验发布文件，运行各模块回归测试，并检查五个本机页面和计算接口。
- [多阶段策略测试](research/v6.92/cpu-policy/policy_test.py) 对照独立枚举结果，检查同源副本、费用、失败、撤回与记录改动。
- [SHA-256 清单](research/v6.92/cpu-policy/MANIFEST_SHA256.json) 按 LF 换行计算。摘要可用于检查一致性，不能证明来源身份。

## 适用范围

主工作台支持 2–4 个连续期间、最多 4 个待查来源根，误报与失败上限分别为 0–2。同源副本共享一次查询机会。阈值两侧均包含等号，分支数不表示概率。来源独立性、约束及损失函数均由案例声明。

本目录只使用合成数据，无需显卡、模型权重、外部 API 或密钥。计算结果不构成财务建议、真实经济机制认证或模型能力认证。请勿输入敏感业务资料。

## Project overview

Zant-LLM v6.92 is a local, CPU-only research workbench for evidence collection under uncertainty. Explore competing explanations, compare the cost of asking another question with the regret of stopping, and replay decisions after evidence is withdrawn. The interface uses Chinese examples. See the [English setup and method guide](research/v6.92/cpu-policy/README.md).

---

[历史仓库说明 · v1.6](https://github.com/AIantPDE/Zant-LLM/blob/50d68fddb90840934ff6a459e3a608aa1b8b278a/README.md) · [v6.52 冻结分支](https://github.com/AIantPDE/Zant-LLM/tree/v6.52-release-frozen)
