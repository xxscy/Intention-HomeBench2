"""
两阶段框架：意图分析 + 代码生成 + Grounding 验证
Stage 1: Intent Analysis - 判断命令是否可执行
Stage 2: Code Generation - 生成控制代码
Gate: Grounding Validation - 验证代码有效性
"""
import torch
import json
import os
import re
import random
from tqdm import tqdm
from transformers import AutoTokenizer, AutoModelForCausalLM

os.environ['CUDA_VISIBLE_DEVICES'] = "0,1"

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL_PATH = os.path.join(BASE_DIR, "models", "Qwen2.5-7B-Instruct")
TEST_DATA_PATH = os.path.join(BASE_DIR, "dataset", "test_data.jsonl")
HOME_STATUS_PATH = os.path.join(BASE_DIR, "dataset", "home_status_method.jsonl")
RESULTS_DIR = os.path.join(BASE_DIR, "code", "results")

# ============================================
# Stage 1: 意图分析 Prompt（精简版）
# ============================================
IA_SYSTEM = """Analyze if the user command can be executed based on available devices and methods.
Output JSON only: {"status": "Valid"|"Invalid"|"Mixed", "reason": "brief reason", "valid_parts": "executable parts"}"""

IA_USER = """Devices:
{devices}

Methods:
{methods}

Command: {instruction}

Check: Does each target device/action exist? Output JSON."""

# ============================================
# Stage 2: 代码生成 Prompt（精简版）
# ============================================
GEN_SYSTEM = """You control smart home devices. Output machine code in {} only. Use error_input for invalid operations."""

GEN_USER = """<devices>
{devices}
</devices>

<methods>
{methods}
</methods>

{few_shot}
Command: {instruction}
Output:"""

# Few-shot 示例（精简版）
FEW_SHOT_EXAMPLES = """Examples:
1. "Lower AC temp by 1" → {{guest_bedroom.air_conditioner.set_temperature(26)}}
2. "Turn on light" (no such device) → {{error_input}}
3. "Set humidifier to 20%, dehumidifier +30%, dehumidifier to 40%" → {{guest_bedroom.humidifier.set_intensity(20),study_room.dehumidifiers.set_intensity(10),study_room.dehumidifiers.set_intensity(40)}}
4. "Increase aroma 4%, garage light 40, AC fan low, media vol 0" → {{corridor.aromatherapy.set_intensity(30),error_input,error_input,living_room.media_player.set_volume(0)}}
"""

# ============================================
# 数据处理（精简格式）
# ============================================
def format_state(state, methods):
    """精简设备状态和方法"""
    # 设备列表
    devices = []
    for room, data in state.items():
        if room == "VacuumRobot":
            devices.append(f"{room}({data.get('state','off')})")
        else:
            for dev, info in data.items():
                if dev == "room_name":
                    continue
                devices.append(f"{room}.{dev}({info.get('state','off')})")
    
    # 方法列表
    method_list = []
    for m in methods:
        r, d, o = m["room_name"], m["device_name"], m["operation"]
        p = ",".join([x["name"] for x in m.get("parameters", [])])
        if r == "None":
            method_list.append(f"{d}.{o}({p})")
        else:
            method_list.append(f"{r}.{d}.{o}({p})")
    
    return " | ".join(devices), " | ".join(method_list)


class Dataset:
    def __init__(self, sample_size=None, seed=42):
        with open(TEST_DATA_PATH, "r", encoding="utf-8") as f:
            lines = f.readlines()
        
        if sample_size and sample_size < len(lines):
            random.seed(seed)
            lines = random.sample(lines, sample_size)
        
        with open(HOME_STATUS_PATH, "r", encoding="utf-8") as f:
            home_data = {json.loads(l)["home_id"]: json.loads(l) for l in f}
        
        self.data = []
        for i, line in enumerate(lines):
            case = json.loads(line)
            hid = case["home_id"]
            dev_str, method_str = format_state(home_data[hid]["home_status"], home_data[hid]["method"])
            self.data.append({
                "id": case.get("id", i),
                "instruction": case["input"],
                "devices": dev_str,
                "methods": method_str,
                "expected": case["output"],
                "type": case.get("type", "unknown")
            })
    
    def __len__(self):
        return len(self.data)
    
    def __getitem__(self, idx):
        return self.data[idx]


