# 修复说明 - IM 类型显示

## 问题描述

在运行 `python code/eval_with_type.py` 时，IM（无效多指令）类型没有显示。

## 原因分析

### 数据类型命名

测试数据中的无效多指令类型命名为：
- `multi2_unexist_device`
- `multi2_unexist_attribute`
- `multi3_unexist_device`
- `multi3_unexist_attribute`
- ...

### 原始判断逻辑

```python
elif type_str.startswith("multi") and "invalid" in type_str:
    return "IM"  # 无效多指令
```

**问题**：数据中的类型包含 `"unexist"` 而不是 `"invalid"`，导致无法匹配。

## 修复方案

### 修改后的判断逻辑

```python
elif type_str.startswith("multi") and ("unexist" in type_str or "invalid" in type_str):
    return "IM"  # 无效多指令
```

**改进**：同时匹配 `"unexist"` 和 `"invalid"`，覆盖所有无效多指令类型。

## 修复结果

### 修复前

```
【all (全部)】
样本数量: 1000
EM (Exact Match): 0.6240 (624/1000)

【VS (有效单指令)】
样本数量: 366
EM (Exact Match): 0.6093 (223/366)

【IS (无效单指令)】
样本数量: 400
EM (Exact Match): 0.6275 (251/400)

【VM (有效多指令)】
样本数量: 14
EM (Exact Match): 0.7143 (10/14)

【MM (混合多指令)】
样本数量: 216
EM (Exact Match): 0.6343 (137/216)

❌ 缺少 IM（无效多指令）
```

### 修复后

```
【all (全部)】
样本数量: 1000
EM (Exact Match): 0.6240 (624/1000)

【VS (有效单指令)】
样本数量: 366
EM (Exact Match): 0.6093 (223/366)

【IS (无效单指令)】
样本数量: 400
EM (Exact Match): 0.6275 (251/400)

【VM (有效多指令)】
样本数量: 14
EM (Exact Match): 0.7143 (10/14)

【IM (无效多指令)】✓
样本数量: 4
EM (Exact Match): 0.7500 (3/4)

【MM (混合多指令)】
样本数量: 216
EM (Exact Match): 0.6343 (137/216)
```

## 数据分布

### 完整测试集（17,356 样本）

| 类型 | 样本数 | 占比 |
|------|--------|------|
| normal | 6,187 | 35.6% |
| unexist_device | 4,194 | 24.2% |
| unexist_attribute | 2,571 | 14.8% |
| multi10_mix | 472 | 2.7% |
| multi9_mix | 486 | 2.8% |
| multi8_mix | 464 | 2.7% |
| multi7_mix | 486 | 2.8% |
| multi6_mix | 468 | 2.7% |
| multi5_mix | 514 | 3.0% |
| multi4_mix | 459 | 2.6% |
| multi3_mix | 417 | 2.4% |
| multi2_mix | 306 | 1.8% |
| multi2_normal | 130 | 0.7% |
| multi3_normal | 57 | 0.3% |
| multi4_normal | 25 | 0.1% |
| multi5_normal | 14 | 0.1% |
| multi6_normal | 10 | 0.1% |
| multi7_normal | 6 | 0.0% |
| multi10_normal | 2 | 0.0% |
| multi8_normal | 1 | 0.0% |
| **multi2_unexist_device** | **55** | **0.3%** |
| **multi2_unexist_attribute** | **18** | **0.1%** |
| **multi3_unexist_device** | **14** | **0.1%** |
| **multi3_unexist_attribute** | **7** | **0.0%** |
| **multi4_unexist_device** | **1** | **0.0%** |
| **multi5_unexist_device** | **2** | **0.0%** |

### 分类汇总

| 主类型 | 子类型 | 样本数 |
|--------|--------|--------|
| **VS** | normal | 6,187 |
| **IS** | unexist_device, unexist_attribute | 6,765 |
| **VM** | multi*_normal | 245 |
| **IM** | multi*_unexist_* | **97** |
| **MM** | multi*_mix | 4,062 |

### 1000 样本实验

| 主类型 | 样本数 | EM |
|--------|--------|-----|
| VS | 366 | 60.93% |
| IS | 400 | 62.75% |
| VM | 14 | 71.43% |
| **IM** | **4** | **75.00%** |
| MM | 216 | 63.43% |

## 关键发现

### IM 类型样本很少

- 完整测试集：97 个（0.6%）
- 1000 样本实验：4 个（0.4%）

**原因**：无效多指令的场景相对较少，大部分多指令是混合类型（MM）。

### IM 类型性能较好

- EM: 75.00%（3/4）
- 高于 VS（60.93%）和 IS（62.75%）

**可能原因**：
1. 样本数太少（只有 4 个），统计不稳定
2. 无效多指令相对容易判断（所有操作都无效）

## 类型定义

### IM（无效多指令）

**定义**：包含多个操作，且所有操作都无效

**示例**：
```
类型: multi2_unexist_device
指令: "Turn on the heater and humidifier in the bedroom"
状态: bedroom 不存在
结果: 两个操作都无效
```

**判断逻辑**：
```python
type_str.startswith("multi") and ("unexist" in type_str or "invalid" in type_str)
```

### 与其他类型的区别

| 类型 | 操作数 | 有效操作 | 无效操作 |
|------|--------|----------|----------|
| VS | 1 | 1 | 0 |
| IS | 1 | 0 | 1 |
| VM | 2+ | 全部 | 0 |
| **IM** | **2+** | **0** | **全部** |
| MM | 2+ | 部分 | 部分 |

## 验证方法

### 运行评估

```bash
python code/eval_with_type.py code/results/ablation_full_framework.json
```

### 检查输出

确认包含 IM 类型：
```
【IM (无效多指令)】
样本数量: 4
  EM (Exact Match): 0.7500 (3/4)
  Precision: 0.7500
  Recall: 0.7500
  F1: 0.7500
```

### 查看日志

```bash
type code\logs\eval_ablation_full_framework_*_summary.json
```

确认 JSON 中包含 IM：
```json
{
  "IM": {
    "name": "IM (无效多指令)",
    "count": 4,
    "em": 0.75,
    "em_count": 3,
    "precision": 0.75,
    "recall": 0.75,
    "f1": 0.75
  }
}
```

## 总结

### 修复内容

✅ 修改 `classify_type()` 函数，支持 `"unexist"` 关键字  
✅ IM 类型现在正确显示  
✅ 评估报告完整显示所有 6 种类型

### 类型覆盖

- ✅ VS（有效单指令）
- ✅ IS（无效单指令）
- ✅ VM（有效多指令）
- ✅ IM（无效多指令）✓ 已修复
- ✅ MM（混合多指令）
- ✅ all（全部）

### 注意事项

1. **IM 样本很少**：完整测试集只有 97 个（0.6%）
2. **统计不稳定**：1000 样本实验只有 4 个 IM 样本
3. **性能评估**：IM 的 EM 可能因样本少而不稳定

### 建议

如果需要更准确的 IM 性能评估：
1. 运行完整测试集（17,356 样本）
2. 或者专门针对 IM 类型进行测试
3. 增加 IM 类型的样本数量

**修复完成！现在评估报告会正确显示 IM 类型。**
