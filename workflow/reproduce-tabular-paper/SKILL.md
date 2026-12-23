---
name: reproduce-tabular-paper
description: Reproduce a tabular machine learning paper with pinned author code, paired data splits and an auditable course report. Use for this RealMLP project or an explicitly requested similar paper reproduction.
---

# 表格机器学习论文复现工作流

先读论文方法、附录中的具体变体和作者代码，建立三类证据：原论文结论、本次实测结果、尚未验证的假设。不要把三类内容混写。

## 固定复现对象

- 在本项目中，复现对象是论文附录 A.2 的 RealMLP-TD-S，而非完整 RealMLP-TD。原代码保存在 `vendor/realmlp_td_s`，锁定提交见 `sources/standalone_manifest.json`。
- 先运行 `src/verify_author_equivalence.py`，确认不带改进项的整理版本与作者版本预测一致。原始 vendor 文件保持不变，修改集中在 `src/models.py`。
- 模型训练采用原有 256 轮、三层 256 单元、coslog4 学习率和最后最佳验证轮选择。变更这些设置时在报告中列出差异。

## 实验顺序

1. `prepare_data.py` 获取公开真实数据，保留来源与 SHA256。
2. `run_experiments.py --pilot --datasets credit-g --seeds 0 --methods RealMLP-TD-S` 验证全流程和耗时。
3. `verify_author_equivalence.py` 检验基线等价性。
4. `run_experiments.py --seeds 0 1 2` 执行预先确定的所有配置。
5. `analyze_results.py` 从逐次指标生成汇总和图，不手工改写实验数值。
6. `verify_results.py` 由保存的预测重算指标，检验划分隔离和每次实验的完整性。
7. `build_report.py` 根据汇总表生成 Word；渲染后检查所有页面。

## 影响结论的约束

- 划分必须先于拟合预处理；中位数、四分位距、标准化、独热编码和类别权重只由训练集估计。
- 同一种子下所有方法共享 60/20/20 分层划分。验证集只用于选择轮次，测试集只用于最终评价。
- 类别加权与平衡准确率选择是两个独立因素，分别运行单因素配置和组合配置。
- 原论文使用十次划分和大规模基准；本项目只用两个原始数据集、三次分层划分和简化变体。这是局部方法复现，不能称为整篇结果完全复现。
- 均值与样本标准差是描述性统计，不当作统计显著性或跨业务泛化证据。负结果也要完整报告。
- 概率阈值固定为 0.5；不得从测试集挑阈值或挑随机种子。调参只能使用训练与验证数据。

## 交付

报告、完整源代码、数据来源、逐次指标、预测、训练记录、环境版本、公开对话记录和此工作流一起归档。对话记录只导出本项目的用户与助手公开消息，不含内部推理或无关聊天。
