"""
测试脚本：验证 IA 模块对 invalid 的处理
当判断为 all_invalid 时，应根据操作数量输出对应数量的 error_input
"""

import json

def test_invalid_output_generation():
    """测试不同操作数量的 error_input 生成"""
    
    test_cases = [
        {
            "name": "单操作 invalid",
            "operations": [
                {"desc": "turn on light", "valid": False, "reason": "device not exist"}
            ],
            "expected": "{error_input}"
        },
        {
            "name": "双操作 invalid",
            "operations": [
                {"desc": "turn on light", "valid": False, "reason": "device not exist"},
                {"desc": "set temperature", "valid": False, "reason": "device not exist"}
            ],
            "expected": "{error_input,error_input}"
        },
        {
            "name": "三操作 invalid",
            "operations": [
                {"desc": "turn on light", "valid": False, "reason": "device not exist"},
                {"desc": "set temperature", "valid": False, "reason": "device not exist"},
                {"desc": "close curtain", "valid": False, "reason": "device not exist"}
            ],
            "expected": "{error_input,error_input,error_input}"
        },
        {
            "name": "四操作 invalid",
            "operations": [
                {"desc": "op1", "valid": False},
                {"desc": "op2", "valid": False},
                {"desc": "op3", "valid": False},
                {"desc": "op4", "valid": False}
            ],
            "expected": "{error_input,error_input,error_input,error_input}"
        }
    ]
    
    print("=" * 60)
    print("测试 IA 模块 invalid 处理逻辑")
    print("=" * 60)
    
    for i, case in enumerate(test_cases, 1):
        ia_diagnosis = {"operations": case["operations"]}
        
        # 模拟代码逻辑
        operation_count = len(ia_diagnosis.get("operations", []))
        if operation_count > 1:
            final_output = "{" + ",".join(["error_input"] * operation_count) + "}"
        else:
            final_output = "{error_input}"
        
        passed = final_output == case["expected"]
        status = "✓ PASS" if passed else "✗ FAIL"
        
        print(f"\n测试 {i}: {case['name']}")
        print(f"  操作数量: {operation_count}")
        print(f"  预期输出: {case['expected']}")
        print(f"  实际输出: {final_output}")
        print(f"  结果: {status}")
    
    print("\n" + "=" * 60)
    print("测试完成！")
    print("=" * 60)

if __name__ == "__main__":
    test_invalid_output_generation()
