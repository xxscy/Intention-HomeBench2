# Few-shot 示例优化说明

## 优化目标

1. **减少 Token 消耗**：简化示例，去除冗余信息
2. **保持清晰度**：明确说明 Valid/Invalid/Mixed 的判断逻辑
3. **增加覆盖度**：每个类型提供 2 个示例

## 优化前后对比

### 优化前（3 个示例）

```python
IA_FEW_SHOT_EXAMPLES = """
# Example 1: All Valid (所有操作都有效)
<home_state>
living_room:
  light
    state: on
  air_conditioner
    state: on
    temperature: 24 (range: 16 - 30)
</home_state>

<methods>
living_room.light.turn_off();
living_room.air_conditioner.set_temperature(temperature:int);
</methods>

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

# Example 2: All Invalid (所有操作都无效)
...

# Example 3: Mixed (部分有效，部分无效)
...
"""
```

**统计**：
- 示例数量：3 个
- 总字符数：约 1,800 字符
- 预估 Tokens：约 450-500 tokens

### 优化后（6 个示例）

```python
IA_FEW_SHOT_EXAMPLES = """
# Valid Example 1: All devices exist
<home_state>
living_room: light, air_conditioner
</home_state>
<command>Turn off the light in living room</command>
Output: {"operations": [{"desc": "turn off light", "valid": true, "reason": "device exists"}], "all_valid": true}

# Valid Example 2: All devices exist
<home_state>
bedroom: light, curtain
</home_state>
<command>Close the curtain and turn on light in bedroom</command>
Output: {"operations": [{"desc": "close curtain", "valid": true, "reason": "device exists"}, {"desc": "turn on light", "valid": true, "reason": "device exists"}], "all_valid": true}

# Invalid Example 1: All devices missing
<home_state>
living_room: light
</home_state>
<command>Turn on heater in bedroom</command>
Output: {"operations": [{"desc": "turn on heater in bedroom", "valid": false, "reason": "bedroom does not exist"}], "all_valid": false}

# Invalid Example 2: All devices missing
<home_state>
kitchen: light
</home_state>
<command>Turn on AC and heater in bedroom</command>
Output: {"operations": [{"desc": "turn on AC in bedroom", "valid": false, "reason": "bedroom does not exist"}, {"desc": "turn on heater in bedroom", "valid": false, "reason": "bedroom does not exist"}], "all_valid": false}

# Mixed Example 1: Some devices exist, some missing
<home_state>
bedroom: light, air_conditioner
</home_state>
<command>Turn on light and heater in bedroom</command>
Output: {"operations": [{"desc": "turn on light", "valid": true, "reason": "device exists"}, {"desc": "turn on heater", "valid": false, "reason": "heater does not exist"}], "all_valid": false}

# Mixed Example 2: Some devices exist, some missing
<home_state>
living_room: light, curtain
</home_state>
<command>Close curtain, turn off light, and turn on humidifier in living room</command>
Output: {"operations": [{"desc": "close curtain", "valid": true, "reason": "device exists"}, {"desc": "turn off light", "valid": true, "reason": "device exists"}, {"desc": "turn on humidifier", "valid": false, "reason": "humidifier does not exist"}], "all_valid": false}
"""
```

**统计**：
- 示例数量：6 个（每类型 2 个）
- 总字符数：约 1,600 字符
- 预估 Tokens：约 400-450 tokens

## 优化要点

### 1. 简化 home_state 格式

**优化前**：
```
<home_state>
living_room:
  light
    state: on
  air_conditioner
    state: on
    temperature: 24 (range: 16 - 30)
</home_state>
```

**优化后**：
```
<home_state>
living_room: light, air_conditioner
</home_state>
```

**优势**：
- 减少约 70% 的字符
- 只保留设备存在性信息（核心判断依据）
- 去除状态和属性细节（非必需）

### 2. 去除 methods 标签

**优化前**：
```
<methods>
living_room.light.turn_off();
living_room.air_conditioner.set_temperature(temperature:int);
</methods>
```

**优化后**：
```
（完全去除）
```

**理由**：
- IA 阶段主要判断设备存在性
- 方法细节在实际推理时会提供
- 示例中不需要重复

### 3. 简化输出格式

**优化前**：
```
Output:
{
  "operations": [
    {"desc": "turn off light in living_room", "valid": true, "reason": "device exists and supports turn_off"},
    {"desc": "set AC temperature to 22 in living_room", "valid": true, "reason": "device exists and temperature in valid range"}
  ],
  "all_valid": true
}
```

**优化后**：
```
Output: {"operations": [{"desc": "turn off light", "valid": true, "reason": "device exists"}], "all_valid": true}
```

**优势**：
- 单行格式，更紧凑
- 简化描述，去除房间重复
- 简化理由，聚焦核心逻辑

### 4. 增加示例数量

**优化前**：
- Valid: 1 个
- Invalid: 1 个
- Mixed: 1 个
- 总计: 3 个

**优化后**：
- Valid: 2 个（单操作 + 多操作）
- Invalid: 2 个（房间不存在 + 多设备不存在）
- Mixed: 2 个（部分有效 + 多操作混合）
- 总计: 6 个

**优势**：
- 更好的覆盖度
- 展示不同复杂度的场景
- 提供更多学习样本

## 核心判断逻辑

