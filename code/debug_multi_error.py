"""
调试脚本：测试「整体判断」模式的正确率
假设：对于 multi_error 类型，只要模型输出包含 error_input，就视为正确
"""
import json
import re
from collections import Counter

def extract_code_content(text):
    if not text or not text.strip():
        return ""
    brace_matches = re.findall(r'\{(.*?)\}', text, re.DOTALL)
    if brace_matches:
        return "\n".join(brace_matches)
    markdown_match = re.search(r'```(?:python)?\s*\n?(.*?)\n?```', text, re.DOTALL | re.IGNORECASE)
    if markdown_match:
        return markdown_match.group(1).strip()
    return text.strip()

def normalize_instruction(inst):
    inst = re.sub(r'\((\w+):(\w+)\)', r'(\2)', inst)
    inst = inst.rstrip(';')
    inst = inst.replace(" ", "")
    return inst

def parse_text(text, is_expected=False):
    if is_expected:
        text = text.replace("'''", "")
        text = text.replace("\n", ",")
        text = text.replace(";", ",")
        text = text.replace(" ", "")
    else:
        text = extract_code_content(text)
        text = text.replace("\n", ",")
        text = text.replace(";", ",")
        text = text.replace(" ", "")
    
    result = [normalize_instruction(x.strip()) for x in text.split(",") if x.strip()]
    return result

def simplify_expected_for_multi_error(expected_list):
    """
    对于 multi_error 类型，将多个 error_input 简化为单个
    例如: ['error_input', 'error_input'] -> ['error_input']
    """
    if all(x == 'error_input' for x in expected_list):
        return ['error_input']
    return expected_list

print("=" * 70)
print("测试「整体判断」模式 vs 「逐条判断」模式")
print("=" * 70)

with open('results/deepseek_v3_250324_4shot.json', 'r', encoding='utf-8') as f:
    count = 0
    match_original = 0  # 原始模式（逐条）
    match_simplified = 0  # 简化模式（整体）
    
    samples_to_show = []
    
    for i, line in enumerate(f):
        item = json.loads(line)
        item_type = item.get('type', '')
        
        # 只处理 multi_error 类型
        if 'multi' in item_type and 'normal' not in item_type and 'mix' not in item_type:
            expected_list = parse_text(item['expected'], is_expected=True)
            generated_list = parse_text(item['generated'], is_expected=False)
            
            # 原始匹配（逐条）
            is_match_original = Counter(expected_list) == Counter(generated_list)
            
            # 简化匹配（整体）- 将期望的多个 error_input 简化为单个
            expected_simplified = simplify_expected_for_multi_error(expected_list)
            generated_simplified = simplify_expected_for_multi_error(generated_list)
            is_match_simplified = Counter(expected_simplified) == Counter(generated_simplified)
            
            if is_match_original:
                match_original += 1
            if is_match_simplified:
                match_simplified += 1
            
            # 收集样本
            if len(samples_to_show) < 8:
                samples_to_show.append({
                    'idx': i,
                    'type': item_type,
                    'raw': item['generated'][:100],
                    'expected': expected_list,
                    'generated': generated_list,
                    'expected_simp': expected_simplified,
                    'generated_simp': generated_simplified,
                    'match_orig': is_match_original,
                    'match_simp': is_match_simplified
                })
            
            count += 1

# 显示样本
for s in samples_to_show:
    status = "[OK]" if s['match_simp'] else "[X]"
    print(f"\n{status} Sample {s['idx']} ({s['type']})")
    print(f"   Generated: {s['generated']}")
    print(f"   逐条期望: {s['expected']} -> Match: {s['match_orig']}")
    print(f"   整体期望: {s['expected_simp']} vs {s['generated_simp']} -> Match: {s['match_simp']}")

print(f"\n" + "=" * 70)
print(f"multi_error 总样本数: {count}")
print(f"=" * 70)
print(f"【逐条判断模式】(原始)")
print(f"   匹配数: {match_original}, EM: {match_original/count*100:.2f}%")
print(f"\n【整体判断模式】(简化)")
print(f"   匹配数: {match_simplified}, EM: {match_simplified/count*100:.2f}%")
print(f"=" * 70)

