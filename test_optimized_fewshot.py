"""
测试优化后的 Few-shot 示例
"""

# 优化后的 Few-shot 示例
IA_FEW_SHOT_EXAMPLES = """
# Valid Example 1: All devices exist
<home_state>
living_room: light, air_conditioner
</home_state>
<command>Turn off the light in living room</command>
Output: {"operations": [{"desc": "turn off light", "valid": true, "reason": "device exists"}], "all_valid": true}

# Valid Example 2: All devices exist
<home_state>
bedroom: light, curtain
</home_state>
<command>Close the curtain and turn on light in bedroom</command>
Output: {"operations": [{"desc": "close curtain", "valid": true, "reason": "device exists"}, {"desc": "turn on light", "valid": true, "reason": "device exists"}], "all_valid": true}

# Invalid Example 1: All devices missing
<home_state>
living_room: light
</home_state>
<command>Turn on heater in bedroom</command>
Output: {"operations": [{"desc": "turn on heater in bedroom", "valid": false, "reason": "bedroom does not exist"}], "all_valid": false}

# Invalid Example 2: All devices missing
<home_state>
kitchen: light
</home_state>
<command>Turn on AC and heater in bedroom</command>
Output: {"operations": [{"desc": "turn on AC in bedroom", "valid": false, "reason": "bedroom does not exist"}, {"desc": "turn on heater in bedroom", "valid": false, "reason": "bedroom does not exist"}], "all_valid": false}

# Mixed Example 1: Some devices exist, some missing
<home_state>
bedroom: light, air_conditioner
</home_state>
<command>Turn on light and heater in bedroom</command>
Output: {"operations": [{"desc": "turn on light", "valid": true, "reason": "device exists"}, {"desc": "turn on heater", "valid": false, "reason": "heater does not exist"}], "all_valid": false}

# Mixed Example 2: Some devices exist, some missing
<home_state>
living_room: light, curtain
</home_state>
<command>Close curtain, turn off light, and turn on humidifier in living room</command>
Output: {"operations": [{"desc": "close curtain", "valid": true, "reason": "device exists"}, {"desc": "turn off light", "valid": true, "reason": "device exists"}, {"desc": "turn on humidifier", "valid": false, "reason": "humidifier does not exist"}], "all_valid": false}

"""

def count_tokens_estimate(text):
    """估算 token 数量（粗略估计：1 token ≈ 4 字符）"""
    return len(text) // 4

def analyze_examples():
    """分析示例"""
    print("=" * 80)
    print("优化后的 Few-shot 示例分析")
    print("=" * 80)
    print()
    
    # 统计
    lines = IA_FEW_SHOT_EXAMPLES.strip().split('\n')
    example_count = len([l for l in lines if l.startswith('# ')])
    
    # 按类型统计
    valid_count = len([l for l in lines if 'Valid Example' in l])
    invalid_count = len([l for l in lines if 'Invalid Example' in l])
    mixed_count = len([l for l in lines if 'Mixed Example' in l])
    
    # Token 估算
    total_chars = len(IA_FEW_SHOT_EXAMPLES)
    estimated_tokens = count_tokens_estimate(IA_FEW_SHOT_EXAMPLES)
    
    print("【示例统计】")
    print(f"  总示例数: {example_count}")
    print(f"    - Valid: {valid_count}")
    print(f"    - Invalid: {invalid_count}")
    print(f"    - Mixed: {mixed_count}")
    print()
    
    print("【Token 估算】")
    print(f"  总字符数: {total_chars:,}")
    print(f"  估算 Tokens: {estimated_tokens:,}")
    print(f"  平均 Tokens/示例: {estimated_tokens // example_count}")
    print()
    
    # 提取每个示例
    print("【示例详情】")
    print()
    
    current_example = []
    example_num = 0
    
    for line in lines:
        if line.startswith('# '):
            if current_example:
                # 分析上一个示例
                example_text = '\n'.join(current_example)
                example_tokens = count_tokens_estimate(example_text)
                example_num += 1
                
                print(f"示例 {example_num}:")
                print(f"  类型: {current_example[0][2:]}")
                print(f"  字符数: {len(example_text)}")
                print(f"  估算 Tokens: {example_tokens}")
                print()
                
                current_example = []
            
            current_example.append(line)
        elif line.strip():
            current_example.append(line)
    
    # 最后一个示例
    if current_example:
        example_text = '\n'.join(current_example)
        example_tokens = count_tokens_estimate(example_text)
        example_num += 1
        
        print(f"示例 {example_num}:")
        print(f"  类型: {current_example[0][2:]}")
        print(f"  字符数: {len(example_text)}")
        print(f"  估算 Tokens: {example_tokens}")
        print()
    
    # 对比优化前
    print("=" * 80)
    print("【对比优化前】")
    print("=" * 80)
    print()
    
    print("优化前（3 个示例）:")
    print("  - 示例数: 3")
    print("  - 估算 Tokens: ~500")
    print("  - 覆盖: Valid(1), Invalid(1), Mixed(1)")
    print()
    
    print("优化后（6 个示例）:")
    print(f"  - 示例数: {example_count}")
    print(f"  - 估算 Tokens: ~{estimated_tokens}")
    print(f"  - 覆盖: Valid({valid_count}), Invalid({invalid_count}), Mixed({mixed_count})")
    print()
    
    # 计算差异
    old_tokens = 500
    token_change = estimated_tokens - old_tokens
    token_change_pct = token_change / old_tokens * 100
    
    print("差异:")
    print(f"  - Token 变化: {token_change:+,} ({token_change_pct:+.1f}%)")
    print(f"  - 示例数变化: +{example_count - 3}")
    print(f"  - 平均 Token/示例: {estimated_tokens // example_count} vs {old_tokens // 3}")
    print()
    
    # 优势
    print("=" * 80)
    print("【优化优势】")
    print("=" * 80)
    print()
    
    print("✓ 示例数量增加: 3 → 6（每类型 2 个）")
    print("✓ 格式简化: 去除冗余的状态和方法信息")
    print("✓ 判断逻辑清晰: 聚焦设备存在性")
    print("✓ 覆盖度提升: 单操作 + 多操作场景")
    
    if token_change < 0:
        print(f"✓ Token 消耗减少: {abs(token_change)} tokens ({abs(token_change_pct):.1f}%)")
    elif token_change < 50:
        print(f"✓ Token 消耗基本持平: {token_change:+} tokens ({token_change_pct:+.1f}%)")
    else:
        print(f"⚠ Token 消耗略微增加: {token_change:+} tokens ({token_change_pct:+.1f}%)")
        print("  但示例数量翻倍，覆盖度显著提升")
    
    print()
    
    # 建议
    print("=" * 80)
    print("【使用建议】")
    print("=" * 80)
    print()
    
    print("1. 运行实验验证效果:")
    print("   python code/ablation_study.py --experiment full_framework --sample_size 100")
    print()
    
    print("2. 查看性能统计:")
    print("   type code\\results\\ablation_full_framework_perf.json")
    print()
    
    print("3. 对比优化前后:")
    print("   python compare_fewshot_impact.py")
    print()
    
    print("4. 如果需要进一步减少 Token:")
    print("   - 每类型只保留 1 个示例（减少 50% Token）")
    print("   - 进一步简化输出格式")
    print("   - 使用更短的描述")
    print()
    
    print("=" * 80)

if __name__ == "__main__":
    analyze_examples()
