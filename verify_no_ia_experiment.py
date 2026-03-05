"""
验证 no_ia 实验配置是否正确
确保没有任何意图分析，只有 LLM 生成 + Grounding 验证
"""
import json
import os

def verify_no_ia_results():
    """验证 no_ia 实验结果"""
    
    print("=" * 80)
    print("验证 no_ia 实验配置")
    print("=" * 80)
    print()
    
    # 检查结果文件
    result_file = "code/results/ablation_no_ia.json"
    perf_file = "code/results/ablation_no_ia_perf.json"
    
    if not os.path.exists(result_file):
        print(f"❌ 结果文件不存在: {result_file}")
        print()
        print("请先运行实验:")
        print("  python code/ablation_study.py --experiment no_ia --sample_size 10")
        return False
    
    # 读取结果
    results = []
    with open(result_file, 'r', encoding='utf-8') as f:
        for line in f:
            results.append(json.loads(line))
    
    print(f"✓ 找到结果文件: {result_file}")
    print(f"  样本数: {len(results)}")
    print()
    
    # 验证 1: 检查 ia_status
    print("【验证 1: IA 状态】")
    print("-" * 80)
    
    ia_status_counts = {}
    for r in results:
        status = r.get("ia_status", "unknown")
        ia_status_counts[status] = ia_status_counts.get(status, 0) + 1
    
    print(f"IA 状态分布:")
    for status, count in ia_status_counts.items():
        print(f"  - {status}: {count}")
    
    if ia_status_counts.get("disabled", 0) == len(results):
        print(f"\n✅ 通过: 所有样本的 ia_status 都是 'disabled'")
    else:
        print(f"\n❌ 失败: 发现非 'disabled' 的 ia_status")
        return False
    print()
    
    # 验证 2: 检查 ia_diagnosis
    print("【验证 2: IA 诊断】")
    print("-" * 80)
    
    has_diagnosis = 0
    for r in results:
        diagnosis = r.get("ia_diagnosis", "")
        if diagnosis and diagnosis.strip():
            has_diagnosis += 1
            print(f"  样本 {r['id']}: '{diagnosis}'")
    
    if has_diagnosis == 0:
        print(f"✅ 通过: 所有样本的 ia_diagnosis 都为空")
    else:
        print(f"❌ 失败: 发现 {has_diagnosis} 个样本有 ia_diagnosis")
        return False
    print()
    
    # 验证 3: 检查 grounding 状态
    print("【验证 3: Grounding 状态】")
    print("-" * 80)
    
    grounding_counts = {}
    for r in results:
        status = r.get("grounding", "unknown")
        grounding_counts[status] = grounding_counts.get(status, 0) + 1
    
    print(f"Grounding 状态分布:")
    for status, count in grounding_counts.items():
        print(f"  - {status}: {count}")
    
    if grounding_counts.get("disabled", 0) == 0:
        print(f"\n✅ 通过: Grounding 已启用（没有 'disabled' 状态）")
    else:
        print(f"\n❌ 失败: 发现 {grounding_counts.get('disabled', 0)} 个样本 Grounding 被禁用")
        return False
    print()
    
    # 验证 4: 检查性能统计
    if os.path.exists(perf_file):
        print("【验证 4: 性能统计】")
        print("-" * 80)
        
        with open(perf_file, 'r', encoding='utf-8') as f:
            perf = json.load(f)
        
        ia_tokens = perf["performance"].get("ia_tokens", 0)
        ia_calls = perf["performance"].get("ia_calls", 0)
        ia_time = perf["performance"].get("ia_time", 0)
        
        print(f"IA 模块性能:")
        print(f"  - Tokens: {ia_tokens}")
        print(f"  - Calls: {ia_calls}")
        print(f"  - Time: {ia_time:.2f}s")
        
        if ia_tokens == 0 and ia_calls == 0 and ia_time == 0:
            print(f"\n✅ 通过: IA 模块没有任何调用")
        else:
            print(f"\n❌ 失败: IA 模块有调用记录")
            return False
        print()
        
        codegen_calls = perf["performance"].get("codegen_calls", 0)
        print(f"CodeGen 模块:")
        print(f"  - Calls: {codegen_calls}")
        
        if codegen_calls == len(results):
            print(f"\n✅ 通过: CodeGen 调用次数 = 样本数")
        else:
            print(f"\n⚠️  警告: CodeGen 调用次数 ({codegen_calls}) ≠ 样本数 ({len(results)})")
        print()
    
    # 验证 5: 检查工作流程
    print("【验证 5: 工作流程】")
    print("-" * 80)
    print()
    print("预期流程:")
    print("  1. ❌ 跳过意图分析（IA）")
    print("  2. ✓ LLM 直接生成代码（CodeGen）")
    print("  3. ✓ Grounding 验证生成的代码")
    print("  4. ✓ 输出最终结果")
    print()
    
    # 随机抽取几个样本检查
    import random
    sample_indices = random.sample(range(len(results)), min(3, len(results)))
    
    print("抽样检查:")
    for idx in sample_indices:
        r = results[idx]
        print(f"\n  样本 {r['id']}:")
        print(f"    - ia_status: {r.get('ia_status', 'N/A')}")
        print(f"    - ia_diagnosis: '{r.get('ia_diagnosis', '')}'")
        print(f"    - grounding: {r.get('grounding', 'N/A')}")
        print(f"    - generated: {r.get('generated', 'N/A')[:50]}...")
        
        # 验证流程
        if (r.get('ia_status') == 'disabled' and 
            not r.get('ia_diagnosis', '').strip() and
            r.get('grounding') in ['valid', 'invalid']):
            print(f"    ✓ 流程正确")
        else:
            print(f"    ✗ 流程异常")
    
    print()
    
    # 总结
    print("=" * 80)
    print("【验证总结】")
    print("=" * 80)
    print()
    print("✅ no_ia 实验配置正确！")
    print()
    print("确认:")
    print("  ✓ 没有意图分析（IA）")
    print("  ✓ 没有 IA 诊断理由")
    print("  ✓ 没有 IA Token 消耗")
    print("  ✓ LLM 直接生成代码")
    print("  ✓ Grounding 验证已启用")
    print()
    print("工作流程: LLM 生成 → Grounding 验证 → 输出结果")
    print()
    
    return True


