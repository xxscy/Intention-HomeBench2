@echo off
REM 在多指令类型子集上运行实验

echo ======================================================================
echo 多指令类型子集实验
echo ======================================================================
echo.
echo 步骤:
echo   1. 创建子集 (VM: 50, IM: 50, MM: 50)
echo   2. 运行 Full Framework 实验
echo   3. 运行 No IA 实验
echo   4. 对比结果
echo.
echo ======================================================================
echo.

REM 步骤 1: 创建子集
echo 步骤 1: 创建多指令类型子集
echo ----------------------------------------------------------------------
echo.

python create_multi_type_subset.py --samples_per_type 50 --seed 42

if errorlevel 1 (
    echo.
    echo [错误] 创建子集失败
    pause
    exit /b 1
)

echo.
echo ======================================================================
echo 步骤 2: 运行 Full Framework 实验
echo ======================================================================
echo.

python code/ablation_study.py --experiment full_framework --test_data dataset/test_data_multi_types.jsonl

if errorlevel 1 (
    echo.
    echo [错误] Full Framework 实验失败
    pause
    exit /b 1
)

echo.
echo ======================================================================
echo 步骤 3: 运行 No IA 实验
echo ======================================================================
echo.

python code/ablation_study.py --experiment no_ia --test_data dataset/test_data_multi_types.jsonl

if errorlevel 1 (
    echo.
    echo [错误] No IA 实验失败
    pause
    exit /b 1
)

echo.
echo ======================================================================
echo 步骤 4: 对比结果
echo ======================================================================
echo.

python compare_multi_instruction_types.py code/results/ablation_full_framework.json code/results/ablation_no_ia.json

if errorlevel 1 (
    echo.
    echo [错误] 对比分析失败
    pause
    exit /b 1
)

echo.
echo ======================================================================
echo 实验完成！
echo ======================================================================
echo.
echo 生成的文件:
echo   - dataset/test_data_multi_types.jsonl (子集数据)
echo   - code/results/ablation_full_framework.json (Full Framework 结果)
echo   - code/results/ablation_no_ia.json (No IA 结果)
echo   - code/results/ablation_full_framework_perf.json (性能统计)
echo   - code/results/ablation_no_ia_perf.json (性能统计)
echo.
echo 下一步:
echo   1. 查看详细的对比分析结果
echo   2. 评估 EM 分数:
echo      python code/eval_with_type.py code/results/ablation_full_framework.json
echo      python code/eval_with_type.py code/results/ablation_no_ia.json
echo.
pause
