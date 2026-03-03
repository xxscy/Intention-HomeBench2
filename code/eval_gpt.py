"""
GPT 测试结果评估脚本
专门用于评估 gpt_test.py 生成的结果
"""
import json
import re
import os
import sys
from collections import Counter
from datetime import datetime

# 日志输出类，同时输出到控制台和文件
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
    """
    从模型输出中提取代码内容（更鲁棒的解析）
    
    优先级：
    1. 匹配花括号 {...}
    2. 匹配 Markdown 代码块 ```python ... ``` 或 ``` ... ```
    3. 兜底：直接返回原始文本
    
    Returns:
        提取的代码内容字符串
    """
    if not text or not text.strip():
        return ""
    
    # 策略1: 尝试匹配花括号 {...}
    # 使用 DOTALL 让 . 匹配换行符，支持多行内容
    brace_matches = re.findall(r'\{(.*?)\}', text, re.DOTALL)
    if brace_matches:
        # 如果有多个花括号匹配，用换行连接（保留分隔）
        return "\n".join(brace_matches)
    
    # 策略2: 尝试匹配 Markdown 代码块
    # 匹配 ```python ... ``` 或 ``` ... ```
    markdown_match = re.search(r'```(?:python)?\s*\n?(.*?)\n?```', text, re.DOTALL | re.IGNORECASE)
    if markdown_match:
        return markdown_match.group(1).strip()
    
    # 策略3: 兜底 - 直接返回原始文本
    return text.strip()


def normalize_instruction(inst):
    """
    标准化单条指令
    - 移除参数名（如 brightness:50 -> 50）
    - 移除末尾分号
    - 移除多余空格
    """
    # 将 room.device.method(param_name:value) 转换为 room.device.method(value)
    inst = re.sub(r'\((\w+):(\w+)\)', r'(\2)', inst)
    # 移除末尾的分号
    inst = inst.rstrip(';')
    # 移除所有空格
    inst = inst.replace(" ", "")
    return inst


def compute_accuracy(generated_texts, expected_texts):
    """
    计算准确率指标
    返回: EM, Precision, Recall, F1
    """
    print(f"样本数量: {len(generated_texts)}")
    correct_num = 0
    tp = 0
    all_pre = 0
    all_gold = 0
    error_cases = []
    
    for generated_text, expected_text in zip(generated_texts, expected_texts):
        # ========== 处理生成的文本 ==========
        # 1. 使用鲁棒的提取函数（不预先移除换行符）
        extracted_code = extract_code_content(generated_text)
        
        # 2. 将换行符和分号统一替换为逗号，便于分割
        extracted_code = extracted_code.replace("\n", ",")
        extracted_code = extracted_code.replace(";", ",")
        
        # 3. 移除空格
        extracted_code = extracted_code.replace(" ", "")
        
        # 4. 按逗号分割，过滤空字符串
        generated_list = [x.strip() for x in extracted_code.split(",") if x.strip()]
        
        # ========== 处理期望的文本 ==========
        expected_text = expected_text.replace("'''", "")
        # 同样将换行符和分号统一为逗号
        expected_text = expected_text.replace("\n", ",")
        expected_text = expected_text.replace(";", ",")
        expected_text = expected_text.replace(" ", "")
        
        expected_list = [x.strip() for x in expected_text.split(",") if x.strip()]
        
        # ========== 标准化处理 ==========
        generated_list = [normalize_instruction(x) for x in generated_list]
        expected_list = [normalize_instruction(x) for x in expected_list]
        
        # ========== 使用 Counter 进行比较 ==========
        generated_counter = Counter(generated_list)
        expected_counter = Counter(expected_list)
        
        if generated_counter == expected_counter:
            correct_num += 1
        else:
            error_cases.append({
                "generated": generated_list, 
                "expected": expected_list
            })
        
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
    """
    按类型分类评估
    
    分类说明：
    - VS (Valid Single): 有效单指令 (原 normal)
    - IS (Invalid Single): 无效单指令 (原 unexist_device + unexist_attribute)
    - VM (Valid Multi): 有效多指令 (原 multi_normal)
    - IM (Invalid Multi): 无效多指令 (原 multi_error)
    - MM (Mixed Multi): 混合多指令 (原 multi_mix)
    """
    # 分类存储 - 使用新命名
    categories = {
        "all": {"generated": [], "expected": []},
        "VS": {"generated": [], "expected": []},   # Valid Single (有效单指令)
        "IS": {"generated": [], "expected": []},   # Invalid Single (无效单指令)
        "VM": {"generated": [], "expected": []},   # Valid Multi (有效多指令)
        "IM": {"generated": [], "expected": []},   # Invalid Multi (无效多指令)
        "MM": {"generated": [], "expected": []},   # Mixed Multi (混合多指令)
    }
    
    # 分类名称映射（用于显示）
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
        
        # 添加到 all
        categories["all"]["generated"].append(generated)
        categories["all"]["expected"].append(expected)
        
        # 按类型分类
        if item_type == "normal":
            # VS: 有效单指令
            categories["VS"]["generated"].append(generated)
            categories["VS"]["expected"].append(expected)
        elif item_type == "unexist_device" or item_type == "unexist_attribute":
            # IS: 无效单指令 (合并 unexist_device 和 unexist_attribute)
            categories["IS"]["generated"].append(generated)
            categories["IS"]["expected"].append(expected)
        elif "multi" in item_type:
            if "normal" in item_type:
                # VM: 有效多指令
                categories["VM"]["generated"].append(generated)
                categories["VM"]["expected"].append(expected)
            elif "mix" in item_type:
                # MM: 混合多指令
                categories["MM"]["generated"].append(generated)
                categories["MM"]["expected"].append(expected)
            else:
                # IM: 无效多指令
                categories["IM"]["generated"].append(generated)
                categories["IM"]["expected"].append(expected)
    
    # 评估每个类别
    print("\n" + "=" * 60)
    print("分类评估结果")
    print("=" * 60)
    
    results_summary = {}
    # 按指定顺序输出: all, VS, IS, VM, IM, MM
    eval_order = ["all", "VS", "IS", "VM", "IM", "MM"]
    
    for cat_name in eval_order:
        cat_data = categories[cat_name]
        if len(cat_data["generated"]) > 0:
            print(f"\n【{category_names[cat_name]}】")
            em, precision, recall, f1, _ = compute_accuracy(
                cat_data["generated"], 
                cat_data["expected"]
            )
            results_summary[cat_name] = {
                "count": len(cat_data["generated"]),
                "em": em,
                "precision": precision,
                "recall": recall,
                "f1": f1
            }
    
    return results_summary


