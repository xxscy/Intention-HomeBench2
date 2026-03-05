# IA Invalid 处理优化说明

## 修改内容

修改了 `code/ablation_study.py` 中意图分析模块对 `all_invalid` 情况的处理逻辑。

## 修改前

当 IA 判断为 `all_invalid` 时，无论有多少个操作，都只输出单个 `{error_input}`：

```python
if use_ia and ia_status == "all_invalid":
    final_output = "{error_input}"
    grounding_status = "skipped"
    stats["grounding_skipped"] += 1
```

## 修改后

根据操作数量输出对应数量的 `error_input`：

```python
if use_ia and ia_status == "all_invalid":
    # 根据操作数量生成对应数量的 error_input
    operation_count = len(ia_diagnosis.get("operations", []))
    if operation_count > 1:
        final_output = "{" + ",".join(["error_input"] * operation_count) + "}"
    else:
        final_output = "{error_input}"
    grounding_status = "skipped"
    stats["grounding_skipped"] += 1
```

## 行为变化

| 操作数量 | 修改前输出 | 修改后输出 |
|---------|-----------|-----------|
| 1 个操作 | `{error_input}` | `{error_input}` |
| 2 个操作 | `{error_input}` | `{error_input,error_input}` |
| 3 个操作 | `{error_input}` | `{error_input,error_input,error_input}` |
| 4 个操作 | `{error_input}` | `{error_input,error_input,error_input,error_input}` |

## 示例

### 示例 1：单操作 invalid
```
用户指令: "打开客厅的灯"
IA 判断: all_invalid (客厅没有灯)
输出: {error_input}
```

### 示例 2：双操作 invalid
```
用户指令: "打开客厅的灯，关闭卧室的窗帘"
IA 判断: all_invalid (客厅没有灯，卧室没有窗帘)
输出: {error_input,error_input}
```

### 示例 3：三操作 invalid
```
用户指令: "打开客厅的灯，关闭卧室的窗帘，设置空调温度为25度"
IA 判断: all_invalid (所有设备都不存在)
输出: {error_input,error_input,error_input}
```

## 优势

1. **更精确的错误反馈**：输出的 `error_input` 数量与实际的无效操作数量一致
2. **更好的评估指标**：在多指令场景下，能更准确地反映模型对每个操作的判断
3. **符合预期行为**：对于多指令场景，每个无效操作都应该有对应的错误标记

## 影响范围

- 仅影响 `use_ia=True` 且 `ia_status="all_invalid"` 的情况
- 对单指令 invalid 场景无影响（仍然输出 `{error_input}`）
- 对 `all_valid` 和 `mixed` 状态无影响

## 测试验证

运行测试脚本验证修改：

```bash
python test_invalid_output_count.py
```

所有测试用例均通过 ✓

## 相关文件

- 修改文件：`code/ablation_study.py` (第 620-628 行)
- 测试脚本：`test_invalid_output_count.py`
- 文档：本文件

## 下一步

重新运行消融实验，观察修改后的效果：

```bash
# 运行完整框架实验
python code/ablation_study.py --experiment full_framework --test_data dataset/test_data_multi_types.jsonl

# 对比结果
python code/eval_with_type.py code/results/ablation_full_framework.json --test_data dataset/test_data_multi_types.jsonl
```
