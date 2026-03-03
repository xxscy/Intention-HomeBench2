"""
消融实验脚本 - 基于 model_test_ia.py
测试不同模块组合的性能：
1. Full Framework: IA + CodeGen + Grounding
2. No IA: CodeGen + Grounding
3. No Grounding: IA + CodeGen
4. Baseline: CodeGen Only
"""
import torch
import os
os.environ['CUDA_VISIBLE_DEVICES'] = "0,1"
import json
from transformers import AutoTokenizer, AutoModelForCausalLM
import re
from tqdm import tqdm
import time
import random
import argparse

# 路径配置
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEST_DATA_PATH = os.path.join(BASE_DIR, "dataset", "test_data.jsonl")
HOME_STATUS_PATH = os.path.join(BASE_DIR, "dataset", "home_status_method.jsonl")
SYSTEM_PATH = os.path.join(BASE_DIR, "code", "system.txt")
EXAMPLE_PATH = os.path.join(BASE_DIR, "code", "example.txt")
MODEL_PATH = os.path.join(BASE_DIR, "models", "Qwen2.5-7B-Instruct")
RESULTS_DIR = os.path.join(BASE_DIR, "code", "results")

# ============================================
# 意图分析 Prompt
# ============================================
IA_SYSTEM = """You are a smart home intent analyzer. Analyze if each operation in the user command is valid.
Check: 1) Does the room exist? 2) Does the device exist in that room? 3) Does the device support the action/attribute?
Output JSON: {"operations": [{"desc": "...", "valid": true/false, "reason": "..."}], "all_valid": true/false}"""

IA_USER = """<home_state>
{state}
</home_state>

<methods>
{methods}
</methods>

<command>
{command}
</command>

Analyze each operation and output JSON only."""


# ============================================
# 数据格式转换
# ============================================
def chang_json2str(state, methods):
    """转换状态和方法为字符串格式"""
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
# Grounding 验证器（细粒度版本）
# ============================================
class GroundingValidator:
    """基于 home_status_method.jsonl 的 Grounding 验证"""
    
    def __init__(self, home_status, methods):
        self.rooms = set()
        self.devices = {}
        self.device_attrs = {}
        self.valid_methods = set()
        
        # 解析设备状态
        for room, room_data in home_status.items():
            self.rooms.add(room)
            if room == "VacuumRobot":
                self.devices[room] = {"VacuumRobot"}
                self.device_attrs[f"{room}.VacuumRobot"] = set(room_data.get("attributes", {}).keys())
            else:
                self.devices[room] = set()
                for device, device_data in room_data.items():
                    if device == "room_name":
                        continue
                    self.devices[room].add(device)
                    attrs = set(device_data.get("attributes", {}).keys())
                    attrs.add("state")
                    self.device_attrs[f"{room}.{device}"] = attrs
        
        # 解析可用方法
        for m in methods:
            room = m["room_name"]
            device = m["device_name"]
            op = m["operation"]
            if room == "None":
                self.valid_methods.add(f"{device}.{op}")
            else:
                self.valid_methods.add(f"{room}.{device}.{op}")
    
    def validate_call(self, call_str):
        """验证单个方法调用"""
        call_str = call_str.strip()
        
        if call_str == "error_input":
            return True, "error_input"
        
        # 解析调用
        match = re.match(r'^([a-z_]+)\.([a-z_]+)\.([a-z_]+)\(.*\)$', call_str, re.IGNORECASE)
        if not match:
            match2 = re.match(r'^([a-z_]+)\.([a-z_]+)\(.*\)$', call_str, re.IGNORECASE)
            if match2:
                device, op = match2.groups()
                method_key = f"{device}.{op}"
                if method_key in self.valid_methods:
                    return True, "valid"
                return False, f"invalid_method:{method_key}"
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
        """验证完整输出（细粒度版本）"""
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


