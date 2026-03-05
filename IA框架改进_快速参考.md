# IA框架改进 - 快速参考

## 🚨 核心问题

**IA 准确率只有 51.6%，导致性能下降！**

```
Full Framework (有IA):  60.4% EM
No IA (无IA):          63.9% EM
差异:                  -3.5% ❌
```

## 📊 关键数据

### IA 准确性分析

| 指标 | 数值 |
|------|------|
| 总体准确率 | 51.6% ❌ |
| False Positive | 20.7% |
| False Negative | 15.0% |
| Mixed Error | 12.7% |

### 高错误率类型

| 类型 | 准确率 | 问题 |
|------|--------|------|
| `unexist_attribute` | 29.0% | ❌❌❌ 属性验证最差 |
| `multi9_mix` | 0.0% | ❌❌❌ 长指令完全错误 |
| `multi10_mix` | 0.0% | ❌❌❌ 长指令完全错误 |
| `multi8_mix` | 0.0% | ❌❌❌ 长指令完全错误 |

## 💡 解决方案（优先级排序）

### 1. 简化 IA 任务 ⭐⭐⭐⭐⭐

**当前**：要求精确判断每个操作
**改进**：三分类（Valid/Invalid/Uncertain）

```python
IA_SYSTEM_V2 = """Classify: VALID, INVALID, or UNCERTAIN.
When uncertain, output "uncertain"!"""
```

### 2. 改进协作机制 ⭐⭐⭐⭐⭐

**当前**：IA 判断 → 强制执行
**改进**：IA 提示 → Grounding 决策

```python
if ia_status == "invalid" and confidence > 0.9:
    return "{error_input}"
else:
    # 交给 Grounding
    return grounding_validate(code)
```

### 3. 增强 Few-shot ⭐⭐⭐⭐

**当前**：3 个通用示例
**改进**：7-10 个针对性示例

重点覆盖：
- `unexist_attribute`（准确率 29%）
- `multi8+`（准确率 0%）

### 4. 后验 IA ⭐⭐⭐⭐⭐

**当前**：先判断 → 再生成
**改进**：先生成 → 再验证

```python
code = generate_code()
if not grounding_valid(code):
    ia_hint = intent_analysis()
    return fix_with_hint(code, ia_hint)
```

## 🎯 预期效果

| 指标 | 当前 | 目标 | 提升 |
|------|------|------|------|
| IA 准确率 | 51.6% | 70%+ | +18% |
| 总体 EM | 60.4% | 66%+ | +6% |
| MM EM | 61.6% | 67%+ | +5% |

## 📝 实施步骤

### Step 1: 修改 IA Prompt

```python
# 在 code/ablation_study.py 中

IA_SYSTEM_V2 = """Classify the command: VALID, INVALID, or UNCERTAIN.
Output: {"status": "valid"|"invalid"|"uncertain", "confidence": 0.0-1.0}
When uncertain, output "uncertain"!"""
```

### Step 2: 修改协作机制

```python
# 在 run_ablation_study 函数中

if ia_status == "invalid" and ia_confidence > 0.9:
    final_output = "{error_input}"
else:
    code = generate_code(model, item)
    validated = grounding_partial_fix(code, item)
    final_output = validated
```

### Step 3: 添加针对性示例

```python
# 添加 unexist_attribute 示例
"""
<device>
light: supports [turn_on, turn_off, set_color]
      NOT supports [set_brightness]
</device>

<command>Set brightness to 50</command>
Output: {"status": "invalid"}
"""

# 添加长指令示例
"""
<command>8+ operations...</command>
Output: {"status": "uncertain"}
"""
```

### Step 4: 运行实验

```bash
# 1. 运行改进实验
python code/ablation_study.py --experiment full_framework_v2 --sample_size 1000

# 2. 分析 IA 准确性
python analyze_ia_accuracy.py

# 3. 评估性能
python code/eval_with_type.py code/results/ablation_full_framework_v2.json
```

## 📚 相关文档

- `IA框架核心问题与解决方案.md` - 详细分析
- `IA框架问题诊断与改进方案.md` - 完整诊断
- `analyze_ia_accuracy.py` - 准确性分析脚本

## ✅ 检查清单

- [ ] 修改 IA Prompt（简化输出）
- [ ] 修改协作机制（高置信度才使用）
- [ ] 添加针对性 Few-shot 示例
- [ ] 运行实验验证
- [ ] 分析 IA 准确性
- [ ] 对比性能提升

## 🎯 成功标准

- IA 准确率 > 70%
- 总体 EM > 63.9%（超越 No IA）
- MM EM > 64.4%（超越 No IA）
