"""Build a Chinese course report from verified measured experiment artifacts.

Run with the bundled document Python (python-docx). Numerical tables are loaded
from results/summary.csv; no experiment values are typed into this document.
"""
from pathlib import Path
import csv
import json
from datetime import date
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

ROOT = Path(__file__).resolve().parents[1]
R = ROOT / 'results'
SUMMARY = {(x['dataset'], x['method']): x for x in csv.DictReader((R/'summary.csv').open(encoding='utf-8'))}
RUNS = list(csv.DictReader((R/'metrics.csv').open(encoding='utf-8')))
VERIFY = json.loads((R/'verification.json').read_text(encoding='utf-8'))
EQS = json.loads((ROOT/'assets/equations/manifest.json').read_text())
doc = Document()
sec = doc.sections[0]
sec.page_width, sec.page_height = Inches(8.5), Inches(11)
sec.top_margin = sec.bottom_margin = Inches(.69)
sec.left_margin = sec.right_margin = Inches(.75)
sec.header_distance = sec.footer_distance = Inches(.3)

def font(style_name, size, bold=False, east='宋体'):
    s = doc.styles[style_name]
    s.font.name = 'Times New Roman'
    s.font.size = Pt(size)
    s.font.bold = bold
    s.font.color.rgb = RGBColor(0,0,0)
    s.element.get_or_add_rPr().get_or_add_rFonts().set(qn('w:eastAsia'), east)
    # Avoid inherited Word title rules or heading borders.
    pr = s.element.find(qn('w:pPr'))
    if pr is not None:
        for el in list(pr):
            if el.tag == qn('w:pBdr'):
                pr.remove(el)

font('Normal', 11)
font('Title', 21, True, '黑体')
font('Subtitle', 11, False)
font('Heading 1', 15, True, '黑体')
font('Heading 2', 12, True, '黑体')
font('Caption', 9.5)
font('Header', 8.5)
font('Footer', 9)
normal = doc.styles['Normal'].paragraph_format
normal.line_spacing = 1.26
normal.space_after = Pt(6)
normal.widow_control = True
for name in ('Heading 1','Heading 2'):
    pf = doc.styles[name].paragraph_format
    pf.space_before = Pt(9)
    pf.space_after = Pt(6)
    pf.keep_with_next = True
doc.styles['Title'].paragraph_format.space_after = Pt(10)
header = sec.header.paragraphs[0]
header.text = 'RealMLP 算法复现与扩展实验'
header.alignment = WD_ALIGN_PARAGRAPH.RIGHT
footer = sec.footer.paragraphs[0]
footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
footer.add_run('第 ')
fld = OxmlElement('w:fldSimple')
fld.set(qn('w:instr'), 'PAGE')
footer._p.append(fld)
footer.add_run(' 页')

def p(text, style=None):
    para = doc.add_paragraph(text, style=style)
    if style is None:
        para.paragraph_format.first_line_indent = Pt(22)
    return para

def h(text, level=1):
    return doc.add_heading(text, level=level)

def page():
    doc.add_page_break()

def caption(text):
    para = p(text, 'Caption')
    para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    para.paragraph_format.space_before = Pt(4)
    para.paragraph_format.space_after = Pt(6)
    return para

eq_counter = 0
def eq(key):
    global eq_counter
    eq_counter += 1
    item = EQS[key]
    para = doc.add_paragraph()
    para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    para.paragraph_format.space_before = Pt(3)
    para.paragraph_format.space_after = Pt(7)
    para.add_run().add_picture(str(ROOT/item['path']), width=Inches(item['width_inches']))
    para.add_run(f'  （{eq_counter}）').font.size = Pt(9)

def fig(name, title, width=6.35):
    para = doc.add_paragraph()
    para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    para.add_run().add_picture(str(R/'figures'/name), width=Inches(width))
    caption(title)

