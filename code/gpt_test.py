"""
多模型 API 测试脚本
用于 HomeBench 智能家居控制任务
支持: GPT-4o, GPT-4o-mini, o1-mini, DeepSeek-V3, DeepSeek-R1 等
"""
import json
import os
from tqdm import tqdm
from openai import OpenAI

# ============================================
# 1. API 配置
# ============================================
# 不同 API 提供商的配置
API_CONFIGS = {
    # 中转服务（你当前使用的）
    "default": {
        "api_key": "sk-iNPFkz9hb4QfwuqWbVBh6YoEbBrvv4yyBs5UYEFfPNbc3KeK",
        "base_url": "https://ai.nengyongai.cn/v1"
    },
    # DeepSeek 官方 API
    "deepseek": {
        "api_key": "your-deepseek-api-key",  # 替换为你的 DeepSeek API Key
        "base_url": "https://api.deepseek.com/v1"
    },
    # OpenAI 官方 API
    "openai": {
        "api_key": "your-openai-api-key",
        "base_url": "https://api.openai.com/v1"
    }
}

# 模型名称映射（方便使用简称）
MODEL_ALIASES = {
    "deepseek-v3": "deepseek-chat",      # DeepSeek-V3 的实际模型名
    "deepseek-r1": "deepseek-reasoner",  # DeepSeek-R1 的实际模型名
    "gpt4o": "gpt-4o",
    "gpt4o-mini": "gpt-4o-mini",
}

def get_client(provider="default"):
    """获取指定提供商的 API 客户端"""
    config = API_CONFIGS.get(provider, API_CONFIGS["default"])
    return OpenAI(
        api_key=config["api_key"],
        base_url=config["base_url"]
    )

# 默认使用中转服务
client = get_client("default")

# ============================================
# 2. 数据处理函数 (从 model_test.py 复制)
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
        method_str += ");"
    return state_str, method_str


# ============================================
# 3. 数据集类
# ============================================
class HomeAssistantDataset:
    def __init__(self, use_few_shot=False, few_shot_num=4):
        """
        初始化数据集
        Args:
            use_few_shot: 是否使用 few-shot 示例
            few_shot_num: few-shot 示例数量 (1-5)
        """
        # 获取当前脚本所在目录
        current_dir = os.path.dirname(os.path.abspath(__file__))
        dataset_dir = os.path.join(current_dir, "..", "dataset")
        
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
        
        # 读取 System Prompt
        system_path = os.path.join(current_dir, "system.txt")
        with open(system_path, "r", encoding="utf-8") as f:
            system_prompt = f.read().strip()
        
        # 读取 Few-shot 示例
        examples = ""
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
                    examples = f.read()
        
        # 构建数据集
        self.data = []
        for i in range(len(lines)):
            case = json.loads(lines[i])
            
            # 转换家居状态和方法为字符串
            state_str, method_str = chang_json2str(
                home_status[case["home_id"]]["home_status"], 
                home_status[case["home_id"]]["method"]
            )
            
            # 拼接 Prompt
            home_status_case = "<home_state>\n  The following provides the status of all devices in each room of the current household, the adjustable attributes of each device, and the threshold values for adjustable attributes:" + state_str + "\n</home_state>\n"
            
            device_method_case = "<device_method>\n  The following provides the methods to control each device in the current household:" + method_str + "\n</device_method>\n"
            
            case_input = "-------------------------------\nHere are the user instructions you need to reply to.\n<User instructions:> \n" + case["input"] + "\n<Machine instructions:>"
            
            # 最终输入给 GPT 的全文
            full_prompt = system_prompt + "\n" + home_status_case + device_method_case + examples + case_input
            
            self.data.append({
                "input": full_prompt, 
                "output": case["output"],
                "type": case.get("type", "unknown"),
                "id": case.get("id", f"item_{i}")
            })

    def __len__(self):
        return len(self.data)

    def __getitem__(self, idx):
        return self.data[idx]


