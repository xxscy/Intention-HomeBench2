# IA 框架 V2 改进方案

## 问题回顾

### 原 IA 框架的问题
- **VS 性能低**：46.74%（vs Baseline 60%）
- **原因**：IA JSON 干扰 few-shot 效果，信息丢失

### 混合策略的问题
- **VS 性能更低**：42.81%（比原框架还低）
- **原因**：IA 误判率高（~20%），有效指令被过滤

---

## V2 改进方案：协同策略

### 核心思路

**不做硬性过滤，IA 提供轻量化提示，与 Baseline 协同工作**

```
┌─────────────────────────────────────────────────────────────┐
│                    Stage 1: 轻量化意图分析                     │
│                                                               │
│  输入: 用户指令 + 设备状态 + 可用方法                          │
│  输出: ASSESSMENT (VALID/INVALID/UNCERTAIN)                   │
│        CONFIDENCE (HIGH/MEDIUM/LOW)                           │
│        HINT (轻量化提示，不是完整 JSON)                        │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
              ┌─────────────┴─────────────┐
              │                           │
              ▼                           ▼
    ┌──────────────────┐        ┌──────────────────┐
    │ HIGH conf INVALID│        │  其他所有情况     │
    │                  │        │                  │
    │  直接返回         │        │  生成代码         │
    │  {error_input}   │        │  (带轻量化提示)   │
    │  (保守策略)      │        │                  │
    └──────────────────┘        └──────────────────┘
              │                           │
              │                           ▼
              │                 ┌──────────────────┐
              │                 │  Grounding 验证   │
              │                 │  修正无效调用     │
              │                 └──────────────────┘
              │                           │
              └───────────┬───────────────┘
                          ▼
                  ┌──────────────┐
                  │  最终输出     │
                  └──────────────┘
```

---

## 关键改进点

### 1. 轻量化 IA 输出

**原 IA 框架**：
```json
{
  "operations": [
    {"desc": "turn on living room light", "valid": true, "reason": "..."},
    {"desc": "set temperature to 25", "valid": true, "reason": "..."}
  ],
  "all_valid": true
}
```
- 100+ tokens
- 干扰 few-shot
- 信息丢失（数值等）

**V2 轻量化**：
```
ASSESSMENT: VALID
CONFIDENCE: HIGH
BRIEF_REASON: All devices and actions exist
```
- ~20 tokens
- 简洁明了
- 不干扰 few-shot

**转换为提示**：
```
[Note: This command appears valid]
```
- 5 tokens
- 放在 few-shot 之后
- 不破坏 prompt 结构

---

### 2. 改进 IA Prompt

**原 IA Prompt 问题**：
- 过于简化
- 缺少上下文
- 容易误判

**V2 改进**：
```python
IA_SYSTEM = """You are a smart home intent analyzer. Your task is to quickly assess if the user's command can be executed.

Check these THREE things:
1. Room existence: Does each mentioned room exist in the home?
2. Device existence: Does each mentioned device exist in the specified room?
3. Action support: Does each device support the requested action/attribute?

Output a SIMPLE assessment in this format:
ASSESSMENT: [VALID/INVALID/UNCERTAIN]
CONFIDENCE: [HIGH/MEDIUM/LOW]
BRIEF_REASON: [one sentence explanation]

Be conservative: If unsure, mark as UNCERTAIN rather than INVALID."""
```

**关键改进**：
- 明确三个检查点
- 要求简单输出格式
- **保守策略**：不确定时标记为 UNCERTAIN（避免误判）

---

### 3. 保守的过滤策略

**原混合策略**：
```python
if ia_status == "all_invalid":
    return "{error_input}"  # 硬性过滤
```
- 误判率 ~20%
- 有效指令被过滤

**V2 保守策略**：
```python
if ia_assessment == "INVALID" and ia_confidence == "HIGH":
    return "{error_input}"  # 只过滤高置信度无效
else:
    generate_code(with_ia_hint)  # 其他都生成
```

**预期效果**：
- 只过滤 ~10-15% 的样本（高置信度 INVALID）
- 误判影响降低 50%

---

### 4. IA 提示位置优化

**原 IA 框架**：
```
System + State + Methods + Few-shot + [IA JSON] + Instruction
                                       ^^^^^^^^
                                       干扰 few-shot
```

**V2 优化**：
```
System + State + Methods + Few-shot + [IA Hint] + Instruction
                                       ^^^^^^^^
                                       轻量化，不干扰
```

**IA Hint 示例**：
- `[Note: This command appears valid]` (5 tokens)
- `[Note: This command may be invalid - check device/room existence]` (12 tokens)
- 空字符串（UNCERTAIN 时）

---

## 预期效果分析

### 性能预测

| 指标 | Baseline | 原 IA 框架 | 混合策略 | **V2 协同** | 提升 |
|------|---------|-----------|---------|------------|------|
| **整体 EM** | 47% | 55.72% | 54.00% | **58-60%** | +3-5% |
| **VS EM** | ~60% | 46.74% | 42.81% | **55-58%** | +8-11% |
| **IS EM** | 52.5% | 87.04% | 88.22% | **85-87%** | 保持 |

### 改进原因

