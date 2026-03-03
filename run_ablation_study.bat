@echo off
REM 消融实验批处理脚本 - Windows版本
REM 在1000个样本上进行消融实验

echo ==========================================
echo 消融实验 - 1000样本
echo ==========================================

REM 激活虚拟环境
call venv\Scripts\activate.bat

REM 实验1: 完整框架 (IA + Grounding)
echo.
echo 实验1: 完整框架 (IA + CodeGen + Grounding)
echo ------------------------------------------
python code\qwen_test_ia.py --sample_size 1000 --seed 42 --output ablation_full_framework.json

REM 实验2: 去除意图分析模块 (只有 CodeGen + Grounding)
echo.
echo 实验2: 去除意图分析 (CodeGen + Grounding)
echo ------------------------------------------
python code\qwen_test_ia.py --sample_size 1000 --seed 42 --no_ia --output ablation_no_ia.json

REM 实验3: 去除Grounding验证模块 (只有 IA + CodeGen)
echo.
echo 实验3: 去除Grounding (IA + CodeGen)
echo ------------------------------------------
python code\qwen_test_ia.py --sample_size 1000 --seed 42 --no_grounding --output ablation_no_grounding.json

REM 实验4: Baseline (只有 CodeGen)
echo.
echo 实验4: Baseline (仅CodeGen)
echo ------------------------------------------
python code\qwen_test_ia.py --sample_size 1000 --seed 42 --no_ia --no_grounding --output ablation_baseline.json

echo.
echo ==========================================
echo 所有实验完成！
echo ==========================================
echo.
echo 评估结果：
echo ------------------------------------------

REM 评估所有结果
echo 评估实验1: 完整框架
python code\eval_ia.py ablation_full_framework.json

echo.
echo 评估实验2: 去除IA
python code\eval_ia.py ablation_no_ia.json

echo.
echo 评估实验3: 去除Grounding
python code\eval_ia.py ablation_no_grounding.json

echo.
echo 评估实验4: Baseline
python code\eval_ia.py ablation_baseline.json

echo.
echo ==========================================
echo 所有评估完成！结果保存在 code\logs\ 目录
echo ==========================================

pause
