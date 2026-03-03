"""
两阶段实验测试脚本 (带意图分析模块)
Stage 1: Intention Analysis (IA) - 意图分析与可行性检查
Stage 2: Code Generation - 代码生成

实验设计：
- 对照组 (Baseline): 直接生成代码 (使用 gpt_test.py)
- 实验组 (Ours): 先意图分析，再生成代码 (本脚本)
"""
import json
import os
import re
from tqdm import tqdm
from openai import OpenAI

# ============================================
# 1. API 配置
# ============================================
API_CONFIGS = {
    "default": {
        "api_key": "sk-iNPFkz9hb4QfwuqWbVBh6YoEbBrvv4yyBs5UYEFfPNbc3KeK",
        "base_url": "https://ai.nengyongai.cn/v1"
    },
    "deepseek": {
        "api_key": "your-deepseek-api-key",
        "base_url": "https://api.deepseek.com/v1"
    },
    "openai": {
        "api_key": "your-openai-api-key",
        "base_url": "https://api.openai.com/v1"
    }
}

def get_client(provider="default"):
    config = API_CONFIGS.get(provider, API_CONFIGS["default"])
    return OpenAI(api_key=config["api_key"], base_url=config["base_url"])

client = get_client("default")

# ============================================
# 2. Stage 1: 意图分析 Prompt 模板
# ============================================
IA_SYSTEM_PROMPT = """You are an expert in smart home intention analysis. Your goal is NOT to generate code, but to analyze the feasibility of the user's instruction based on the current home state.

You must carefully check if each requested operation is valid by verifying:
1. Does the target Room exist?
2. Does the target Device exist in that Room?
3. Does the Device support the requested Attribute/Action?

For EACH operation in the instruction, you must perform this grounding check."""

IA_USER_PROMPT_TEMPLATE = """Analyze the following user instruction based on the home state.

<Home State>
{home_state}
</Home State>

<Available Methods>
{methods}
</Available Methods>

<User Instruction>
{user_instruction}
</User Instruction>

Analysis Steps:
1. Extract Targets: Identify ALL target Room(s), Device(s), and Attribute(s)/Action(s) mentioned by the user.
2. Grounding Check: For EACH target, verify:
   - Does the Room exist in <Home State>?
   - Does the Device exist in that Room?
   - Does the Device support the requested Attribute/Action in <Available Methods>?
3. Feasibility Conclusion:
   - "Valid": ALL operations can be executed.
   - "Invalid": ALL operations are invalid (devices/attributes don't exist).
   - "Mixed": Some operations are valid, some are invalid.

Output in JSON format:
{{
  "analysis": [
    {{
      "operation": "description of operation 1",
      "room": "room_name",
      "device": "device_name", 
      "action": "action_name",
      "room_exists": true/false,
      "device_exists": true/false,
      "action_supported": true/false,
      "is_valid": true/false
    }}
  ],
  "status": "Valid" | "Invalid" | "Mixed",
  "valid_operations": ["list of valid operation descriptions"],
  "invalid_operations": ["list of invalid operation descriptions with reasons"],
  "sanitized_instruction": "Only the valid parts of the instruction (empty if all invalid)"
}}

IMPORTANT: Output ONLY the JSON, no other text."""


# ============================================
# 3. Stage 2: 代码生成 Prompt 模板
# ============================================
CODE_GEN_SYSTEM_PROMPT = """You are 'Al', a helpful AI Assistant that controls the devices in a house. Complete the following task as instructed with the information provided only. The current status of the device and the methods it possesses are provided below, please only use the methods provided. Only output machine instructions and enclose them in {}."""

CODE_GEN_USER_PROMPT_TEMPLATE = """<home_state>
The following provides the status of all devices in each room of the current household, the adjustable attributes of each device, and the threshold values for adjustable attributes:
{home_state}
</home_state>

<device_method>
The following provides the methods to control each device in the current household:
{methods}
</device_method>
{few_shot_section}
-------------------------------
Here are the user instructions you need to reply to.
<User instructions:>
{user_instruction}
<Machine instructions:>"""