def show_comparison():
    """显示 no_ia 与 full_framework 的对比"""
    
    print("=" * 80)
    print("【对比: no_ia vs full_framework】")
    print("=" * 80)
    print()
    
    # 读取两个实验的性能统计
    no_ia_perf_file = "code/results/ablation_no_ia_perf.json"
    full_perf_file = "code/results/ablation_full_framework_perf.json"
    
    if not os.path.exists(no_ia_perf_file):
        print("❌ no_ia 性能文件不存在")
        return
    
    if not os.path.exists(full_perf_file):
        print("⚠️  full_framework 性能文件不存在，无法对比")
        return
    
    with open(no_ia_perf_file, 'r', encoding='utf-8') as f:
        no_ia_perf = json.load(f)
    
    with open(full_perf_file, 'r', encoding='utf-8') as f:
        full_perf = json.load(f)
    
    # 对比
    print("工作流程对比:")
    print()
    print("  full_framework:")
    print("    1. IA 意图分析")
    print("    2. CodeGen 生成代码（带 IA 诊断）")
    print("    3. Grounding 验证")
    print()
    print("  no_ia:")
    print("    1. ❌ 跳过 IA")
    print("    2. CodeGen 生成代码（无 IA 诊断）")
    print("    3. Grounding 验证")
    print()
    
    # Token 对比
    full_ia_tokens = full_perf["performance"]["ia_tokens"]
    full_codegen_tokens = full_perf["performance"]["codegen_tokens"]
    full_total = full_ia_tokens + full_codegen_tokens
    
    no_ia_tokens = no_ia_perf["performance"]["codegen_tokens"]
    
    print("Token 消耗对比:")
    print(f"  full_framework:")
    print(f"    - IA: {full_ia_tokens:,}")
    print(f"    - CodeGen: {full_codegen_tokens:,}")
    print(f"    - 总计: {full_total:,}")
    print()
    print(f"  no_ia:")
    print(f"    - IA: 0")
    print(f"    - CodeGen: {no_ia_tokens:,}")
    print(f"    - 总计: {no_ia_tokens:,}")
    print()
    print(f"  节省: {full_total - no_ia_tokens:,} tokens ({(full_total - no_ia_tokens)/full_total*100:.1f}%)")
    print()
    
    # 时间对比
    full_time = full_perf["total_time"]
    no_ia_time = no_ia_perf["total_time"]
    
    print("时间对比:")
    print(f"  full_framework: {full_time:.1f}s")
    print(f"  no_ia: {no_ia_time:.1f}s")
    print(f"  节省: {full_time - no_ia_time:.1f}s ({(full_time - no_ia_time)/full_time*100:.1f}%)")
    print()


if __name__ == "__main__":
    print()
    
    # 验证 no_ia 实验
    success = verify_no_ia_results()
    
    if success:
        print()
        # 显示对比
        show_comparison()
    
    print("=" * 80)
    print()
    
    if not success:
        print("建议:")
        print("  1. 运行 no_ia 实验:")
        print("     python code/ablation_study.py --experiment no_ia --sample_size 10")
        print()
        print("  2. 重新运行验证:")
        print("     python verify_no_ia_experiment.py")
        print()
