import json

# 读取结果
import os
base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
result_path = os.path.join(base_dir, 'code', 'results', 'qwen_hybrid_test_result.json')
with open(result_path, 'r', encoding='utf-8') as f:
    data = [json.loads(line) for line in f]

# 分析 VS (normal 类型)
vs_data = [d for d in data if d['type'] == 'normal']
print(f"VS (normal) 总数: {len(vs_data)}")
print(f"{'='*60}")

# 按 IA 状态分类
ia_valid = [d for d in vs_data if d['ia_status'] == 'all_valid']
ia_invalid = [d for d in vs_data if d['ia_status'] == 'all_invalid']
ia_mixed = [d for d in vs_data if d['ia_status'] == 'mixed']

print(f"\nIA 判断分布:")
print(f"  all_valid: {len(ia_valid)} ({len(ia_valid)/len(vs_data)*100:.1f}%)")
print(f"  all_invalid: {len(ia_invalid)} ({len(ia_invalid)/len(vs_data)*100:.1f}%)")
print(f"  mixed: {len(ia_mixed)} ({len(ia_mixed)/len(vs_data)*100:.1f}%)")

# 分析 IA 误判
print(f"\n{'='*60}")
print(f"IA 误判分析:")
print(f"{'='*60}")

# all_invalid 中实际是有效的（误判）
ia_invalid_wrong = [d for d in ia_invalid if d['expected'].strip("'").strip() != 'error_input']
print(f"\n1. IA 判断为 all_invalid，但实际是有效指令:")
print(f"   数量: {len(ia_invalid_wrong)} / {len(ia_invalid)} ({len(ia_invalid_wrong)/len(ia_invalid)*100:.1f}%)")
if len(ia_invalid_wrong) > 0:
    print(f"   示例:")
    for i, d in enumerate(ia_invalid_wrong[:3]):
        print(f"     [{i+1}] ID: {d['id']}")
        print(f"         Expected: {d['expected']}")
        print(f"         Generated: {d['generated']}")

# all_valid 中实际是无效的（误判）
ia_valid_wrong = [d for d in ia_valid if d['expected'].strip("'").strip() == 'error_input']
print(f"\n2. IA 判断为 all_valid，但实际是无效指令:")
print(f"   数量: {len(ia_valid_wrong)} / {len(ia_valid)} ({len(ia_valid_wrong)/len(ia_valid)*100:.1f}%)")
if len(ia_valid_wrong) > 0:
    print(f"   示例:")
    for i, d in enumerate(ia_valid_wrong[:3]):
        print(f"     [{i+1}] ID: {d['id']}")
        print(f"         Expected: {d['expected']}")
        print(f"         Generated: {d['generated']}")

# 分析 all_valid 的性能
print(f"\n{'='*60}")
print(f"all_valid 样本性能分析:")
print(f"{'='*60}")

ia_valid_correct = [d for d in ia_valid if d['generated'].strip("{}").strip() == d['expected'].strip("'").strip()]
print(f"正确数: {len(ia_valid_correct)} / {len(ia_valid)} ({len(ia_valid_correct)/len(ia_valid)*100:.1f}%)")

# 分析错误原因
ia_valid_errors = [d for d in ia_valid if d['generated'].strip("{}").strip() != d['expected'].strip("'").strip()]
print(f"\n错误样本分析 ({len(ia_valid_errors)} 个):")

# 按 grounding 状态分类
grounding_valid = [d for d in ia_valid_errors if d['grounding'] == 'valid']
grounding_invalid = [d for d in ia_valid_errors if d['grounding'] == 'invalid']

print(f"  Grounding valid (代码格式正确，但内容错误): {len(grounding_valid)}")
print(f"  Grounding invalid (代码格式错误，被修正): {len(grounding_invalid)}")

if len(grounding_valid) > 0:
    print(f"\n  Grounding valid 错误示例:")
    for i, d in enumerate(grounding_valid[:5]):
        print(f"    [{i+1}] ID: {d['id']}")
        print(f"        Expected:  {d['expected']}")
        print(f"        Generated: {d['generated']}")

# 总结
print(f"\n{'='*60}")
print(f"问题总结:")
print(f"{'='*60}")
print(f"1. IA 误判率:")
print(f"   - 将有效指令误判为无效: {len(ia_invalid_wrong)} ({len(ia_invalid_wrong)/len(vs_data)*100:.1f}%)")
print(f"   - 将无效指令误判为有效: {len(ia_valid_wrong)} ({len(ia_valid_wrong)/len(vs_data)*100:.1f}%)")
print(f"   - 总误判率: {(len(ia_invalid_wrong)+len(ia_valid_wrong))/len(vs_data)*100:.1f}%")
print(f"\n2. all_valid 样本的 Baseline 生成性能:")
print(f"   - EM: {len(ia_valid_correct)/len(ia_valid)*100:.1f}%")
print(f"   - 这个性能远低于预期的 60%")
print(f"\n3. 可能原因:")
print(f"   - IA 误判导致有效指令被过滤")
print(f"   - Baseline prompt 本身性能不如预期")
print(f"   - Grounding 验证过于严格")