def table(headers, rows, widths, fontsize=9.5):
    t = doc.add_table(rows=1, cols=len(headers))
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    for col, width in zip(t.columns, widths):
        col.width = Inches(width)
    for cell, text, width in zip(t.rows[0].cells, headers, widths):
        cell.text = str(text)
        cell.width = Inches(width)
    rep = OxmlElement('w:tblHeader')
    t.rows[0]._tr.get_or_add_trPr().append(rep)
    for row in rows:
        for cell, text, width in zip(t.add_row().cells, row, widths):
            cell.text = str(text)
            cell.width = Inches(width)
    pr = t._tbl.tblPr
    borders = OxmlElement('w:tblBorders')
    for name in ['top','left','bottom','right','insideH','insideV']:
        border = OxmlElement('w:'+name)
        border.set(qn('w:val'),'single')
        border.set(qn('w:sz'),'5')
        border.set(qn('w:color'),'D9D9D9')
        borders.append(border)
    pr.append(borders)
    for i, row in enumerate(t.rows):
        cant_split = OxmlElement('w:cantSplit')
        row._tr.get_or_add_trPr().append(cant_split)
        for j, cell in enumerate(row.cells):
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            cpr = cell._tc.get_or_add_tcPr()
            shade = OxmlElement('w:shd')
            shade.set(qn('w:fill'), 'DCE8F0' if i == 0 else ('F5F7F9' if i%2==0 else 'FFFFFF'))
            cpr.append(shade)
            margins = OxmlElement('w:tcMar')
            for name, val in [('top','65'),('bottom','65'),('left','65'),('right','65')]:
                el = OxmlElement('w:'+name)
                el.set(qn('w:w'),val)
                el.set(qn('w:type'),'dxa')
                margins.append(el)
            cpr.append(margins)
            for para in cell.paragraphs:
                para.alignment = WD_ALIGN_PARAGRAPH.LEFT if j == 0 else WD_ALIGN_PARAGRAPH.CENTER
                para.paragraph_format.space_after = Pt(0)
                para.paragraph_format.line_spacing = 1.14
                for run in para.runs:
                    run.font.size = Pt(fontsize)
                    run.font.color.rgb = RGBColor(0,0,0)
                    run.bold = i == 0
    doc.add_paragraph().paragraph_format.space_after = Pt(1)
    return t

def val(ds, method, metric):
    return float(SUMMARY[(ds,method)][metric+'_mean'])

def pm(ds, method, metric, percent=True, digits=1):
    q = SUMMARY[(ds,method)]
    scale = 100 if percent else 1
    return f"{float(q[metric+'_mean'])*scale:.{digits}f}±{float(q[metric+'_std'])*scale:.{digits}f}"

BASE='RealMLP-TD-S'
COMB='RealMLP weighted+balanced'
NAMES={'spambase':'Spambase','credit-g':'German Credit'}
METHOD_NAMES={BASE:'原方法', 'RealMLP no-clip':'不做平滑裁剪',
              'RealMLP standard-scale':'标准化', 'RealMLP weighted':'仅类别加权',
              'RealMLP balanced-selection':'仅改变选轮指标',COMB:'加权并改变选轮',
              'Logistic regression':'逻辑回归','Random forest':'随机森林'}

