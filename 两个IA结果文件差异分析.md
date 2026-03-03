# 两个IA结果文件差异分析报告

## 📊 基本信息对比

| 项目 | qwen_ia_test_result.json | ablation_full_framework.json |
|------|-------------------------|------------------------------|
| **生成脚本** | `model_test_ia.py` | `qwen_test_ia.py` |
| **生成时间** | 2026-01-14 (更早) | 2026-02-09 (最新) |
| **数据集大小** | 2500 条 | 1000 条 |
| **MM样本数** | 592 条 | 253 条 |
| **MM类型EM** | **24.49%** (145/592) | **0%** (0/253) |

---

## 🔍 核心差异分析

### 1️⃣ **输出格式差异（最关键）**

#### qwen_ia_test_result.json (旧版本)
- **多操作输出**: 588条 (97.2%)
- **单个error_input**: 17条 (2.8%)
- **示例输出**:
  ```
  {error_input,kitchen.light.set_brightness(50),master_bedroom.air_conditioner.set_swing('up'),...}
  ```

#### ablation_full_framework.json (新版本)
- **多操作输出**: 14条 (5.5%)
- **单个error_input**: 239条 (94.5%)
- **示例输出**:
  ```
  {error_input}
  ```

**结论**: 新版本采用"一刀切"策略，检测到任何无效操作就返回单个`{error_input}`，导致MM类型EM=0。

---

### 2️⃣ **IA Status字段差异**

#### qwen_ia_test_result.json
- 使用: `all_valid`, `all_invalid`, `mixed`
- 分布:
  - all_valid: 407 (67.3%)
  - mixed: 183 (30.2%)
  - all_invalid: 15 (2.5%)

#### ablation_full_framework.json
- 使用: `Valid`, `Invalid`
- 分布:
  - Valid: 222 (87.7%)
  - Invalid: 31 (12.3%)

**结论**: 新版本简化了IA状态分类，去掉了`mixed`状态。

---

### 3️⃣ **代码实现差异**

#### model_test_ia.py (旧版本) - 细粒度验证

**Grounding验证函数**:
```python
def validate_output(self, output_str):
    """验证完整输出，返回: (all_valid, validated_calls, reasons)"""
    # 提取 {} 中的内容
    calls = [c.strip() for c in content.split(",") if c.strip()]
    
    validated = []
    all_valid = True
    
    for call in calls:
        is_valid, reason = self.validate_call(call)
        validated.append(call if is_valid else "error_input")  # 逐个替换
        if not is_valid and call != "error_input":
            all_valid = False
    
    return all_valid, validated, reasons  # 返回替换后的列表
```

**使用方式**:
```python
# Stage 2: 代码生成
if ia_status == "all_invalid":
    final_output = "{error_input}"
else:
    raw_output = generate_code(model, item)
    
    # Grounding验证
    all_valid, validated_calls, reasons = validator.validate_output(raw_output)
    
    if all_valid:
        final_output = raw_output  # 全部有效，保持原样
    else:
        # 部分无效，用验证后的结果替换（保留有效操作）
        final_output = "{" + ",".join(validated_calls) + "}"
```

**关键**: 旧版本会**逐个验证每个操作**，只替换无效的部分为`error_input`，**保留所有有效操作**。

---

#### qwen_test_ia.py (新版本) - 一刀切策略

**Grounding验证函数**:
```python
def validate_grounding(code, methods_str):
    """验证代码中的方法调用是否有效"""
    if "error_input" in code:
        return True, "error_input"
    
    calls = [c.strip() for c in inner.split(",") if c.strip()]
    methods_lower = methods_str.lower()
    
    for call in calls:
        base = call.split("(")[0].lower()
        if base not in methods_lower:
            return False, f"invalid:{base}"  # 发现无效立即返回False
    
    return True, "valid"
```

**使用方式**:
```python
# Stage 2: 代码生成
if ia_status == "Invalid":
    final_code = "{error_input}"
else:
    final_code = generate_code(model, item, instruction, use_few_shot)
    
    # Grounding验证
    if use_grounding:
        is_valid, grounding = validate_grounding(final_code, item["methods"])
        if not is_valid:
            final_code = "{error_input}"  # 一刀切：全部替换为error_input
```

**关键**: 新版本只返回**True/False**，一旦检测到任何无效操作，就**直接返回单个`{error_input}`**，不保留任何有效操作。

---

## 📈 性能对比

### MM类型性能

| 指标 | qwen_ia_test_result | ablation_full_framework |
|------|---------------------|-------------------------|
| **EM** | 24.49% | 0% |
| **Precision** | 77.68% | 94.5% (单error_input) |
| **Recall** | 77.17% | 极低 |
| **F1** | 77.42% | 极低 |

### 全部类型性能

