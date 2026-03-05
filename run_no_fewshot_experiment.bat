@echo off
REM 对比实验：有无 Few-shot 的影响
REM 
REM 实验设置：
REM 1. Full Framework (有 Few-shot) - 已有结果
REM 2. Full Framework (无 Few-shot) - 新实验

echo ======================================================================
echo 消融实验：去除意图分析阶段的 Few-shot
echo ======================================================================
echo.
echo 实验目的：
echo   对比有无 Few-shot 对 IA 模块性能的影响
echo.
echo 实验配置：
echo   - 实验 1: Full Framework (有 Few-shot) - 使用已有结果
echo   - 实验 2: Full Framework (无 Few-shot) - 新运行
echo.
echo 对比指标：
echo   - IA Token 消耗
echo   - IA 准确率
echo   - 总体 EM 分数
echo   - 推理时间
echo.
echo ======================================================================
echo.

REM 检查是否已有 Full Framework 结果
if exist "code\results\ablation_full_framework.json" (
    echo [信息] 检测到已有 Full Framework 结果
    echo        文件: code\results\ablation_full_framework.json
    echo.
) else (
    echo [警告] 未找到 Full Framework 结果，将先运行有 Few-shot 的实验
    echo.
    echo ======================================================================
    echo 步骤 1: 运行 Full Framework (有 Few-shot)
    echo ======================================================================
    echo.
    python code/ablation_study.py --experiment full_framework --sample_size 100
    echo.
    if errorlevel 1 (
        echo [错误] Full Framework 实验失败
        pause
        exit /b 1
    )
)

echo ======================================================================
echo 步骤 2: 运行 Full Framework (无 Few-shot)
echo ======================================================================
echo.
echo 开始时间: %date% %time%
echo.

python code/ablation_study.py --experiment full_framework --sample_size 100 --no_few_shot

if errorlevel 1 (
    echo.
    echo [错误] 无 Few-shot 实验失败
    pause
    exit /b 1
)

echo.
echo 结束时间: %date% %time%
echo.

REM 重命名结果文件以区分
echo ======================================================================
echo 步骤 3: 重命名结果文件
echo ======================================================================
echo.

if exist "code\results\ablation_full_framework.json" (
    copy "code\results\ablation_full_framework.json" "code\results\ablation_full_framework_no_fewshot.json"
    echo [完成] 结果文件已复制: ablation_full_framework_no_fewshot.json
)

if exist "code\results\ablation_full_framework_perf.json" (
    copy "code\results\ablation_full_framework_perf.json" "code\results\ablation_full_framework_no_fewshot_perf.json"
    echo [完成] 性能文件已复制: ablation_full_framework_no_fewshot_perf.json
)

echo.
echo ======================================================================
echo 步骤 4: 评估结果
echo ======================================================================
echo.

echo 评估无 Few-shot 结果...
python code/eval_with_type.py code/results/ablation_full_framework_no_fewshot.json

echo.
echo ======================================================================
echo 实验完成！
echo ======================================================================
echo.
echo 生成的文件：
echo   - code\results\ablation_full_framework_no_fewshot.json
echo   - code\results\ablation_full_framework_no_fewshot_perf.json
echo.
echo 下一步：
echo   1. 对比性能统计：
echo      type code\results\ablation_full_framework_perf.json
echo      type code\results\ablation_full_framework_no_fewshot_perf.json
echo.
echo   2. 对比 EM 分数：
echo      python code/eval_with_type.py code/results/ablation_full_framework.json
echo      python code/eval_with_type.py code/results/ablation_full_framework_no_fewshot.json
echo.
echo   3. 分析 IA 准确性：
echo      python analyze_ia_accuracy.py --oracle code/results/ablation_oracle_ia.json --model code/results/ablation_full_framework_no_fewshot.json
echo.
pause