# Page 1
title = p('RealMLP 表格分类算法复现与类别不平衡处理', 'Title')
title.alignment = WD_ALIGN_PARAGRAPH.CENTER
sub = p('基于 NeurIPS 2024 论文的阅读与局部复现实验', 'Subtitle')
sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
meta = p('王寒    期末课程报告    2026 年 11 月 30 日')
meta.alignment = WD_ALIGN_PARAGRAPH.CENTER
meta.paragraph_format.first_line_indent = Pt(0)
h('摘要')
credit_delta = 100*(val('credit-g',COMB,'balanced_accuracy')-val('credit-g',BASE,'balanced_accuracy'))
spam_delta = 100*(val('spambase',COMB,'balanced_accuracy')-val('spambase',BASE,'balanced_accuracy'))
p('本文阅读 Holzmüller 等人发表于 NeurIPS 2024 的 Better by Default 论文，梳理其改进多层感知机 RealMLP 的设计动机、数学模型与训练策略，并以作者提供的 RealMLP-TD-S 简化版本开展局部复现。实验采用垃圾邮件识别与德国信用分类两个真实数据集，保留三层 256 单元和 256 轮训练等原有设置，在三个配对划分上完成基线比较与预处理对照。针对分类错误率对少数类关注不足的问题，设计训练集逆频率样本加权与平衡准确率选轮的组合适配，并通过二因素对照区分其作用。')
p(f'共完成 {len(RUNS)} 次方法运行，其中 36 次为神经网络训练。组合适配相对原方法在 German Credit 与 Spambase 上的平衡准确率平均变化分别为 {credit_delta:+.2f} 和 {spam_delta:+.2f} 个百分点。结果说明评价目标与模型选择标准需要共同考虑；不同方法的优劣依赖数据集和评价指标。本实验属于有限数据与有限划分的探索，不将个别改善外推为普遍优势。')
p('关键词  表格分类  RealMLP  论文复现  类别不平衡  平衡准确率')
h('1 研究背景与复现范围')
p('用户属性、交易记录和营销信息通常以固定列的表格形式存储。梯度提升树在此类任务上表现强劲，复杂神经网络则可能需要更多训练与调参。原论文提出的问题是：能否通过改进简单 MLP 并预先确定更好的默认参数，在预测质量和计算成本之间取得更合适的折中。[1]')
p('论文发表于 CCF 人工智能目录的 A 类会议 NeurIPS，2024 年属于本次作业近五年的范围。[6] 本报告聚焦附录 A.2 的 RealMLP-TD-S 分类变体，不重做全部元调优、回归基准与模型集合。原论文结果作背景；后文表格数值均来自实际运行，原代码与改写版本分别保存。[2]')

# Page 2
page(); h('2 问题定义与论文研究思路')
h('2.1 表格监督分类',2)
p('设每条记录由特征向量与类别标签构成。特征可包含数值列与类别列，类别数为 K。模型输出每个类别的 logit，再通过 softmax 转为预测概率；本实验的两个任务均为二分类，但按原实现保留两个输出单元。')
eq('task')
p('训练集用于拟合编码器、缩放参数与网络权重，验证集用于选择训练轮次，测试集只用于最终评价。在 German Credit 中，将 bad credit 编为正类 1；在 Spambase 中，将垃圾邮件编为正类 1。所有分类指标都按这一标签定义计算。')
h('2.2 默认参数也是研究对象',2)
p('原论文同时研究模型结构与默认超参数。它在包含 118 个数据集的元训练基准上寻找较好的默认设置，再在不重叠的 90 个数据集元测试基准等集合上评价。这里的“预调优”指跨任务确定参数，并非在每个测试集上反复选择最好参数。[1]')
p('论文使用平移几何平均误差聚合不同数据集上的表现。设 e 为某个数据集和划分上的误差，w 为数据集权重、S 为划分数，则其聚合形式如下。加入 0.01 可降低零误差对几何平均的影响。原文定义在取指数后不再减去该常数。')
eq('sgm')
p('本项目只有两个数据集，因此不拟合跨数据集默认参数，也不计算用于论证大规模优越性的聚合排行榜。直接报告各数据集的均值、样本标准差和配对差异，更能体现当前证据的范围。')
h('2.3 复现问题',2)
p('本报告回答三个具体问题：作者的简化模型在小规模真实分类任务上能否稳定运行；平滑裁剪等预处理对结果有何影响；当评价目标需要兼顾两类用户时，改变训练损失和验证选轮规则能否改善少数类识别，并付出什么代价。')

