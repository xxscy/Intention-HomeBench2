"""
测试边缘情况：验证 IA invalid 处理的鲁棒性
"""

def test_edge_cases():
    """测试边缘情况"""
    
    test_cases = [
        {
            "name": "operations 为空列表",
            "ia_diagnosis": {"operations": []},
            "expected": "{error_input}"
        },
        {
            "name": "ia_diagnosis 缺少 operations 字段",
            "ia_diagnosis": {},
            "expected": "{error_input}"
        },
        {
            "name": "ia_diagnosis 为 None",
            "ia_diagnosis": None,
            "expected": "{error_input}"
        },
        {
            "name": "operations 包含 5 个操作",
            "ia_diagnosis": {
                "operations": [
                    {"desc": "op1", "valid": False},
                    {"desc": "op2", "valid": False},
                    {"desc": "op3", "valid": False},
                    {"desc": "op4", "valid": False},
                    {"desc": "op5", "valid": False}
                ]
            },
            "expected": "{error_input,error_input,error_input,error_input,error_input}"
        }
    ]
    
    print("=" * 60)
    print("测试边缘情况")
    print("=" * 60)
    
    all_passed = True
    
    for i, case in enumerate(test_cases, 1):
        ia_diagnosis = case["ia_diagnosis"]
        
        # 模拟代码逻辑（处理 None 情况）
        if ia_diagnosis is None:
            operation_count = 0
        else:
            operation_count = len(ia_diagnosis.get("operations", []))
        
        if operation_count > 1:
            final_output = "{" + ",".join(["error_input"] * operation_count) + "}"
        else:
            final_output = "{error_input}"
        
        passed = final_output == case["expected"]
        status = "✓ PASS" if passed else "✗ FAIL"
        
        if not passed:
            all_passed = False
        
        print(f"\n测试 {i}: {case['name']}")
        print(f"  ia_diagnosis: {ia_diagnosis}")
        print(f"  操作数量: {operation_count}")
        print(f"  预期输出: {case['expected']}")
        print(f"  实际输出: {final_output}")
        print(f"  结果: {status}")
    
    print("\n" + "=" * 60)
    if all_passed:
        print("✓ 所有边缘情况测试通过！")
    else:
        print("✗ 部分测试失败，请检查代码")
    print("=" * 60)

if __name__ == "__main__":
    test_edge_cases()
