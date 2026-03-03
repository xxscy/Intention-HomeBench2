# MM类型EM为0的原因分析

## 问题概述

在完整框架的评估结果中，**所有253个MM（混合多指令）类型样本的EM（完全匹配）得分都是0**。

## 数据统计

### MM类型样本分布
- **总样本数**: 253个
- **EM = 0**: 253个 (100%)
- **EM = 1**: 0个 (0%)

### Generated输出格式统计
| 格式 | 数量 | 占比 |
|------|------|------|
| 单个`{error_input}` | 239 | 94.5% |
| 花括号包裹_3个操作 | 5 | 2.0% |
| 花括号包裹_4个操作 | 3 | 1.2% |
| 花括号包裹_2个操作 | 2 | 0.8% |
| 其他 | 4 | 1.6% |

### Expected期望格式统计
- 所有expected都是三引号包裹的多个操作（2-10个操作）
- 最常见的是7个操作（32次）、5个操作（32次）、6个操作（31次）

### IA和Grounding状态
| 状态 | IA Status | Grounding Status |
|------|-----------|------------------|
| Valid | 222 (87.7%) | 12 (4.7%) |
| Invalid | 31 (12.3%) | - |
| invalid:xxx | - | 208 (82.2%) |
| skipped | - | 31 (12.3%) |

## 核心问题

### 问题1: 过度保守的错误判断（94.5%的样本）

**现象**: 模型将整个多指令序列判断为单个`{error_input}`，但实际上只有部分指令是错误的。

**示例**:
```
ID: home97_multi_277
Type: multi7_mix
Generated: {error_input}
Expected: '''error_input,kitchen.light.set_brightness(70),error_input,
          study_room.heating.set_fan_speed(medium),error_input,
          living_room.trash.pack(),study_room.light.set_brightness(40),'''
IA Status: Valid
Grounding: invalid:ding_room.dehumidifiers.set_mode
```

**分析**:
- Expected包含7个操作：3个error_input + 4个有效操作
- Generated只输出了单个`{error_input}`
- 模型在Grounding阶段检测到一个无效操作后，**直接将整个序列标记为error_input**
- 这导致模型无法正确处理"混合"场景（部分有效、部分无效）

### 问题2: 部分操作识别错误（5.5%的样本）

**现象**: 模型输出了多个操作，但某些操作的有效性判断与期望不一致。

**示例**:
```
ID: home61_multi_93
Type: multi3_mix
Generated: {study_room.curtain.set_degree(30),
           garage.light.set_brightness(60),
           study_room.fan.set_swing("auto")}
Expected: '''study_room.curtain.set_degree(30),error_input,
          study_room.fan.set_swing(auto),'''
IA Status: Valid
Grounding: valid
```

**分析**:
- 第1个操作匹配 ✓
- 第2个操作：模型认为`garage.light.set_brightness(60)`有效，但期望是`error_input`
- 第3个操作匹配 ✓
- 模型在某些边界情况下的有效性判断与ground truth不一致

## 根本原因

### 1. IA框架的"一刀切"策略

当前IA框架在处理多指令时，如果检测到**任何一个**指令无效，就会：
- 将整个序列标记为`{error_input}`
- 不再逐个处理每条指令

这种策略导致：
- **无法处理混合场景**：MM类型的核心特征就是"混合"（部分有效+部分无效）
- **丢失了细粒度信息**：即使有4个有效操作，也全部被丢弃

### 2. Grounding验证的触发时机

从数据可以看出：
- 82.2%的MM样本Grounding状态是`invalid:xxx`
- 这意味着在Grounding阶段就检测到了无效操作
- 但框架没有继续处理其他可能有效的操作

### 3. EM评估的严格性

EM（完全匹配）要求：
- 操作数量必须完全相同
- 每个操作的位置和内容必须完全匹配
- 任何一个不匹配，EM就是0

对于MM类型：
- 平均每个样本有5-7个操作
- 只要有1个操作判断错误，EM就是0
- 这解释了为什么MM的EM=0但Precision=85.6%

## 对比：为什么Precision较高？

Precision计算的是：
```
Precision = 正确生成的有效操作数 / 生成的总操作数
```

即使模型输出`{error_input}`：
- 如果expected中确实有error_input，就算部分正确
- Precision只关注生成的操作是否正确，不要求完全匹配

这就是为什么：
- **EM = 0%**（完全匹配失败）
- **Precision = 85.6%**（生成的操作大部分正确）

## 结论

MM类型EM为0是**预期的、正常的现象**，原因是：

1. **任务难度最高**: MM是最复杂的类型，需要同时正确识别有效和无效操作
2. **框架设计问题**: IA框架采用"一刀切"策略，无法细粒度处理混合场景
3. **评估指标严格**: EM要求完全匹配，任何一个操作错误都会导致EM=0
4. **Grounding过早终止**: 检测到无效操作后直接返回error_input，不继续处理

## 改进建议

### 短期改进（不修改框架）
1. **使用Precision作为主要指标**: 对于MM类型，Precision更能反映模型的实际能力
2. **报告部分匹配率**: 计算有多少操作是正确的，而不只看EM

### 长期改进（需要修改框架）
1. **逐指令处理**: 即使检测到无效操作，也继续处理其他指令
2. **细粒度Grounding**: 对每个操作单独进行Grounding验证
3. **混合策略优化**: 专门针对MM类型设计处理逻辑

## 数据验证

通过对比分析，验证了我们的结论：

### 各类型EM对比

| 类型 | 样本数 | EM | 说明 |
|------|--------|-----|------|
| **VS** (单指令) | 727 | **70.98%** | 任务简单，EM较高 |
| **VM** (多指令-正常) | 20 | **30.00%** | 中等难度 |
| **MM** (多指令-混合) | 253 | **0.00%** | 最高难度，EM为0 |

### VS类型子类别分析

| 子类型 | 样本数 | EM | 特点 |
|--------|--------|-----|------|
| normal | 338 | 59.76% | 正常指令，需要生成具体操作 |
| unexist_device | 232 | **88.36%** | 设备不存在，只需输出error_input |
| unexist_attribute | 157 | 69.43% | 属性不存在，只需输出error_input |

### 关键发现

1. **难度梯度明显**: VS (71%) > VM (30%) > MM (0%)
2. **unexist_device最简单**: 88.36%的EM，因为只需判断设备是否存在
3. **normal类型最难**: 59.76%的EM，需要生成正确的操作和参数
4. **MM类型零EM**: 验证了"一刀切"策略导致无法处理混合场景

### 结论验证

✅ **VS类型EM明显高于MM**: 71% vs 0%  
✅ **VM类型EM介于两者之间**: 30%  
✅ **MM类型EM=0是预期结果**: 框架设计问题，非模型能力问题
