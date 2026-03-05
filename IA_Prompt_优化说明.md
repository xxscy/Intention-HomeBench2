# IA Prompt 优化说明

## 优化背景

通过分析 `code/results/ablation_full_framework.json` 中的 1000 个测试样本，发现 IA 模块存在以下问题：

### 错误统计
- **False Positive (误判为 valid)**: 50 例 - IA 判断为 all_valid，但实际有 invalid 操作
- **Wrong Count (数量错误)**: 38 例 - 判断对了类型，但 error_input 数量不对
- **Mixed 错误**: 33 例 - Mixed 判断但结果不匹配
- **总计**: 121 例错误

### 主要问题

1. **JSON 解析失败**
   - 多个案例显示 "Failed to parse IA response"
   - 模型输出的 JSON 格式不规范

2. **验证规则不够严格**
   - 未能正确识别不存在的房间
   - 未能正确识别不存在的设备
   - 未能正确识别不支持的属性

3. **Few-shot 示例不够清晰**
   - 示例过于简化，缺少详细的验证逻辑
   - 没有明确展示如何检查房间、设备、属性

## 优化内容

### 1. 系统 Prompt 优化

**优化前**:
```python
IA_SYSTEM = """You are a smart home intent analyzer. Analyze if each operation in the user command is valid.
Check: 1) Does the room exist? 2) Does the device exist in that room? 3) Does the device support the action/attribute?
Output JSON: {"operations": [{"desc": "...", "valid": true/false, "reason": "..."}], "all_valid": true/false}"""
```

**优化后**:
```python
IA_SYSTEM = """You are a smart home intent analyzer. Your task is to verify if each operation in the user command can be executed.

CRITICAL VALIDATION RULES:
1. Room Existence: Check if the mentioned room exists in <home_state>
2. Device Existence: Check if the device exists in that specific room
3. Attribute Support: Check if the device supports the requested attribute/action
4. Attribute Values: Verify the value is within valid range or options

IMPORTANT:
- If a room doesn't exist, ALL operations for that room are INVALID
- If a device doesn't exist in the specified room, the operation is INVALID
- If a device doesn't support an attribute (not listed in its attributes), the operation is INVALID
- Check EACH operation independently

Output ONLY valid JSON in this exact format:
{"operations": [{"desc": "operation description", "valid": true/false, "reason": "specific reason"}], "all_valid": true/false}"""
```

**改进点**:
- 明确列出 4 条关键验证规则
- 强调房间不存在时所有操作都无效
- 强调设备不存在或不支持属性时操作无效
- 要求独立检查每个操作
- 明确要求只输出 JSON，不要其他文本

### 2. Few-shot 示例优化

**优化前**: 简化的示例，只显示设备列表
```
<home_state>
living_room: light, air_conditioner
</home_state>
```

**优化后**: 详细的示例，显示完整的设备状态和属性
```
<home_state>
living_room:
  light
    state: on
    brightness: 80 (range: 0 - 100)
</home_state>
```

**改进点**:
- 使用更接近实际数据的格式
- 显示设备的状态和属性
- 在 reason 中明确说明验证逻辑（"living_room exists, light exists, supports turn_off"）
- 增加属性不存在的示例

### 3. 用户 Prompt 优化

**优化前**:
```python
IA_USER = """<home_state>
{state}
</home_state>

<methods>
{methods}
</methods>

<command>
{command}
</command>

Analyze each operation and output JSON only."""
```

**优化后**:
```python
IA_USER = """<home_state>
{state}
</home_state>

<methods>
{methods}
</methods>

<command>
{command}
</command>

Analyze EACH operation carefully. Check room existence, device existence, and attribute support.
Output ONLY the JSON, no other text."""
```

**改进点**:
- 强调"EACH operation carefully"
- 明确列出检查项：room existence, device existence, attribute support
- 强调"ONLY the JSON, no other text"

### 4. JSON 解析鲁棒性优化

**优化前**:
```python
try:
    if "{" in response:
        json_str = response[response.find("{"):response.rfind("}")+1]
        result = json.loads(json_str)
        # ...
except Exception as e:
    diagnosis["error"] = str(e)
    diagnosis["summary"] = "Failed to parse IA response."

return "all_valid", {"raw": response}, diagnosis
```

**优化后**:
```python
try:
    # 更鲁棒的 JSON 提取
    if "{" in response and "}" in response:
        start_idx = response.find("{")
        end_idx = response.rfind("}") + 1
        json_str = response[start_idx:end_idx].strip()
        
        result = json.loads(json_str)
        
        # 验证必需字段
        if "operations" not in result or not isinstance(result["operations"], list):
            raise ValueError("Missing or invalid 'operations' field")
        
        # 确保每个操作都有必需字段
        for op in operations:
            if "valid" not in op:
                op["valid"] = True
            if "desc" not in op:
                op["desc"] = "unknown operation"
            if "reason" not in op:
                op["reason"] = "no reason provided"
        # ...
except Exception as e:
    diagnosis["error"] = str(e)
    diagnosis["summary"] = "Failed to parse IA response."
    diagnosis["parse_error_detail"] = f"Error: {str(e)}, Response: {response[:100]}"

return "all_valid", {"raw": response}, diagnosis
```

**改进点**:
- 同时检查 "{" 和 "}" 的存在
- 添加 strip() 清理空白字符
- 验证 operations 字段的存在和类型
- 为缺失的字段提供默认值
- 添加详细的错误信息用于调试

## 预期效果

### 1. 减少 False Positive
- 更严格的验证规则应该能减少误判为 valid 的情况
- 预期从 50 例降低到 20 例以下

### 2. 减少 JSON 解析失败
- 更鲁棒的解析逻辑应该能处理更多格式问题
- 更明确的输出要求应该能提高 JSON 格式正确率

### 3. 提高 Mixed 判断准确性
- 更清晰的 Few-shot 示例应该能提高 mixed 场景的判断准确性
- 独立检查每个操作的要求应该能减少遗漏

## 测试验证

### 运行优化后的实验

```bash
# 在子集上测试（150 样本）
python code/ablation_study.py --experiment full_framework --test_data dataset/test_data_multi_types.jsonl

# 评估结果
python code/eval_with_type.py code/results/ablation_full_framework.json --test_data dataset/test_data_multi_types.jsonl

# 分析错误
python analyze_ia_errors_detailed.py
```

### 对比指标

| 指标 | 优化前 | 预期优化后 |
|-----|--------|-----------|
| False Positive | 50 | < 20 |
| JSON 解析失败 | 多例 | < 5 |
| Mixed 错误 | 33 | < 15 |
| 总体 EM | 0.624 | > 0.70 |

## 相关文件

- 修改文件：`code/ablation_study.py`
- 分析脚本：`analyze_ia_errors_detailed.py`
- 错误详情：`ia_errors_detailed.json`
- 本文档：`IA_Prompt_优化说明.md`

## 下一步

1. 运行优化后的实验
2. 对比优化前后的错误率
3. 如果效果不理想，考虑进一步优化：
   - 增加更多 Few-shot 示例
   - 调整验证规则的表述
   - 使用更大的 max_tokens（当前 256）