# ============================================
# 数据集类
# ============================================
class AblationDataset:
    def __init__(self, tokenizer, use_few_shot=True, sample_size=None, seed=42):
        self.tokenizer = tokenizer
        
        with open(TEST_DATA_PATH, "r", encoding="utf-8") as f:
            lines = f.readlines()
        
        if sample_size and sample_size < len(lines):
            random.seed(seed)
            lines = random.sample(lines, sample_size)
        
        with open(HOME_STATUS_PATH, "r", encoding="utf-8") as f:
            home_data = {}
            for line in f:
                d = json.loads(line)
                home_data[d["home_id"]] = {"home_status": d["home_status"], "method": d["method"]}
        
        with open(SYSTEM_PATH, "r", encoding="utf-8") as f:
            system_prompt = f.read()
        
        examples = ""
        if use_few_shot and os.path.exists(EXAMPLE_PATH):
            with open(EXAMPLE_PATH, "r", encoding="utf-8") as f:
                examples = f.read()
        
        self.data = []
        for line in lines:
            case = json.loads(line)
            hid = case["home_id"]
            home_status = home_data[hid]["home_status"]
            methods = home_data[hid]["method"]
            
            state_str, method_str = chang_json2str(home_status, methods)
            
            case_input = "-------------------------------\n" + \
                        "Here are the user instructions you need to reply to.\n" + \
                        "<User instructions:> \n" + case["input"] + "\n" + \
                        "<Machine instructions:>"
            home_status_case = "<home_state>\n  The following provides the status of all devices in each room of the current household, the adjustable attributes of each device, and the threshold values for adjustable attributes:" + state_str + "\n</home_state>\n"
            device_method_case = "<device_method>\n     The following provides the methods to control each device in the current household:" + method_str + "\n</device_method>\n"
            
            gen_input = system_prompt + home_status_case + device_method_case
            if examples:
                gen_input += examples
            gen_input += case_input
            
            self.data.append({
                "id": case.get("id", len(self.data)),
                "input": case["input"],
                "output": case["output"],
                "type": case.get("type", "unknown"),
                "home_id": hid,
                "state_str": state_str,
                "method_str": method_str,
                "gen_input": gen_input,
                "home_status": home_status,
                "methods": methods
            })
    
    def __len__(self):
        return len(self.data)
    
    def __getitem__(self, idx):
        return self.data[idx]


# ============================================
# 模型类
# ============================================
class QwenModel:
    def __init__(self):
        print(f"Loading model: {MODEL_PATH}")
        print(f"CUDA available: {torch.cuda.is_available()}")
        
        self.tokenizer = AutoTokenizer.from_pretrained(MODEL_PATH, padding_side='left')
        self.tokenizer.pad_token = self.tokenizer.eos_token
        self.model = AutoModelForCausalLM.from_pretrained(
            MODEL_PATH,
            torch_dtype=torch.bfloat16,
            device_map="auto",
            attn_implementation="sdpa"
        )
        self.model.eval()
        print("Model loaded!")
    
    @torch.inference_mode()
    def generate(self, prompt, max_tokens=512, is_chat=True):
        if is_chat:
            messages = [{"role": "user", "content": prompt}]
            text = self.tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
        else:
            text = prompt
        
        inputs = self.tokenizer([text], return_tensors="pt").to(self.model.device)
        
        outputs = self.model.generate(
            **inputs,
            max_new_tokens=max_tokens,
            do_sample=False,
            pad_token_id=self.tokenizer.eos_token_id,
            use_cache=True
        )
        
        response = outputs[0][len(inputs['input_ids'][0]):]
        return self.tokenizer.decode(response, skip_special_tokens=True)


# ============================================
# 意图分析
# ============================================
def oracle_intent_analysis(item):
    """Oracle意图分析：使用数据集真实标签（理论上限）"""
    item_type = item["type"]
    
    # 单指令类型
    if item_type == "normal":
        return "all_valid", {"oracle": True, "type": item_type}
    elif item_type in ["unexist_device", "unexist_attribute"]:
        return "all_invalid", {"oracle": True, "type": item_type}
    
    # 多指令类型
    if item_type.startswith("multi"):
        if "_normal" in item_type:
            return "all_valid", {"oracle": True, "type": item_type}
        elif "_mix" in item_type:
            return "mixed", {"oracle": True, "type": item_type}
        elif "_unexist_device" in item_type or "_unexist_attribute" in item_type:
            return "all_invalid", {"oracle": True, "type": item_type}
    
    # 默认（未知类型）
    return "all_valid", {"oracle": True, "type": item_type}