def main(result_file, log_dir="logs"):
    """
    主评估函数
    
    Args:
        result_file: 测试结果文件路径
        log_dir: 日志保存目录
    """
    # 创建日志目录
    current_dir = os.path.dirname(os.path.abspath(__file__))
    log_path = os.path.join(current_dir, log_dir)
    os.makedirs(log_path, exist_ok=True)
    
    # 生成日志文件名
    result_basename = os.path.splitext(os.path.basename(result_file))[0]
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_file = os.path.join(log_path, f"eval_{result_basename}_{timestamp}.log")
    
    # 设置日志输出
    logger = Logger(log_file)
    sys.stdout = logger
    
    try:
        print("=" * 60)
        print("HomeBench GPT 评估报告")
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
        
        # 保存 JSON 格式的汇总结果
        summary_file = os.path.join(log_path, f"eval_{result_basename}_{timestamp}_summary.json")
        with open(summary_file, "w", encoding="utf-8") as f:
            json.dump({
                "timestamp": timestamp,
                "result_file": result_file,
                "total_samples": len(results),
                "metrics": summary
            }, f, indent=2, ensure_ascii=False)
        print(f"汇总 JSON 已保存至: {summary_file}")
        
        return summary
        
    finally:
        # 恢复标准输出
        sys.stdout = logger.terminal
        logger.close()
        print(f"\n[Done] 评估完成！日志已保存至: {log_file}")


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Evaluate GPT test results")
    parser.add_argument("--input", type=str, default="result.json",
                        help="测试结果文件名（默认从 results/ 目录读取）")
    parser.add_argument("--log_dir", type=str, default="logs",
                        help="日志保存目录，默认为 logs")
    
    args = parser.parse_args()
    
    # 获取文件路径，优先从 results 目录查找
    current_dir = os.path.dirname(os.path.abspath(__file__))
    results_dir = os.path.join(current_dir, "results")
    
    # 查找顺序: results/文件名 -> 当前目录/文件名 -> 直接路径
    result_file = os.path.join(results_dir, args.input)
    
    if not os.path.exists(result_file):
        result_file = os.path.join(current_dir, args.input)
    
    if not os.path.exists(result_file):
        result_file = args.input
    
    if os.path.exists(result_file):
        main(result_file, log_dir=args.log_dir)
    else:
        print(f"错误: 找不到文件 {args.input}")
        print(f"已搜索路径:")
        print(f"  1. {os.path.join(results_dir, args.input)}")
        print(f"  2. {os.path.join(current_dir, args.input)}")
        print(f"  3. {args.input}")