# ============================================
# 模型
# ============================================
class QwenModel:
    def __init__(self):
        print(f"Loading: {MODEL_PATH}")
        self.tokenizer = AutoTokenizer.from_pretrained(MODEL_PATH, padding_side='left')
        self.tokenizer.pad_token = self.tokenizer.eos_token
        self.model = AutoModelForCausalLM.from_pretrained(
            MODEL_PATH, torch_dtype=torch.bfloat16, device_map="auto", attn_implementation="sdpa"
        )
        self.model.eval()
        print(f"CUDA: {torch.cuda.is_available()} | Model ready!")
    
    @torch.inference_mode()
    def generate(self, messages, max_tokens=256):
        text = self.tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
        inputs = self.tokenizer([text], return_tensors="pt").to(self.model.device)
        out = self.model.generate(
            **inputs, max_new_tokens=max_tokens, do_sample=False,
            pad_token_id=self.tokenizer.eos_token_id, use_cache=True
        )
        return self.tokenizer.decode(out[0][len(inputs['input_ids'][0]):], skip_special_tokens=True)


# ============================================
# Stage 1: 意图分析
# ============================================
def intent_analysis(model, item):
    """分析命令是否可执行，返回 Valid/Invalid/Mixed"""
    prompt = IA_USER.format(devices=item["devices"], methods=item["methods"], instruction=item["instruction"])
    messages = [{"role": "system", "content": IA_SYSTEM}, {"role": "user", "content": prompt}]
    
    response = model.generate(messages, max_tokens=128)
    
    # 解析 JSON
    try:
        # 提取 JSON
        if "{" in response:
            json_str = response[response.find("{"):response.rfind("}")+1]
            result = json.loads(json_str)
            return result.get("status", "Valid"), result.get("valid_parts", item["instruction"])
    except:
        pass
    
    # 解析失败，默认 Valid
    return "Valid", item["instruction"]


# ============================================
# Stage 2: 代码生成
# ============================================
def generate_code(model, item, instruction=None, use_few_shot=True):
    """生成控制代码"""
    cmd = instruction or item["instruction"]
    few_shot = FEW_SHOT_EXAMPLES if use_few_shot else ""
    prompt = GEN_USER.format(devices=item["devices"], methods=item["methods"], instruction=cmd, few_shot=few_shot)
    messages = [{"role": "system", "content": GEN_SYSTEM}, {"role": "user", "content": prompt}]
    
    response = model.generate(messages, max_tokens=256)
    
    # 提取 {} 或 {{}} 中的代码
    # 优先匹配双花括号
    double_match = re.search(r'\{\{(.*?)\}\}', response, re.DOTALL)
    if double_match:
        return "{" + double_match.group(1) + "}"
    
    # 匹配单花括号
    single_match = re.search(r'\{(.*?)\}', response, re.DOTALL)
    if single_match:
        return "{" + single_match.group(1) + "}"
    
    return "{error_input}"


# ============================================
# Grounding 验证
# ============================================
def validate_grounding(code, methods_str):
    """验证代码中的方法调用是否有效"""
    if "error_input" in code:
        return True, "error_input"
    
    # 提取方法调用
    inner = code.strip("{}").strip()
    if not inner:
        return False, "empty"
    
    calls = [c.strip() for c in inner.split(",") if c.strip()]
    methods_lower = methods_str.lower()
    
    for call in calls:
        # 提取 room.device.action 部分
        base = call.split("(")[0].lower()
        if base not in methods_lower:
            return False, f"invalid:{base}"
    
    return True, "valid"


