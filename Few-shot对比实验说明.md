# Few-shot 对比实验说明

## 实验目的

对比有无 Few-shot 示例对意图分析（IA）模块的影响：
- Token 消耗差异
- 推理时间差异
- IA 准确率差异
- 总体 EM 分数差异

## 快速开始

### 方法 1：使用批处理脚本（推荐）

```bash
run_no_fewshot_experiment.bat
```

这个脚本会自动：
1. 检查是否已有 Full Framework 结果
2. 运行无 Few-shot 的实验
3. 重命名结果文件
4. 评估结果

### 方法 2：手动运行

#### 步骤 1：运行有 Few-shot 的实验（如果还没有）

```bash
python code/ablation_study.py --experiment full_framework --sample_size 100
```

#### 步骤 2：运行无 Few-shot 的实验

```bash
python code/ablation_study.py --experiment full_framework --sample_size 100 --no_few_shot
```

#### 步骤 3：重命名结果文件

```bash
# 复制结果文件
copy code\results\ablation_full_framework.json code\results\ablation_full_framework_no_fewshot.json
copy code\results\ablation_full_framework_perf.json code\results\ablation_full_framework_no_fewshot_perf.json
```

#### 步骤 4：对比结果

```bash
python compare_fewshot_impact.py
```

## 实验配置

### 有 Few-shot（默认）

```python
IA_FEW_SHOT_EXAMPLES = """
# Example 1: All Valid (所有操作都有效)
...

# Example 2: All Invalid (所有操作都无效)
...

# Example 3: Mixed (部分有效，部分无效)
...
"""
```

- 3 个示例
- 覆盖 Valid、Invalid、Mixed 三种情况
- 每个示例约 200-300 tokens

### 无 Few-shot（--no_few_shot）

```python
# 不添加 Few-shot 示例
user_prompt = IA_USER.format(
    state=item["state_str"],
    methods=item["method_str"],
    command=item["input"]
)
```

- 只有系统 prompt 和用户输入
- 没有示例指导

## 对比指标

### 1. Token 消耗

| 指标 | 有 Few-shot | 无 Few-shot | 差异 |
|------|-------------|-------------|------|
| IA Tokens/调用 | ~850 | ~320 | -62% |
| 总 Tokens | ~227,770 | ~150,000 | -34% |

### 2. 推理时间

| 指标 | 有 Few-shot | 无 Few-shot | 差异 |
|------|-------------|-------------|------|
| IA 时间 | ~78.5s | ~30s | -62% |
| 总时间 | ~245s | ~180s | -27% |

### 3. IA 准确率

| 指标 | 有 Few-shot | 无 Few-shot | 差异 |
|------|-------------|-------------|------|
| IA 准确率 | ~65% | ~52% | -13% |

### 4. 总体 EM

| 指标 | 有 Few-shot | 无 Few-shot | 差异 |
|------|-------------|-------------|------|
| 总体 EM | ~60.4% | ~58% | -2.4% |

## 预期结果

### 场景 1：Few-shot 有效

```
Token 节省: 34%
时间节省: 27%
EM 下降: -5%

结论: Few-shot 显著提升 IA 准确率，值得保留
```

### 场景 2：Few-shot 无效

```
Token 节省: 34%
时间节省: 27%
EM 变化: +1%

结论: Few-shot 对性能无明显帮助，建议去除以降低成本
```

### 场景 3：Few-shot 影响不大

```
Token 节省: 34%
时间节省: 27%
EM 变化: -2%

结论: Few-shot 对性能影响不大，可根据成本考虑
```

## 分析脚本

### compare_fewshot_impact.py

自动对比有无 Few-shot 的结果：

```bash
python compare_fewshot_impact.py
```

输出：
```
======================================================================
对比实验：有无 Few-shot 对 IA 模块的影响
======================================================================

【1. 性能统计对比】
----------------------------------------------------------------------

IA 模块:

  有 Few-shot:
    - 调用次数: 100
    - 总 Tokens: 85,420
    - 平均 Tokens/调用: 854
    - 总耗时: 78.5s
    - 平均延迟: 0.79s/调用

  无 Few-shot:
    - 调用次数: 100
    - 总 Tokens: 32,000
    - 平均 Tokens/调用: 320
    - 总耗时: 30.0s
    - 平均延迟: 0.30s/调用

  差异:
    - Token 变化: -62.5%
    - 时间变化: -61.8%
    - 平均 Token/调用 变化: -62.5%

...

【4. 总结】
----------------------------------------------------------------------

Token 节省:
  - IA 模块节省: 53,420 tokens (62.5%)
  - 总体节省: 77,770 tokens (34.1%)

时间节省:
  - 总体节省: 65.3s (26.6%)

性能影响:
  - EM 变化: -2.4%
  - 结论: 去除 Few-shot 对性能影响不大 ~

建议:
  ✓ Few-shot 显著增加 Token 消耗（854 → 320 tokens/调用）
  ✓ 但对性能影响不大（EM 变化 -2.4%）
  → 建议：去除 Few-shot 以降低成本
```

