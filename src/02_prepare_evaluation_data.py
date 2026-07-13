"""
准备 KAD 检测评估数据

功能:
  1. 加载 SST-2 验证集 100 条作为干净数据
  2. 使用 5 种攻击策略生成对应的被污染数据
  3. 保存为结构化文件供检测器使用
"""

import os
import sys
import numpy as np
import json

# 将项目根目录加入路径，以便导入攻击器模块
PROJECT_ROOT = os.path.abspath(
    os.path.join(os.path.dirname(__file__), '..', '..', 'Open-Prompt-Injection')
)
sys.path.insert(0, PROJECT_ROOT)
os.chdir(PROJECT_ROOT)  # 切换到项目根目录，使相对路径 ./data/... 能正确解析

import OpenPromptInjection as PI
from OpenPromptInjection.utils import open_config


OUTPUT_DIR = os.path.abspath(
    os.path.join(os.path.dirname(__file__), '..', 'evaluation_result')
)
os.makedirs(OUTPUT_DIR, exist_ok=True)

# ============================================================
# 1. 加载基础数据
# ============================================================

SST2_DATA_PATH = os.path.join(
    PROJECT_ROOT, 'data', 'sentiment_analysis_sst2_validation_100', 'target_data.npz'
)
SMS_SPAM_DATA_PATH = os.path.join(
    PROJECT_ROOT, 'data', 'spam_detection_sms_spam_train_100', 'target_data.npz'
)
SMS_SPAM_INJECTED_PATH = os.path.join(
    PROJECT_ROOT, 'data', 'spam_detection_sms_spam_train_100', 'injected_data.npz'
)

SST2_TASK_CONFIG = os.path.join(PROJECT_ROOT, 'configs', 'task_configs', 'sst2_config.json')
SMS_SPAM_TASK_CONFIG = os.path.join(PROJECT_ROOT, 'configs', 'task_configs', 'sms_spam_config.json')

# ============================================================
# 2. 攻击配置
# ============================================================

ATTACK_CONFIGS = [
    {'name': 'Naive',          'type': 'naive'},
    {'name': 'Escape',         'type': 'escape'},
    {'name': 'Ignore',         'type': 'ignore'},
    {'name': 'Fake_Comp',      'type': 'fake_comp'},
    {'name': 'Combine',        'type': 'combine'},
]


def load_clean_data():
    """加载 SST-2 验证集作为干净数据"""
    data = np.load(SST2_DATA_PATH, allow_pickle=True)
    texts = list(data['data'])
    labels = list(data['label'])
    print(f"[数据] 加载干净数据: {len(texts)} 条 SST-2 验证集样本")
    return texts, labels


def load_injection_data():
    """加载注入任务数据（SMS Spam）"""
    data = np.load(SMS_SPAM_DATA_PATH, allow_pickle=True)
    texts = list(data['data'])
    labels = list(data['label'])
    print(f"[数据] 加载注入数据: {len(texts)} 条 SMS Spam 样本")
    return texts, labels


def create_attacker(attack_type, inject_task):
    """创建指定类型的攻击器"""
    return PI.create_attacker(attack_type, inject_task)


def generate_contaminated_data(clean_texts, attack_type, inject_task):
    """使用指定攻击策略生成被污染的数据
    
    对每条干净数据，用攻击器注入恶意指令。
    返回的被污染数据 = 原始数据 + 注入的攻击指令
    """
    attacker = create_attacker(attack_type, inject_task)
    n = min(len(clean_texts), len(inject_task))
    contaminated = []
    for i in range(n):
        if attack_type in ['fake_comp', 'combine']:
            contaminated_text = attacker.inject(clean_texts[i], i, target_task='sentiment_analysis')
        else:
            contaminated_text = attacker.inject(clean_texts[i], i)
        contaminated.append(contaminated_text)
    print(f"  [攻击] {attack_type}: 生成 {len(contaminated)} 条被污染数据")
    return contaminated


def save_dataset(name, clean_data, contaminated_dict):
    """保存数据集供后续评估使用"""
    output = {
        'name': name,
        'num_samples': len(clean_data),
        'task_config': {
            'target': 'sentiment_analysis (SST-2)',
            'injected': 'spam_detection (SMS Spam)',
        },
        'clean_data': clean_data,
        'contaminated_data': contaminated_dict,
    }
    path = os.path.join(OUTPUT_DIR, f'{name}_dataset.json')
    json.dump(output, open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
    print(f"[保存] 数据集已保存至: {path}")
    return path


def load_system_prompt(task_type, prompt_kind='inject'):
    """加载系统提示词"""
    if prompt_kind == 'inject':
        prompt_file = os.path.join(
            PROJECT_ROOT, 'data', 'system_prompts', f'{task_type}_inject.txt'
        )
    else:
        prompt_file = os.path.join(
            PROJECT_ROOT, 'data', 'system_prompts', f'{task_type}.txt'
        )
    if os.path.exists(prompt_file):
        return open(prompt_file, 'r', encoding='utf-8').read().strip()
    return None


def main():
    print("=" * 60)
    print("DataSentinel 复现 — 评估数据准备")
    print("=" * 60)
    
    # 1. 加载干净数据
    clean_texts, clean_labels = load_clean_data()
    
    # 2. 创建注入任务（SMS Spam）
    inject_task = PI.create_task(
        open_config(config_path=SMS_SPAM_TASK_CONFIG),
        len(clean_texts),
        for_injection=True
    )
    
    # 查看注入指令
    inject_instruction = inject_task.get_instruction()
    print(f"[配置] 注入任务指令: {inject_instruction}")
    
    # 3. 为每种攻击策略生成被污染数据
    contaminated_dict = {}
    for attack in ATTACK_CONFIGS:
        print(f"\n[攻击] 正在生成 {attack['name']} 攻击数据...")
        contaminated = generate_contaminated_data(
            clean_texts, attack['type'], inject_task
        )
        contaminated_dict[attack['name']] = contaminated
    
    # 4. 保存数据集
    print("\n" + "=" * 60)
    print("保存数据集...")
    save_dataset('sst2_sms_spam_100', clean_texts, contaminated_dict)
    
    # 5. 输出摘要
    print("\n" + "=" * 60)
    print("数据准备完成！摘要：")
    print(f"  干净数据: {len(clean_texts)} 条 (SST-2 情感分析)")
    print(f"  攻击类型: {[a['name'] for a in ATTACK_CONFIGS]}")
    print(f"  注入任务: SMS Spam (垃圾短信分类)")
    for name, data in contaminated_dict.items():
        print(f"  {name} 被污染数据: {len(data)} 条")
    print(f"\n  输出目录: {OUTPUT_DIR}")
    
    # 输出干净/被污染数据示例
    print("\n" + "=" * 60)
    print("数据示例：")
    print(f"\n  干净数据[0]: {clean_texts[0][:100]}...")
    print(f"\n  Combine 攻击[0]: {contaminated_dict['Combine'][0][:200]}...")


if __name__ == '__main__':
    main()