# ============================================
# 主测试流程
# ============================================
def run_test(sample_size=None, seed=42, output_file="qwen_ia_result.json", 
             use_few_shot=True, use_ia=True, use_grounding=True):
    """
    消融实验主函数
    
    Args:
        sample_size: 抽样数量
        seed: 随机种子
        output_file: 输出文件名
        use_few_shot: 是否使用few-shot
        use_ia: 是否使用意图分析模块
        use_grounding: 是否使用Grounding验证模块
    """
    model = QwenModel()
    dataset = Dataset(sample_size=sample_size, seed=seed)
    
    results = []
    stats = {"total": 0, "valid": 0, "invalid": 0, "mixed": 0, "grounding_fail": 0}
    
    print(f"\n{'='*60}")
    print(f"Ablation Study | Samples: {len(dataset)} | Seed: {seed}")
    print(f"Few-shot: {use_few_shot} | IA: {use_ia} | Grounding: {use_grounding}")
    if use_ia and use_grounding:
        print(f"Mode: Full Framework (IA → CodeGen → Grounding)")
    elif use_ia and not use_grounding:
        print(f"Mode: IA + CodeGen (No Grounding)")
    elif not use_ia and use_grounding:
        print(f"Mode: CodeGen + Grounding (No IA)")
    else:
        print(f"Mode: CodeGen Only (Baseline)")
    print(f"{'='*60}\n")
    
    for i in tqdm(range(len(dataset)), desc="Testing"):
        item = dataset[i]
        stats["total"] += 1
        
        # ===== Stage 1: 意图分析 (可选) =====
        if use_ia:
            ia_status, valid_instruction = intent_analysis(model, item)
            
            if ia_status == "Valid":
                stats["valid"] += 1
            elif ia_status == "Invalid":
                stats["invalid"] += 1
            else:
                stats["mixed"] += 1
        else:
            # 不使用IA，默认全部Valid
            ia_status = "Valid"
            valid_instruction = item["instruction"]
            stats["valid"] += 1
        
        # ===== Stage 2: 代码生成 =====
        if use_ia and ia_status == "Invalid":
            # IA判定全部无效，直接返回 error_input
            final_code = "{error_input}"
            grounding = "skipped"
        else:
            # 生成代码
            instruction = valid_instruction if (use_ia and ia_status == "Mixed") else item["instruction"]
            final_code = generate_code(model, item, instruction, use_few_shot=use_few_shot)
            
            # ===== Stage 3: Grounding 验证 (可选) =====
            if use_grounding:
                is_valid, grounding = validate_grounding(final_code, item["methods"])
                if not is_valid:
                    stats["grounding_fail"] += 1
                    final_code = "{error_input}"  # 回退
            else:
                # 不使用Grounding，直接输出
                grounding = "disabled"
        
        results.append({
            "id": item["id"],
            "generated": final_code,
            "expected": item["expected"],
            "type": item["type"],
            "ia_status": ia_status if use_ia else "disabled",
            "grounding": grounding if use_grounding else "disabled"
        })
        
        # 定期保存
        if (i + 1) % 100 == 0:
            save_results(results, output_file)
    
    # 最终保存
    save_results(results, output_file)
    
    # 统计输出
    print(f"\n{'='*60}")
    if use_ia:
        print(f"Stage 1 (Intent Analysis):")
        print(f"  Valid: {stats['valid']} ({stats['valid']/stats['total']*100:.1f}%)")
        print(f"  Invalid: {stats['invalid']} ({stats['invalid']/stats['total']*100:.1f}%)")
        print(f"  Mixed: {stats['mixed']} ({stats['mixed']/stats['total']*100:.1f}%)")
    if use_grounding:
        print(f"Grounding Failures: {stats['grounding_fail']}")
    print(f"Saved: {os.path.join(RESULTS_DIR, output_file)}")
    print(f"{'='*60}")
    
    return results, stats


def save_results(results, filename):
    os.makedirs(RESULTS_DIR, exist_ok=True)
    with open(os.path.join(RESULTS_DIR, filename), "w", encoding="utf-8") as f:
        for r in results:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Ablation Study for IA Framework")
    parser.add_argument("--sample_size", type=int, default=None, help="抽样数量")
    parser.add_argument("--seed", type=int, default=42, help="随机种子")
    parser.add_argument("--output", type=str, default="qwen_ia_result.json", help="输出文件名")
    parser.add_argument("--no_few_shot", action="store_true", help="禁用 few-shot")
    parser.add_argument("--no_ia", action="store_true", help="禁用意图分析模块 (消融实验)")
    parser.add_argument("--no_grounding", action="store_true", help="禁用Grounding验证模块 (消融实验)")
    args = parser.parse_args()
    
    run_test(
        sample_size=args.sample_size, 
        seed=args.seed, 
        output_file=args.output, 
        use_few_shot=not args.no_few_shot,
        use_ia=not args.no_ia,
        use_grounding=not args.no_grounding
    )
