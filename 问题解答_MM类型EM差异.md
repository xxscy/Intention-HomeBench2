# 问题解答：为什么两个IA结果文件的MM类型EM差异巨大？

## ❓ 问题

- `qwen_ia_test_result.json`: MM类型EM = **24.49%**
- `ablation_full_framework.json`: MM类型EM = **0%**

两个文件都是IA框架的结果，为什么EM差异这么大？

---

## ✅ 答案

**根本原因：两个文件使用了不同版本的代码，Grounding验证策略完全不同。**

---

## 📋 详细对比

### 1. 生成脚本不同

| 文件 | 生成脚本 | 生成时间 |
|------|---------|---------|
| qwen_ia_test_result.json | `model_test_ia.py` | 2026-01-14 |
| ablation_full_framework.json | `qwen_test_ia.py` | 2026-02-09 |

### 2. Grounding验证策略不同

#### 旧版本 (model_test_ia.py) - 细粒度验证
```python
# 逐个验证，只替换无效操作
all_valid, validated_calls, reasons = validator.validate_output(raw_output)
if not all_valid:
    final_output = "{" + ",".join(validated_calls) + "}"  # 保留有效操作
```

**结果**: 输出混合结果，如 `{valid_op1,error_input,valid_op2}`

#### 新版本 (qwen_test_ia.py) - 一刀切策略
```python
# 检测到任何无效操作，直接返回error_input
is_valid, grounding = validate_grounding(final_code, item["methods"])
if not is_valid:
    final_code = "{error_input}"  # 一刀切
```

**结果**: 只输出单个 `{error_input}`

---

## 🔍 具体示例

### 场景：混合指令
```
用户指令: "打开客厅灯，打开不存在的设备，设置卧室温度26度"
期望输出: {living_room.light.turn_on(),error_input,bedroom.ac.set_temp(26)}
```

### 旧版本处理流程
```
1. 模型生成: {living_room.light.turn_on(),invalid.device.turn_on(),bedroom.ac.set_temp(26)}
2. Grounding验证:
   - living_room.light.turn_on() → 有效 ✓
   - invalid.device.turn_on() → 无效 ✗ → 替换为 error_input
   - bedroom.ac.set_temp(26) → 有效 ✓
3. 最终输出: {living_room.light.turn_on(),error_input,bedroom.ac.set_temp(26)}
4. 与期望对比: 完全匹配 → EM = 1 ✓
```

### 新版本处理流程
```
1. 模型生成: {living_room.light.turn_on(),invalid.device.turn_on(),bedroom.ac.set_temp(26)}
2. Grounding验证:
   - 遍历所有操作
   - 发现 invalid.device.turn_on() 无效
   - 立即返回 False
3. 最终输出: {error_input}
4. 与期望对比: 完全不匹配 → EM = 0 ✗
```

---

## 📊 数据统计

### qwen_ia_test_result.json (旧版本)
- MM样本数: 592
- 多操作输出: 588 (97.2%)
- 单个error_input: 17 (2.8%)
- **MM类型EM: 24.49%**

### ablation_full_framework.json (新版本)
- MM样本数: 253
- 多操作输出: 14 (5.5%)
- 单个error_input: 239 (94.5%)
- **MM类型EM: 0%**

---

## 💡 结论

1. **不是bug，是设计差异**
   - 旧版本：追求性能，保留有效操作
   - 新版本：追求安全，一刀切回退

2. **哪个版本更好？**
   - 如果追求EM/F1性能 → 使用旧版本
   - 如果追求安全性 → 使用新版本

3. **如何提升新版本的MM性能？**
   - 方案1: 回退到旧版本的Grounding策略
   - 方案2: 改进验证逻辑，支持部分有效输出
   - 方案3: 训练模型更好地处理混合指令

---

## 📁 相关文件

- 详细分析报告: `两个IA结果文件差异分析.md`
- 对比脚本: `compare_two_results.py`
- 旧版本代码: `code/model_test_ia.py`
- 新版本代码: `code/qwen_test_ia.py`
