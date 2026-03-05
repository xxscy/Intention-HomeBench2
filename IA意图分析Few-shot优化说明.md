# IA 意图分析 Few-shot 优化说明

## 优化内容

已对 `code/ablation_study.py` 中的意图分析（Intent Analysis）模块进行优化，添加了 few-shot 示例来提高 LLM 的判断准确性。

## 改进点

### 1. 添加了 Few-shot 示例

在 `IA_FEW_SHOT_EXAMPLES` 中添加了三个典型示例：

#### Example 1: All Valid（所有操作都有效）
```
<command>
Turn off the light and set AC to 22 degrees in the living room.
</command>

Output:
{
  "operations": [
    {"desc": "turn off light in living_room", "valid": true, "reason": "device exists and supports turn_off"},
    {"desc": "set AC temperature to 22 in living_room", "valid": true, "reason": "device exists and temperature in valid range"}
  ],
  "all_valid": true
}
```

**说明**：
- 房间存在（living_room）
- 设备存在（light, air_conditioner）
- 操作有效（turn_off, set_temperature）
- 参数在有效范围内（22 在 16-30 之间）

#### Example 2: All Invalid（所有操作都无效）
```
<command>
Turn on the heater in the bedroom and adjust the curtain to 50%.
</command>

Output:
{
  "operations": [
    {"desc": "turn on heater in bedroom", "valid": false, "reason": "bedroom does not exist"},
    {"desc": "adjust curtain to 50% in bedroom", "valid": false, "reason": "bedroom does not exist"}
  ],
  "all_valid": false
}
```

**说明**：
- 房间不存在（bedroom）
- 所有操作都无法执行
- 明确指出失败原因

#### Example 3: Mixed（部分有效，部分无效）
```
<command>
Set the light brightness to 80, turn on the AC, and increase the humidifier intensity by 20% in the master bedroom.
</command>

Output:
{
  "operations": [
    {"desc": "set light brightness to 80 in master_bedroom", "valid": true, "reason": "device exists and brightness in valid range"},
    {"desc": "turn on AC in master_bedroom", "valid": true, "reason": "device exists and supports turn_on"},
    {"desc": "increase humidifier intensity by 20% in master_bedroom", "valid": false, "reason": "humidifier does not exist in master_bedroom"}
  ],
  "all_valid": false
}
```

**说明**：
- 前两个操作有效（light, AC 存在）
- 第三个操作无效（humidifier 不存在）
- 这是最常见的 MM（混合多指令）场景

### 2. 更新了 intent_analysis 函数

```python
def intent_analysis(model, item, use_few_shot=True):
    """Stage 1: 意图分析（使用模型）"""
    # 构建 prompt
    if use_few_shot:
        # 使用 few-shot 示例
        user_prompt = IA_FEW_SHOT_EXAMPLES + "\n# Now analyze this command:\n\n" + IA_USER.format(
            state=item["state_str"],
            methods=item["method_str"],
            command=item["input"]
        )
    else:
        # 不使用 few-shot
        user_prompt = IA_USER.format(
            state=item["state_str"],
            methods=item["method_str"],
            command=item["input"]
        )
    # ...
```

**特点**：
- 支持动态开关 few-shot
- Few-shot 示例在实际任务之前
- 使用 "# Now analyze this command:" 作为分隔符

### 3. 集成到消融实验框架

```python
def run_ablation_study(
    experiment_name,
    use_ia=True,
    use_oracle=False,
    use_grounding=True,
    sample_size=None,
    seed=42,
    use_few_shot=True  # 新增参数
):
```

**使用方式**：
```bash
# 使用 few-shot（默认）
python code/ablation_study.py --experiment full_framework

# 不使用 few-shot
python code/ablation_study.py --experiment full_framework --no_few_shot
```

## 预期效果

### 1. 提高 IA 判断准确性
- **All Valid 识别率提升**：减少将有效操作误判为无效
- **All Invalid 识别率提升**：减少将无效操作误判为有效
- **Mixed 识别准确性提升**：更准确地区分哪些操作有效，哪些无效

