"""
生成评估结果表格
格式: Model | VS-SUCC | VS-F1 | IS-SUCC | IS-F1 | VM-SUCC | VM-F1 | IM-SUCC | IM-F1 | MM-SUCC | MM-F1 | ALL-SUCC | ALL-F1
"""
import json
import os

def load_summary(file_path):
    """加载评估汇总 JSON 文件"""
    with open(file_path, "r", encoding="utf-8") as f:
        return json.load(f)

def format_value(val, default="-"):
    """格式化数值，保留4位小数，如果是 None 或不存在则返回 default"""
    if val is None:
        return default
    return f"{val:.4f}"

def generate_table(summary_files, model_names):
    """
    生成表格
    
    Args:
        summary_files: 汇总文件路径列表
        model_names: 模型名称列表
    """
    print("Model\tVS-SUCC\tVS-F1\tIS-SUCC\tIS-F1\tVM-SUCC\tVM-F1\tIM-SUCC\tIM-F1\tMM-SUCC\tMM-F1\tALL-SUCC\tALL-F1")
    
    for summary_file, model_name in zip(summary_files, model_names):
        if not os.path.exists(summary_file):
            print(f"{model_name}\t-\t-\t-\t-\t-\t-\t-\t-\t-\t-\t-\t-")
            continue
        
        data = load_summary(summary_file)
        metrics = data.get("metrics", {})
        
        # 提取各类型指标
        vs_em = metrics.get("VS", {}).get("em")
        vs_f1 = metrics.get("VS", {}).get("f1")
        
        is_em = metrics.get("IS", {}).get("em")
        is_f1 = metrics.get("IS", {}).get("f1")
        
        vm_em = metrics.get("VM", {}).get("em")
        vm_f1 = metrics.get("VM", {}).get("f1")
        
        im_em = metrics.get("IM", {}).get("em")
        im_f1 = metrics.get("IM", {}).get("f1")
        
        mm_em = metrics.get("MM", {}).get("em")
        mm_f1 = metrics.get("MM", {}).get("f1")
        
        all_em = metrics.get("all", {}).get("em")
        all_f1 = metrics.get("all", {}).get("f1")
        
        # 输出表格行
        print(f"{model_name}\t"
              f"{format_value(vs_em)}\t{format_value(vs_f1)}\t"
              f"{format_value(is_em)}\t{format_value(is_f1)}\t"
              f"{format_value(vm_em)}\t{format_value(vm_f1)}\t"
              f"{format_value(im_em)}\t{format_value(im_f1)}\t"
              f"{format_value(mm_em)}\t{format_value(mm_f1)}\t"
              f"{format_value(all_em)}\t{format_value(all_f1)}")

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="生成评估结果表格")
    parser.add_argument("--baseline", type=str, required=True, help="Baseline 汇总 JSON 文件路径")
    parser.add_argument("--ia", type=str, required=True, help="IA 汇总 JSON 文件路径")
    parser.add_argument("--baseline_name", type=str, default="Baseline", help="Baseline 模型名称")
    parser.add_argument("--ia_name", type=str, default="IA", help="IA 模型名称")
    
    args = parser.parse_args()
    
    generate_table(
        [args.baseline, args.ia],
        [args.baseline_name, args.ia_name]
    )




