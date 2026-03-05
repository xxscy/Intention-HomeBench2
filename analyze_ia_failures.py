"""
分析 IA 分类失败案例
从 ablation_full_framework.json 中提取分类错误的案例
"""

import json

def analyze_failures(result_file):
    """分析分类失败案例"""
    
    results = []
    with open(result_file, 'r', encoding='utf-8') as f:
        for line in f:
            if line.strip():
                results.append(json.loads(line))
    
    failures = {
        "false_positive": [],  # IA 判断为 valid，但实际是 invalid
        "false_negative": [],  # IA 判断为 invalid，但实际是 valid
        "mixed_errors": []     # mixed 判断错误
    }
    
    for item in results:
        pred = item.get("prediction", "")
        gt = item.get("ground_truth", "")
        ia_status = item.get("ia_status", "")
        user_input = item.get("input", "")
        
        # 判断是否包含 error_input
        pred_has_error = "error_input" in pred
        gt_has_error = "error_input" in gt
        
        # False Positive: IA 认为 valid，但实际应该有 error
        if ia_status == "all_valid" and gt_has_error:
            failures["false_positive"].append({
                "input": user_input,
                "ia_status": ia_status,
                "prediction": pred,
                "ground_truth": gt,
                "type": item.get("type", "unknown")
            })
        
        # False Negative: IA 认为 invalid，但实际不应该有 error
        elif ia_status == "all_invalid" and not gt_has_error:
            failures["false_negative"].append({
                "input": user_input,
                "ia_status": ia_status,
                "prediction": pred,
                "ground_truth": gt,
                "type": item.get("type", "unknown")
            })
        
        # Mixed 错误：IA 判断为 mixed，但结果不匹配
        elif ia_status == "mixed" and pred != gt:
            failures["mixed_errors"].append({
                "input": user_input,
                "ia_status": ia_status,
                "prediction": pred,
                "ground_truth": gt,
                "type": item.get("type", "unknown")
            })
    
    # 输出分析结果
    print("=" * 80)
    print("IA 分类失败案例分析")
    print("=" * 80)
    
    print(f"\n【False Positive】IA 判断为 valid，但实际是 invalid")
    print(f"数量: {len(failures['false_positive'])}")
    for i, case in enumerate(failures['false_positive'][:10], 1):
        print(f"\n案例 {i}:")
        print(f"  类型: {case['type']}")
        print(f"  用户指令: {case['input']}")
        print(f"  IA 判断: {case['ia_status']}")
        print(f"  预测输出: {case['prediction'][:100]}")
        print(f"  标准答案: {case['ground_truth'][:100]}")
    
    print(f"\n{'=' * 80}")
    print(f"\n【False Negative】IA 判断为 invalid，但实际是 valid")
    print(f"数量: {len(failures['false_negative'])}")
    for i, case in enumerate(failures['false_negative'][:10], 1):
        print(f"\n案例 {i}:")
        print(f"  类型: {case['type']}")
        print(f"  用户指令: {case['input']}")
        print(f"  IA 判断: {case['ia_status']}")
        print(f"  预测输出: {case['prediction'][:100]}")
        print(f"  标准答案: {case['ground_truth'][:100]}")
    
    print(f"\n{'=' * 80}")
    print(f"\n【Mixed 错误】IA 判断为 mixed，但结果不匹配")
    print(f"数量: {len(failures['mixed_errors'])}")
    for i, case in enumerate(failures['mixed_errors'][:10], 1):
        print(f"\n案例 {i}:")
        print(f"  类型: {case['type']}")
        print(f"  用户指令: {case['input']}")
        print(f"  IA 判断: {case['ia_status']}")
        print(f"  预测输出: {case['prediction'][:100]}")
        print(f"  标准答案: {case['ground_truth'][:100]}")
    
    print(f"\n{'=' * 80}")
    print("\n统计汇总:")
    print(f"  False Positive (误判为 valid): {len(failures['false_positive'])}")
    print(f"  False Negative (误判为 invalid): {len(failures['false_negative'])}")
    print(f"  Mixed 错误: {len(failures['mixed_errors'])}")
    print(f"  总计: {len(failures['false_positive']) + len(failures['false_negative']) + len(failures['mixed_errors'])}")
    print("=" * 80)
    
    # 保存详细结果
    with open("ia_failure_analysis.json", 'w', encoding='utf-8') as f:
        json.dump(failures, f, ensure_ascii=False, indent=2)
    
    print("\n详细结果已保存至: ia_failure_analysis.json")

if __name__ == "__main__":
    analyze_failures("code/results/ablation_full_framework.json")
