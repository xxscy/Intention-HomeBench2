"""
对比多指令类型在完整框架和无 IA 框架下的性能
重点关注: VM (有效多指令), IM (无效多指令), MM (混合多指令)
"""
import json
import os
import sys

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TEST_DATA_PATH = os.path.join(BASE_DIR, "dataset", "test_data.jsonl")


def load_test_data_types():
    """加载测试数据的类型信息"""
    type_map = {}
    with open(TEST_DATA_PATH, "r", encoding="utf-8") as f:
        for idx, line in enumerate(f):
            data = json.loads(line)
            type_map[idx] = data.get("type", "unknown")
    return type_map


def classify_type(type_str):
    """将详细类型分类为主要类型"""
    if type_str == "normal":
        return "VS"
    elif type_str in ["unexist_device", "unexist_attribute", "unexist_room"]:
        return "IS"
    elif type_str.startswith("multi") and "normal" in type_str:
        return "VM"
    elif type_str.startswith("multi") and ("unexist" in type_str or "invalid" in type_str):
        return "IM"
    elif type_str.startswith("multi") and "mix" in type_str:
        return "MM"
    else:
        return "unknown"


def load_results(filepath):
    """加载结果文件"""
    results = []
    with open(filepath, 'r', encoding='utf-8') as f:
        for line in f:
            results.append(json.loads(line))
    return results


def calculate_em(generated, expected):
    """计算 EM"""
    import re
    
    def normalize(code_str):
        code_str = code_str.replace(" ", "").replace("\n", "").replace("'", "").replace('"', "")
        match = re.findall(r'\{([^}]*)\}', code_str)
        if match:
            code_str = match[0]
        calls = [c.strip() for c in code_str.split(",") if c.strip()]
        return set(calls)
    
    return 1 if normalize(generated) == normalize(expected) else 0


def analyze_by_type(results, type_map, type_filter=None):
    """按类型分析结果"""
    stats = {}
    
    for idx, result in enumerate(results):
        detail_type = type_map.get(idx, "unknown")
        main_type = classify_type(detail_type)
        
        # 如果指定了类型过滤，只统计指定类型
        if type_filter and main_type not in type_filter:
            continue
        
        if main_type not in stats:
            stats[main_type] = {
                "count": 0,
                "em_count": 0,
                "samples": []
            }
        
        em = calculate_em(result.get("generated", ""), result.get("expected", ""))
        
        stats[main_type]["count"] += 1
        stats[main_type]["em_count"] += em
        
        # 保存样本详情（用于后续分析）
        stats[main_type]["samples"].append({
            "id": result.get("id", idx),
            "detail_type": detail_type,
            "generated": result.get("generated", ""),
            "expected": result.get("expected", ""),
            "em": em,
            "ia_status": result.get("ia_status", "N/A"),
            "ia_diagnosis": result.get("ia_diagnosis", ""),
            "grounding": result.get("grounding", "N/A")
        })
    
    # 计算 EM 百分比
    for main_type in stats:
        if stats[main_type]["count"] > 0:
            stats[main_type]["em"] = stats[main_type]["em_count"] / stats[main_type]["count"]
    
    return stats