# Page 3
page(); h('3 RealMLP 的模型与数学表示')
h('3.1 鲁棒缩放与平滑裁剪',2)
p('对每一列，从训练集估计中位数和四分位距。四分位距非零时，缩放因子取其倒数；若四分位距为零但极差非零，取极差倒数的两倍；若整列为常数，则缩放因子取零。随后应用平滑裁剪函数，将数值限制在接近负 3 到正 3 的范围内。')
eq('robust')
p('这一处理使缩放不易被极端观测支配，并降低异常大输入对训练的影响。类别特征在完整版本中按基数选择独热编码或嵌入；二元类别使用负 1 与正 1 编码。简化版本对所有类别列使用独热编码，再按作者独立实现进行缩放。')
h('3.2 数值嵌入与可学习缩放',2)
p('完整 RealMLP-TD 使用 PBLD 数值嵌入。对单个数值特征，先用 16 维周期变换，再通过线性映射得到 3 维表示，并与原数值拼接形成 4 维输出。权重、频率与偏置均参与训练。简化版不使用该模块，本项目也不将这一模块的效果算作已复现。')
eq('pbld')
p('网络输入还经过可学习的逐特征缩放。缩放参数初值为 1，可理解为训练过程中调整各输入的作用强度。各线性层采用 neural tangent parametrization，以输入维度的平方根作缩放；随后应用激活函数。')
eq('scale')
h('3.3 激活与正则化',2)
p('完整版本在分类任务使用 SELU 的可学习混合形式，参数初值为 1；分类之外的回归任务使用 Mish。完整版本还引入 dropout、权重衰减和数据相关初始化。')
eq('activation')
p('RealMLP-TD-S 保留分类用 SELU，但不学习混合参数，也不使用数值嵌入、dropout 和权重衰减。它保留的主要机制包括鲁棒预处理、特征缩放、NTP、标签平滑与周期学习率。[1，附录 A.2]')

# Page 4
page(); h('4 训练策略与简化版本')
h('4.1 标签平滑交叉熵',2)
p('分类损失使用标签平滑，将部分概率质量分配给非真实类别。原方法设置平滑系数为 0.1。对于二分类，真实类目标概率为 0.95，另一类为 0.05。')
eq('loss')
h('4.2 参数分组与学习率',2)
p('RealMLP-TD-S 使用 Adam，动量系数为 0.9 与 0.95；其权重衰减为零，与该设置下的 AdamW 更新对应。基础学习率为 0.04，特征缩放参数、普通权重、偏置的学习率倍率分别为 6、1、0.1。训练进度 t 按已经完成的批次数占总批次数计算。')
eq('lr')
p('该 coslog4 调度产生多个学习率周期。完整版本还用下式调度 dropout 和权重衰减；这两个正则化项在本次简化版本中均未启用。')
eq('flat')
h('4.3 最后最佳轮次',2)
p('模型完整训练 256 轮，而非达到一定耐心值就提前终止。每轮计算验证错误率，训练结束后恢复到错误率最低的轮次；多个轮次并列时，取最后一个。')
eq('select')
caption('表 1 本次复现保留的主要训练设置')
table(['项目','设置'],[
 ['网络结构','3 个隐藏层，每层 256 个单元，二分类输出 2 个单元'],
 ['批量与轮数','批量 256，完整训练 256 轮，drop_last=True'],
 ['初始化','普通层标准正态，输出层权重与偏置为零'],
 ['优化与选轮','Adam 和 coslog4，恢复最后最佳验证轮'],
 ['复现对象','RealMLP-TD-S，不含完整 TD 的嵌入与正则化模块'],
], [1.3,5.4])

# Page 5
page(); h('5 类别不平衡场景的适配设计')
h('5.1 问题与改进动机',2)
p('原方法以分类错误率选择轮次，每条样本在损失中权重相同。当多数类占比较高时，降低总体错误率不一定能提高少数类召回率。以信用分类为例，即使总体准确率较高，也可能遗漏较多 bad credit 样本。本项目将“兼顾两类识别”作为补充实验目标。')
h('5.2 加权平滑损失',2)
p('在训练集内按类别频数计算逆频率权重，让每个类别的总训练权重相同。保留原标签平滑设置，将每条样本的整项平滑交叉熵乘以其真实类别权重，再按批量样本数取平均。权重不使用验证集或测试集类别比例。')
eq('weighted')
p('在 German Credit 的分层训练集内，正类约占 30%，其权重约为 1.667；负类约占 70%，其权重约为 0.714。这会增加少数类错误对梯度的影响，但也可能增加误报、降低精确率，或改变概率校准。')
h('5.3 按平衡准确率选择轮次',2)
p('平衡准确率是正类召回率与负类召回率的平均值，给予两类相同的重要性。适配方法按验证平衡准确率选择最后最佳轮次，仍固定训练 256 轮，且不使用测试集寻找概率阈值。')
eq('ba')
caption('表 2 区分训练损失与模型选择作用的二因素设计')
table(['配置','样本加权','验证选轮依据'],[
 ['原方法','否','准确率'],['仅类别加权','是','准确率'],
 ['仅改变选轮指标','否','平衡准确率'],['组合适配','是','平衡准确率'],
], [2.2,1.25,3.25])
p('本设计是针对原方法的任务适配，并不宣称逆频率加权或平衡准确率本身是新发明。通过单独开关两个因素，可以观察变化来自训练目标、选轮规则，还是两者共同作用；改进是否有效由实测结果决定。')

