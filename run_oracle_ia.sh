#!/bin/bash
# 快速运行Oracle IA实验

echo "===================================================================="
echo "Oracle IA 实验（理论上限）"
echo "===================================================================="
echo ""
echo "这个实验使用数据集的真实标签进行意图分析，"
echo "展示IA框架设计的理论上限性能。"
echo ""
echo "===================================================================="
echo ""

# 设置参数
SAMPLE_SIZE=1000
SEED=42

echo "配置:"
echo "  样本数: $SAMPLE_SIZE"
echo "  随机种子: $SEED"
echo "  模式: Oracle (使用真实标签)"
echo ""

# 运行实验
python code/ablation_study.py --experiment oracle_ia --sample_size $SAMPLE_SIZE --seed $SEED

if [ $? -ne 0 ]; then
    echo ""
    echo "错误: Oracle IA实验失败"
    exit 1
fi

echo ""
echo "===================================================================="
echo "实验完成！"
echo "===================================================================="
echo ""
echo "结果文件: code/results/ablation_oracle_ia.json"
echo ""
echo "下一步: 运行评估"
echo "  python code/eval_ia.py ablation_oracle_ia.json"
echo ""
echo "对比分析:"
echo "  Oracle IA vs No IA    → 证明IA框架设计价值"
echo "  Oracle IA vs Model IA → 量化IA模块改进空间"
echo ""