# ============================================
# 4. 数据处理函数
# ============================================
def chang_json2str(state, methods):
    """将 JSON 格式的家居状态和方法转换为字符串"""
    state_str = ""
    for room in state.keys():
        state_str += room + ":\n"
        if room == "VacuumRobot":
            state_str += "  state: " + state[room]["state"] + "\n"
            for attribute in state[room]["attributes"].keys():
                state_str += "  " + attribute + ": " + str(state[room]["attributes"][attribute]["value"])
                if "options" in state[room]["attributes"][attribute].keys():
                    state_str += " (options" + str(state[room]["attributes"][attribute]["options"]) + ")\n"
                elif "lowest" in state[room]["attributes"][attribute].keys():
                    state_str += " (range: " + str(state[room]["attributes"][attribute]["lowest"]) + " - " + str(state[room]["attributes"][attribute]["highest"]) + ")\n"
                else:
                    state_str += "\n"
        else:
            for device in state[room].keys():
                if device == "room_name":
                    continue
                else:
                    state_str += "  " + device + "\n"
                    state_str += "    state: " + state[room][device]["state"] + "\n"
                    for attribute in state[room][device]["attributes"].keys():
                        state_str += "    " + attribute + ": " + str(state[room][device]["attributes"][attribute]["value"])
                        if "options" in state[room][device]["attributes"][attribute].keys():
                            state_str += " (options" + str(state[room][device]["attributes"][attribute]["options"]) + ")\n"
                        elif "lowest" in state[room][device]["attributes"][attribute].keys():
                            state_str += " (range: " + str(state[room][device]["attributes"][attribute]["lowest"]) + " - " + str(state[room][device]["attributes"][attribute]["highest"]) + ")\n"
                        else:
                            state_str += "\n"

    method_str = ""
    for method in methods:
        if method["room_name"] == "None":
            method_str += method["device_name"] + "." + method["operation"] + "("
        else:
            method_str += method["room_name"] + "." + method["device_name"] + "." + method["operation"] + "("
        if len(method["parameters"]) > 0:
            for parameter in method["parameters"]:
                method_str += parameter["name"] + ":" + parameter["type"] + ","
            method_str = method_str[:-1]
        method_str += ");\n"
    return state_str, method_str


# ============================================
# 5. 数据集类
# ============================================
class HomeAssistantDatasetIA:
    def __init__(self, use_few_shot=False, few_shot_num=4):
        """
        初始化数据集，保留原始结构用于两阶段处理
        
        Args:
            use_few_shot: 是否使用 few-shot 示例
            few_shot_num: few-shot 示例数量 (1-5)
        """
        current_dir = os.path.dirname(os.path.abspath(__file__))
        dataset_dir = os.path.join(current_dir, "..", "dataset")
        
        # 读取 few-shot 示例
        self.few_shot_examples = ""
        if use_few_shot:
            shot_files = {
                1: "one_shot.txt",
                2: "two_shot.txt", 
                3: "three_shot.txt",
                4: "four_shot.txt",
                5: "five_shot.txt"
            }
            shot_file = shot_files.get(few_shot_num, "four_shot.txt")
            shot_path = os.path.join(current_dir, shot_file)
            if os.path.exists(shot_path):
                with open(shot_path, "r", encoding="utf-8") as f:
                    self.few_shot_examples = f.read()
        
        # 读取测试数据
        test_data_path = os.path.join(dataset_dir, "test_data.jsonl")
        with open(test_data_path, "r", encoding="utf-8") as f:
            lines = f.readlines()
        
        # 读取环境状态
        home_status_path = os.path.join(dataset_dir, "home_status_method.jsonl")
        with open(home_status_path, "r", encoding="utf-8") as f:
            lines_home = f.readlines()
        
        home_status = {}
        for line in lines_home:
            data = json.loads(line)
            home_status[data["home_id"]] = {
                "home_status": data["home_status"], 
                "method": data["method"]
            }
        
        # 构建数据集
        self.data = []
        for i in range(len(lines)):
            case = json.loads(lines[i])
            home_id = case["home_id"]
            
            # 转换为字符串格式
            state_str, method_str = chang_json2str(
                home_status[home_id]["home_status"], 
                home_status[home_id]["method"]
            )
            
            self.data.append({
                "id": case.get("id", f"item_{i}"),
                "user_instruction": case["input"],  # 原始用户指令
                "home_state_str": state_str,        # 家居状态字符串
                "method_str": method_str,           # 可用方法字符串
                "expected_output": case["output"],  # 期望输出
                "type": case.get("type", "unknown"),
                "home_id": home_id,
                "few_shot_examples": self.few_shot_examples  # few-shot 示例
            })

    def __len__(self):
        return len(self.data)

    def __getitem__(self, idx):
        return self.data[idx]