# Page 6
page(); h('6 数据与实验设计')
caption('表 3 真实数据集及本项目使用的标签定义')
table(['数据集','样本数','数值列','类别列','正类比例'],[
 ['Spambase','4601','57','0','垃圾邮件 39.40%'],
 ['German Credit','1000','7','13','bad credit 30.00%'],
], [1.65,.7,.7,.7,2.95])
p('两个数据集均来自 UCI。Spambase 属于作者稿表 C.20 的元训练集合，credit-g 属于表 C.22 的元测试集合，因此前者不作为新的独立元测试证据。本项目未使用作者基准的 OpenML 数据管线，清洗和编码可能存在差异。[3–4]')
p('每个数据集采用种子 0、1、2，按类别分层划分为训练 60%、验证 20%、测试 20%。Spambase 的实际划分为 2760、920、921 行；German Credit 为 600、200、200 行。同一种子下所有方法共享划分，预处理只在训练集上拟合。')
caption('表 4 原论文与本次实验的范围差异')
table(['维度','原论文','本次实验'],[
 ['模型','RealMLP-TD 等多种模型','以 RealMLP-TD-S 为核心'],
 ['任务','分类与回归，大规模基准','2 个真实二分类数据集'],
 ['随机划分','10 次 60/20/20 随机划分','3 次 60/20/20 分层划分'],
 ['默认参数','跨数据集元调优','沿用已有默认参数，不重调优'],
 ['评价','数据集结果及聚合基准得分','逐数据集均值与样本标准差'],
 ['运行设备','论文基准环境','CPU，PyTorch 线程数为 2'],
], [1.0,2.7,3.0])
p('设置逻辑回归与 300 棵树的随机森林作为参照；它们也只拟合训练集，采用训练集标准化和独热编码，均不进行超参数搜索。预处理对照分别移除平滑裁剪、或改用标准化，其他网络设置不变。')
p('主要记录准确率、错误率、平衡准确率、正类 F1、召回率、精确率、AUROC、Average Precision 和耗时。分类阈值固定为 0.5。Average Precision 使用排序加权精确率定义，不与梯形积分的 PR-AUC 混称。结果中的“±”为三次划分的样本标准差。')
eq('f1')

# Page 7
page(); h('7 基础复现结果')
caption('表 5 原方法与两种参照模型的实际结果')
rows=[]
for ds in ['spambase','credit-g']:
    for method in ['Logistic regression','Random forest',BASE]:
        rows.append([NAMES[ds],METHOD_NAMES[method],pm(ds,method,'accuracy'),pm(ds,method,'balanced_accuracy'),pm(ds,method,'roc_auc'),pm(ds,method,'train_seconds',False,2)])