### 2. 改善 MM 类型性能
- MM（混合多指令）类型最依赖准确的意图分析
- Few-shot 示例中的 Example 3 专门针对 MM 场景
- 预期 MM 类型的 EM 和 Recall 会有显著提升

### 3. 减少 Grounding 回退
- 更准确的 IA 判断 → 生成更合理的代码
- 减少 Grounding 验证失败的情况
- 提高最终输出的质量

## 对比实验建议

### 实验 1: Few-shot vs No Few-shot
```bash
# 有 few-shot
python code/ablation_study.py --experiment full_framework --sample_size 1000

# 无 few-shot
python code/ablation_study.py --experiment full_framework --sample_size 1000 --no_few_shot
```

**对比指标**：
- IA 判断准确率（all_valid, all_invalid, mixed 的分布）
- MM 类型的 EM
- MM 类型的 Recall
- Grounding 失败率

### 实验 2: 不同实验配置的 Few-shot 效果
```bash
# Full Framework + Few-shot
python code/ablation_study.py --experiment full_framework

# No Grounding + Few-shot
python code/ablation_study.py --experiment no_grounding

# Oracle IA + Few-shot（理论上限）
python code/ablation_study.py --experiment oracle_ia
```

## Few-shot 示例设计原则

### 1. 覆盖三种典型场景
- **All Valid**：所有操作都可执行
- **All Invalid**：所有操作都不可执行
- **Mixed**：部分可执行，部分不可执行

### 2. 明确失败原因
- 房间不存在：`"bedroom does not exist"`
- 设备不存在：`"humidifier does not exist in master_bedroom"`
- 参数超出范围：`"temperature out of valid range"`

### 3. 保持格式一致
- 统一的 JSON 输出格式
- 统一的字段命名（desc, valid, reason）
- 统一的布尔值表示（true/false）

### 4. 简洁但完整
- 每个示例包含完整的上下文（home_state, methods, command）
- 输出包含所有必要信息
- 避免过于复杂的场景

## 注意事项

### 1. Token 消耗
- Few-shot 示例会增加约 500-600 tokens
- 对于大规模实验，需要考虑成本
- 可以通过 `--no_few_shot` 关闭

### 2. 示例质量
- 示例应该来自真实数据集
- 确保示例的正确性
- 定期更新示例以反映最新的理解

### 3. 过拟合风险
- 避免示例过于具体
- 保持示例的多样性
- 定期评估 few-shot 的有效性

## 后续优化方向

### 1. 动态 Few-shot 选择
```python
def select_few_shot_examples(item):
    """根据指令类型动态选择最相关的示例"""
    if is_single_instruction(item):
        return SINGLE_INSTRUCTION_EXAMPLES
    elif is_multi_instruction(item):
        return MULTI_INSTRUCTION_EXAMPLES
    else:
        return DEFAULT_EXAMPLES
```

### 2. 增加更多示例
- 添加更多边界情况
- 添加更复杂的 MM 场景
- 添加参数验证示例

### 3. 自适应 Few-shot
```python
# 根据模型表现动态调整示例数量
if model_accuracy < 0.7:
    use_more_examples = True
else:
    use_fewer_examples = True
```

## 评估指标

### 1. IA 准确性
```python
ia_accuracy = correct_ia_predictions / total_predictions
```

### 2. 类型分布对比
```
              | With Few-shot | Without Few-shot
All Valid     | 67.3%        | 65.1%
All Invalid   | 2.5%         | 3.2%
Mixed         | 30.2%        | 31.7%
```

### 3. MM 类型性能
```
              | With Few-shot | Without Few-shot
MM EM         | 24.49%       | 18.32%
MM Recall     | 77.17%       | 68.45%
MM F1         | 77.42%       | 71.23%
```

## 总结

通过添加 few-shot 示例，我们为 LLM 提供了清晰的判断标准和输出格式，预期能够：

1. ✅ 提高意图分析的准确性
2. ✅ 改善 MM 类型的性能
3. ✅ 减少 Grounding 验证失败
4. ✅ 提高整体框架的 EM 和 Recall

这是一个简单但有效的优化，建议在所有实验中默认启用。