# ============================================
# 6. Stage 1: 意图分析
# ============================================
def intention_analysis(client, model_name, user_instruction, home_state_str, method_str):
    """
    Stage 1: 意图分析
    返回: {"status": "Valid/Invalid/Mixed", "sanitized_instruction": "...", ...}
    """
    ia_prompt = IA_USER_PROMPT_TEMPLATE.format(
        home_state=home_state_str,
        methods=method_str,
        user_instruction=user_instruction
    )
    
    try:
        response = client.chat.completions.create(
            model=model_name,
            messages=[
                {"role": "system", "content": IA_SYSTEM_PROMPT},
                {"role": "user", "content": ia_prompt}
            ],
            temperature=0.0,
            max_tokens=2048
        )
        
        response_text = response.choices[0].message.content
        
        # 尝试解析 JSON
        # 处理可能的 markdown 代码块
        if "```json" in response_text:
            response_text = response_text.split("```json")[1].split("```")[0]
        elif "```" in response_text:
            response_text = response_text.split("```")[1].split("```")[0]
        
        result = json.loads(response_text.strip())
        return result
        
    except json.JSONDecodeError as e:
        # JSON 解析失败，返回默认值（视为 Valid，让 Stage 2 处理）
        return {
            "status": "Valid",
            "sanitized_instruction": user_instruction,
            "error": f"JSON parse error: {str(e)}",
            "raw_response": response_text if 'response_text' in locals() else ""
        }
    except Exception as e:
        return {
            "status": "Valid",
            "sanitized_instruction": user_instruction,
            "error": f"API error: {str(e)}"
        }


# ============================================
# 7. Stage 2: 代码生成
# ============================================
def generate_code(client, model_name, user_instruction, home_state_str, method_str, few_shot_examples=""):
    """
    Stage 2: 代码生成
    
    Args:
        few_shot_examples: few-shot 示例文本
    
    返回: 生成的代码字符串
    """
    # 构建 few-shot 部分
    few_shot_section = ""
    if few_shot_examples:
        few_shot_section = f"\n\n<examples>\nHere are some examples of user instructions and machine instructions:\n{few_shot_examples}\n</examples>\n"
    
    code_prompt = CODE_GEN_USER_PROMPT_TEMPLATE.format(
        home_state=home_state_str,
        methods=method_str,
        few_shot_section=few_shot_section,
        user_instruction=user_instruction
    )
    
    try:
        response = client.chat.completions.create(
            model=model_name,
            messages=[
                {"role": "system", "content": CODE_GEN_SYSTEM_PROMPT},
                {"role": "user", "content": code_prompt}
            ],
            temperature=0.0,
            max_tokens=1024
        )
        return response.choices[0].message.content
    except Exception as e:
        return f"{{error_call: {str(e)}}}"