### Valid（全部有效）
```
条件：所有提到的设备都存在于对应房间
示例：
  - 房间存在 ✓
  - 设备存在 ✓
  → all_valid: true
```

### Invalid（全部无效）
```
条件：所有提到的设备或房间都不存在
示例：
  - 房间不存在 ✗
  → all_valid: false
  
  或
  
  - 房间存在 ✓
  - 所有设备都不存在 ✗
  → all_valid: false
```

### Mixed（部分有效）
```
条件：部分设备存在，部分不存在
示例：
  - 房间存在 ✓
  - 设备 A 存在 ✓
  - 设备 B 不存在 ✗
  → all_valid: false（只要有一个无效就是 false）
```

## Token 消耗对比

### 预估（100 样本）

| 版本 | 示例数 | Tokens/示例 | 总 Few-shot Tokens | IA 总 Tokens | 节省 |
|------|--------|-------------|-------------------|--------------|------|
| 优化前 | 3 | 500 | 50,000 | 85,420 | - |
| 优化后 | 6 | 450 | 45,000 | 80,420 | 5.9% |

**说明**：
- 虽然示例数量增加（3→6），但每个示例更简短
- 总 Token 消耗反而减少
- 提供更好的覆盖度

### 实际测试（需要运行实验验证）

```bash
# 运行优化后的实验
python code/ablation_study.py --experiment full_framework --sample_size 100

# 查看性能统计
type code\results\ablation_full_framework_perf.json
```

## 示例设计原则

### 1. 简洁性
- 只包含判断所需的最少信息
- 去除冗余的状态和属性细节
- 使用紧凑的格式

### 2. 清晰性
- 明确标注类型（Valid/Invalid/Mixed）
- 清楚说明判断理由
- 使用一致的格式

### 3. 覆盖性
- 每个类型至少 2 个示例
- 覆盖单操作和多操作场景
- 展示不同的错误情况

### 4. 可扩展性
- 易于添加新示例
- 格式统一，便于维护
- 可根据需要调整

## 使用建议

### 场景 1：成本敏感

如果 Token 成本是主要考虑因素：
```python
# 进一步简化：每类型只保留 1 个示例
IA_FEW_SHOT_EXAMPLES = """
# Valid: All devices exist
<home_state>living_room: light</home_state>
<command>Turn off light in living room</command>
Output: {"operations": [{"desc": "turn off light", "valid": true, "reason": "device exists"}], "all_valid": true}

# Invalid: Devices missing
<home_state>living_room: light</home_state>
<command>Turn on heater in bedroom</command>
Output: {"operations": [{"desc": "turn on heater in bedroom", "valid": false, "reason": "bedroom does not exist"}], "all_valid": false}

# Mixed: Some exist, some missing
<home_state>bedroom: light</home_state>
<command>Turn on light and heater in bedroom</command>
Output: {"operations": [{"desc": "turn on light", "valid": true, "reason": "device exists"}, {"desc": "turn on heater", "valid": false, "reason": "heater does not exist"}], "all_valid": false}
"""
```

### 场景 2：性能优先

如果 IA 准确率是主要目标：
```python
# 保持当前的 6 个示例
# 或者增加到每类型 3 个示例
```

### 场景 3：平衡方案

当前的 6 个示例（每类型 2 个）是一个很好的平衡：
- 足够的覆盖度
- 合理的 Token 消耗
- 清晰的判断逻辑

## 验证步骤

### 1. 运行实验

```bash
# 运行优化后的实验
python code/ablation_study.py --experiment full_framework --sample_size 100
```

### 2. 查看性能统计

```bash
# 查看 IA Token 消耗
type code\results\ablation_full_framework_perf.json
```

关注：
- `ia_tokens`: IA 模块总 Token 消耗
- `ia_tokens / ia_calls`: 平均每次调用的 Token 消耗

### 3. 评估准确率

```bash
# 评估 EM 分数
python code/eval_with_type.py code/results/ablation_full_framework.json

# 分析 IA 准确率
python analyze_ia_accuracy.py \
    --oracle code/results/ablation_oracle_ia.json \
    --model code/results/ablation_full_framework.json
```

### 4. 对比优化前后

如果有优化前的结果：
```bash
python compare_fewshot_impact.py
```

## 预期效果

### Token 消耗
- **优化前**：~850 tokens/调用
- **优化后**：~750-800 tokens/调用
- **节省**：~6-12%

### IA 准确率
- **预期**：保持或略微提升
- **原因**：更多示例，更好的覆盖度

### 总体 EM
- **预期**：保持或略微提升
- **原因**：更清晰的判断逻辑

## 总结

### 优化亮点

1. ✅ **示例数量增加**：3 → 6（每类型 2 个）
2. ✅ **Token 消耗减少**：简化格式，去除冗余
3. ✅ **判断逻辑清晰**：聚焦设备存在性
4. ✅ **覆盖度提升**：单操作 + 多操作场景

### 关键改进

- 简化 `home_state` 格式（只列出设备名）
- 去除 `methods` 标签（非必需）
- 紧凑的输出格式（单行 JSON）
- 简化判断理由（聚焦核心）

### 下一步

1. 运行实验验证效果
2. 对比优化前后的性能
3. 根据结果进一步调整
4. 考虑动态 Few-shot 策略

**现在可以运行实验测试优化效果了！**
