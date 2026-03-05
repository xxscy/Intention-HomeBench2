# 快速命令参考 - IA Invalid 修改后

## 验证修改

```bash
# 测试基本功能
python test_invalid_output_count.py

# 测试边缘情况
python test_edge_cases_invalid.py
```

## 在子集上测试（150 样本：VM 50 + IM 50 + MM 50）

```bash
# Full Framework
python code/ablation_study.py --experiment full_framework --test_data dataset/test_data_multi_types.jsonl

# 评估
python code/eval_with_type.py code/results/ablation_full_framework.json --test_data dataset/test_data_multi_types.jsonl
```

## 在完整测试集上运行（1000 样本）

```bash
# Full Framework
python code/ablation_study.py --experiment full_framework

# No IA
python code/ablation_study.py --experiment no_ia

# 评估
python code/eval_with_type.py code/results/ablation_full_framework.json
python code/eval_with_type.py code/results/ablation_no_ia.json
```

## 对比分析

```bash
# 对比多指令类型性能
python compare_multi_instruction_types.py code/results/ablation_full_framework.json code/results/ablation_no_ia.json
```

## 重点观察指标

**IM (Invalid Multi) 类型的 EM 指标** - 预期显著提升 ✓

## 文档

- `IA_Invalid_处理优化说明.md` - 详细说明
- `修改总结_IA_Invalid_多操作处理.md` - 修改总结
- `运行修改后的实验_快速指南.md` - 完整指南