# ============================================
# 8. 两阶段测试主函数
# ============================================
def test_with_ia(
    model_name="gpt-4o-mini",
    output_file="ia_result.json",
    max_samples=None,
    provider="default",
    save_ia_details=True,  # 是否保存意图分析的详细结果
    use_few_shot=False,    # 是否使用 few-shot
    few_shot_num=4         # few-shot 数量
):
    """
    带意图分析模块的两阶段测试
    
    Args:
        model_name: 模型名称
        output_file: 结果保存文件名
        max_samples: 最大测试样本数
        provider: API 提供商
        save_ia_details: 是否保存 IA 阶段的详细分析结果
        use_few_shot: 是否使用 few-shot (仅用于 Stage 2 代码生成)
        few_shot_num: few-shot 示例数量 (1-5)
    """
    api_client = get_client(provider)
    dataset = HomeAssistantDatasetIA(use_few_shot=use_few_shot, few_shot_num=few_shot_num)
    results = []
    ia_details = []  # 保存意图分析的详细结果
    
    # 统计数据
    stats = {
        "total": 0,
        "valid_count": 0,
        "invalid_count": 0,
        "mixed_count": 0,
        "ia_error_count": 0
    }
    
    total_samples = len(dataset) if max_samples is None else min(max_samples, len(dataset))
    
    print("=" * 60)
    print("两阶段实验测试 (带意图分析模块)")
    print("=" * 60)
    print(f"模型: {model_name}")
    print(f"API 提供商: {provider}")
    print(f"Few-shot: {use_few_shot} (num={few_shot_num if use_few_shot else 0})")
    print(f"测试样本数: {total_samples}")
    print("=" * 60)
    print("\n流程: User Instruction → [Stage 1: IA] → [Stage 2: Code Gen] → Output\n")
    
    for i in tqdm(range(total_samples), desc="Testing with IA"):
        item = dataset[i]
        stats["total"] += 1
        
        user_instruction = item["user_instruction"]
        home_state_str = item["home_state_str"]
        method_str = item["method_str"]
        expected = item["expected_output"]
        
        # ========== Stage 1: 意图分析 ==========
        ia_result = intention_analysis(
            api_client, model_name,
            user_instruction, home_state_str, method_str
        )
        
        status = ia_result.get("status", "Valid")
        
        # 记录统计
        if "error" in ia_result:
            stats["ia_error_count"] += 1
        if status == "Valid":
            stats["valid_count"] += 1
        elif status == "Invalid":
            stats["invalid_count"] += 1
        elif status == "Mixed":
            stats["mixed_count"] += 1
        
        # 获取 few-shot 示例
        few_shot_examples = item.get("few_shot_examples", "")
        
        # ========== Stage 2: 策略执行 ==========
        if status == "Invalid":
            # 策略 A: 全部无效，直接返回 error_input
            final_output = "{error_input}"
            
        elif status == "Mixed":
            # 策略 B: 混合指令，生成有效部分的代码 + 无效部分的 error_input
            sanitized = ia_result.get("sanitized_instruction", "")
            valid_ops = ia_result.get("valid_operations", [])
            invalid_ops = ia_result.get("invalid_operations", [])
            
            if sanitized and sanitized.strip():
                # 生成有效部分的代码
                valid_code = generate_code(
                    api_client, model_name,
                    sanitized, home_state_str, method_str,
                    few_shot_examples=few_shot_examples
                )
                # 组合输出：有效代码 + error_input（对应无效操作数量）
                error_parts = ",".join(["error_input"] * len(invalid_ops))
                if error_parts:
                    # 提取 valid_code 中的内容
                    code_match = re.findall(r'\{(.*?)\}', valid_code.replace("\n", ""))
                    if code_match:
                        final_output = "{" + ",".join(code_match) + "," + error_parts + "}"
                    else:
                        final_output = "{" + error_parts + "}"
                else:
                    final_output = valid_code
            else:
                # 没有有效指令，全部返回 error_input
                final_output = "{error_input}"
                
        else:  # Valid
            # 策略 C: 全部有效，正常生成代码
            final_output = generate_code(
                api_client, model_name,
                user_instruction, home_state_str, method_str,
                few_shot_examples=few_shot_examples
            )
        
        # 保存结果
        result_item = {
            "id": item["id"],
            "generated": final_output,
            "expected": expected,
            "type": item["type"],
            "ia_status": status  # 记录 IA 判断结果
        }
        results.append(result_item)
        
        # 保存 IA 详细结果
        if save_ia_details:
            ia_details.append({
                "id": item["id"],
                "type": item["type"],
                "user_instruction": user_instruction,
                "ia_result": ia_result,
                "final_output": final_output,
                "expected": expected
            })
        
        # 每 100 条保存一次
        if (i + 1) % 100 == 0:
            with open(output_file, "w", encoding="utf-8") as f:
                for r in results:
                    f.write(json.dumps(r, ensure_ascii=False) + "\n")
            print(f"\n已保存 {i + 1} 条结果")

    # 最终保存
    with open(output_file, "w", encoding="utf-8") as f:
        for r in results:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    
    # 保存 IA 详细结果
    if save_ia_details:
        ia_details_file = output_file.replace(".json", "_ia_details.json")
        with open(ia_details_file, "w", encoding="utf-8") as f:
            json.dump(ia_details, f, indent=2, ensure_ascii=False)
        print(f"IA 详细结果已保存至: {ia_details_file}")
    
    # 输出统计
    print("\n" + "=" * 60)
    print("Stage 1 (意图分析) 统计")
    print("=" * 60)
    print(f"总样本数: {stats['total']}")
    print(f"Valid (全部有效): {stats['valid_count']} ({stats['valid_count']/stats['total']*100:.1f}%)")
    print(f"Invalid (全部无效): {stats['invalid_count']} ({stats['invalid_count']/stats['total']*100:.1f}%)")
    print(f"Mixed (混合): {stats['mixed_count']} ({stats['mixed_count']/stats['total']*100:.1f}%)")
    print(f"IA 解析错误: {stats['ia_error_count']}")
    print("=" * 60)
    print(f"\n测试完成！结果已保存至: {output_file}")
    
    return results, stats