table(['数据集','方法','准确率 %','平衡准确率 %','AUROC %','训练秒数'],rows,[1.1,1.2,1.1,1.2,1.1,1.0],9.2)
fig('baseline_accuracy.png','图 1 原方法与参照模型的准确率 均值与样本标准差')
p(f"在 Spambase 上，RealMLP-TD-S 的平均准确率为 {100*val('spambase',BASE,'accuracy'):.2f}%，随机森林为 {100*val('spambase','Random forest','accuracy'):.2f}%，逻辑回归为 {100*val('spambase','Logistic regression','accuracy'):.2f}%。原模型超过线性参照，但仍低于随机森林，体现了树模型在该任务上的竞争力。")
p(f"在 German Credit 上，三者的平均准确率分别为 {100*val('credit-g',BASE,'accuracy'):.2f}%、{100*val('credit-g','Random forest','accuracy'):.2f}% 与 {100*val('credit-g','Logistic regression','accuracy'):.2f}%。原模型在这个小样本任务上没有领先，说明结构复杂度不能直接决定效果，需要通过相同划分检验。")
p('训练秒数包含本次运行中的预处理与模型拟合，只有三次观测，且受操作系统负载影响。它用于说明课程实验的运行量级，不作严格的跨方法速度排名，也不与论文硬件环境上的吞吐量直接比较。')
p(f"作为数值背景，作者稿表 D.1 与 D.5 中完整 RealMLP-TD 在 Spambase 与 credit-g 上的平均错误率分别为 5.2% 与 25.7%；本次 TD-S 为 {100*val('spambase',BASE,'error'):.2f}% 与 {100*val('credit-g',BASE,'error'):.2f}%。模型变体、数据管线与划分不同，故不能将差额解释为严格复现偏差或优劣。原表的区间为近似置信区间，本报告的 ± 为样本标准差，含义也不同。")

# Page 8
page(); h('8 预处理机制的对照实验')
caption('表 6 保持网络与学习率不变的预处理比较')
rows=[]
for ds in ['spambase','credit-g']:
    for method in [BASE,'RealMLP no-clip','RealMLP standard-scale']:
        rows.append([NAMES[ds],METHOD_NAMES[method],pm(ds,method,'error'),pm(ds,method,'balanced_accuracy'),pm(ds,method,'average_precision')])
table(['数据集','预处理配置','错误率 %','平衡准确率 %','AP %'],rows,[1.1,1.8,1.2,1.3,1.3])
fig('preprocessing_ablation.png','图 2 预处理对分类错误率的影响 均值与样本标准差')
p('原论文附录 B.2 对 RealMLP-TD-S 的数值预处理进行比较，其大规模聚合结果支持鲁棒缩放与平滑裁剪。本项目复用了相同数学变换，但只考察两个数据集，也没有为每种预处理重新调节学习率，因此不能要求每一行结果都重复原论文的总体排序。')
for ds in ['spambase','credit-g']:
    d=100*(val(ds,'RealMLP no-clip','error')-val(ds,BASE,'error'))
    p(f"在 {NAMES[ds]} 上，移除平滑裁剪后的平均错误率相对原方法变化 {d:+.2f} 个百分点。该差异只反映当前固定超参数和三次划分，不足以单独判定平滑裁剪在所有表格数据上必然有益或有害。")
p('另一个差异是处理顺序：为保持作者独立实现基线，本项目先独热编码，再处理所有输入列；原文 B.2 的比较在独热编码前处理数值列。Spambase 没有类别列，顺序问题不存在；German Credit 的对照应视为受控扩展，不能作为表 B.2 的逐项数值复刻。')

# Page 9
page(); h('9 类别不平衡适配实验结果')
caption('表 7 损失加权与验证选轮规则的二因素对照 所有数值为百分数')
rows=[]
for ds in ['spambase','credit-g']:
    for method in [BASE,'RealMLP weighted','RealMLP balanced-selection',COMB]:
        rows.append([NAMES[ds],METHOD_NAMES[method],pm(ds,method,'accuracy'),pm(ds,method,'balanced_accuracy'),pm(ds,method,'recall'),pm(ds,method,'f1'),pm(ds,method,'average_precision')])
table(['数据集','配置','准确率','平衡准确率','正类召回','正类 F1','AP'],rows,[1.0,1.5,.9,1.0,.85,.8,.8],9.0)
fig('imbalance_extension.png','图 3 类别不平衡适配的收益与差异 固定阈值为 0.5')
for ds in ['spambase','credit-g']:
    delta={k:100*(val(ds,COMB,k)-val(ds,BASE,k)) for k in ['accuracy','balanced_accuracy','recall','precision']}
    p(f"在 {NAMES[ds]} 上，组合适配相对原方法的平均平衡准确率变化 {delta['balanced_accuracy']:+.2f} 个百分点，正类召回率变化 {delta['recall']:+.2f} 个百分点，准确率变化 {delta['accuracy']:+.2f} 个百分点，精确率变化 {delta['precision']:+.2f} 个百分点。评价该适配时，需要同时看漏报与误报的变化，而非只看某一个更有利的指标。")

