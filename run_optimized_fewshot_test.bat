@echo off
REM 测试优化后的 Few-shot 示例

echo ======================================================================
echo 测试优化后的 Few-shot 示例
echo ======================================================================
echo.
echo 优化内容:
echo   - 示例数量: 3 → 6 (每类型 2 个)
echo   - Token 消耗: ~500 → ~515 (仅增加 3%%)
echo   - 平均 Token/示例: 166 → 85 (减少 49%%)
echo   - 格式简化: 去除冗余信息，聚焦设备存在性
echo.
echo ======================================================================
echo.

REM 步骤 1: 分析优化后的示例
echo 步骤 1: 分析优化后的 Few-shot 示例
echo ----------------------------------------------------------------------
python test_optimized_fewshot.py
echo.

REM 步骤 2: 运行小规模测试
echo ======================================================================
echo 步骤 2: 运行小规模测试 (10 样本)
echo ======================================================================
echo.
echo 这将快速验证优化后的 Few-shot 是否正常工作...
echo.

python code/ablation_study.py --experiment full_framework --sample_size 10

if errorlevel 1 (
    echo.
    echo [错误] 实验失败
    pause
    exit /b 1
)

echo.
echo ======================================================================
echo 步骤 3: 查看性能统计
echo ======================================================================
echo.

if exist "code\results\ablation_full_framework_perf.json" (
    type code\results\ablation_full_framework_perf.json
    echo.
) else (
    echo [警告] 性能统计文件未找到
)

echo.
echo ======================================================================
echo 测试完成！
echo ======================================================================
echo.
echo 下一步:
echo   1. 运行中等规模实验 (100 样本):
echo      python code/ablation_study.py --experiment full_framework --sample_size 100
echo.
echo   2. 对比有无 Few-shot:
echo      run_no_fewshot_experiment.bat
echo.
echo   3. 运行完整实验 (700 样本):
echo      python code/ablation_study.py --experiment full_framework
echo.
pause