# ============================================
# 9. 主程序入口
# ============================================
if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Two-Stage Test with Intention Analysis Module")
    parser.add_argument("--model", type=str, default="gpt-4o-mini",
                        help="模型名称: gpt-4o-mini, gpt-4o, deepseek-v3")
    parser.add_argument("--output", type=str, default="ia_result.json",
                        help="结果保存文件名")
    parser.add_argument("--max_samples", type=int, default=None,
                        help="最大测试样本数")
    parser.add_argument("--provider", type=str, default="default",
                        help="API 提供商: default, deepseek, openai")
    parser.add_argument("--no_ia_details", action="store_true",
                        help="不保存 IA 详细结果")
    parser.add_argument("--few_shot", action="store_true",
                        help="是否使用 few-shot (仅用于 Stage 2 代码生成)")
    parser.add_argument("--shot_num", type=int, default=4,
                        help="Few-shot 示例数量 (1-5)")
    
    args = parser.parse_args()
    
    # 确保 results 目录存在
    current_dir = os.path.dirname(os.path.abspath(__file__))
    results_dir = os.path.join(current_dir, "results")
    os.makedirs(results_dir, exist_ok=True)
    
    # 输出文件保存到 results 目录
    output_path = os.path.join(results_dir, args.output)
    
    test_with_ia(
        model_name=args.model,
        output_file=output_path,
        max_samples=args.max_samples,
        provider=args.provider,
        save_ia_details=not args.no_ia_details,
        use_few_shot=args.few_shot,
        few_shot_num=args.shot_num
    )


