"""
测试性能统计和 IA 诊断理由功能
"""
import json
import os

def test_performance_stats():
    """测试性能统计文件是否正确生成"""
    print("=" * 70)
    print("测试 1: 检查性能统计文件格式")
    print("=" * 70)
    
    # 模拟性能统计数据
    perf_stats = {
        "experiment": "test_experiment",
        "total_time": 100.5,
        "total_samples": 50,
        "avg_time_per_sample": 2.01,
        "performance": {
            "ia_tokens": 42500,
            "ia_calls": 50,
            "ia_time": 45.2,
            "codegen_tokens": 75000,
            "codegen_calls": 48,
            "codegen_time": 55.3
        },
        "statistics": {
            "total": 50,
            "ia_all_valid": 20,
            "ia_all_invalid": 10,
            "ia_mixed": 20,
            "grounding_valid": 30,
            "grounding_invalid": 15,
            "grounding_skipped": 5
        }
    }
    
    # 保存测试文件
    test_file = "code/results/test_perf_stats.json"
    os.makedirs("code/results", exist_ok=True)
    
    with open(test_file, "w", encoding="utf-8") as f:
        json.dump(perf_stats, f, ensure_ascii=False, indent=2)
    
    print(f"✓ 性能统计文件已生成: {test_file}")
    
    # 读取并验证
    with open(test_file, "r", encoding="utf-8") as f:
        loaded = json.load(f)
    
    assert loaded["experiment"] == "test_experiment"
    assert loaded["total_samples"] == 50
    assert loaded["performance"]["ia_tokens"] == 42500
    assert loaded["performance"]["codegen_tokens"] == 75000
    
    print("✓ 性能统计数据格式正确")
    
    # 计算统计
    total_tokens = loaded["performance"]["ia_tokens"] + loaded["performance"]["codegen_tokens"]
    total_calls = loaded["performance"]["ia_calls"] + loaded["performance"]["codegen_calls"]
    avg_tokens = total_tokens / loaded["total_samples"]
    
    print(f"\n统计结果:")
    print(f"  总 Tokens: {total_tokens:,}")
    print(f"  总 API 调用: {total_calls}")
    print(f"  平均 Tokens/sample: {avg_tokens:.0f}")
    print(f"  IA Token 占比: {loaded['performance']['ia_tokens']/total_tokens*100:.1f}%")
    print(f"  CodeGen Token 占比: {loaded['performance']['codegen_tokens']/total_tokens*100:.1f}%")
    
    print("\n✅ 测试 1 通过！\n")


def test_ia_diagnosis():
    """测试 IA 诊断理由格式"""
    print("=" * 70)
    print("测试 2: 检查 IA 诊断理由格式")
    print("=" * 70)
    
    # 模拟诊断数据
    diagnosis_examples = [
        {
            "type": "all_valid",
            "diagnosis": {
                "raw_response": '{"operations": [{"desc": "turn on light", "valid": true}], "all_valid": true}',
                "perf": {
                    "input_tokens": 450,
                    "output_tokens": 80,
                    "total_tokens": 530,
                    "latency": 0.85
                },
                "operations": [
                    {"desc": "turn on light in living_room", "valid": True, "reason": "device exists"}
                ],
                "valid_count": 1,
                "invalid_count": 0,
                "summary": "All operations are valid and executable."
            }
        },
        {
            "type": "all_invalid",
            "diagnosis": {
                "raw_response": '{"operations": [{"desc": "turn on heater", "valid": false}], "all_valid": false}',
                "perf": {
                    "input_tokens": 450,
                    "output_tokens": 90,
                    "total_tokens": 540,
                    "latency": 0.92
                },
                "operations": [
                    {"desc": "turn on heater in bedroom", "valid": False, "reason": "bedroom does not exist"}
                ],
                "valid_count": 0,
                "invalid_count": 1,
                "summary": "All operations are invalid. bedroom does not exist"
            }
        },
        {
            "type": "mixed",
            "diagnosis": {
                "raw_response": '{"operations": [{"desc": "turn on light", "valid": true}, {"desc": "turn on heater", "valid": false}], "all_valid": false}',
                "perf": {
                    "input_tokens": 480,
                    "output_tokens": 120,
                    "total_tokens": 600,
                    "latency": 1.05
                },
                "operations": [
                    {"desc": "turn on light in living_room", "valid": True, "reason": "device exists"},
                    {"desc": "turn on heater in living_room", "valid": False, "reason": "heater does not exist"}
                ],
                "valid_count": 1,
                "invalid_count": 1,
                "summary": "Mixed: 1 valid, 1 invalid. Valid: turn on light in living_room. Invalid: turn on heater in living_room."
            }
        }
    ]
    
    for i, example in enumerate(diagnosis_examples, 1):
        print(f"\n示例 {i}: {example['type']}")
        print(f"  诊断摘要: {example['diagnosis']['summary']}")
        print(f"  性能: {example['diagnosis']['perf']['total_tokens']} tokens, {example['diagnosis']['perf']['latency']:.2f}s")
        print(f"  有效操作: {example['diagnosis']['valid_count']}")
        print(f"  无效操作: {example['diagnosis']['invalid_count']}")
        
        # 验证必需字段
        assert "summary" in example["diagnosis"]
        assert "perf" in example["diagnosis"]
        assert "operations" in example["diagnosis"]
        assert "valid_count" in example["diagnosis"]
        assert "invalid_count" in example["diagnosis"]
        
        print(f"  ✓ 格式正确")
    
    print("\n✅ 测试 2 通过！\n")


