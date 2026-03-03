#!/bin/bash
# 消融实验批量运行脚本 (Linux/Mac)
# 基于 model_test_ia.py 的细粒度Grounding策略

echo "===================================================================="
echo "消融实验批量运行"
echo "===================================================================="
echo ""

# 设置参数
SAMPLE_SIZE=1000
SEED=42

echo "配置:"
echo "  样本数: $SAMPLE_SIZE"
echo "  随机种子: $SEED"
echo "  Few-shot: 启用"
echo ""
echo "===================================================================="
echo ""

# 1. 完整框架 (IA + CodeGen + Grounding)
echo "[1/4] 运行完整框架实验..."
python code/ablation_study.py --experiment full_framework --sample_size $SAMPLE_SIZE --seed $SEED
if [ $? -ne 0 ]; then
    echo "错误: 完整框架实验失败"
    exit 1
fi
echo ""

# 2. 无意图分析 (CodeGen + Grounding)
echo "[2/4] 运行无意图分析实验..."
python code/ablation_study.py --experiment no_ia --sample_size $SAMPLE_SIZE --seed $SEED
if [ $? -ne 0 ]; then
    echo "错误: 无意图分析实验失败"
    exit 1
fi
echo ""

# 3. 无Grounding验证 (IA + CodeGen)
echo "[3/4] 运行无Grounding验证实验..."
python code/ablation_study.py --experiment no_grounding --sample_size $SAMPLE_SIZE --seed $SEED
if [ $? -ne 0 ]; then
    echo "错误: 无Grounding验证实验失败"
    exit 1
fi
echo ""

# 4. 基线 (仅CodeGen)
echo "[4/4] 运行基线实验..."
python code/ablation_study.py --experiment baseline --sample_size $SAMPLE_SIZE --seed $SEED
if [ $? -ne 0 ]; then
    echo "错误: 基线实验失败"
    exit 1
fi
echo ""

echo "===================================================================="
echo "所有实验完成！"
echo "===================================================================="
echo ""
echo "结果文件:"
echo "  - code/results/ablation_full_framework.json"
echo "  - code/results/ablation_no_ia.json"
echo "  - code/results/ablation_no_grounding.json"
echo "  - code/results/ablation_baseline.json"
echo ""
echo "下一步: 运行评估脚本"
echo "  python code/eval_ia.py ablation_full_framework.json"
echo "  python code/eval_ia.py ablation_no_ia.json"
echo "  python code/eval_ia.py ablation_no_grounding.json"
echo "  python code/eval_ia.py ablation_baseline.json"
echo ""