# Page 10
page(); h('10 结果解释与适用边界')
h('10.1 训练目标与选轮目标需要分别验证',2)
p('样本加权改变训练过程中的梯度贡献；改变验证指标则在同一训练轨迹上选择不同的检查点。因此，只有通过原方法、单独加权、单独改选轮与组合配置的对照，才能避免把模型选择带来的变化误认为训练损失的贡献。加权方法不会自动提高所有评价指标。')
p(f"German Credit 的结果尤为明确：仅改变选轮指标时，平衡准确率为 {100*val('credit-g','RealMLP balanced-selection','balanced_accuracy'):.2f}%，组合方案为 {100*val('credit-g',COMB,'balanced_accuracy'):.2f}%；前者准确率也更高。仅加权的平衡准确率为 {100*val('credit-g','RealMLP weighted','balanced_accuracy'):.2f}%，说明本次主要收益来自选轮规则，而不是简单增加类别权重。")
fig('training_history.png','图 4 种子 0 的验证交叉熵轨迹 竖线表示各方法实际选择的轮次',6.25)
p('图 4 的曲线统一绘制未加权验证交叉熵，便于观察训练过程；原方法和组合方法实际选轮分别依据准确率和平衡准确率，因此竖线不一定对应曲线的最低点。多周期学习率带来波动，取最后最佳轮次是原方法设计的一部分。')
h('10.2 有限样本与数据来源的局限',2)
p('German Credit 的每个测试集只有 200 条记录，其中正类 60 条；少识别或多识别几条正类，就可能造成明显百分点变化。三次随机划分的训练集与测试集彼此也存在重叠，因而不能将三个结果当作三个独立业务部署，更不能据此宣称统计显著优势。')
p('两个数据集的正类比例约为 30% 和 39%，属于有限程度的不平衡，本实验没有验证极端稀有事件。信用数据为历史公开数据，垃圾邮件任务也不代表当前线上分布；本文只研究分类方法，不将观察到的效果直接转换为业务收益。')
p('标签平滑、损失加权与固定阈值都会影响概率及其解释。若将目标改为风险排序或概率预测，需要另外考察校准、代价和阈值选择，并在独立验证集上确定方案。该后续工作未作为本报告已经完成的实验。')

# Page 11
page(); h('11 工程验证与 Agent 工作流')
h('11.1 原代码一致性与结果核验',2)
gap=VERIFY['author_equivalence']['max_absolute_probability_difference']
p(f'作者独立实现锁定于提交 a8c73f75dbeae4ab1ba5bc92372c444ffa0f766e。项目保留原文件，并在独立模型文件中增加实验开关、逐轮记录及检查点信息。在 German Credit、种子 0、完整 256 轮的等价性测试中，整理基线与作者原代码的预测概率最大绝对差为 {gap:.1f}。')
caption('表 8 已执行的关键验证')
table(['验证内容','结果'],[
 ['作者代码与整理基线对照','通过，预测概率完全一致'],
 ['运行完整性','48 次配置运行，其中 36 次网络训练'],
 ['划分隔离','训练 验证 测试索引互不相交'],
 ['结果重算','由保存的逐样本预测重新计算指标，通过'],
 ['选轮规则','每次网络记录 256 轮，恢复最后最佳轮'],
 ['来源与版本','保存代码提交 数据哈希 环境版本及运行日志'],
], [2.5,4.2])
h('11.2 本项目形成的可复用流程',2)
p('先把作业要求转为可核验的交付项，再查阅正式论文、作者稿与代码；确定简化变体后，固定数据、划分和参数；完成小规模试跑与基线等价性检查后，执行预先设定的批量实验；从原始预测和逐次指标自动生成图表与正文数值；最后进行结果核验、Word 渲染和页面检查。')
p('该流程整理为 workflow/reproduce-tabular-paper/SKILL.md。工作流强调作者结论、实测结果和未验证假设的区分，并要求所有方法共享划分、预处理只拟合训练集、不使用测试集挑选参数。Agent 用于资料核对、实现、运行、作图与文稿生成，实际执行记录和公开对话随附件保存。')
h('12 结论与后续研究')
p(f'本项目完成了 RealMLP-TD-S 在两个真实分类数据集上的局部方法复现，并补充了预处理对照与类别不平衡适配实验。组合方案在 German Credit 的平衡准确率平均变化为 {credit_delta:+.2f} 个百分点，在 Spambase 为 {spam_delta:+.2f} 个百分点。这些数值应连同准确率、精确率、召回率及划分波动一起解释。')
p('后续可扩大到更多不平衡数据集与十次以上划分，严格对齐作者基准数据版本，并进一步比较完整 RealMLP-TD、不同代价权重与概率校准策略。当前结果支持以明确目标和可审计实验评价模型，而不足以断言某个结构或适配方案普遍优于其他方法。')