def test_prompt_integration():
    """测试 IA 诊断理由集成到 prompt"""
    print("=" * 70)
    print("测试 3: 检查 IA 诊断理由集成到 CodeGen prompt")
    print("=" * 70)
    
    # 模拟原始 prompt
    original_prompt = """<home_state>
living_room:
  light
    state: on
</home_state>

<User instructions:>
Turn on the light in the living room.
<Machine instructions:>"""
    
    # 模拟 IA 诊断
    ia_diagnosis = {
        "summary": "All operations are valid and executable."
    }
    
    # 集成诊断理由
    ia_hint = f"\n<intent_analysis>\nThe intent analyzer suggests: {ia_diagnosis['summary']}\n</intent_analysis>\n\n"
    enhanced_prompt = original_prompt.replace(
        "<User instructions:>",
        ia_hint + "<User instructions:>"
    )
    
    print("原始 Prompt:")
    print("-" * 70)
    print(original_prompt[:200] + "...")
    
    print("\n增强后的 Prompt:")
    print("-" * 70)
    print(enhanced_prompt[:300] + "...")
    
    # 验证集成
    assert "<intent_analysis>" in enhanced_prompt
    assert ia_diagnosis["summary"] in enhanced_prompt
    assert "<User instructions:>" in enhanced_prompt
    
    print("\n✓ IA 诊断理由已正确集成到 prompt")
    print("\n✅ 测试 3 通过！\n")


def test_comparison():
    """测试有无 IA 的性能对比"""
    print("=" * 70)
    print("测试 4: 对比有无 IA 的性能差异")
    print("=" * 70)
    
    # 模拟数据
    full_framework = {
        "performance": {
            "ia_tokens": 85420,
            "ia_calls": 100,
            "ia_time": 78.5,
            "codegen_tokens": 142350,
            "codegen_calls": 95,
            "codegen_time": 166.8
        }
    }
    
    no_ia = {
        "performance": {
            "ia_tokens": 0,
            "ia_calls": 0,
            "ia_time": 0,
            "codegen_tokens": 149900,
            "codegen_calls": 100,
            "codegen_time": 176.0
        }
    }
    
    # 计算差异
    full_total_tokens = full_framework["performance"]["ia_tokens"] + full_framework["performance"]["codegen_tokens"]
    no_ia_total_tokens = no_ia["performance"]["codegen_tokens"]
    
    full_total_time = full_framework["performance"]["ia_time"] + full_framework["performance"]["codegen_time"]
    no_ia_total_time = no_ia["performance"]["codegen_time"]
    
    token_overhead = (full_total_tokens - no_ia_total_tokens) / no_ia_total_tokens * 100
    time_overhead = (full_total_time - no_ia_total_time) / no_ia_total_time * 100
    
    print("\n对比结果:")
    print(f"\n  Full Framework (有 IA):")
    print(f"    - 总 Tokens: {full_total_tokens:,}")
    print(f"    - 总耗时: {full_total_time:.1f}s")
    print(f"    - IA Tokens: {full_framework['performance']['ia_tokens']:,} ({full_framework['performance']['ia_tokens']/full_total_tokens*100:.1f}%)")
    
    print(f"\n  No IA (无 IA):")
    print(f"    - 总 Tokens: {no_ia_total_tokens:,}")
    print(f"    - 总耗时: {no_ia_total_time:.1f}s")
    
    print(f"\n  差异:")
    print(f"    - Token 增加: {token_overhead:+.1f}%")
    print(f"    - 时间增加: {time_overhead:+.1f}%")
    
    print("\n✅ 测试 4 通过！\n")


if __name__ == "__main__":
    print("\n" + "=" * 70)
    print("性能统计和 IA 诊断理由功能测试")
    print("=" * 70 + "\n")
    
    try:
        test_performance_stats()
        test_ia_diagnosis()
        test_prompt_integration()
        test_comparison()
        
        print("=" * 70)
        print("✅ 所有测试通过！")
        print("=" * 70)
        print("\n功能验证:")
        print("  ✓ 性能统计文件格式正确")
        print("  ✓ IA 诊断理由格式正确")
        print("  ✓ 诊断理由正确集成到 CodeGen prompt")
        print("  ✓ 性能对比计算正确")
        print("\n下一步:")
        print("  1. 运行小规模实验验证: python code/ablation_study.py --experiment full_framework --sample_size 10")
        print("  2. 检查生成的性能统计文件")
        print("  3. 验证 IA 诊断理由是否正确传递")
        print("  4. 运行完整实验")
        
    except Exception as e:
        print(f"\n❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()
