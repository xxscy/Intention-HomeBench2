"""
详细分析 IA 分类错误案例
"""

import json
import re

def count_error_inputs(text):
    """统计 error_input 的数量"""
    return text.count("error_input")

def analyze_detailed_errors(result_file):
    """详细分析错误案例"""
    
    results = []
    with open(result_file, 'r', encoding='utf-8') as f:
        for line in f:
            if line.strip():
                results.append(json.loads(line))
    
    # 加载测试数据获取用户指令
    test_data = {}
    with open("dataset/test_data.jsonl", 'r', encoding='utf-8') as f:
        for line in f:
            if line.strip():
                item = json.loads(line)
                test_data[item.get("id", "")] = item
    
    errors = {
        "false_positive": [],  # 应该判 invalid，但判成 valid
        "false_negative": [],  # 应该判 valid，但判成 invalid
        "wrong_count": [],     # 判断对了类型，但 error_input 数量不对
        "mixed_errors": []     # mixed 判断错误
    }
    
    for item in results:
        item_id = item.get("id", "")
        generated = item.get("generated", "")
        expected = item.get("expected", "")
        ia_status = item.get("ia_status", "")
        item_type = item.get("type", "")
        ia_diagnosis = item.get("ia_diagnosis", "")
        
        # 获取用户指令
        user_input = test_data.get(item_id, {}).get("input", "N/A")
        
        gen_errors = count_error_inputs(generated)
        exp_errors = count_error_inputs(expected)
        
        # 分析错误类型
        if exp_errors == 0 and ia_status == "all_invalid":
            # False Negative: 实际全部有效，但 IA 判断为全部无效
            errors["false_negative"].append({
                "id": item_id,
                "type": item_type,
                "input": user_input,
                "ia_status": ia_status,
                "ia_diagnosis": ia_diagnosis,
                "generated": generated[:150],
                "expected": expected[:150]
            })
        
        elif exp_errors > 0 and ia_status == "all_valid":
            # False Positive: 实际有无效操作，但 IA 判断为全部有效
            errors["false_positive"].append({
                "id": item_id,
                "type": item_type,
                "input": user_input,
                "ia_status": ia_status,
                "ia_diagnosis": ia_diagnosis,
                "generated": generated[:150],
                "expected": expected[:150],
                "expected_errors": exp_errors
            })
        
        elif gen_errors != exp_errors and ia_status in ["all_invalid", "mixed"]:
            # 判断对了有问题，但数量不对
            errors["wrong_count"].append({
                "id": item_id,
                "type": item_type,
                "input": user_input,
                "ia_status": ia_status,
                "ia_diagnosis": ia_diagnosis,
                "gen_errors": gen_errors,
                "exp_errors": exp_errors,
                "generated": generated[:150],
                "expected": expected[:150]
            })
        
        elif ia_status == "mixed" and generated != expected:
            # Mixed 判断但结果不匹配
            errors["mixed_errors"].append({
                "id": item_id,
                "type": item_type,
                "input": user_input,
                "ia_status": ia_status,
                "ia_diagnosis": ia_diagnosis,
                "gen_errors": gen_errors,
                "exp_errors": exp_errors,
                "generated": generated[:150],
                "expected": expected[:150]
            })
    
    # 输出分析
    print("=" * 100)
    print("IA 分类错误详细分析")
    print("=" * 100)
    
    print(f"\n【1. False Positive】应该判 invalid，但判成 valid")
    print(f"数量: {len(errors['false_positive'])}")
    for i, case in enumerate(errors['false_positive'][:5], 1):
        print(f"\n案例 {i}:")
        print(f"  ID: {case['id']}")
        print(f"  类型: {case['type']}")
        print(f"  用户指令: {case['input']}")
        print(f"  IA 判断: {case['ia_status']}")
        print(f"  IA 诊断: {case['ia_diagnosis']}")
        print(f"  预期 error 数: {case['expected_errors']}")
        print(f"  生成输出: {case['generated']}")
        print(f"  标准答案: {case['expected']}")
    
    print(f"\n{'=' * 100}")
    print(f"\n【2. False Negative】应该判 valid，但判成 invalid")
    print(f"数量: {len(errors['false_negative'])}")
    for i, case in enumerate(errors['false_negative'][:5], 1):
        print(f"\n案例 {i}:")
        print(f"  ID: {case['id']}")
        print(f"  类型: {case['type']}")
        print(f"  用户指令: {case['input']}")
        print(f"  IA 判断: {case['ia_status']}")
        print(f"  IA 诊断: {case['ia_diagnosis']}")
        print(f"  生成输出: {case['generated']}")
        print(f"  标准答案: {case['expected']}")
    
    print(f"\n{'=' * 100}")
    print(f"\n【3. Wrong Count】判断对了类型，但 error_input 数量不对")
    print(f"数量: {len(errors['wrong_count'])}")
    for i, case in enumerate(errors['wrong_count'][:5], 1):
        print(f"\n案例 {i}:")
        print(f"  ID: {case['id']}")
        print(f"  类型: {case['type']}")
        print(f"  用户指令: {case['input']}")
        print(f"  IA 判断: {case['ia_status']}")
        print(f"  IA 诊断: {case['ia_diagnosis']}")
        print(f"  生成 error 数: {case['gen_errors']}, 预期 error 数: {case['exp_errors']}")
        print(f"  生成输出: {case['generated']}")
        print(f"  标准答案: {case['expected']}")
    
    print(f"\n{'=' * 100}")
    print(f"\n【4. Mixed 错误】Mixed 判断但结果不匹配")
    print(f"数量: {len(errors['mixed_errors'])}")
    for i, case in enumerate(errors['mixed_errors'][:5], 1):
        print(f"\n案例 {i}:")
        print(f"  ID: {case['id']}")
        print(f"  类型: {case['type']}")
        print(f"  用户指令: {case['input']}")
        print(f"  IA 判断: {case['ia_status']}")
        print(f"  IA 诊断: {case['ia_diagnosis']}")
        print(f"  生成 error 数: {case['gen_errors']}, 预期 error 数: {case['exp_errors']}")
        print(f"  生成输出: {case['generated']}")
        print(f"  标准答案: {case['expected']}")
    
    print(f"\n{'=' * 100}")
    print("\n统计汇总:")
    print(f"  False Positive (误判为 valid): {len(errors['false_positive'])}")
    print(f"  False Negative (误判为 invalid): {len(errors['false_negative'])}")
    print(f"  Wrong Count (数量错误): {len(errors['wrong_count'])}")
    print(f"  Mixed 错误: {len(errors['mixed_errors'])}")
    print(f"  总计: {sum(len(v) for v in errors.values())}")
    print("=" * 100)
    
    # 保存详细结果
    with open("ia_errors_detailed.json", 'w', encoding='utf-8') as f:
        json.dump(errors, f, ensure_ascii=False, indent=2)
    
    print("\n详细结果已保存至: ia_errors_detailed.json")

if __name__ == "__main__":
    analyze_detailed_errors("code/results/ablation_full_framework.json")
