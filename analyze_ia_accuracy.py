"""
分析 IA 框架的准确性
对比 Oracle IA 和 Model IA 的判断差异
"""
import json
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TEST_DATA_PATH = os.path.join(BASE_DIR, "dataset", "test_data.jsonl")


def load_results(filepath):
    """加载结果文件"""
    results = []
    with open(filepath, "r", encoding="utf-8") as f:
        for line in f:
            results.append(json.loads(line))
    return results


def load_test_data():
    """加载测试数据"""
    data = []
    with open(TEST_DATA_PATH, "r", encoding="utf-8") as f:
        for line in f:
            data.append(json.loads(line))
    return data


def get_oracle_status(item_type):
    """根据类型获取 Oracle IA 状态"""
    if item_type == "normal":
        return "all_valid"
    elif item_type in ["unexist_device", "unexist_attribute", "unexist_room"]:
        return "all_invalid"
    elif item_type.startswith("multi") and "normal" in item_type:
        return "all_valid"
    elif item_type.startswith("multi") and "invalid" in item_type:
        return "all_invalid"
    elif item_type.startswith("multi") and "mix" in item_type:
        return "mixed"
    else:
        return "unknown"


def analyze_ia_accuracy(oracle_file, model_file):
    """分析 IA 准确性"""
    print(f"\n{'='*70}")
    print(f"IA 准确性分析")
    print(f"{'='*70}\n")
    
    # 加载数据
    oracle_results = load_results(oracle_file)
    model_results = load_results(model_file)
    test_data = load_test_data()
    
    # 创建 ID 到类型的映射
    id_to_type = {item["id"]: item.get("type", "unknown") for item in test_data}
    
    # 统计
    stats = {
        "total": 0,
        "correct": 0,
        "false_positive": 0,  # 误判为有效
        "false_negative": 0,  # 误判为无效
        "mixed_error": 0,     # Mixed 判断错误
        "by_type": {}
    }
    
    errors = []
    
    # 对比每个样本
    for oracle, model in zip(oracle_results, model_results):
        if oracle["id"] != model["id"]:
            print(f"警告: ID 不匹配 {oracle['id']} vs {model['id']}")
            continue
        
        item_id = oracle["id"]
        item_type = id_to_type.get(item_id, "unknown")
        
        # 获取 Oracle 状态
        oracle_status = oracle.get("ia_status", "unknown")
        model_status = model.get("ia_status", "unknown")
        
        stats["total"] += 1
        
        # 初始化类型统计
        if item_type not in stats["by_type"]:
            stats["by_type"][item_type] = {
                "total": 0,
                "correct": 0,
                "errors": []
            }
        
        stats["by_type"][item_type]["total"] += 1
        
        # 判断是否正确
        if oracle_status == model_status:
            stats["correct"] += 1
            stats["by_type"][item_type]["correct"] += 1
        else:
            # 记录错误
            error_info = {
                "id": item_id,
                "type": item_type,
                "oracle": oracle_status,
                "model": model_status,
                "input": test_data[stats["total"]-1].get("input", "")[:100]
            }
            errors.append(error_info)
            stats["by_type"][item_type]["errors"].append(error_info)
            
            # 分类错误类型
            if oracle_status == "all_invalid" and model_status in ["all_valid", "mixed"]:
                stats["false_positive"] += 1
            elif oracle_status == "all_valid" and model_status in ["all_invalid", "mixed"]:
                stats["false_negative"] += 1
            elif oracle_status == "mixed":
                stats["mixed_error"] += 1
    
    # 输出结果
    print(f"总体统计:")
    print(f"  总样本数: {stats['total']}")
    print(f"  正确判断: {stats['correct']} ({stats['correct']/stats['total']*100:.1f}%)")
    print(f"  错误判断: {stats['total']-stats['correct']} ({(stats['total']-stats['correct'])/stats['total']*100:.1f}%)")
    print(f"\n错误类型:")
    print(f"  False Positive (误判为有效): {stats['false_positive']} ({stats['false_positive']/stats['total']*100:.1f}%)")
    print(f"  False Negative (误判为无效): {stats['false_negative']} ({stats['false_negative']/stats['total']*100:.1f}%)")
    print(f"  Mixed Error (Mixed 判断错误): {stats['mixed_error']} ({stats['mixed_error']/stats['total']*100:.1f}%)")
    
    # 按类型统计
    print(f"\n按类型统计:")
    print(f"{'类型':<30} {'总数':<10} {'正确':<10} {'准确率':<10}")
    print(f"{'-'*60}")
    
    for type_name, type_stats in sorted(stats["by_type"].items(), key=lambda x: x[1]["total"], reverse=True):
        if type_stats["total"] > 0:
            accuracy = type_stats["correct"] / type_stats["total"] * 100
            print(f"{type_name:<30} {type_stats['total']:<10} {type_stats['correct']:<10} {accuracy:<10.1f}%")
    
    # 输出错误示例
    print(f"\n错误示例 (前 10 个):")
    print(f"{'='*70}")
    for i, error in enumerate(errors[:10]):
        print(f"\n{i+1}. ID: {error['id']} | Type: {error['type']}")
        print(f"   Input: {error['input']}")
        print(f"   Oracle: {error['oracle']} | Model: {error['model']}")
    
    # 保存详细错误报告
    error_file = "ia_accuracy_errors.json"
    with open(error_file, "w", encoding="utf-8") as f:
        json.dump(errors, f, ensure_ascii=False, indent=2)
    
    print(f"\n{'='*70}")
    print(f"详细错误报告已保存至: {error_file}")
    print(f"{'='*70}\n")
    
    return stats, errors


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="分析 IA 准确性")
    parser.add_argument("--oracle", type=str, default="code/results/ablation_oracle_ia.json",
                       help="Oracle IA 结果文件")
    parser.add_argument("--model", type=str, default="code/results/ablation_full_framework.json",
                       help="Model IA 结果文件")
    
    args = parser.parse_args()
    
    analyze_ia_accuracy(args.oracle, args.model)
