"""
评估脚本（基于 eval_gpt.py 完善）
支持按类型分类统计，日志保存
"""
import json
import re
import os
import sys
from collections import Counter
from datetime import datetime

# 日志输出类
class Logger:
    def __init__(self, log_file):
        self.terminal = sys.stdout
        self.log = open(log_file, "w", encoding="utf-8")
    
    def write(self, message):
        self.terminal.write(message)
        self.log.write(message)
    
    def flush(self):
        self.terminal.flush()
        self.log.flush()
    
    def close(self):
        self.log.close()


def extract_code_content(text):
    """从模型输出中提取代码内容"""
    if not text or not text.strip():
        return ""
    
    # 先移除可能的三引号
    text = text.replace("'''", "").strip()
    
    # 匹配花括号 {...} 或 {{...}}
    # 优先匹配双花括号
    double_brace_match = re.search(r'\{\{(.*?)\}\}', text, re.DOTALL)
    if double_brace_match:
        return double_brace_match.group(1).strip()
    
    # 匹配单花括号
    single_brace_match = re.search(r'\{(.*?)\}', text, re.DOTALL)
    if single_brace_match:
        return single_brace_match.group(1).strip()
    
    # 匹配 Markdown 代码块
    markdown_match = re.search(r'```(?:python)?\s*\n?(.*?)\n?```', text, re.DOTALL | re.IGNORECASE)
    if markdown_match:
        return markdown_match.group(1).strip()
    
    return text.strip()


def normalize_instruction(inst):
    """标准化单条指令"""
    # 移除空格和换行
    inst = inst.replace(" ", "").replace("\n", "")
    
    # 移除引号 (处理 "auto" 和 auto 的情况)
    inst = inst.replace('"', '').replace("'", "")
    
    # 将 room.device.method(param_name:value) 转换为 room.device.method(value)
    inst = re.sub(r'\((\w+):(\w+)\)', r'(\2)', inst)
    
    # 移除末尾的分号
    inst = inst.rstrip(';')
    
    return inst


def compute_accuracy(generated_texts, expected_texts):
    """计算准确率指标"""
    print(f"样本数量: {len(generated_texts)}")
    correct_num = 0
    tp = 0
    all_pre = 0
    all_gold = 0
    error_cases = []
    
    for generated_text, expected_text in zip(generated_texts, expected_texts):
        # 处理生成的文本
        extracted_code = extract_code_content(generated_text)
        extracted_code = extracted_code.replace("\n", ",").replace(";", ",").replace(" ", "")
        generated_list = [x.strip() for x in extracted_code.split(",") if x.strip()]
        
        # 处理期望的文本
        expected_text = expected_text.replace("'''", "")
        expected_text = expected_text.replace("\n", ",").replace(";", ",").replace(" ", "")
        expected_list = [x.strip() for x in expected_text.split(",") if x.strip()]
        
        # 标准化处理
        generated_list = [normalize_instruction(x) for x in generated_list]
        expected_list = [normalize_instruction(x) for x in expected_list]
        
        # 使用 Counter 进行比较
        generated_counter = Counter(generated_list)
        expected_counter = Counter(expected_list)
        
        if generated_counter == expected_counter:
            correct_num += 1
        else:
            error_cases.append({"generated": generated_list, "expected": expected_list})
        
        # 计算 TP
        intersection = generated_counter & expected_counter
        tp += len(list(intersection.elements()))
        all_pre += len(generated_list)
        all_gold += len(expected_list)
    
    # 计算指标
    em = correct_num / len(generated_texts) if generated_texts else 0
    precision = tp / all_pre if all_pre > 0 else 0
    recall = tp / all_gold if all_gold > 0 else 0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0
    
    print(f"  EM (Exact Match): {em:.4f} ({correct_num}/{len(generated_texts)})")
    print(f"  Precision: {precision:.4f}")
    print(f"  Recall: {recall:.4f}")
    print(f"  F1: {f1:.4f}")
    
    return em, precision, recall, f1, error_cases


