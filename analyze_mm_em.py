import json
import re

def extract_operations(code_str):
    """提取代码中的操作列表"""
    if not code_str or code_str == "{error_input}":
        return ["error_input"]
    
    # 移除外层的花括号和三引号
    code_str = code_str.strip()
    if code_str.startswith("'''") and code_str.endswith("'''"):
        code_str = code_str[3:-3]
    if code_str.startswith("{") and code_str.endswith("}"):
        code_str = code_str[1:-1]
    
    # 按逗号分割操作
    operations = []
    for op in code_str.split(','):
        op = op.strip()
        if op:
            operations.append(op)
    
    return operations if operations else ["error_input"]

def normalize_operation(op):
    """标准化操作字符串"""
    op = op.strip()
    # 移除引号差异
    op = op.replace('"', '').replace("'", '')
    # 移除空格
    op = op.replace(' ', '')
    return op

def calculate_em(generated, expected):
    """计算EM分数"""
    gen_ops = extract_operations(generated)
    exp_ops = extract_operations(expected)
    
    # 标准化
    gen_ops_norm = [normalize_operation(op) for op in gen_ops]
    exp_ops_norm = [normalize_operation(op) for op in exp_ops]
    
    # EM要求完全匹配
    if len(gen_ops_norm) != len(exp_ops_norm):
        return 0, gen_ops, exp_ops, "长度不匹配"
    
    for i, (gen, exp) in enumerate(zip(gen_ops_norm, exp_ops_norm)):
        if gen != exp:
            return 0, gen_ops, exp_ops, f"第{i+1}个操作不匹配: '{gen_ops[i]}' vs '{exp_ops[i]}'"
    
    return 1, gen_ops, exp_ops, "完全匹配"

# 读取数据
data = []
with open('code/results/ablation_full_framework.json', 'r', encoding='utf-8') as f:
    for line in f:
        if line.strip():
            data.append(json.loads(line))

# 筛选MM类型
mm_samples = []
for item in data:
    item_type = item.get('type', '')
    # MM类型：multiN_mix 或 multiN_unexist_*
    if item_type.startswith("multi") and ("_mix" in item_type or "_unexist_" in item_type):
        if "_normal" not in item_type:  # 排除VM类型
            mm_samples.append(item)

print(f"MM类型样本总数: {len(mm_samples)}")
print("=" * 80)

# 分析前10个MM样本
em_count = 0
for i, item in enumerate(mm_samples[:10]):
    em, gen_ops, exp_ops, reason = calculate_em(item['generated'], item['expected'])
    em_count += em
    
    print(f"\n样本 {i+1}: {item['id']}")
    print(f"Type: {item['type']}")
    print(f"EM: {em}")
    print(f"原因: {reason}")
    print(f"Generated ({len(gen_ops)}): {item['generated'][:100]}...")
    print(f"Expected ({len(exp_ops)}): {item['expected'][:100]}...")
    if not em:
        print(f"Generated操作: {gen_ops[:3]}...")
        print(f"Expected操作: {exp_ops[:3]}...")

print("\n" + "=" * 80)
print(f"前10个样本EM率: {em_count}/10 = {em_count/10*100:.1f}%")

# 统计所有MM样本的EM
total_em = 0
for item in mm_samples:
    em, _, _, _ = calculate_em(item['generated'], item['expected'])
    total_em += em

print(f"\n所有{len(mm_samples)}个MM样本EM率: {total_em}/{len(mm_samples)} = {total_em/len(mm_samples)*100:.1f}%")

# 分析常见的不匹配原因
print("\n" + "=" * 80)
print("不匹配原因统计:")
reasons = {}
for item in mm_samples[:50]:  # 分析前50个
    em, gen_ops, exp_ops, reason = calculate_em(item['generated'], item['expected'])
    if not em:
        reason_type = reason.split(':')[0] if ':' in reason else reason
        reasons[reason_type] = reasons.get(reason_type, 0) + 1

for reason, count in sorted(reasons.items(), key=lambda x: x[1], reverse=True):
    print(f"  {reason}: {count}次")
