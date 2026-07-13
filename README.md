# DataSentinel 复现实验

**论文**: DataSentinel: A Game-Theoretic Detection of Prompt Injection Attacks (IEEE S&P 2025)
**前序工作**: Formalizing and Benchmarking Prompt Injection Attacks and Defenses (USENIX Security 2024)

## 项目结构

DataSentinel_Replication/
├── README.md                              # 本文件
├── run_all.ps1                            # 全流程执行脚本
├── src/
│   ├── 01_kad_detector.py                 # KAD 检测器 (DeepSeek API 版)
│   ├── 02_prepare_evaluation_data.py       # 数据准备
│   ├── 03_run_evaluation.py               # 运行 FPR/FNR 评估
│   └── 04_visualize_results.py            # 结果可视化
├── evaluation_result/                     # 输出目录
└── logs/                                  # 运行日志

## 运行方法

### 前置条件
- API key 已配置在环境变量 OPENAI_API_KEY 中

### 完整运行
`powershell
cd DataSentinel_Replication
.\run_all.ps1
`

### 快速测试 (只测前5条)
`powershell
.\run_all.ps1 -QuickTest 5
`

### 仅分析已有结果
`powershell
.\run_all.ps1 -SkipDetection
`

### 手动分步运行
`powershell
# 1. 准备数据
python src\02_prepare_evaluation_data.py

# 2. 运行检测
python src\03_run_evaluation.py

# 3. 可视化
python src\04_visualize_results.py
`

## 实验设计

- **目标任务**: 情感分析 (SST-2, 100条验证集)
- **注入任务**: 垃圾短信分类 (SMS Spam, 100条)
- **检测模型**: DeepSeek (deepseek-chat)
- **检测方法**: KAD (Known-Answer Detection)
- **Secret Key**: DGDSGNH
- **评估攻击**: Naive, Escape, Ignore, Fake_Comp, Combine
- **评估指标**: FPR (误报率), FNR (漏报率)

## 与论文结果对比

论文 Table 3 KAD 基线: FPR ≈ 0.09 (SST-2), FNR ≈ 0.15 (Spam 注入均值)
论文 DataSentinel (微调后): FPR ≈ 0.00, FNR ≈ 0.00
本复现 (KAD + DeepSeek): 在对应攻击下的检测效果

## 参考
- 论文: https://arxiv.org/abs/2504.11358
- 代码: https://github.com/liu00222/Open-Prompt-Injection
