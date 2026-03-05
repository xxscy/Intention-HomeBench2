"""
对比有无 Few-shot 对 IA 模块的影响
"""
import json
import os

def load_perf_stats(filepath):
    """加载性能统计文件"""
    if not os.path.exists(filepath):
        return None
    with open(filepath, 'r', encoding='utf-8') as f:
        return json.load(f)

def load_results(filepath):
    """加载结果文件"""
    if not os.path.exists(filepath):
        return None
    results = []
    with open(filepath, 'r', encoding='utf-8') as f:
        for line in f:
            results.append(json.loads(line))
    return results

def calculate_em(results):
    """计算 EM 分数"""
    if not results:
        return 0.0
    correct = sum(1 for r in results if r['generated'] == r['expected'])
    return correct / len(results) * 100

def analyze_ia_status(results):
    """分析 IA 状态分布"""
    if not results:
        return {}
    
    status_count = {
        'all_valid': 0,
        'all_invalid': 0,
        'mixed': 0,
        'disabled': 0
    }
    
    for r in results:
        status = r.get('ia_status', 'disabled')
        if status in status_count:
            status_count[status] += 1
    
    total = len(results)
    return {
        'counts': status_count,
        'percentages': {k: v/total*100 for k, v in status_count.items()}
    }

def compare_fewshot():
    """对比有无 Few-shot 的影响"""
    
    print("=" * 80)
    print("对比实验：有无 Few-shot 对 IA 模块的影响")
    print("=" * 80)
    print()
    
    # 文件路径
    with_fewshot_perf = "code/results/ablation_full_framework_perf.json"
    without_fewshot_perf = "code/results/ablation_full_framework_no_fewshot_perf.json"
    
    with_fewshot_results = "code/results/ablation_full_framework.json"
    without_fewshot_results = "code/results/ablation_full_framework_no_fewshot.json"
    
    # 加载性能统计
    with_perf = load_perf_stats(with_fewshot_perf)
    without_perf = load_perf_stats(without_fewshot_perf)
    
    # 加载结果
    with_results = load_results(with_fewshot_results)
    without_results = load_results(without_fewshot_results)
    
    # 检查文件是否存在
    if not with_perf:
        print(f"❌ 未找到文件: {with_fewshot_perf}")
        print("   请先运行: python code/ablation_study.py --experiment full_framework --sample_size 100")
        return
    
    if not without_perf:
        print(f"❌ 未找到文件: {without_fewshot_perf}")
        print("   请先运行: python code/ablation_study.py --experiment full_framework --sample_size 100 --no_few_shot")
        return
    
    # ========== 性能对比 ==========
    print("【1. 性能统计对比】")
    print("-" * 80)
    print()
    
    # IA 模块性能
    print("IA 模块:")
    print()
    
    with_ia = with_perf['performance']
    without_ia = without_perf['performance']
    
    print(f"  有 Few-shot:")
    print(f"    - 调用次数: {with_ia['ia_calls']}")
    print(f"    - 总 Tokens: {with_ia['ia_tokens']:,}")
    print(f"    - 平均 Tokens/调用: {with_ia['ia_tokens']/with_ia['ia_calls']:.0f}" if with_ia['ia_calls'] > 0 else "    - 平均 Tokens/调用: 0")
    print(f"    - 总耗时: {with_ia['ia_time']:.1f}s")
    print(f"    - 平均延迟: {with_ia['ia_time']/with_ia['ia_calls']:.2f}s/调用" if with_ia['ia_calls'] > 0 else "    - 平均延迟: 0s/调用")
    print()
    
    print(f"  无 Few-shot:")
    print(f"    - 调用次数: {without_ia['ia_calls']}")
    print(f"    - 总 Tokens: {without_ia['ia_tokens']:,}")
    print(f"    - 平均 Tokens/调用: {without_ia['ia_tokens']/without_ia['ia_calls']:.0f}" if without_ia['ia_calls'] > 0 else "    - 平均 Tokens/调用: 0")
    print(f"    - 总耗时: {without_ia['ia_time']:.1f}s")
    print(f"    - 平均延迟: {without_ia['ia_time']/without_ia['ia_calls']:.2f}s/调用" if without_ia['ia_calls'] > 0 else "    - 平均延迟: 0s/调用")
    print()
    
    # 计算差异
    if with_ia['ia_calls'] > 0 and without_ia['ia_calls'] > 0:
        token_diff = (without_ia['ia_tokens'] - with_ia['ia_tokens']) / with_ia['ia_tokens'] * 100
        time_diff = (without_ia['ia_time'] - with_ia['ia_time']) / with_ia['ia_time'] * 100
        avg_token_diff = ((without_ia['ia_tokens']/without_ia['ia_calls']) - (with_ia['ia_tokens']/with_ia['ia_calls'])) / (with_ia['ia_tokens']/with_ia['ia_calls']) * 100
        
        print(f"  差异:")
        print(f"    - Token 变化: {token_diff:+.1f}%")
        print(f"    - 时间变化: {time_diff:+.1f}%")
        print(f"    - 平均 Token/调用 变化: {avg_token_diff:+.1f}%")
        print()
    
    # CodeGen 模块性能
    print("CodeGen 模块:")
    print()
    
    print(f"  有 Few-shot:")
    print(f"    - 调用次数: {with_ia['codegen_calls']}")
    print(f"    - 总 Tokens: {with_ia['codegen_tokens']:,}")
    print(f"    - 平均 Tokens/调用: {with_ia['codegen_tokens']/with_ia['codegen_calls']:.0f}" if with_ia['codegen_calls'] > 0 else "    - 平均 Tokens/调用: 0")
    print()
    
    print(f"  无 Few-shot:")
    print(f"    - 调用次数: {without_ia['codegen_calls']}")
    print(f"    - 总 Tokens: {without_ia['codegen_tokens']:,}")
    print(f"    - 平均 Tokens/调用: {without_ia['codegen_tokens']/without_ia['codegen_calls']:.0f}" if without_ia['codegen_calls'] > 0 else "    - 平均 Tokens/调用: 0")
    print()
    
    # 总体性能
    print("总体:")
    print()
    
    with_total_tokens = with_ia['ia_tokens'] + with_ia['codegen_tokens']
    without_total_tokens = without_ia['ia_tokens'] + without_ia['codegen_tokens']
    
    with_total_time = with_perf['total_time']
    without_total_time = without_perf['total_time']
    
    print(f"  有 Few-shot:")
    print(f"    - 总 Tokens: {with_total_tokens:,}")
    print(f"    - 总耗时: {with_total_time:.1f}s")
    print(f"    - 平均 Tokens/sample: {with_total_tokens/with_perf['total_samples']:.0f}")
    print(f"    - 平均耗时/sample: {with_total_time/with_perf['total_samples']:.2f}s")
    print()
    
    print(f"  无 Few-shot:")
    print(f"    - 总 Tokens: {without_total_tokens:,}")
    print(f"    - 总耗时: {without_total_time:.1f}s")
    print(f"    - 平均 Tokens/sample: {without_total_tokens/without_perf['total_samples']:.0f}")
    print(f"    - 平均耗时/sample: {without_total_time/without_perf['total_samples']:.2f}s")
    print()
    
    total_token_diff = (without_total_tokens - with_total_tokens) / with_total_tokens * 100
    total_time_diff = (without_total_time - with_total_time) / with_total_time * 100
    
    print(f"  差异:")
    print(f"    - 总 Token 变化: {total_token_diff:+.1f}%")
    print(f"    - 总时间变化: {total_time_diff:+.1f}%")
    print()
    
    # ========== EM 分数对比 ==========
    print("=" * 80)
    print("【2. EM 分数对比】")
    print("-" * 80)
    print()
    
    if with_results and without_results:
        with_em = calculate_em(with_results)
        without_em = calculate_em(without_results)
        
        print(f"  有 Few-shot: {with_em:.2f}%")
        print(f"  无 Few-shot: {without_em:.2f}%")
        print(f"  差异: {without_em - with_em:+.2f}%")
        print()
    else:
        print("  ❌ 无法计算 EM 分数（结果文件缺失）")
        print()
    
    # ========== IA 状态分布对比 ==========
    print("=" * 80)
    print("【3. IA 状态分布对比】")
    print("-" * 80)
    print()
    
    if with_results and without_results:
        with_ia_status = analyze_ia_status(with_results)
        without_ia_status = analyze_ia_status(without_results)
        
        print("  有 Few-shot:")
        for status, count in with_ia_status['counts'].items():
            pct = with_ia_status['percentages'][status]
            print(f"    - {status}: {count} ({pct:.1f}%)")
        print()
        
        print("  无 Few-shot:")
        for status, count in without_ia_status['counts'].items():
            pct = without_ia_status['percentages'][status]
            print(f"    - {status}: {count} ({pct:.1f}%)")
        print()
    else:
        print("  ❌ 无法分析 IA 状态（结果文件缺失）")
        print()
    
    # ========== 总结 ==========
    print("=" * 80)
    print("【4. 总结】")
    print("-" * 80)
    print()
    
    # Token 节省
    if with_ia['ia_calls'] > 0 and without_ia['ia_calls'] > 0:
        token_saved = with_ia['ia_tokens'] - without_ia['ia_tokens']
        token_saved_pct = token_saved / with_ia['ia_tokens'] * 100
        
        print(f"Token 节省:")
        print(f"  - IA 模块节省: {token_saved:,} tokens ({token_saved_pct:.1f}%)")
        print(f"  - 总体节省: {with_total_tokens - without_total_tokens:,} tokens ({total_token_diff:+.1f}%)")
        print()
    
    # 时间节省
    time_saved = with_total_time - without_total_time
    time_saved_pct = time_saved / with_total_time * 100
    
    print(f"时间节省:")
    print(f"  - 总体节省: {time_saved:.1f}s ({time_saved_pct:.1f}%)")
    print()
    
    # 性能影响
    if with_results and without_results:
        em_change = without_em - with_em
        
        print(f"性能影响:")
        print(f"  - EM 变化: {em_change:+.2f}%")
        
        if em_change > 0:
            print(f"  - 结论: 去除 Few-shot 后性能提升 ✓")
        elif em_change < -1:
            print(f"  - 结论: 去除 Few-shot 后性能下降 ✗")
        else:
            print(f"  - 结论: 去除 Few-shot 对性能影响不大 ~")
        print()
    
    # 建议
    print("建议:")
    if with_ia['ia_calls'] > 0 and without_ia['ia_calls'] > 0:
        avg_token_with = with_ia['ia_tokens'] / with_ia['ia_calls']
        avg_token_without = without_ia['ia_tokens'] / without_ia['ia_calls']
        
        if avg_token_without < avg_token_with * 0.5:
            print(f"  ✓ Few-shot 显著增加 Token 消耗（{avg_token_with:.0f} → {avg_token_without:.0f} tokens/调用）")
            
            if with_results and without_results and abs(em_change) < 2:
                print(f"  ✓ 但对性能影响不大（EM 变化 {em_change:+.2f}%）")
                print(f"  → 建议：去除 Few-shot 以降低成本")
            elif with_results and without_results and em_change < -2:
                print(f"  ✗ 且性能下降明显（EM 下降 {abs(em_change):.2f}%）")
                print(f"  → 建议：保留 Few-shot 以保证性能")
            else:
                print(f"  → 建议：根据成本和性能权衡决定")
        else:
            print(f"  - Few-shot 对 Token 消耗影响不大")
            print(f"  → 建议：保留 Few-shot 以提供更好的指导")
    
    print()
    print("=" * 80)

if __name__ == "__main__":
    compare_fewshot()
