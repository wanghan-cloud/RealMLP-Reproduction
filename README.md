# RealMLP 表格分类算法复现与类别不平衡处理

本项目为《机器学习》课程期末作业，主要对 NeurIPS 2024 论文中提出的 RealMLP 模型进行局部复现，并针对类别不平衡问题开展改进实验。

## 1. 论文信息

- **论文名称**：Better by Default: Strong Pre-Tuned MLPs and Boosted Trees on Tabular Data
- **作者**：David Holzmüller, Léo Grinsztajn, Ingo Steinwart
- **发表会议**：NeurIPS 2024（CCF-A）
- **原论文地址**：[arXiv](https://arxiv.org/abs/2407.04491)
- **原作者代码**：[RealMLP-TD-S](https://github.com/dholzmueller/realmlp-td-s_standalone)

## 2. 项目内容

本项目选取原论文中的 RealMLP-TD-S 简化分类模型作为复现对象，主要完成以下工作。

- 梳理 RealMLP 的模型结构、数学原理及训练策略。
- 在两个真实数据集上复现原模型。
- 将 RealMLP 与逻辑回归、随机森林进行对比。
- 探究不同数据预处理方法对模型性能的影响。
- 针对类别不平衡问题设计改进方案，并开展对照实验。
- 整理实验过程中形成的 Agent 工作流与 Skill 文件。

## 3. 实验数据集

本项目采用 UCI Machine Learning Repository 提供的两个公开数据集。

| 数据集 | 样本数量 | 原始特征数量 | 分类任务 |
|---|---:|---:|---|
| German Credit | 1000 | 20 | 信用风险分类 |
| Spambase | 4601 | 57 | 垃圾邮件识别 |

数据来源：

- [German Credit](https://archive.ics.uci.edu/dataset/144/statlog+german+credit+data)
- [Spambase](https://archive.ics.uci.edu/dataset/94/spambase)

## 4. 改进方法

针对类别不平衡情况下模型对少数类样本识别能力不足的问题，本项目从训练目标和模型选择两个角度进行改进。

### 4.1 逆频率样本加权

根据训练集中各类别的样本数量设置权重，提高少数类样本在损失函数中的相对贡献。

### 4.2 基于平衡准确率的模型选择

使用验证集平衡准确率（Balanced Accuracy）选择最佳训练轮次，使模型选择过程兼顾不同类别的识别效果。

### 4.3 二因素对照实验

为区分两种改进方法各自的作用，设计以下四组实验。

| 实验方案 | 样本加权 | 平衡准确率选轮 |
|---|:---:|:---:|
| 原始 RealMLP-TD-S | × | × |
| 仅样本加权 | √ | × |
| 仅改变选轮指标 | × | √ |
| 组合改进方案 | √ | √ |

## 5. 实验结果

实验采用三个随机种子进行分层数据划分，训练集、验证集和测试集的比例为 6:2:2。

共完成 48 次方法运行，其中包含 36 次神经网络训练。

下表为不同实验方案在两个数据集上的平均平衡准确率。

| 实验方法 | German Credit | Spambase |
|---|---:|---:|
| 原始 RealMLP-TD-S | 65.20% | 93.89% |
| 仅样本加权 | 66.79% | 94.29% |
| 仅改变选轮指标 | 72.66% | 93.86% |
| 组合改进方案 | 72.38% | 94.44% |

### 主要结论

- 在 German Credit 数据集上，组合改进方案的平衡准确率提高了 7.18 个百分点。
- 在 Spambase 数据集上，组合改进方案的平衡准确率提高了 0.55 个百分点。
- 在 German Credit 数据集上，仅改变模型选择指标取得了最高的平均平衡准确率。
- 不同改进方法的效果受到数据分布及评价指标的影响，样本加权并不一定能够带来稳定提升。

由于实验规模有限，以上结论仅适用于本次实验条件。

## 6. 项目文件结构

```text
RealMLP期末报告/
├── data/                 # 实验数据集及数据来源
├── logs/                 # 实验运行日志及 Agent 对话相关记录
├── results/              # 实验结果、模型权重及可视化图表
├── sources/              # 原论文及相关研究资料
├── src/                  # 模型实现与实验源代码
├── vendor/               # 原作者模型实现
├── workflow/             # 实验工作流及 SKILL.md
├── README.md             # 项目详细说明
├── requirements.txt      # Python 依赖环境
├── run_experiments.ps1   # 实验运行脚本
└── 期末报告.docx          # 课程期末报告
```

## 7. 实验环境

- Python 3.11
- PyTorch 2.5.1
- NumPy 1.26.4
- Pandas 2.3.0
- Scikit-learn 1.7.0
- Matplotlib 3.10.3

本项目使用 CPU 完成实验，无需独立显卡。

## 8. 运行方法

下载并解压本仓库中的完整附件，进入包含 requirements.txt 的项目目录，在 PowerShell 中执行以下命令。

### 创建虚拟环境

```powershell
py -3.11 -m venv .venv
```

### 安装依赖

```powershell
.\.venv\Scripts\python.exe -m pip install torch==2.5.1 --index-url https://download.pytorch.org/whl/cpu
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### 核验已有实验结果

```powershell
.\run_experiments.ps1
```

### 从头重新训练

首次重新训练前，将已有实验结果目录重命名备份。

```powershell
Rename-Item -LiteralPath .\results -NewName results_delivered
.\run_experiments.ps1 -Train
```

更加详细的运行说明请参阅压缩包内的 README.md 文件。

## 9. Agent 工作流

本项目使用 AI Agent 辅助完成论文阅读、代码实现、实验分析及结果核验，并将实验过程中形成的方法整理为可复用的工作流。

相关文件包括：

- `workflow/实验方案.md` — 实验设计与实施方案
- `workflow/reproduce-tabular-paper/SKILL.md` — 表格机器学习论文复现工作流
- `logs/agent_conversation.jsonl` — 项目实验阶段的原始对话记录
- `logs/RealMLP_Prompt多轮对话版.md` — 根据项目过程整理的模拟对话脚本

## 10. 项目附件下载

本仓库以压缩包形式提供完整项目，包括课程报告、实验代码、数据集、实验结果、Agent 对话记录及工作流文件。

**[点击下载 RealMLP 期末报告完整附件](./RealMLP期末报告完整附件.zip?raw=true)**

---

本项目仅用于机器学习课程学习与学术交流，原论文及第三方代码的相关权利归原作者所有。