def compare_experiments(full_framework_file, no_ia_file, focus_types=["VM", "IM", "MM"]):
    """对比两个实验的结果"""
    
    print("=" * 80)
    print("多指令类型性能对比分析")
    print("=" * 80)
    print()
    print(f"对比实验:")
    print(f"  1. Full Framework: {full_framework_file}")
    print(f"  2. No IA: {no_ia_file}")
    print()
    print(f"关注类型: {', '.join(focus_types)}")
    print()
    
    # 加载数据
    print("加载数据...")
    type_map = load_test_data_types()
    full_results = load_results(full_framework_file)
    no_ia_results = load_results(no_ia_file)
    
    print(f"  Full Framework: {len(full_results)} 样本")
    print(f"  No IA: {len(no_ia_results)} 样本")
    print()
    
    # 分析结果
    print("分析结果...")
    full_stats = analyze_by_type(full_results, type_map, focus_types)
    no_ia_stats = analyze_by_type(no_ia_results, type_map, focus_types)
    print()
    
    # ========== 总体对比 ==========
    print("=" * 80)
    print("【总体对比】")
    print("=" * 80)
    print()
    
    type_names = {
        "VM": "VM (有效多指令)",
        "IM": "IM (无效多指令)",
        "MM": "MM (混合多指令)"
    }
    
    print(f"{'类型':<25} {'样本数':<10} {'Full Framework':<20} {'No IA':<20} {'差异':<15}")
    print("-" * 90)
    
    for type_key in focus_types:
        if type_key in full_stats or type_key in no_ia_stats:
            full_count = full_stats.get(type_key, {}).get("count", 0)
            no_ia_count = no_ia_stats.get(type_key, {}).get("count", 0)
            
            full_em = full_stats.get(type_key, {}).get("em", 0) * 100
            no_ia_em = no_ia_stats.get(type_key, {}).get("em", 0) * 100
            
            diff = no_ia_em - full_em
            diff_str = f"{diff:+.2f}%"
            
            print(f"{type_names[type_key]:<25} {full_count:<10} {full_em:>6.2f}% ({full_stats.get(type_key, {}).get('em_count', 0)}/{full_count}){' '*5} {no_ia_em:>6.2f}% ({no_ia_stats.get(type_key, {}).get('em_count', 0)}/{no_ia_count}){' '*5} {diff_str:<15}")
    
    print()
    
    # ========== 详细分析 ==========
    print("=" * 80)
    print("【详细分析】")
    print("=" * 80)
    print()
    
    for type_key in focus_types:
        if type_key not in full_stats and type_key not in no_ia_stats:
            continue
        
        print(f"{'='*80}")
        print(f"{type_names[type_key]}")
        print(f"{'='*80}")
        print()
        
        full_count = full_stats.get(type_key, {}).get("count", 0)
        no_ia_count = no_ia_stats.get(type_key, {}).get("count", 0)
        
        full_em = full_stats.get(type_key, {}).get("em", 0) * 100
        no_ia_em = no_ia_stats.get(type_key, {}).get("em", 0) * 100
        
        print(f"样本数: {full_count}")
        print()
        print(f"Full Framework:")
        print(f"  EM: {full_em:.2f}% ({full_stats.get(type_key, {}).get('em_count', 0)}/{full_count})")
        print()
        print(f"No IA:")
        print(f"  EM: {no_ia_em:.2f}% ({no_ia_stats.get(type_key, {}).get('em_count', 0)}/{no_ia_count})")
        print()
        print(f"差异: {no_ia_em - full_em:+.2f}%")
        
        if no_ia_em > full_em:
            print(f"  → No IA 性能更好 ✓")
        elif no_ia_em < full_em:
            print(f"  → Full Framework 性能更好 ✓")
        else:
            print(f"  → 性能相同")
        
        print()
        
        # 子类型分布
        if type_key in full_stats:
            detail_types = {}
            for sample in full_stats[type_key]["samples"]:
                dt = sample["detail_type"]
                if dt not in detail_types:
                    detail_types[dt] = {"count": 0, "em_count": 0}
                detail_types[dt]["count"] += 1
                detail_types[dt]["em_count"] += sample["em"]
            
            print(f"子类型分布 (Full Framework):")
            for dt in sorted(detail_types.keys()):
                count = detail_types[dt]["count"]
                em_count = detail_types[dt]["em_count"]
                em_pct = em_count / count * 100 if count > 0 else 0
                print(f"  - {dt}: {count} 样本, EM {em_pct:.2f}% ({em_count}/{count})")
            print()
    
    # ========== 错误案例分析 ==========
    print("=" * 80)
    print("【错误案例分析】")
    print("=" * 80)
    print()
    
    for type_key in focus_types:
        if type_key not in full_stats:
            continue
        
        print(f"{type_names[type_key]} - 错误案例:")
        print("-" * 80)
        
        # Full Framework 错误但 No IA 正确的案例
        full_errors = [s for s in full_stats[type_key]["samples"] if s["em"] == 0]
        no_ia_correct = []
        
        if type_key in no_ia_stats:
            for full_sample in full_errors:
                # 找到对应的 no_ia 样本
                no_ia_sample = next((s for s in no_ia_stats[type_key]["samples"] if s["id"] == full_sample["id"]), None)
                if no_ia_sample and no_ia_sample["em"] == 1:
                    no_ia_correct.append({
                        "full": full_sample,
                        "no_ia": no_ia_sample
                    })
        
        if no_ia_correct:
            print(f"\nFull Framework 错误但 No IA 正确的案例: {len(no_ia_correct)} 个")
            for i, case in enumerate(no_ia_correct[:3], 1):  # 只显示前3个
                print(f"\n  案例 {i}:")
                print(f"    ID: {case['full']['id']}")
                print(f"    类型: {case['full']['detail_type']}")
                print(f"    Expected: {case['full']['expected']}")
                print(f"    Full Framework: {case['full']['generated']}")
                print(f"    No IA: {case['no_ia']['generated']}")
                print(f"    IA Status: {case['full']['ia_status']}")
                print(f"    IA Diagnosis: {case['full']['ia_diagnosis'][:100]}..." if len(case['full']['ia_diagnosis']) > 100 else f"    IA Diagnosis: {case['full']['ia_diagnosis']}")
        else:
            print(f"\n  没有 Full Framework 错误但 No IA 正确的案例")
        
        # No IA 错误但 Full Framework 正确的案例
        if type_key in no_ia_stats:
            no_ia_errors = [s for s in no_ia_stats[type_key]["samples"] if s["em"] == 0]
            full_correct = []
            
            for no_ia_sample in no_ia_errors:
                full_sample = next((s for s in full_stats[type_key]["samples"] if s["id"] == no_ia_sample["id"]), None)
                if full_sample and full_sample["em"] == 1:
                    full_correct.append({
                        "full": full_sample,
                        "no_ia": no_ia_sample
                    })
            
            if full_correct:
                print(f"\nNo IA 错误但 Full Framework 正确的案例: {len(full_correct)} 个")
                for i, case in enumerate(full_correct[:3], 1):
                    print(f"\n  案例 {i}:")
                    print(f"    ID: {case['full']['id']}")
                    print(f"    类型: {case['full']['detail_type']}")
                    print(f"    Expected: {case['full']['expected']}")
                    print(f"    Full Framework: {case['full']['generated']}")
                    print(f"    No IA: {case['no_ia']['generated']}")
                    print(f"    IA Status: {case['full']['ia_status']}")
                    print(f"    IA Diagnosis: {case['full']['ia_diagnosis'][:100]}..." if len(case['full']['ia_diagnosis']) > 100 else f"    IA Diagnosis: {case['full']['ia_diagnosis']}")
            else:
                print(f"\n  没有 No IA 错误但 Full Framework 正确的案例")
        
        print()
    
    # ========== 总结 ==========
    print("=" * 80)
    print("【总结】")
    print("=" * 80)
    print()
    
    for type_key in focus_types:
        if type_key not in full_stats and type_key not in no_ia_stats:
            continue
        
        full_em = full_stats.get(type_key, {}).get("em", 0) * 100
        no_ia_em = no_ia_stats.get(type_key, {}).get("em", 0) * 100
        diff = no_ia_em - full_em
        
        print(f"{type_names[type_key]}:")
        print(f"  Full Framework: {full_em:.2f}%")
        print(f"  No IA: {no_ia_em:.2f}%")
        print(f"  差异: {diff:+.2f}%")
        
        if abs(diff) < 1:
            print(f"  结论: IA 框架对 {type_names[type_key]} 影响不大")
        elif diff > 0:
            print(f"  结论: 去除 IA 框架后 {type_names[type_key]} 性能提升 {diff:.2f}%")
        else:
            print(f"  结论: IA 框架提升了 {type_names[type_key]} 性能 {abs(diff):.2f}%")
        print()
    
    print("=" * 80)


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("用法: python compare_multi_instruction_types.py <full_framework_file> <no_ia_file> [types]")
        print()
        print("示例:")
        print("  python compare_multi_instruction_types.py code/results/ablation_full_framework.json code/results/ablation_no_ia.json")
        print("  python compare_multi_instruction_types.py code/results/ablation_full_framework.json code/results/ablation_no_ia.json VM,IM,MM")
        print()
        print("可选类型: VM (有效多指令), IM (无效多指令), MM (混合多指令)")
        sys.exit(1)
    
    full_framework_file = sys.argv[1]
    no_ia_file = sys.argv[2]
    
    # 解析类型参数
    if len(sys.argv) >= 4:
        focus_types = sys.argv[3].split(",")
    else:
        focus_types = ["VM", "IM", "MM"]
    
    # 检查文件是否存在
    if not os.path.exists(full_framework_file):
        print(f"错误: 文件不存在 - {full_framework_file}")
        sys.exit(1)
    
    if not os.path.exists(no_ia_file):
        print(f"错误: 文件不存在 - {no_ia_file}")
        sys.exit(1)
    
    compare_experiments(full_framework_file, no_ia_file, focus_types)
