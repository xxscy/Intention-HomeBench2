@echo off
REM 消融实验批量运行脚本 (Windows)
REM 基于 model_test_ia.py 的细粒度Grounding策略

echo ====================================================================
echo 消融实验批量运行（包含Oracle IA）
echo ====================================================================
echo.

REM 设置参数
set SAMPLE_SIZE=1000
set SEED=42

echo 配置:
echo   样本数: %SAMPLE_SIZE%
echo   随机种子: %SEED%
echo   Few-shot: 启用
echo.
echo ====================================================================
echo.

REM 1. Oracle IA (理论上限)
echo [1/5] 运行Oracle IA实验（理论上限）...
python code/ablation_study.py --experiment oracle_ia --sample_size %SAMPLE_SIZE% --seed %SEED%
if errorlevel 1 (
    echo 错误: Oracle IA实验失败
    pause
    exit /b 1
)
echo.

REM 2. 完整框架 (Model IA + CodeGen + Grounding)
echo [2/5] 运行完整框架实验...
python code/ablation_study.py --experiment full_framework --sample_size %SAMPLE_SIZE% --seed %SEED%
if errorlevel 1 (
    echo 错误: 完整框架实验失败
    pause
    exit /b 1
)
echo.

REM 3. 无意图分析 (CodeGen + Grounding)
echo [3/5] 运行无意图分析实验...
python code/ablation_study.py --experiment no_ia --sample_size %SAMPLE_SIZE% --seed %SEED%
if errorlevel 1 (
    echo 错误: 无意图分析实验失败
    pause
    exit /b 1
)
echo.

REM 4. 无Grounding验证 (Model IA + CodeGen)
echo [4/5] 运行无Grounding验证实验...
python code/ablation_study.py --experiment no_grounding --sample_size %SAMPLE_SIZE% --seed %SEED%
if errorlevel 1 (
    echo 错误: 无Grounding验证实验失败
    pause
    exit /b 1
)
echo.

REM 5. 基线 (仅CodeGen)
echo [5/5] 运行基线实验...
python code/ablation_study.py --experiment baseline --sample_size %SAMPLE_SIZE% --seed %SEED%
if errorlevel 1 (
    echo 错误: 基线实验失败
    pause
    exit /b 1
)
echo.

echo ====================================================================
echo 所有实验完成！
echo ====================================================================
echo.
echo 结果文件:
echo   - code/results/ablation_oracle_ia.json        (理论上限)
echo   - code/results/ablation_full_framework.json   (完整框架)
echo   - code/results/ablation_no_ia.json            (无IA)
echo   - code/results/ablation_no_grounding.json     (无Grounding)
echo   - code/results/ablation_baseline.json         (基线)
echo.
echo 下一步: 运行评估脚本
echo   python code/eval_ia.py ablation_oracle_ia.json
echo   python code/eval_ia.py ablation_full_framework.json
echo   python code/eval_ia.py ablation_no_ia.json
echo   python code/eval_ia.py ablation_no_grounding.json
echo   python code/eval_ia.py ablation_baseline.json
echo.

pause
