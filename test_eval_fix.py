"""测试评估函数的修复"""
import re
from collections import Counter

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

# 测试用例
test_cases = [
    {
        "generated": "{{study_room.curtain.set_degree(30),garage.light.set_brightness(60),study_room.fan.set_swing(\"auto\")}}",
        "expected": "'''study_room.curtain.set_degree(30),error_input,study_room.fan.set_swing(auto),'''",
        "name": "双花括号 + 引号"
    },
    {
        "generated": "{{balcony.media_player.set_volume(22)}}",
        "expected": "''' balcony.media_player.set_volume(0)'''",
        "name": "双花括号 + 空格"
    },
    {
        "generated": "{error_input}",
        "expected": "'''error_input'''",
        "name": "error_input"
    },
    {
        "generated": "{living_room.light.turn_on()}",
        "expected": "{living_room.light.turn_on()}",
        "name": "单花括号"
    },
]

print("=" * 80)
print("测试评估函数修复")
print("=" * 80)

for i, test in enumerate(test_cases, 1):
    print(f"\n测试 {i}: {test['name']}")
    print("-" * 80)
    
    # 提取代码
    gen_code = extract_code_content(test["generated"])
    exp_code = extract_code_content(test["expected"])
    
    print(f"原始生成: {test['generated']}")
    print(f"提取生成: {gen_code}")
    print(f"原始期望: {test['expected']}")
    print(f"提取期望: {exp_code}")
    
    # 分割和标准化
    gen_code = gen_code.replace("\n", ",").replace(";", ",").replace(" ", "")
    exp_code = exp_code.replace("\n", ",").replace(";", ",").replace(" ", "")
    
    gen_list = [x.strip() for x in gen_code.split(",") if x.strip()]
    exp_list = [x.strip() for x in exp_code.split(",") if x.strip()]
    
    gen_list = [normalize_instruction(x) for x in gen_list]
    exp_list = [normalize_instruction(x) for x in exp_list]
    
    print(f"标准化生成: {gen_list}")
    print(f"标准化期望: {exp_list}")
    
    # 比较
    gen_counter = Counter(gen_list)
    exp_counter = Counter(exp_list)
    
    match = gen_counter == exp_counter
    print(f"匹配结果: {'✓ 匹配' if match else '✗ 不匹配'}")
    
    if not match:
        print(f"  生成Counter: {gen_counter}")
        print(f"  期望Counter: {exp_counter}")

print("\n" + "=" * 80)
