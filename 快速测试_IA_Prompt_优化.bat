@echo off
echo ========================================
echo IA Prompt 优化 - 快速测试
echo ========================================
echo.

echo [1/4] 备份旧结果...
if exist code\results\ablation_full_framework.json (
    copy code\results\ablation_full_framework.json code\results\ablation_full_framework_before_prompt_opt.json
    echo 旧结果已备份至: ablation_full_framework_before_prompt_opt.json
) else (
    echo 未找到旧结果文件，跳过备份
)
echo.

echo [2/4] 运行优化后的实验（子集 150 样本）...
python code/ablation_study.py --experiment full_framework --test_data dataset/test_data_multi_types.jsonl
echo.

echo [3/4] 评估结果...
python code/eval_with_type.py code/results/ablation_full_framework.json --test_data dataset/test_data_multi_types.jsonl
echo.

echo [4/4] 分析错误...
python analyze_ia_errors_detailed.py
echo.

echo ========================================
echo 测试完成！
echo ========================================
echo.
echo 查看详细错误: ia_errors_detailed.json
echo 查看优化说明: IA_Prompt_优化说明.md
echo.
pause
