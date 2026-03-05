@echo off
REM 测试 no_ia 实验配置

echo ======================================================================
echo 测试 no_ia 实验配置
echo ======================================================================
echo.
echo 目的: 验证 no_ia 实验完全跳过意图分析阶段
echo.
echo 预期配置:
echo   - IA 意图分析: ✗ 完全跳过
echo   - CodeGen 生成: ✓ 直接生成（无 IA 诊断）
echo   - Grounding 验证: ✓ 启用
echo.
echo 预期结果:
echo   - ia_status: "disabled"
echo   - ia_diagnosis: ""
echo   - ia_tokens: 0
echo   - ia_calls: 0
echo   - ia_time: 0
echo   - codegen_calls: 等于样本数
echo   - grounding: "valid" 或 "invalid"
echo.
echo ======================================================================
echo.

REM 步骤 1: 运行小规模测试
echo 步骤 1: 运行 no_ia 实验 (10 样本)
echo ----------------------------------------------------------------------
echo.

python code/ablation_study.py --experiment no_ia --sample_size 10

if errorlevel 1 (
    echo.
    echo [错误] 实验失败
    pause
    exit /b 1
)

echo.
echo ======================================================================
echo 步骤 2: 验证配置
echo ======================================================================
echo.

python verify_no_ia_experiment.py

if errorlevel 1 (
    echo.
    echo [错误] 验证失败
    pause
    exit /b 1
)

echo.
echo ======================================================================
echo 测试完成！
echo ======================================================================
echo.
echo no_ia 实验配置正确：
echo   ✓ 完全跳过意图分析
echo   ✓ LLM 直接生成代码
echo   ✓ Grounding 验证已启用
echo   ✓ 没有任何 IA 开销
echo.
echo 工作流程: 用户指令 → CodeGen 生成 → Grounding 验证 → 输出结果
echo.
echo 下一步:
echo   1. 运行中等规模实验 (100 样本):
echo      python code/ablation_study.py --experiment no_ia --sample_size 100
echo.
echo   2. 对比 no_ia vs full_framework:
echo      python code/ablation_study.py --experiment full_framework --sample_size 100
echo      python compare_two_results.py code/results/ablation_no_ia.json code/results/ablation_full_framework.json
echo.
echo   3. 运行完整实验 (700 样本):
echo      python code/ablation_study.py --experiment no_ia
echo.
pause