def intent_analysis(model, item):
    """Stage 1: 意图分析（使用模型）"""
    prompt = IA_USER.format(
        state=item["state_str"],
        methods=item["method_str"],
        command=item["input"]
    )
    
    messages = [
        {"role": "system", "content": IA_SYSTEM},
        {"role": "user", "content": prompt}
    ]
    text = model.tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
    
    response = model.generate(text, max_tokens=256, is_chat=False)
    
    try:
        if "{" in response:
            json_str = response[response.find("{"):response.rfind("}")+1]
            result = json.loads(json_str)
            
            all_valid = result.get("all_valid", True)
            operations = result.get("operations", [])
            
            valid_count = sum(1 for op in operations if op.get("valid", True))
            invalid_count = len(operations) - valid_count
            
            if invalid_count == 0:
                return "all_valid", result
            elif valid_count == 0:
                return "all_invalid", result
            else:
                return "mixed", result
    except:
        pass
    
    return "all_valid", {"raw": response}


# ============================================
# 代码生成
# ============================================
def generate_code(model, item):
    """Stage 2: 代码生成"""
    response = model.generate(item["gen_input"], max_tokens=512, is_chat=True)
    return response


# ============================================
# 消融实验主函数
# ============================================
def run_ablation_study(
    experiment_name,
    use_ia=True,
    use_oracle=False,  # 新增：是否使用Oracle IA（真实标签）
    use_grounding=True,
    sample_size=None,
    seed=42,
    use_few_shot=True
):
    """
    运行消融实验
    
    Args:
        experiment_name: 实验名称（用于输出文件名）
        use_ia: 是否使用意图分析模块
        use_oracle: 是否使用Oracle IA（真实标签，理论上限）
        use_grounding: 是否使用Grounding验证模块
        sample_size: 抽样数量
        seed: 随机种子
        use_few_shot: 是否使用few-shot
    """
    print(f"\n{'='*70}")
    print(f"消融实验: {experiment_name}")
    print(f"{'='*70}")
    print(f"配置:")
    print(f"  - 意图分析 (IA): {'✓' if use_ia else '✗'}")
    if use_ia:
        print(f"  - Oracle模式: {'✓ (使用真实标签)' if use_oracle else '✗ (使用模型判断)'}")
    print(f"  - Grounding验证: {'✓' if use_grounding else '✗'}")
    print(f"  - Few-shot: {'✓' if use_few_shot else '✗'}")
    print(f"  - 样本数: {sample_size if sample_size else '全部'}")
    print(f"  - 随机种子: {seed}")
    print(f"{'='*70}\n")
    
    model = QwenModel()
    dataset = AblationDataset(
        model.tokenizer,
        use_few_shot=use_few_shot,
        sample_size=sample_size,
        seed=seed
    )
    
    results = []
    stats = {
        "total": 0,
        "ia_all_valid": 0,
        "ia_all_invalid": 0,
        "ia_mixed": 0,
        "grounding_valid": 0,
        "grounding_invalid": 0,
        "grounding_skipped": 0
    }
    
    start_time = time.time()
    
    for i in tqdm(range(len(dataset)), desc=f"Testing {experiment_name}"):
        item = dataset[i]
        stats["total"] += 1
        
        validator = GroundingValidator(item["home_status"], item["methods"])
        
        ia_status = "disabled"
        grounding_status = "disabled"
        
        # ===== Stage 1: 意图分析 (可选) =====
        if use_ia:
            if use_oracle:
                # 使用Oracle IA（真实标签）
                ia_status, ia_result = oracle_intent_analysis(item)
            else:
                # 使用模型IA
                ia_status, ia_result = intent_analysis(model, item)
            
            if ia_status == "all_valid":
                stats["ia_all_valid"] += 1
            elif ia_status == "all_invalid":
                stats["ia_all_invalid"] += 1
            else:
                stats["ia_mixed"] += 1
        
        # ===== Stage 2: 代码生成 =====
        if use_ia and ia_status == "all_invalid":
            final_output = "{error_input}"
            grounding_status = "skipped"
            stats["grounding_skipped"] += 1
        else:
            raw_output = generate_code(model, item)
            
            # ===== Stage 3: Grounding 验证 (可选) =====
            if use_grounding:
                all_valid, validated_calls, reasons = validator.validate_output(raw_output)
                
                if all_valid:
                    stats["grounding_valid"] += 1
                    grounding_status = "valid"
                    final_output = raw_output
                else:
                    stats["grounding_invalid"] += 1
                    grounding_status = "invalid"
                    # 细粒度验证：保留有效操作
                    final_output = "{" + ",".join(validated_calls) + "}"
            else:
                final_output = raw_output
                grounding_status = "disabled"
        
        # 提取最终代码
        match = re.findall(r'\{([^}]*)\}', final_output)
        if match:
            final_code = "{" + match[0] + "}"
        else:
            final_code = "{error_input}"
        
        results.append({
            "id": item["id"],
            "generated": final_code,
            "expected": item["output"],
            "type": item["type"],
            "ia_status": ia_status,
            "grounding": grounding_status
        })
        
        if (i + 1) % 100 == 0:
            save_results(results, f"ablation_{experiment_name}.json")
    
    end_time = time.time()
    
    save_results(results, f"ablation_{experiment_name}.json")
    
    # 输出统计
    print(f"\n{'='*70}")
    print(f"实验完成: {experiment_name}")
    print(f"{'='*70}")
    print(f"总耗时: {end_time - start_time:.1f}s")
    print(f"总样本数: {stats['total']}")
    
    if use_ia:
        print(f"\n【意图分析统计】")
        if use_oracle:
            print(f"  模式: Oracle (使用真实标签)")
        else:
            print(f"  模式: Model (使用模型判断)")
        print(f"  All Valid: {stats['ia_all_valid']} ({stats['ia_all_valid']/stats['total']*100:.1f}%)")
        print(f"  All Invalid: {stats['ia_all_invalid']} ({stats['ia_all_invalid']/stats['total']*100:.1f}%)")
        print(f"  Mixed: {stats['ia_mixed']} ({stats['ia_mixed']/stats['total']*100:.1f}%)")
    
    if use_grounding:
        print(f"\n【Grounding验证统计】")
        print(f"  Valid: {stats['grounding_valid']} ({stats['grounding_valid']/stats['total']*100:.1f}%)")
        print(f"  Invalid (已修正): {stats['grounding_invalid']} ({stats['grounding_invalid']/stats['total']*100:.1f}%)")
        print(f"  Skipped: {stats['grounding_skipped']} ({stats['grounding_skipped']/stats['total']*100:.1f}%)")
    
    output_path = os.path.join(RESULTS_DIR, f"ablation_{experiment_name}.json")
    print(f"\n结果已保存: {output_path}")
    print(f"{'='*70}\n")
    
    return results, stats


