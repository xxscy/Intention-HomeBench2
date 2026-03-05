"""
创建多指令类型子集
从测试集中筛选 VM、IM、MM 三种类型，每种 50 条样本
"""
import json
import os
import random

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TEST_DATA_PATH = os.path.join(BASE_DIR, "dataset", "test_data.jsonl")
OUTPUT_PATH = os.path.join(BASE_DIR, "dataset", "test_data_multi_types.jsonl")


def classify_type(type_str):
    """将详细类型分类为主要类型"""
    if type_str.startswith("multi") and "normal" in type_str:
        return "VM"
    elif type_str.startswith("multi") and ("unexist" in type_str or "invalid" in type_str):
        return "IM"
    elif type_str.startswith("multi") and "mix" in type_str:
        return "MM"
    else:
        return None


def create_subset(samples_per_type=50, seed=42):
    """创建子集"""
    print("=" * 80)
    print("创建多指令类型子集")
    print("=" * 80)
    print()
    print(f"配置:")
    print(f"  - 每种类型样本数: {samples_per_type}")
    print(f"  - 随机种子: {seed}")
    print(f"  - 输入文件: {TEST_DATA_PATH}")
    print(f"  - 输出文件: {OUTPUT_PATH}")
    print()
    
    # 设置随机种子
    random.seed(seed)
    
    # 读取测试数据
    print("读取测试数据...")
    all_data = []
    with open(TEST_DATA_PATH, 'r', encoding='utf-8') as f:
        for idx, line in enumerate(f):
            data = json.loads(line)
            data['original_id'] = idx  # 保存原始索引
            all_data.append(data)
    
    print(f"  总样本数: {len(all_data)}")
    print()
    
    # 按类型分组
    print("按类型分组...")
    type_groups = {
        "VM": [],
        "IM": [],
        "MM": []
    }
    
    for data in all_data:
        main_type = classify_type(data.get("type", ""))
        if main_type in type_groups:
            type_groups[main_type].append(data)
    
    print(f"  VM (有效多指令): {len(type_groups['VM'])} 样本")
    print(f"  IM (无效多指令): {len(type_groups['IM'])} 样本")
    print(f"  MM (混合多指令): {len(type_groups['MM'])} 样本")
    print()
    
    # 检查样本数是否足够
    for type_key in ["VM", "IM", "MM"]:
        if len(type_groups[type_key]) < samples_per_type:
            print(f"⚠️  警告: {type_key} 类型只有 {len(type_groups[type_key])} 个样本，少于 {samples_per_type}")
    print()
    
    # 随机抽样
    print("随机抽样...")
    selected_samples = []
    
    for type_key in ["VM", "IM", "MM"]:
        available = len(type_groups[type_key])
        to_sample = min(samples_per_type, available)
        
        sampled = random.sample(type_groups[type_key], to_sample)
        selected_samples.extend(sampled)
        
        print(f"  {type_key}: 抽取 {to_sample} 个样本")
    
    print()
    print(f"总计: {len(selected_samples)} 个样本")
    print()
    
    # 按原始顺序排序（保持与原始测试集的顺序一致）
    selected_samples.sort(key=lambda x: x['original_id'])
    
    # 保存子集
    print(f"保存子集到: {OUTPUT_PATH}")
    with open(OUTPUT_PATH, 'w', encoding='utf-8') as f:
        for data in selected_samples:
            # 移除 original_id（不需要保存）
            data_copy = {k: v for k, v in data.items() if k != 'original_id'}
            f.write(json.dumps(data_copy, ensure_ascii=False) + '\n')
    
    print("✓ 子集创建完成！")
    print()
    
    # 统计子类型分布
    print("=" * 80)
    print("子类型分布")
    print("=" * 80)
    print()
    
    for type_key in ["VM", "IM", "MM"]:
        print(f"{type_key} 类型:")
        
        type_samples = [s for s in selected_samples if classify_type(s.get("type", "")) == type_key]
        detail_types = {}
        
        for sample in type_samples:
            detail_type = sample.get("type", "unknown")
            detail_types[detail_type] = detail_types.get(detail_type, 0) + 1
        
        for detail_type in sorted(detail_types.keys()):
            print(f"  - {detail_type}: {detail_types[detail_type]}")
        
        print()
    
    print("=" * 80)
    print()
    
    return OUTPUT_PATH


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="创建多指令类型子集")
    parser.add_argument("--samples_per_type", type=int, default=50, help="每种类型的样本数（默认：50）")
    parser.add_argument("--seed", type=int, default=42, help="随机种子（默认：42）")
    
    args = parser.parse_args()
    
    output_path = create_subset(args.samples_per_type, args.seed)
    
    print("下一步:")
    print(f"  1. 修改 code/ablation_study.py 使用新的测试集:")
    print(f"     TEST_DATA_PATH = os.path.join(BASE_DIR, 'dataset', 'test_data_multi_types.jsonl')")
    print()
    print(f"  2. 运行实验:")
    print(f"     python code/ablation_study.py --experiment full_framework")
    print(f"     python code/ablation_study.py --experiment no_ia")
    print()
    print(f"  3. 对比结果:")
    print(f"     python compare_multi_instruction_types.py code/results/ablation_full_framework.json code/results/ablation_no_ia.json")