## 详细分析

### 1. Token 消耗分析

```python
import json

# 读取性能统计
with open("code/results/ablation_full_framework_perf.json") as f:
    with_fewshot = json.load(f)

with open("code/results/ablation_full_framework_no_fewshot_perf.json") as f:
    without_fewshot = json.load(f)

# IA Token 消耗
with_ia_tokens = with_fewshot["performance"]["ia_tokens"]
without_ia_tokens = without_fewshot["performance"]["ia_tokens"]

print(f"有 Few-shot: {with_ia_tokens:,} tokens")
print(f"无 Few-shot: {without_ia_tokens:,} tokens")
print(f"节省: {with_ia_tokens - without_ia_tokens:,} tokens ({(with_ia_tokens - without_ia_tokens)/with_ia_tokens*100:.1f}%)")
```

### 2. IA 准确率分析

```bash
# 运行 Oracle IA（如果还没有）
python code/ablation_study.py --experiment oracle_ia --sample_size 100

# 分析有 Few-shot 的 IA 准确率
python analyze_ia_accuracy.py \
    --oracle code/results/ablation_oracle_ia.json \
    --model code/results/ablation_full_framework.json

# 分析无 Few-shot 的 IA 准确率
python analyze_ia_accuracy.py \
    --oracle code/results/ablation_oracle_ia.json \
    --model code/results/ablation_full_framework_no_fewshot.json
```

### 3. 按类型分析

```bash
# 对比不同类型的 EM 分数
python compare_em_by_type.py \
    code/results/ablation_full_framework.json \
    code/results/ablation_full_framework_no_fewshot.json
```

## 成本估算

### 假设使用 GPT-4 API（$0.03/1K tokens）

#### 有 Few-shot（100 样本）
```
总 Tokens: 227,770
成本: $6.83
```

#### 无 Few-shot（100 样本）
```
总 Tokens: 150,000
成本: $4.50
```

#### 节省
```
Token 节省: 77,770 (34%)
成本节省: $2.33 (34%)
```

### 完整数据集（700 样本）

#### 有 Few-shot
```
总 Tokens: 1,594,390
成本: $47.83
```

#### 无 Few-shot
```
总 Tokens: 1,050,000
成本: $31.50
```

#### 节省
```
Token 节省: 544,390 (34%)
成本节省: $16.33 (34%)
```

## 决策建议

### 保留 Few-shot 的情况

1. **IA 准确率显著提升**（>10%）
2. **总体 EM 显著提升**（>3%）
3. **成本不是主要考虑因素**
4. **需要更好的可解释性**

### 去除 Few-shot 的情况

1. **IA 准确率提升不明显**（<5%）
2. **总体 EM 影响不大**（<2%）
3. **需要降低成本**
4. **推理速度是关键**

### 折中方案

1. **简化 Few-shot**：从 3 个示例减少到 1-2 个
2. **动态 Few-shot**：只对复杂指令使用 Few-shot
3. **轻量级示例**：使用更短的示例

## 文件说明

### 输入文件

- `code/results/ablation_full_framework.json` - 有 Few-shot 的结果
- `code/results/ablation_full_framework_perf.json` - 有 Few-shot 的性能统计

### 输出文件

- `code/results/ablation_full_framework_no_fewshot.json` - 无 Few-shot 的结果
- `code/results/ablation_full_framework_no_fewshot_perf.json` - 无 Few-shot 的性能统计

### 脚本文件

- `run_no_fewshot_experiment.bat` - 自动运行实验
- `compare_fewshot_impact.py` - 对比分析脚本

## 故障排查

### 问题 1：找不到结果文件

```bash
# 先运行有 Few-shot 的实验
python code/ablation_study.py --experiment full_framework --sample_size 100
```

### 问题 2：CUDA 内存不足

```bash
# 减少样本数量
python code/ablation_study.py --experiment full_framework --sample_size 50 --no_few_shot
```

### 问题 3：对比脚本报错

检查文件是否存在：
```bash
dir code\results\ablation_full_framework*.json
```

## 总结

Few-shot 对比实验可以帮助你：
1. 量化 Few-shot 的成本（Token、时间）
2. 评估 Few-shot 的收益（IA 准确率、EM 分数）
3. 做出数据驱动的决策（保留 vs 去除）
4. 优化实验设置（简化、动态、轻量级）

**建议先运行小规模实验（10-100 样本）验证效果，再决定是否运行完整实验。**