# ============================================
# 4. API 测试主函数
# ============================================
def test_gpt(
    model_name="gpt-4o-mini",  # 模型名称
    output_file="gpt4o_mini_result.json",
    use_few_shot=False,
    few_shot_num=4,
    max_samples=None,  # 限制测试样本数量，None 表示全部
    temperature=0.0,
    provider="default"  # API 提供商: default, deepseek, openai
):
    """
    使用 API 进行测试
    
    Args:
        model_name: 模型名称，支持别名如 "deepseek-v3", "deepseek-r1", "gpt-4o-mini", "o1-mini"
        output_file: 结果保存文件名
        use_few_shot: 是否使用 few-shot
        few_shot_num: few-shot 数量
        max_samples: 最大测试样本数
        temperature: 生成温度，评测通常设为 0（o1/deepseek-r1 系列不支持此参数）
        provider: API 提供商 (default/deepseek/openai)
    """
    # 获取对应的 API 客户端
    api_client = get_client(provider)
    
    # 处理模型别名
    actual_model = MODEL_ALIASES.get(model_name, model_name)
    
    dataset = HomeAssistantDataset(use_few_shot=use_few_shot, few_shot_num=few_shot_num)
    results = []
    
    # 检测特殊模型类型
    is_o1_model = model_name.startswith("o1")
    is_deepseek_r1 = model_name in ["deepseek-r1", "deepseek-reasoner"]
    is_reasoning_model = is_o1_model or is_deepseek_r1  # 推理模型不支持 temperature
    
    # 限制样本数量
    total_samples = len(dataset) if max_samples is None else min(max_samples, len(dataset))
    
    print(f"=" * 50)
    print(f"开始测试 {model_name}")
    if model_name != actual_model:
        print(f"实际模型名: {actual_model}")
    print(f"API 提供商: {provider}")
    if is_reasoning_model:
        print(f"检测到推理模型，将使用特殊参数配置")
    print(f"Few-shot: {use_few_shot} (num={few_shot_num if use_few_shot else 0})")
    print(f"测试样本数: {total_samples}")
    print(f"=" * 50)
    
    for i in tqdm(range(total_samples), desc=f"Testing {model_name}"):
        item = dataset[i]
        prompt = item["input"]
        expected = item["output"]
        
        try:
            # 推理模型（o1/deepseek-r1）有特殊限制
            if is_reasoning_model:
                response = api_client.chat.completions.create(
                    model=actual_model,
                    messages=[
                        {"role": "user", "content": prompt}
                    ],
                    max_tokens=4096
                )
            else:
                response = api_client.chat.completions.create(
                    model=actual_model,
                    messages=[
                        {"role": "user", "content": prompt}
                    ],
                    temperature=temperature,
                    max_tokens=1024
                )
            generated_text = response.choices[0].message.content
        except Exception as e:
            print(f"\nError at sample {i}: {e}")
            generated_text = "error_call"

        results.append({
            "id": item["id"],
            "generated": generated_text,
            "expected": expected,
            "type": item["type"]
        })
        
        # 每 100 条保存一次（防止中断丢失数据）
        if (i + 1) % 100 == 0:
            with open(output_file, "w", encoding="utf-8") as f:
                for r in results:
                    f.write(json.dumps(r, ensure_ascii=False) + "\n")
            print(f"\n已保存 {i + 1} 条结果到 {output_file}")

    # 最终保存结果（使用 jsonl 格式，与原项目 eval.py 兼容）
    with open(output_file, "w", encoding="utf-8") as f:
        for r in results:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    
    print(f"\n" + "=" * 50)
    print(f"测试完成！结果已保存至 {output_file}")
    print(f"=" * 50)
    
    return results


# ============================================
# 5. 主程序入口
# ============================================
if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Multi-Model API Test for HomeBench")
    parser.add_argument("--model", type=str, default="gpt-4o-mini", 
                        help="模型名称: gpt-4o-mini, gpt-4o, o1-mini, deepseek-v3, deepseek-r1")
    parser.add_argument("--output", type=str, default="result.json",
                        help="结果保存文件名")
    parser.add_argument("--few_shot", action="store_true",
                        help="是否使用 few-shot")
    parser.add_argument("--shot_num", type=int, default=4,
                        help="Few-shot 示例数量 (1-5)")
    parser.add_argument("--max_samples", type=int, default=None,
                        help="最大测试样本数，默认全部")
    parser.add_argument("--temperature", type=float, default=0.0,
                        help="生成温度")
    parser.add_argument("--provider", type=str, default="default",
                        help="API 提供商: default(中转), deepseek(官方), openai(官方)")
    
    args = parser.parse_args()
    
    # 确保 results 目录存在
    current_dir = os.path.dirname(os.path.abspath(__file__))
    results_dir = os.path.join(current_dir, "results")
    os.makedirs(results_dir, exist_ok=True)
    
    # 输出文件保存到 results 目录
    output_path = os.path.join(results_dir, args.output)
    
    # 运行测试
    test_gpt(
        model_name=args.model,
        output_file=output_path,
        use_few_shot=args.few_shot,
        few_shot_num=args.shot_num,
        max_samples=args.max_samples,
        temperature=args.temperature,
        provider=args.provider
    )
