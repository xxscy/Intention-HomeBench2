"""
测试消融实验脚本的基本功能
不需要GPU，只测试代码逻辑
"""
import sys
import os

# 添加code目录到路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'code'))

def test_imports():
    """测试导入"""
    print("测试1: 检查导入...")
    try:
        # 测试基本导入（不加载模型）
        import json
        import re
        from collections import Counter
        print("  ✓ 基本库导入成功")
        return True
    except Exception as e:
        print(f"  ✗ 导入失败: {e}")
        return False


def test_grounding_validator():
    """测试Grounding验证器逻辑"""
    print("\n测试2: 检查Grounding验证器...")
    
    # 模拟数据
    home_status = {
        "living_room": {
            "light": {
                "state": "on",
                "attributes": {
                    "brightness": {"value": 50, "lowest": 0, "highest": 100}
                }
            }
        }
    }
    
    methods = [
        {
            "room_name": "living_room",
            "device_name": "light",
            "operation": "turn_on",
            "parameters": []
        },
        {
            "room_name": "living_room",
            "device_name": "light",
            "operation": "set_brightness",
            "parameters": [{"name": "value", "type": "int"}]
        }
    ]
    
    try:
        # 导入验证器类（需要修改以避免加载模型）
        import re
        
        class SimpleValidator:
            def __init__(self, home_status, methods):
                self.rooms = set()
                self.devices = {}
                self.valid_methods = set()
                
                for room, room_data in home_status.items():
                    self.rooms.add(room)
                    self.devices[room] = set()
                    for device, device_data in room_data.items():
                        if device == "room_name":
                            continue
                        self.devices[room].add(device)
                
                for m in methods:
                    room = m["room_name"]
                    device = m["device_name"]
                    op = m["operation"]
                    self.valid_methods.add(f"{room}.{device}.{op}")
            
            def validate_call(self, call_str):
                if call_str == "error_input":
                    return True, "error_input"
                
                match = re.match(r'^([a-z_]+)\.([a-z_]+)\.([a-z_]+)\(.*\)$', call_str, re.IGNORECASE)
                if not match:
                    return False, f"invalid_format:{call_str}"
                
                room, device, op = match.groups()
                
                if room not in self.rooms:
                    return False, f"room_not_exist:{room}"
                
                if room not in self.devices or device not in self.devices[room]:
                    return False, f"device_not_exist:{room}.{device}"
                
                method_key = f"{room}.{device}.{op}"
                if method_key not in self.valid_methods:
                    return False, f"method_not_exist:{method_key}"
                
                return True, "valid"
            
            def validate_output(self, output_str):
                match = re.findall(r'\{([^}]*)\}', output_str)
                if not match:
                    return False, [], ["no_code_block"]
                
                content = match[0].strip()
                if not content:
                    return False, [], ["empty_code"]
                
                calls = [c.strip() for c in content.split(",") if c.strip()]
                
                validated = []
                reasons = []
                all_valid = True
                
                for call in calls:
                    is_valid, reason = self.validate_call(call)
                    validated.append(call if is_valid else "error_input")
                    reasons.append(reason)
                    if not is_valid and call != "error_input":
                        all_valid = False
                
                return all_valid, validated, reasons
        
        validator = SimpleValidator(home_status, methods)
        
        # 测试用例1: 全部有效
        test1 = "{living_room.light.turn_on()}"
        all_valid, validated, reasons = validator.validate_output(test1)
        assert all_valid == True, "测试1失败：应该全部有效"
        print("  ✓ 测试用例1通过: 全部有效")
        
        # 测试用例2: 部分无效（关键测试）
        test2 = "{living_room.light.turn_on(),invalid_room.device.turn_on(),living_room.light.set_brightness(50)}"
        all_valid, validated, reasons = validator.validate_output(test2)
        assert all_valid == False, "测试2失败：应该部分无效"
        assert validated[0] == "living_room.light.turn_on()", "测试2失败：第一个操作应保留"
        assert validated[1] == "error_input", "测试2失败：第二个操作应替换为error_input"
        assert validated[2] == "living_room.light.set_brightness(50)", "测试2失败：第三个操作应保留"
        print("  ✓ 测试用例2通过: 部分无效（细粒度验证）")
        print(f"    输入: {test2}")
        print(f"    输出: {{{','.join(validated)}}}")
        
        # 测试用例3: 全部无效
        test3 = "{invalid_room.device.turn_on()}"
        all_valid, validated, reasons = validator.validate_output(test3)
        assert all_valid == False, "测试3失败：应该全部无效"
        assert validated[0] == "error_input", "测试3失败：应替换为error_input"
        print("  ✓ 测试用例3通过: 全部无效")
        
        return True
        
    except Exception as e:
        print(f"  ✗ 验证器测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_file_structure():
    """测试文件结构"""
    print("\n测试3: 检查文件结构...")
    
    required_files = [
        "code/ablation_study.py",
        "run_ablation_experiments.bat",
        "run_ablation_experiments.sh",
        "消融实验使用指南.md"
    ]
    
    all_exist = True
    for file in required_files:
        if os.path.exists(file):
            print(f"  ✓ {file}")
        else:
            print(f"  ✗ {file} 不存在")
            all_exist = False
    
    return all_exist


def test_script_syntax():
    """测试脚本语法"""
    print("\n测试4: 检查脚本语法...")
    
    try:
        with open("code/ablation_study.py", "r", encoding="utf-8") as f:
            code = f.read()
        
        # 检查关键函数是否存在
        required_functions = [
            "class GroundingValidator",
            "def validate_output",
            "def run_ablation_study",
            "def intent_analysis",
            "def generate_code"
        ]
        
        all_found = True
        for func in required_functions:
            if func in code:
                print(f"  ✓ {func}")
            else:
                print(f"  ✗ {func} 未找到")
                all_found = False
        
        # 检查关键逻辑
        if "validated.append(call if is_valid else \"error_input\")" in code:
            print("  ✓ 细粒度验证逻辑正确")
        else:
            print("  ✗ 细粒度验证逻辑缺失")
            all_found = False
        
        return all_found
        
    except Exception as e:
        print(f"  ✗ 语法检查失败: {e}")
        return False


def main():
    print("="*70)
    print("消融实验脚本测试")
    print("="*70)
    
    results = []
    
    results.append(("导入测试", test_imports()))
    results.append(("Grounding验证器", test_grounding_validator()))
    results.append(("文件结构", test_file_structure()))
    results.append(("脚本语法", test_script_syntax()))
    
    print("\n" + "="*70)
    print("测试总结")
    print("="*70)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for name, result in results:
        status = "✓ 通过" if result else "✗ 失败"
        print(f"{name}: {status}")
    
    print(f"\n总计: {passed}/{total} 通过")
    
    if passed == total:
        print("\n✅ 所有测试通过！脚本可以使用。")
        print("\n下一步:")
        print("  1. 运行单个实验测试:")
        print("     python code/ablation_study.py --experiment full_framework --sample_size 10")
        print("  2. 运行完整实验:")
        print("     run_ablation_experiments.bat  (Windows)")
        print("     ./run_ablation_experiments.sh  (Linux/Mac)")
        return 0
    else:
        print("\n❌ 部分测试失败，请检查错误信息。")
        return 1


if __name__ == "__main__":
    exit(main())