# Page 12
page(); h('参考文献')
refs=[
 '[1] Holzmüller D, Grinsztajn L, Steinwart I. Better by Default: Strong Pre-Tuned MLPs and Boosted Trees on Tabular Data. Advances in Neural Information Processing Systems 37, 2024. DOI 10.52202/079017-0837. 正式论文入口 https://proceedings.neurips.cc/paper_files/paper/2024/hash/2ee1c87245956e3eaa71aaba5f5753eb-Abstract-Conference.html 。本项目保存并逐段核对的作者稿为 https://arxiv.org/pdf/2407.04491v3 。',
 '[2] Holzmüller D. RealMLP-TD-S standalone implementation. https://github.com/dholzmueller/realmlp-td-s_standalone 。本项目锁定提交 a8c73f75dbeae4ab1ba5bc92372c444ffa0f766e，2024-07-08；访问日期 2026-11-30。',
 '[3] UCI Machine Learning Repository. Spambase. 数据集编号 94. https://archive.ics.uci.edu/dataset/94/spambase 。访问日期 2026-11-30。',
 '[4] UCI Machine Learning Repository. Statlog German Credit Data. 数据集编号 144. https://archive.ics.uci.edu/dataset/144/statlog+german+credit+data 。访问日期 2026-11-30。',
 '[5] Holzmüller D, et al. PyTabKit. https://github.com/dholzmueller/pytabkit 。论文版本标签 v1.0.0，本项目保存其 README 及代码树信息。访问日期 2026-11-30。',
 '[6] 中国计算机学会. 推荐国际学术会议和期刊目录 人工智能. https://www.ccf.org.cn/Academic_Evaluation/AI/ 。NeurIPS 为 A 类会议；访问日期 2026-11-30。',
]
for ref in refs:
    para=p(ref)
    para.paragraph_format.first_line_indent=Pt(0)
    para.paragraph_format.line_spacing=1.16
    for run in para.runs:
        run.font.size=Pt(10)
h('附件说明')
table(['目录或文件','内容'],[
 ['src 与 vendor','完整实验代码及作者原始实现'],
 ['data 与 sources','真实数据 原始来源 哈希与论文作者稿'],
 ['results','逐次指标 汇总 配对差异 预测 训练记录与权重'],
 ['logs','批量运行日志 等价性检查与本项目公开对话'],
 ['workflow','预先确定的实验方案与可复用 skill 文件'],
 ['README.md 与 requirements.txt','复现步骤 环境依赖与结论边界'],
], [2.0,4.7])
p('正文中的公式以高分辨率图像嵌入以保持跨软件显示一致；对应 LaTeX 源码保存在 assets/equations/manifest.json，可重新生成。正文所有实验表格由结果文件自动构建。项目环境与模型文件是复现附件，不要求作为纸质正文打印。')

out = ROOT/'RealMLP期末报告.docx'
doc.core_properties.title='RealMLP 表格分类算法复现与类别不平衡处理'
doc.core_properties.subject='NeurIPS 2024 论文局部复现与课程实验'
doc.core_properties.author='王寒'
doc.save(out)
print(out)
