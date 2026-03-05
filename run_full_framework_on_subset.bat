@echo off
REM 在多指令类型子集上运行 Full Framework 实验

echo ======================================================================
echo 在多指令类型子集上运行 Full Framework 实验
echo ======================================================================
echo.

REM 备份现有的 Full Framework 结果（1000 样本）
if exist code\results\ablation_full_framework.json (
    echo 备份现有结果...
    copy code\results\ablation_full_framework.json code\results\ablation_full_framework_1000.json
    echo   已备份到: code\results\ablation_full_framework_1000.json
    echo.
)

REM 运行 Full Framework 实验（150 样本子集）
echo 运行 Full Framework 实验（150 样本子集）...
echo ----------------------------------------------------------------------
echo.

python code/ablation_study.py --experiment full_framework --test_data dataset/test_data_multi_types.jsonl

if errorlevel 1 (
    echo.
    echo [错误] 实验失败
    pause
    exit /b 1
)

echo.
echo ======================================================================
echo 实验完成！
echo ======================================================================
echo.

REM 评估结果
echo 评估结果...
echo ----------------------------------------------------------------------
echo.

python code/eval_with_type.py code/results/ablation_full_framework.json dataset/test_data_multi_types.jsonl

echo.
echo ======================================================================
echo 下一步
echo ======================================================================
echo.
echo 对比 Full Framework 和 No IA 的结果:
echo   python compare_multi_instruction_types.py code/results/ablation_full_framework.json code/results/ablation_no_ia.json
echo.
echo 或者查看详细的评估日志:
echo   code\logs\eval_ablation_full_framework_*.log
echo.
pause
