# No IA 实验配置说明

## 实验目的

验证 **没有意图分析（IA）** 的情况下，只使用 **LLM 生成 + Grounding 验证** 的性能。

## 工作流程

### Full Framework（完整框架）
```
用户指令 → IA 意图分析 → CodeGen 生成代码 → Grounding 验证 → 输出结果
```

### No IA（无意图分析）
```
用户指令 → ❌ 跳过 IA → CodeGen 生成代码 → Grounding 验证 → 输出结果
```

## 配置验证

### 1. 实验参数

```python
{
    "name": "no_ia",
    "use_ia": False,           # ❌ 不使用意图分析
    "use_oracle": False,       # ❌ 不使用 Oracle IA
    "use_grounding": True,     # ✓ 使用 Grounding 验证
    "description": "无意图分析 (CodeGen + Grounding)"
}
```

### 2. 代码流程

```python
# Stage 1: 意图分析（跳过）
if use_ia:  # False，跳过整个 if 块
    ia_status, ia_result, ia_diagnosis = intent_analysis(...)
else:
    ia_status = "disabled"
    ia_diagnosis = None

# Stage 2: 代码生成（无 IA 诊断）
raw_output, codegen_perf = generate_code(
    model, 
    item, 
    ia_diagnosis=None  # 不传递任何 IA 诊断
)

# Stage 3: Grounding 验证（启用）
if use_grounding:  # True
    all_valid, validated_calls, reasons = validator.validate_output(raw_output)
    if all_valid:
        final_output = raw_output
    else:
        final_output = "{" + ",".join(validated_calls) + "}"
```

### 3. 预期输出

#### 结果文件（ablation_no_ia.json）

```json
{
  "id": 0,
  "generated": "{living_room.light.turn_on()}",
  "expected": "{living_room.light.turn_on()}",
  "type": "normal",
  "ia_status": "disabled",        // ✓ 必须是 "disabled"
  "ia_diagnosis": "",             // ✓ 必须为空
  "grounding": "valid"            // ✓ 必须是 "valid" 或 "invalid"
}
```

#### 性能统计文件（ablation_no_ia_perf.json）

```json
{
  "experiment": "no_ia",
  "performance": {
    "ia_tokens": 0,               // ✓ 必须是 0
    "ia_calls": 0,                // ✓ 必须是 0
    "ia_time": 0.0,               // ✓ 必须是 0
    "codegen_tokens": 149900,     // ✓ 有值
    "codegen_calls": 100,         // ✓ 等于样本数
    "codegen_time": 176.0         // ✓ 有值
  },
  "statistics": {
    "ia_all_valid": 0,            // ✓ 必须是 0
    "ia_all_invalid": 0,          // ✓ 必须是 0
    "ia_mixed": 0,                // ✓ 必须是 0
    "grounding_valid": 60,        // ✓ 有值
    "grounding_invalid": 40,      // ✓ 有值
    "grounding_skipped": 0        // ✓ 必须是 0（因为没有 IA 判断为 invalid）
  }
}
```

## 验证方法

### 方法 1：使用验证脚本（推荐）

```bash
# 运行实验
python code/ablation_study.py --experiment no_ia --sample_size 10

# 验证配置
python verify_no_ia_experiment.py
```

### 方法 2：手动检查

#### 检查 1：IA 状态

```bash
# 查看结果文件
type code\results\ablation_no_ia.json

# 检查所有 ia_status 是否为 "disabled"
# 检查所有 ia_diagnosis 是否为空
```

#### 检查 2：性能统计

```bash
# 查看性能文件
type code\results\ablation_no_ia_perf.json

# 检查 ia_tokens, ia_calls, ia_time 是否都为 0
```

#### 检查 3：Grounding 状态

```bash
# 检查 grounding 字段是否为 "valid" 或 "invalid"
# 不应该有 "disabled" 或 "skipped"
```

## 常见问题

### 问题 1：ia_diagnosis 不为空

**症状**：
```json
{
  "ia_diagnosis": "Oracle: all_valid"
}
```

**原因**：可能使用了 Oracle IA

**解决**：确认 `use_oracle=False`

### 问题 2：ia_tokens > 0

**症状**：
```json
{
  "ia_tokens": 85420
}
```

**原因**：IA 模块被调用了

**解决**：确认 `use_ia=False`

### 问题 3：grounding 为 "skipped"

**症状**：
```json
{
  "grounding": "skipped"
}
```

**原因**：IA 判断为 all_invalid，跳过了 CodeGen 和 Grounding