| 指标 | qwen_ia_test_result | ablation_full_framework |
|------|---------------------|-------------------------|
| **EM** | 58.56% | 未知 (需评估) |
| **Precision** | 75.08% | 未知 |
| **Recall** | 74.72% | 未知 |
| **F1** | 74.90% | 未知 |

---

## 🎯 根本原因总结

### 为什么 qwen_ia_test_result 的 MM 类型 EM 有 24%？

1. **旧版本的Grounding验证策略**:
   - 逐个验证每个操作
   - 只替换无效的操作为`error_input`
   - **保留有效的操作**
   - 输出混合结果: `{error_input,valid_op1,valid_op2,...}`

2. **具体示例**:
   ```
   用户指令: "调低客厅灯光亮度，打开不存在的设备，设置卧室空调温度"
   
   模型原始输出: 
   {living_room.light.set_brightness(30),invalid_room.device.turn_on(),bedroom.ac.set_temp(26)}
   
   旧版本Grounding验证:
   - living_room.light.set_brightness(30) → 有效 ✓
   - invalid_room.device.turn_on() → 无效 ✗ → 替换为 error_input
   - bedroom.ac.set_temp(26) → 有效 ✓
   
   最终输出:
   {living_room.light.set_brightness(30),error_input,bedroom.ac.set_temp(26)}
   
   期望输出:
   {living_room.light.set_brightness(30),error_input,bedroom.ac.set_temp(26)}
   
   结果: EM = 1 ✓ (完全匹配)
   ```

### 为什么 ablation_full_framework 的 MM 类型 EM 是 0%？

1. **新版本的Grounding验证策略**:
   - 检测到任何无效操作
   - **直接返回单个 `{error_input}`**
   - 不保留任何有效操作
   - 94.5%的MM样本只输出`{error_input}`

2. **具体示例（同样的场景）**:
   ```
   用户指令: "调低客厅灯光亮度，打开不存在的设备，设置卧室空调温度"
   
   模型原始输出: 
   {living_room.light.set_brightness(30),invalid_room.device.turn_on(),bedroom.ac.set_temp(26)}
   
   新版本Grounding验证:
   - 遍历所有操作
   - 发现 invalid_room.device.turn_on() 无效
   - 立即返回 False
   - 一刀切替换
   
   最终输出:
   {error_input}
   
   期望输出:
   {living_room.light.set_brightness(30),error_input,bedroom.ac.set_temp(26)}
   
   结果: EM = 0 ✗ (完全不匹配)
   ```

3. **为什么94.5%的MM样本只输出单个error_input**:
   - MM类型定义：混合多指令（既有有效操作，也有无效操作）
   - 模型生成的输出通常包含多个操作
   - 新版本Grounding一旦检测到任何无效操作，就返回单个`{error_input}`
   - 因此94.5%的MM样本都被"一刀切"处理了

---

## 💡 结论

### 两个版本的设计哲学差异

| 维度 | 旧版本 (model_test_ia.py) | 新版本 (qwen_test_ia.py) |
|------|---------------------------|--------------------------|
| **策略** | 细粒度验证 | 一刀切回退 |
| **目标** | 最大化保留有效操作 | 最大化安全性 |
| **MM性能** | EM=24%, F1=77% | EM=0%, 高Precision |
| **适用场景** | 研究/实验 | 生产环境 |

### 哪个版本更好？

**取决于应用场景**:

1. **如果追求EM和F1性能** → 使用旧版本 (model_test_ia.py)
   - 能够部分正确处理混合指令
   - 更接近人类的处理方式

2. **如果追求安全性和可靠性** → 使用新版本 (qwen_test_ia.py)
   - 避免执行可能有问题的操作
   - 适合生产环境

### 建议

如果要提升MM类型的EM性能，应该:
1. **回退到旧版本的Grounding策略** (保留有效操作)
2. 或者**改进新版本的验证逻辑**，支持部分有效输出
3. 或者**训练模型更好地处理混合指令**

---

## 📝 附录：对比脚本输出

```
================================================================================
数据集对比

qwen_ia_test_result.json: 2500 条
ablation_full_framework.json: 1000 条

MM类型样本数:
qwen_ia_test: 605
ablation_full: 253

================================================================================
Generated格式对比:

qwen_ia_test_result.json:
  单个error_input: 17 (2.8%)
  多个操作: 588 (97.2%)

ablation_full_framework.json:
  单个error_input: 239 (94.5%)
  多个操作: 14 (5.5%)

================================================================================
IA Status对比:

qwen_ia_test_result.json:
  all_valid: 407 (67.3%)
  mixed: 183 (30.2%)
  all_invalid: 15 (2.5%)

ablation_full_framework.json:
  Valid: 222 (87.7%)
  Invalid: 31 (12.3%)
```