def save_results(results, filename):
    os.makedirs(RESULTS_DIR, exist_ok=True)
    path = os.path.join(RESULTS_DIR, filename)
    with open(path, "w", encoding="utf-8") as f:
        for r in results:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


# ============================================
# 主程序
# ============================================
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="消融实验 - 测试不同模块组合")
    parser.add_argument("--experiment", type=str, required=True,
                       choices=["full_framework", "oracle_ia", "no_ia", "no_grounding", "baseline"],
                       help="实验类型")
    parser.add_argument("--sample_size", type=int, default=None, help="抽样数量")
    parser.add_argument("--seed", type=int, default=42, help="随机种子")
    parser.add_argument("--no_few_shot", action="store_true", help="不使用 few-shot")
    
    args = parser.parse_args()
    
    # 根据实验类型设置参数
    configs = {
        "full_framework": {
            "name": "full_framework",
            "use_ia": True,
            "use_oracle": False,
            "use_grounding": True,
            "description": "完整框架 (Model IA + CodeGen + Grounding)"
        },
        "oracle_ia": {
            "name": "oracle_ia",
            "use_ia": True,
            "use_oracle": True,
            "use_grounding": True,
            "description": "Oracle IA (真实标签 + CodeGen + Grounding)"
        },
        "no_ia": {
            "name": "no_ia",
            "use_ia": False,
            "use_oracle": False,
            "use_grounding": True,
            "description": "无意图分析 (CodeGen + Grounding)"
        },
        "no_grounding": {
            "name": "no_grounding",
            "use_ia": True,
            "use_oracle": False,
            "use_grounding": False,
            "description": "无Grounding验证 (Model IA + CodeGen)"
        },
        "baseline": {
            "name": "baseline",
            "use_ia": False,
            "use_oracle": False,
            "use_grounding": False,
            "description": "基线 (仅CodeGen)"
        }
    }
    
    config = configs[args.experiment]
    
    print(f"\n{'='*70}")
    print(f"开始消融实验")
    print(f"{'='*70}")
    print(f"实验: {config['description']}")
    print(f"{'='*70}\n")
    
    run_ablation_study(
        experiment_name=config["name"],
        use_ia=config["use_ia"],
        use_oracle=config["use_oracle"],
        use_grounding=config["use_grounding"],
        sample_size=args.sample_size,
        seed=args.seed,
        use_few_shot=not args.no_few_shot
    )
