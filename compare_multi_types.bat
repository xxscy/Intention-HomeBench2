@echo off
REM 对比多指令类型在完整框架和无 IA 框架下的性能

echo ======================================================================
echo 多指令类型性能对比分析
echo ======================================================================
echo.
echo 对比实验:
echo   1. Full Framework (完整框架: IA + CodeGen + Grounding)
echo   2. No IA (无 IA: CodeGen + Grounding)
echo.
echo 关注类型:
echo   - VM (有效多指令): 所有操作都有效
echo   - IM (无效多指令): 所有操作都无效
echo   - MM (混合多指令): 部分有效，部分无效
echo.
echo ======================================================================
echo.

REM 检查文件是否存在
if not exist "code\results\ablation_full_framework.json" (
    echo [错误] 未找到 Full Framework 结果文件
    echo        请先运行: python code/ablation_study.py --experiment full_framework
    pause
    exit /b 1
)

if not exist "code\results\ablation_no_ia.json" (
    echo [错误] 未找到 No IA 结果文件
    echo        请先运行: python code/ablation_study.py --experiment no_ia
    pause
    exit /b 1
)

echo 开始对比分析...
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
echo 对比完成！
echo ======================================================================
echo.
echo 下一步:
echo   1. 查看详细的错误案例
echo   2. 分析 IA 诊断理由的影响
echo   3. 针对性优化 IA 模块
echo.
pause