**解决**：这不应该在 no_ia 实验中出现，因为没有 IA 判断

### 问题 4：codegen_calls < 样本数

**症状**：
```json
{
  "codegen_calls": 95,
  "total_samples": 100
}
```

**原因**：部分样本被 IA 判断为 all_invalid，跳过了 CodeGen

**解决**：在 no_ia 实验中，codegen_calls 应该等于样本数

## 对比实验

### No IA vs Full Framework

| 指标 | No IA | Full Framework | 差异 |
|------|-------|----------------|------|
| **工作流程** | CodeGen + Grounding | IA + CodeGen + Grounding | -IA |
| **IA Tokens** | 0 | 85,420 | -100% |
| **IA Calls** | 0 | 100 | -100% |
| **IA Time** | 0s | 78.5s | -100% |
| **CodeGen Calls** | 100 | 95 | +5 |
| **总 Tokens** | 149,900 | 227,770 | -34% |
| **总时间** | 176s | 245s | -28% |
| **EM** | 63.9% | 60.4% | +3.5% |

### 关键发现

1. **Token 节省**：No IA 节省 34% 的 Token（去除 IA 开销）
2. **时间节省**：No IA 节省 28% 的时间
3. **性能提升**：No IA 的 EM 反而提高 3.5%
4. **CodeGen 调用**：No IA 调用次数更多（因为没有 IA 提前过滤）

### 结论

根据之前的实验结果：
- IA 框架增加了 34% 的 Token 消耗
- IA 框架增加了 28% 的时间开销
- IA 框架反而降低了 3.5% 的性能

**原因**：IA 准确率只有 51.6%，误判导致性能下降

## 运行命令

### 小规模测试（10 样本）

```bash
python code/ablation_study.py --experiment no_ia --sample_size 10
```

### 中等规模（100 样本）

```bash
python code/ablation_study.py --experiment no_ia --sample_size 100
```

### 完整实验（700 样本）

```bash
python code/ablation_study.py --experiment no_ia
```

### 验证配置

```bash
python verify_no_ia_experiment.py
```

### 评估性能

```bash
python code/eval_with_type.py code/results/ablation_no_ia.json
```

## 预期输出

### 控制台输出

```
======================================================================
消融实验: no_ia
======================================================================
配置:
  - 意图分析 (IA): ✗
  - Grounding验证: ✓
  - Few-shot: ✓
  - 样本数: 100
  - 随机种子: 42
======================================================================

Testing no_ia: 100%|████████████████████| 100/100 [02:56<00:00,  1.76s/it]

======================================================================
实验完成: no_ia
======================================================================
总耗时: 176.0s
总样本数: 100
平均耗时: 1.76s/sample

【性能统计】
  CodeGen 模块:
    - 调用次数: 100
    - 总 Tokens: 149,900
    - 平均 Tokens/调用: 1,499
    - 总耗时: 176.0s
    - 平均延迟: 1.76s/调用
  
  总计:
    - 总 API 调用: 100
    - 总 Tokens: 149,900
    - 平均 Tokens/sample: 1,499

【Grounding验证统计】
  Valid: 60 (60.0%)
  Invalid (已修正): 40 (40.0%)
  Skipped: 0 (0.0%)

结果已保存: code/results/ablation_no_ia.json
性能统计已保存: code/results/ablation_no_ia_perf.json
```

### 关键指标

- ✅ **IA Tokens**: 0
- ✅ **IA Calls**: 0
- ✅ **IA Time**: 0s
- ✅ **CodeGen Calls**: 100（等于样本数）
- ✅ **Grounding Skipped**: 0

## 总结

### No IA 实验的特点

1. **完全跳过 IA**：没有任何意图分析
2. **直接生成代码**：LLM 根据指令直接生成
3. **Grounding 验证**：验证生成的代码
4. **无 IA 开销**：节省 Token 和时间

### 验证清单

- [ ] ia_status 全部为 "disabled"
- [ ] ia_diagnosis 全部为空
- [ ] ia_tokens = 0
- [ ] ia_calls = 0
- [ ] ia_time = 0
- [ ] codegen_calls = 样本数
- [ ] grounding 为 "valid" 或 "invalid"（无 "skipped"）
- [ ] grounding_skipped = 0

### 使用场景

No IA 实验用于：
1. 评估 IA 框架的价值（对比 Full Framework）
2. 测试 Grounding 单独的效果
3. 作为 Baseline 的改进版本（Baseline + Grounding）
4. 降低成本的替代方案

**当前代码实现是正确的，no_ia 实验已经完全跳过了意图分析阶段！**