def evaluate_by_type(results):
    """按类型分类评估"""
    categories = {
        "all": {"generated": [], "expected": []},
        "VS": {"generated": [], "expected": []},   # Valid Single
        "IS": {"generated": [], "expected": []},   # Invalid Single
        "VM": {"generated": [], "expected": []},   # Valid Multi
        "IM": {"generated": [], "expected": []},   # Invalid Multi
        "MM": {"generated": [], "expected": []},   # Mixed Multi
    }
    
    category_names = {
        "all": "all (全部)",
        "VS": "VS (有效单指令)",
        "IS": "IS (无效单指令)",
        "VM": "VM (有效多指令)",
        "IM": "IM (无效多指令)",
        "MM": "MM (混合多指令)",
    }
    
    for item in results:
        generated = item["generated"]
        expected = item["expected"]
        item_type = item.get("type", "unknown")
        
        categories["all"]["generated"].append(generated)
        categories["all"]["expected"].append(expected)
        
        # 判断是否为多指令
        is_multi = item_type.startswith("multi")
        
        if not is_multi:
            # 单指令
            if item_type == "normal":
                categories["VS"]["generated"].append(generated)
                categories["VS"]["expected"].append(expected)
            elif item_type in ["unexist_device", "unexist_attribute"]:
                categories["IS"]["generated"].append(generated)
                categories["IS"]["expected"].append(expected)
        else:
            # 多指令：multi2_normal, multi3_mix, multi2_unexist_device等
            if "_normal" in item_type:
                categories["VM"]["generated"].append(generated)
                categories["VM"]["expected"].append(expected)
            elif "_mix" in item_type:
                categories["MM"]["generated"].append(generated)
                categories["MM"]["expected"].append(expected)
            elif "_unexist_device" in item_type or "_unexist_attribute" in item_type:
                categories["IM"]["generated"].append(generated)
                categories["IM"]["expected"].append(expected)
    
    print("\n" + "=" * 60)
    print("分类评估结果")
    print("=" * 60)
    
    results_summary = {}
    eval_order = ["all", "VS", "IS", "VM", "IM", "MM"]
    
    for cat_name in eval_order:
        cat_data = categories[cat_name]
        if len(cat_data["generated"]) > 0:
            print(f"\n【{category_names[cat_name]}】")
            em, precision, recall, f1, _ = compute_accuracy(cat_data["generated"], cat_data["expected"])
            results_summary[cat_name] = {
                "count": len(cat_data["generated"]),
                "em": em,
                "precision": precision,
                "recall": recall,
                "f1": f1
            }
    
    return results_summary


def evaluate_ia_stats(results):
    """评估意图分析和 Grounding 统计"""
    ia_stats = Counter([r.get("ia_status", "unknown") for r in results])
    grounding_stats = Counter([r.get("grounding", "unknown") for r in results])
    
    print("\n" + "=" * 60)
    print("意图分析 & Grounding 统计")
    print("=" * 60)
    
    print("\n【IA Status】")
    for status, count in ia_stats.items():
        print(f"  {status}: {count} ({count/len(results)*100:.1f}%)")
    
    print("\n【Grounding】")
    for status, count in grounding_stats.items():
        print(f"  {status}: {count} ({count/len(results)*100:.1f}%)")
    
    return {"ia_status": dict(ia_stats), "grounding": dict(grounding_stats)}


def main(result_file, log_dir="logs"):
    """主评估函数"""
    current_dir = os.path.dirname(os.path.abspath(__file__))
    log_path = os.path.join(current_dir, log_dir)
    os.makedirs(log_path, exist_ok=True)
    
    result_basename = os.path.splitext(os.path.basename(result_file))[0]
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_file = os.path.join(log_path, f"eval_{result_basename}_{timestamp}.log")
    
    logger = Logger(log_file)
    sys.stdout = logger
    
    try:
        print("=" * 60)
        print("HomeBench IA 评估报告")
        print("=" * 60)
        print(f"评估时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"结果文件: {result_file}")
        print(f"日志文件: {log_file}")
        print("=" * 60)
        
        # 读取结果文件
        results = []
        with open(result_file, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    results.append(json.loads(line))
        
        print(f"\n总样本数: {len(results)}")
        
        # 按类型评估
        summary = evaluate_by_type(results)
        
        # IA 和 Grounding 统计
        ia_grounding_stats = evaluate_ia_stats(results)
        
        # 输出汇总表格
        print("\n" + "=" * 60)
        print("汇总表格")
        print("=" * 60)
        print(f"{'类型':<20} {'数量':<8} {'EM':<10} {'Precision':<10} {'Recall':<10} {'F1':<10}")
        print("-" * 68)
        for cat_name, metrics in summary.items():
            print(f"{cat_name:<20} {metrics['count']:<8} {metrics['em']:<10.4f} {metrics['precision']:<10.4f} {metrics['recall']:<10.4f} {metrics['f1']:<10.4f}")
        
        print("\n" + "=" * 60)
        print(f"评估完成！日志已保存至: {log_file}")
        print("=" * 60)
        
        # 保存 JSON 汇总
        summary_file = os.path.join(log_path, f"eval_{result_basename}_{timestamp}_summary.json")
        with open(summary_file, "w", encoding="utf-8") as f:
            json.dump({
                "timestamp": timestamp,
                "result_file": result_file,
                "total_samples": len(results),
                "metrics": summary,
                "ia_grounding_stats": ia_grounding_stats
            }, f, indent=2, ensure_ascii=False)
        print(f"汇总 JSON 已保存至: {summary_file}")
        
        return summary
        
    finally:
        sys.stdout = logger.terminal
        logger.close()
        print(f"\n[Done] 评估完成！日志已保存至: {log_file}")


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Evaluate IA test results")
    parser.add_argument("input", nargs="?", default="qwen_ia_test_result.json", help="结果文件")
    parser.add_argument("--log_dir", type=str, default="logs", help="日志目录")
    
    args = parser.parse_args()
    
    current_dir = os.path.dirname(os.path.abspath(__file__))
    results_dir = os.path.join(current_dir, "results")
    
    # 查找文件
    result_file = os.path.join(results_dir, args.input)
    if not os.path.exists(result_file):
        result_file = os.path.join(current_dir, args.input)
    if not os.path.exists(result_file):
        result_file = args.input
    
    if os.path.exists(result_file):
        main(result_file, log_dir=args.log_dir)
    else:
        print(f"错误: 找不到文件 {args.input}")
