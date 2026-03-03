import json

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
    if item_type.startswith("multi") and ("_mix" in item_type or "_unexist_" in item_type):
        if "_normal" not in item_type:
            mm_samples.append(item)

print(f"MM类型样本总数: {len(mm_samples)}\n")

# 统计generated的模式
generated_patterns = {}
for item in mm_samples:
    gen = item['generated']
    if gen == "{error_input}":
        pattern = "单个error_input"
    elif gen.startswith("{") and gen.endswith("}"):
        # 计算逗号数量来估计操作数
        comma_count = gen.count(',')
        pattern = f"花括号包裹_{comma_count+1}个操作"
    else:
        pattern = "其他格式"
    
    generated_patterns[pattern] = generated_patterns.get(pattern, 0) + 1

print("Generated格式统计:")
for pattern, count in sorted(generated_patterns.items(), key=lambda x: x[1], reverse=True):
    print(f"  {pattern}: {count}次 ({count/len(mm_samples)*100:.1f}%)")

# 统计expected的模式
print("\nExpected格式统计:")
expected_patterns = {}
for item in mm_samples:
    exp = item['expected']
    if exp.startswith("'''") and exp.endswith("'''"):
        # 计算逗号数量
        comma_count = exp.count(',')
        pattern = f"三引号包裹_{comma_count}个操作"
    else:
        pattern = "其他格式"
    
    expected_patterns[pattern] = expected_patterns.get(pattern, 0) + 1

for pattern, count in sorted(expected_patterns.items(), key=lambda x: x[1], reverse=True)[:5]:
    print(f"  {pattern}: {count}次")

# 查看几个具体例子
print("\n" + "="*80)
print("具体例子分析:\n")

# 例子1: 模型输出单个error_input，但期望多个操作
print("【问题1】模型将整个多指令判断为error_input，但实际只有部分是错误的:")
for item in mm_samples[:3]:
    if item['generated'] == "{error_input}":
        print(f"\nID: {item['id']}")
        print(f"Type: {item['type']}")
        print(f"Generated: {item['generated']}")
        print(f"Expected: {item['expected'][:150]}...")
        print(f"IA Status: {item.get('ia_status', 'N/A')}")
        print(f"Grounding: {item.get('grounding', 'N/A')}")
        break

# 例子2: 模型输出了操作但与期望不匹配
print("\n" + "="*80)
print("【问题2】模型输出了操作，但与期望不完全匹配:")
for item in mm_samples:
    if item['generated'] != "{error_input}" and len(item['generated']) > 10:
        print(f"\nID: {item['id']}")
        print(f"Type: {item['type']}")
        print(f"Generated: {item['generated']}")
        print(f"Expected: {item['expected']}")
        print(f"IA Status: {item.get('ia_status', 'N/A')}")
        print(f"Grounding: {item.get('grounding', 'N/A')}")
        break

# 统计IA状态
print("\n" + "="*80)
print("IA状态统计:")
ia_status_count = {}
for item in mm_samples:
    status = item.get('ia_status', 'Unknown')
    ia_status_count[status] = ia_status_count.get(status, 0) + 1

for status, count in sorted(ia_status_count.items(), key=lambda x: x[1], reverse=True):
    print(f"  {status}: {count}次 ({count/len(mm_samples)*100:.1f}%)")

# 统计grounding状态
print("\nGrounding状态统计:")
grounding_patterns = {}
for item in mm_samples:
    grounding = item.get('grounding', 'Unknown')
    if grounding.startswith('invalid:'):
        pattern = "invalid"
    elif grounding == 'valid':
        pattern = "valid"
    elif grounding == 'skipped':
        pattern = "skipped"
    else:
        pattern = grounding
    
    grounding_patterns[pattern] = grounding_patterns.get(pattern, 0) + 1

for pattern, count in sorted(grounding_patterns.items(), key=lambda x: x[1], reverse=True):
    print(f"  {pattern}: {count}次 ({count/len(mm_samples)*100:.1f}%)")
