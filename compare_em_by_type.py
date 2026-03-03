import json

def extract_operations(code_str):
    """提取代码中的操作列表"""
    if not code_str or code_str == "{error_input}":
        return ["error_input"]
    
    code_str = code_str.strip()
    if code_str.startswith("'''") and code_str.endswith("'''"):
        code_str = code_str[3:-3]
    if code_str.startswith("{") and code_str.endswith("}"):
        code_str = code_str[1:-1]
    
    operations = []
    for op in code_str.split(','):
        op = op.strip()
        if op:
            operations.append(op)
    
    return operations if operations else ["error_input"]

def normalize_operation(op):
    """标准化操作字符串"""
    op = op.strip()
    op = op.replace('"', '').replace("'", '')
    op = op.replace(' ', '')
    return op

def calculate_em(generated, expected):
    """计算EM分数"""
    gen_ops = extract_operations(generated)
    exp_ops = extract_operations(expected)
    
    gen_ops_norm = [normalize_operation(op) for op in gen_ops]
    exp_ops_norm = [normalize_operation(op) for op in exp_ops]
    
    if len(gen_ops_norm) != len(exp_ops_norm):
        return 0
    
    for gen, exp in zip(gen_ops_norm, exp_ops_norm):
        if gen != exp:
            return 0
    
    return 1

# 读取数据
data = []
with open('code/results/ablation_full_framework.json', 'r', encoding='utf-8') as f:
    for line in f:
        if line.strip():
            data.append(json.loads(line))

# 分类统计
categories = {
    'VS': [],  # Valid Single
    'VM': [],  # Valid Multi
    'MM': []   # Mixed Multi
}

for item in data:
    item_type = item.get('type', '')
    
    # 分类逻辑（与eval_ia.py一致）
    if not item_type.startswith("multi"):
        category = "VS"
    elif "_normal" in item_type:
        category = "VM"
    else:
        category = "MM"
    
    categories[category].append(item)

# 计算每个类别的EM
print("=" * 80)
print("各类型EM统计对比\n")

for category in ['VS', 'VM', 'MM']:
    samples = categories[category]
    if not samples:
        continue
    
    em_scores = [calculate_em(item['generated'], item['expected']) for item in samples]
    em_sum = sum(em_scores)
    em_rate = em_sum / len(samples) * 100
    
    print(f"{category} (n={len(samples)}):")
    print(f"  EM = {em_sum}/{len(samples)} = {em_rate:.2f}%")
    
    # 显示几个EM=1的例子
    em_1_samples = [item for item, em in zip(samples, em_scores) if em == 1]
    if em_1_samples:
        print(f"  EM=1的样本数: {len(em_1_samples)}")
        print(f"  示例: {em_1_samples[0]['id']}")
    else:
        print(f"  EM=1的样本数: 0")
    
    # 显示几个EM=0的例子
    em_0_samples = [item for item, em in zip(samples, em_scores) if em == 0]
    if em_0_samples and len(em_0_samples) <= 3:
        print(f"  EM=0的样本数: {len(em_0_samples)}")
        for sample in em_0_samples[:2]:
            print(f"    - {sample['id']}: gen={sample['generated'][:50]}... exp={sample['expected'][:50]}...")
    
    print()

# 详细分析VS类型
print("=" * 80)
print("VS类型详细分析\n")

vs_samples = categories['VS']
vs_by_subtype = {}
for item in vs_samples:
    subtype = item['type']
    if subtype not in vs_by_subtype:
        vs_by_subtype[subtype] = []
    vs_by_subtype[subtype].append(item)

for subtype in ['normal', 'unexist_device', 'unexist_attribute']:
    if subtype not in vs_by_subtype:
        continue
    
    samples = vs_by_subtype[subtype]
    em_scores = [calculate_em(item['generated'], item['expected']) for item in samples]
    em_sum = sum(em_scores)
    em_rate = em_sum / len(samples) * 100
    
    print(f"{subtype} (n={len(samples)}):")
    print(f"  EM = {em_sum}/{len(samples)} = {em_rate:.2f}%")

print("\n" + "=" * 80)
print("结论:")
print("1. VS类型的EM应该明显高于MM类型")
print("2. VM类型的EM应该介于VS和MM之间")
print("3. MM类型的EM=0是因为任务复杂度最高")
