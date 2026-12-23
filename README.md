# RealMLP 期末报告与可复现实验

论文：David Holzmüller、Léo Grinsztajn、Ingo Steinwart，*Better by Default: Strong Pre-Tuned MLPs and Boosted Trees on Tabular Data*，NeurIPS 2024。

正文文件为 `RealMLP期末报告.docx`。本项目完成的是作者 **RealMLP-TD-S 简化分类变体的局部复现**，并非完整 TD、元调优和全部论文基准的重做。

## 已完成的实际实验

- UCI Spambase 和 German Credit 两个真实数据集，数据文件已附，无需下载即可训练。
- 每个数据集使用三个分层 60/20/20 划分，所有方法在同一划分上比较。
- 原方法、两个预处理对照、三个类别不平衡适配、逻辑回归和随机森林：共 48 次运行，其中 36 次为 256 轮神经网络训练。
- 保存划分索引、逐样本预测、逐轮训练记录和模型张量。`results/verification.json` 表明完整性和指标重算检查通过。
- German Credit 种子 0 完整 256 轮的基线等价性检查通过：整理版本与作者原始实现预测概率最大差为 0。

实测发现：原模型在 Spambase 的平均准确率约 94.21%，German Credit 约 72.83%。German Credit 仅按平衡准确率选轮时，平均平衡准确率由 65.20% 提高到 72.66%；组合适配为 72.38%，且总体准确率较低。因此不能声称类别加权始终有效，也不能把两份数据上的结果推广为普遍结论。正文给出全部对照及波动。

## 文件说明

| 路径 | 内容 |
| --- | --- |
| `RealMLP期末报告.docx` | 中文正文、公式、实验表格和图 |
| `阅读与答辩说明.md` | 基本概念、结论和常见答辩问题 |
| `src` | 数据准备、模型、批量训练、统计、验证、报告构建代码 |
| `vendor/realmlp_td_s` | 锁定版本的作者原始代码，保留原作者声明 |
| `data` | 原始数据、下载压缩包、来源和哈希 |
| `sources` | 作者稿 v3、作者代码元数据、作业要求、来源说明 |
| `results/metrics.csv` | 每一次运行的实际指标 |
| `results/summary.csv` | 均值与样本标准差 |
| `results/paired_differences.csv` | 相同种子下相对原方法的差异 |
| `results/predictions` | 测试行索引、真实标签和预测概率 |
| `results/histories` | 256 轮验证指标和交叉熵 |
| `results/checkpoints` | 最佳轮网络张量，不包括预处理对象 |
| `logs` | 实际运行日志和本项目公开对话记录 |
| `workflow` | 实验方案和项目形成的 SKILL.md |
| `assets/equations` | 数学公式 PNG 和 LaTeX 源码 |

模型张量只用于核验网络参数。完整推断还需要训练时拟合的类别编码器和缩放器；当前附件没有把它们单独序列化，使用时应运行完整管线重新拟合，不要把 `.pt` 当作开箱即用的业务模型。

## Windows 运行方法

本机项目已建立 `.venv` 并完成实验，可直接在本目录 PowerShell 中运行：

```powershell
.\run_experiments.ps1
```

此命令重算图表并核验已交付结果，不重新训练。训练入口支持断点续跑，已有 `metrics.csv` 中的配置会跳过。

换一台机器，建议 Python 3.11，新建环境并安装依赖：

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install torch==2.5.1 --index-url https://download.pytorch.org/whl/cpu
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

本机原先没有可用的 CPU PyTorch，本项目安装在独立虚拟环境中；为复用已安装的科学计算库，当前本机环境启用了 `system-site-packages`。压缩包不包含虚拟环境。其他机器按上面的干净环境安装方式即可；不同硬件或库实现可能带来细小数值差异。

完全重新训练时，先保留交付结果，再运行：

```powershell
Rename-Item -LiteralPath .\results -NewName results_delivered
.\run_experiments.ps1 -Train
```

`results_delivered` 若已存在，先自行选择不同的备份目录名称。请勿直接删除交付结果。新运行会生成新的 `results`，CPU 即可完成，无需显卡。本次实际耗时见逐次指标，桌面负载会影响速度。

单独运行入口：

```powershell
.\.venv\Scripts\python.exe src\verify_author_equivalence.py
.\.venv\Scripts\python.exe src\run_experiments.py
.\.venv\Scripts\python.exe src\analyze_results.py
.\.venv\Scripts\python.exe src\verify_results.py
.\.venv\Scripts\python.exe src\render_equations.py
.\.venv\Scripts\python.exe src\build_report.py
```

`build_report.py` 需要完整汇总及检查结果。交付正文使用 Codex 的文档运行库构建；训练脚本没有依赖 Codex 或任何外部 API。文稿中的身份和日期可在该脚本开头附近修改。Word 原生导出与逐页图片属于内部排版核验，交付包不包含大型 QA 图片。

## 实验口径与限制

1. 使用原始 UCI 数据，没有声称与作者 OpenML 数据文件和十次随机划分完全一致。三个分层划分的 ± 是样本标准差，并非置信区间。
2. Spambase 位于论文元训练集合，German Credit 位于元测试集合。本文不重新运行跨数据集元调优；Spambase 的观察不是新的独立元测试证据。
3. 基线与独立作者代码一致。预处理对照为了保持基线，在独热编码后处理输入；与原文 B.2 数值列先处理的实验顺序有差别。
4. 适配采用训练集逆频率权重乘整条标签平滑损失，和验证平衡准确率选轮的 2×2 对照；这些基础技术并非本项目发明，贡献在于对该模型的适配和控制实验。
5. 阈值固定 0.5，未根据测试集调参或筛选种子。仅两个数据集和三次划分，不作统计显著性或普遍领先声明。
6. 保存并核对的全文为 arXiv 作者稿 v3；正式 NeurIPS 页面确认出版信息，正式 PDF 本次下载超时，不能声称所存文件就是正式会议排版版。

## 署名与记录

作者原始实现来自 `dholzmueller/realmlp-td-s_standalone`，提交 `a8c73f75dbeae4ab1ba5bc92372c444ffa0f766e`。修改集中于 `src/models.py`，保留原件便于比对。独立代码仓库快照未附许可证文件，不将这些文件重新声明为本项目原创或擅自添加许可证。

Agent 对话附件是本次任务公开消息的真实导出快照，不包含其他聊天、系统提示或内部推理。正文明确说明 Agent 参与，学生仍应阅读论文、理解结果并按课程规定署名、补齐课程和学号信息后提交。