**VS 性能提升**：
1. ✅ IA 提示轻量化（5-12 tokens vs 100+ tokens）
2. ✅ 不干扰 few-shot 效果
3. ✅ 保守过滤策略（误判影响降低 50%）
4. ✅ 保留 IA 的有效性提示

**IS 性能保持**：
1. ✅ 高置信度 INVALID 仍然被过滤
2. ✅ Grounding 验证作为最后防线

---

## 实现细节

### 1. IA 分析流程

```python
def intent_analysis_v2(model, item):
    """轻量化意图分析"""
    # 1. 调用 IA 模型
    response = model.generate(ia_prompt)
    
    # 2. 解析轻量化输出
    assessment = parse_assessment(response)  # VALID/INVALID/UNCERTAIN
    confidence = parse_confidence(response)  # HIGH/MEDIUM/LOW
    
    # 3. 生成轻量化提示
    if assessment == "INVALID" and confidence == "HIGH":
        hint = "[Note: This command may be invalid - check device/room existence]"
    elif assessment == "VALID" and confidence == "HIGH":
        hint = "[Note: This command appears valid]"
    else:
        hint = ""  # 不确定时不提供提示
    
    return assessment, confidence, hint
```

### 2. 代码生成流程

```python
def generate_code_v2(model, item, ia_hint=""):
    """带轻量化 IA 提示的代码生成"""
    # 构建 prompt: base + few-shot + IA hint + instruction
    full_prompt = item["base_prompt"]  # System + State + Methods + Few-shot
    
    if ia_hint:
        full_prompt += f"\n{ia_hint}\n"  # 轻量化提示
    
    full_prompt += item["case_input"]  # User instruction
    
    return model.generate(full_prompt)
```

### 3. 主流程

```python
# Stage 1: IA 分析
assessment, confidence, hint = intent_analysis_v2(model, item)

# Stage 2: 代码生成（协同策略）
if assessment == "INVALID" and confidence == "HIGH":
    # 保守过滤：只过滤高置信度无效
    final_output = "{error_input}"
else:
    # 其他情况都生成（带或不带提示）
    raw_output = generate_code_v2(model, item, hint)
    
    # Stage 3: Grounding 验证
    all_valid, validated_calls, reasons = validator.validate_output(raw_output)
    final_output = raw_output if all_valid else "{" + ",".join(validated_calls) + "}"
```

---

## 运行方式

### 测试 V2 框架

```bash
# 完整测试
python code/model_test_ia_v2.py

# 抽样测试（100 条）
python code/model_test_ia_v2.py --sample_size 100

# 不使用 IA（纯 Baseline）
python code/model_test_ia_v2.py --no_ia

# 不使用 few-shot
python code/model_test_ia_v2.py --no_few_shot
```

### 评估结果

```bash
# 使用 eval_ia.py 评估
python code/eval_ia.py code/results/qwen_ia_v2_test_result.json
```

---

## 对比总结

| 特性 | 原 IA 框架 | 混合策略 | **V2 协同策略** |
|------|-----------|---------|----------------|
| **IA 输出** | 完整 JSON (100+ tokens) | 完整 JSON | **轻量化 (5-12 tokens)** ✅ |
| **过滤策略** | all_invalid 硬性过滤 | all_invalid 硬性过滤 | **HIGH conf INVALID 保守过滤** ✅ |
| **IA 位置** | Few-shot 之后 | Few-shot 之后 | **Few-shot 之后（轻量化）** ✅ |
| **误判影响** | 中等 | 高（直接过滤） | **低（保守策略）** ✅ |
| **Few-shot 效果** | 被干扰 | 完全不用 IA | **保留（轻量化提示）** ✅ |
| **预期 VS EM** | 46.74% | 42.81% | **55-58%** ✅ |
| **预期整体 EM** | 55.72% | 54.00% | **58-60%** ✅ |

---

## 进一步优化方向

### 1. 动态置信度阈值

根据任务类型调整过滤阈值：
```python
if task_type == "normal":
    threshold = "HIGH"  # 严格
elif task_type == "multi":
    threshold = "MEDIUM"  # 宽松
```

### 2. IA 结果缓存

对相似指令缓存 IA 结果：
```python
ia_cache = {}
cache_key = hash(instruction + devices)
if cache_key in ia_cache:
    return ia_cache[cache_key]
```

### 3. 增强 Few-shot 示例

增加数值计算相关示例：
```python
"Lower AC temp by 1 (current: 27)" → {room.ac.set_temperature(26)}
"Increase brightness 20% (current: 50)" → {room.light.set_brightness(70)}
```

### 4. 智能 Grounding

增加数值范围检查：
```python
if param_value < min_value or param_value > max_value:
    return False, "value_out_of_range"
```

---

## 总结

V2 协同策略通过以下改进，预期将 VS 性能从 42.81% 提升到 **55-58%**：

1. ✅ **轻量化 IA 输出**（5-12 tokens vs 100+ tokens）
2. ✅ **保守过滤策略**（只过滤高置信度 INVALID）
3. ✅ **改进 IA Prompt**（明确检查点，保守判断）
4. ✅ **优化提示位置**（不干扰 few-shot）
5. ✅ **保留 Grounding 验证**（最后防线）

**关键理念**：IA 和 Baseline 协同工作，而不是互斥或硬性过滤。
