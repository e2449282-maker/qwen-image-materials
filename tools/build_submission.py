"""Build the submission PDF and PPTX from verified experiment data."""

import argparse
import csv
from datetime import datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
from statistics import median
from xml.sax.saxutils import escape

from PIL import Image as PILImage
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Image, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

ROOT = Path(__file__).resolve().parents[1]
RAW, EVIDENCE = ROOT / "raw", ROOT / "evidence"
SUITE = ROOT.parent / "qwen-image-core/benchmarks/qwen_image/workloads.json"
CONFIGS = {"baseline":"B 基线", "steps":"S 减步", "quant":"Q 量化", "combined":"SQ 组合", "memory":"M 低预算"}
CASES = {"still-life":"静物", "sign":"店招", "landscape":"风景"}
EFFECTS = {
    "steps_at_q3":"Q3_K_S 20 步降至 8 步",
    "steps_at_q2":"Q2_K 20 步降至 8 步",
    "quant_at_20":"20 步时 Q3_K_S 降至 Q2_K",
    "quant_at_8":"8 步时 Q3_K_S 降至 Q2_K",
    "budget_at_q2_8":"预算 5 GiB 降至 3.5 GiB",
    "combined_vs_baseline":"基线 B 切换至组合 SQ",
}
INK = colors.HexColor("#172b3b")
MUTED = colors.HexColor("#536674")
GRID = colors.HexColor("#d4dfe6")
PALE = colors.HexColor("#e4edf3")
CN_TZ = timezone(timedelta(hours=8))


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def s(value, digits=2):
    return "—" if value is None else f"{value:.{digits}f}"


def china_time(iso):
    return datetime.fromisoformat(iso).astimezone(CN_TZ).strftime("%Y-%m-%d %H:%M:%S")


class Project:
    def __init__(self, analysis, charts, identity):
        self.charts = charts
        self.identity = identity
        self.data = read_json(analysis / "summary.json")
        self.plan = read_json(SUITE)
        self.rows = self.data["runs"]
        self.records = {(r["case"], r["config"]):r for r in self.rows if r["success"]}
        quality = analysis / "quality.json"
        self.quality = read_json(quality) if quality.exists() else {}
        self.snapshot, self.snapshot_meta, self.snapshot_run = self.screenshot()
        self.wddm_csv = next(iter(sorted(EVIDENCE.glob("wddm-sd-cli-*.csv"))), None)
        self.wddm_meta = read_json(self.wddm_csv.with_suffix(".json")) if self.wddm_csv else {}
        self.wddm_3d = self.read_wddm()

    def screenshot(self):
        metadata = EVIDENCE / "taskmgr-rtx4060-live.json"
        if not metadata.exists():
            return None, {}, None
        meta = read_json(metadata)
        path = EVIDENCE / meta["file"]
        if hashlib.sha256(path.read_bytes()).hexdigest() != meta["sha256"]:
            raise ValueError("Task Manager screenshot differs from the original capture")
        at = datetime.fromisoformat(meta["captured_utc"])
        matching = []
        for row in self.rows:
            start = datetime.fromisoformat(row["started_utc"])
            if start <= at <= start + timedelta(seconds=row["wall_s"]):
                matching.append(row["id"])
        return path, meta, matching[0] if len(matching) == 1 else None

    def read_wddm(self):
        if not self.wddm_csv:
            return []
        with self.wddm_csv.open(newline="", encoding="utf-8-sig") as stream:
            return [float(row["util_percent"]) for row in csv.DictReader(stream)
                    if row["engine"].endswith("engtype_3d")]

    def metric(self, key, field="speedup_median"):
        return self.data["pairs"][key][field]

    def count(self, key):
        return self.data["pairs"][key]["n_pairs"]

    def png(self, case, config):
        row = self.records.get((case, config))
        return RAW / row["png"] if row else None

    def quality_score(self, case, config):
        checks = self.quality.get(case, {}).get(config, {}).get("checks")
        return f"{sum(checks)}/5" if checks else "—"


class Report:
    def __init__(self, path):
        self.path, self.story = path, []
        fonts = Path("C:/Windows/Fonts")
        pdfmetrics.registerFont(TTFont("CN", str(fonts / "msyh.ttc"), subfontIndex=0))
        pdfmetrics.registerFont(TTFont("CN-Bold", str(fonts / "msyhbd.ttc"), subfontIndex=0))

    def text(self, value, style="body"):
        settings = {
            "title":("CN-Bold",28,39,INK,11), "subtitle":("CN",15,25,MUTED,13),
            "head":("CN-Bold",19,29,INK,11), "sub":("CN-Bold",12,19,INK,7),
            "body":("CN",10.6,18,INK,8), "small":("CN",8.8,14,MUTED,7),
            "caption":("CN",8.8,14,MUTED,8),
        }
        font,size,line,color,after = settings[style]
        paragraph = ParagraphStyle(style,fontName=font,fontSize=size,leading=line,
            textColor=color,spaceAfter=after,alignment=TA_CENTER if style=="caption" else 0,
            keepWithNext=style in ("head","sub"),wordWrap="CJK")
        self.story.append(Paragraph(escape(str(value)).replace("\n","<br/>"),paragraph))

    def page(self, title):
        self.story.append(PageBreak())
        self.text(title,"head")

    def table(self, headers, rows, widths, size=9):
        def cell(value,bold=False):
            return Paragraph(escape(str(value)),ParagraphStyle("cell",fontName="CN-Bold" if bold else "CN",
                fontSize=size,leading=size+4,textColor=INK,wordWrap="CJK"))
        content = [[cell(x,True) for x in headers]] + [[cell(x) for x in row] for row in rows]
        table = Table(content,colWidths=[x*mm for x in widths],hAlign="LEFT",repeatRows=1)
        table.setStyle(TableStyle([
            ("BACKGROUND",(0,0),(-1,0),PALE),
            ("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.white,colors.HexColor("#f7f9fa")]),
            ("GRID",(0,0),(-1,-1),.38,GRID),("VALIGN",(0,0),(-1,-1),"MIDDLE"),
            ("LEFTPADDING",(0,0),(-1,-1),6),("RIGHTPADDING",(0,0),(-1,-1),6),
            ("TOPPADDING",(0,0),(-1,-1),5),("BOTTOMPADDING",(0,0),(-1,-1),5),
        ]))
        self.story.extend([table,Spacer(1,3*mm)])

    def picture(self, path, caption, wide=166, high=100):
        if path is None or not path.is_file():
            return
        with PILImage.open(path) as im:
            w,h = im.size
        scale = min(wide*mm/w,high*mm/h)
        self.story.append(Image(str(path),width=w*scale,height=h*scale))
        self.story.append(Spacer(1,1.6*mm))
        self.text(caption,"caption")

    def image_row(self, paths, labels):
        images = [Image(str(path),width=30.1*mm,height=30.1*mm) if path else "" for path in paths]
        captions = [Paragraph(escape(label),ParagraphStyle("thumb",fontName="CN",
            alignment=TA_CENTER,fontSize=8.2,leading=12,textColor=MUTED)) for label in labels]
        table = Table([images,captions],colWidths=[33.2*mm]*5)
        table.setStyle(TableStyle([("ALIGN",(0,0),(-1,-1),"CENTER"),
            ("LEFTPADDING",(0,0),(-1,-1),0),("RIGHTPADDING",(0,0),(-1,-1),0)]))
        self.story.append(table)

    def save(self):
        def footer(canvas, doc):
            canvas.setFont("CN",8.4)
            canvas.setFillColor(MUTED)
            canvas.drawString(22*mm,12*mm,"计算机组成原理课程设计   Qwen-Image")
            canvas.drawRightString(188*mm,12*mm,str(doc.page))
        SimpleDocTemplate(str(self.path),pagesize=A4,leftMargin=21*mm,rightMargin=21*mm,
            topMargin=17*mm,bottomMargin=20*mm,title="基于 RTX 4060 的 Qwen-Image 单机推理优化"
        ).build(self.story,onFirstPage=footer,onLaterPages=footer)


def make_pdf(p, output):
    r = Report(output / "Qwen-Image-实验报告.pdf")
    r.story.append(Spacer(1,17*mm))
    r.text("计算机组成原理课程设计","subtitle")
    r.text("基于 RTX 4060 的\nQwen-Image 单机推理优化","title")
    r.text("题目二  多模态与语音","subtitle")
    fields = tuple(field for field in ("姓名","学号","班级") if field in p.identity) if p.identity else ("姓名","学号","班级")
    r.text("    ".join(f"{field} {p.identity.get(field) or '____________________'}" for field in fields),"small")
    r.text("Windows 11 · AMD Ryzen 9 7945HX · NVIDIA RTX 4060 Laptop GPU","small")
    r.story.append(Spacer(1,4*mm))
    r.text("摘要","head")
    r.text("在 8 GB 级显卡和 16 GB 主机内存的约束下，部署原版 Qwen-Image 的难点是权重容量、重复去噪以及分段调入的延迟。实验在 stable-diffusion.cpp 的 Vulkan 后端上运行。固定输入、种子、分辨率和采样算法，分别调整扩散 GGUF 位宽、Euler 步数及受管理显存预算。使用引擎日志、Windows 进程计数器和 NVIDIA 整卡采样验证执行路径。")
    r.text(f"正式批次首次通过 {p.data['initial_success']}/{p.data['scheduled']}，计入原参数补跑后获得 {p.data['success']} 张通过校验的 PNG，共执行 {p.data['attempts']} 次。相同输入配对后，基线切换为组合方案的端到端加速比中位数为 {s(p.metric('combined_vs_baseline'))} 倍，Q2_K 由 20 步降到 8 步的对照为 {s(p.metric('steps_at_q2'))} 倍。低预算相对组合配置的整卡峰值差中位数为 {s(p.metric('budget_at_q2_8','board_peak_delta_median_mib'),0)} MiB。")
    r.text("关键词  文生图  ·  GGUF 量化  ·  采样步数  ·  Vulkan  ·  分段调度")
    r.text("阅读索引  任务与架构（第 1–4 节）　测量与结果（第 5–11 节）　复现与提交（第 12–14 节）","small")

    r.page("1  课程任务与验收")
    r.text("题目二要求对 Qwen-Image 做量化、采样加速与显存优化。课程基础版允许单机完成。实验用 Q3_K_S、20 步、5 GiB 管理预算作为可运行参照，验证能否降低延迟、存储和显存占用，并对照图像内容。")
    r.table(["评分项","分值","对应交付和核对方式"],[
        ("优化效果","35%","同一输入下的量化、采样、显存三类对照。保留逐图延迟、峰值和内容变化。"),
        ("代码与复现","30%","构建脚本、基准程序、输入清单和五项测试。资料仓库提供校验与制图程序。"),
        ("报告","25%","架构、方法、数据、结果、故障分析和真实 GPU 截图。"),
        ("提交规范","10%","两个 Git 仓库、原始素材许可、提交记录、独立上游 PR 候选。"),
        ("上游合并","额外 10%","按实际 PR 链接、评审和合并状态记分。"),
    ],[34,25,107])
    r.text("实验记录的最小单位是一次 CLI 运行。每组保存调用参数、退出码、按时间排序的 GPU 采样、引擎日志、PNG 与 SHA-256，允许从聚合图表回到原始数据。")

    r.page("2  实验平台与现场截图")
    r.table(["项目","本机环境或固定依赖"],[
        ("系统","Windows 11 Build 26100，安装内存约 16 GB。"),
        ("处理器","AMD Ryzen 9 7945HX，基准传入 --threads 8。"),
        ("独立显卡","NVIDIA GeForce RTX 4060 Laptop GPU，驱动 566.26，nvidia-smi 报告总显存 8188 MiB。"),
        ("后端","stable-diffusion.cpp Windows Vulkan x64 Release，提交 0d71f963af9c94941f4a67e8ea145935651dd756。"),
        ("固定组件","Qwen2.5-VL-7B-Instruct Q3_K_S 文本编码器和 Qwen-Image VAE。"),
    ],[39,127])
    if p.snapshot:
        run = f"，对应 {p.snapshot_run}" if p.snapshot_run else ""
        r.picture(p.snapshot,f"图 1  Windows 任务管理器原生性能窗口，{china_time(p.snapshot_meta['captured_utc'])}（北京时间）{run}",high=117)
        r.text("任务管理器的 3D、Copy 与专用显存曲线来自 Windows 本机窗口。原始 JPEG 和截图时间存于 evidence。该图反映整卡状态。下一节用 Windows 进程计数器与 Vulkan 日志核对活动归属。")

    r.page("3  GPU 执行的证据")
    r.table(["证据","实际观测","说明"],[
        ("后端枚举","Vulkan0 绑定 RTX 4060 Laptop，启动指定 --backend vulkan0。","确定运行图的目标 GPU。"),
        ("图执行日志","qwen2.5vl、qwen_image 和 wan_vae 的计算缓冲区标记 VRAM、Vulkan0。","文本编码、去噪和解码使用 Vulkan 执行。"),
        ("Windows 进程计数",f"进程 sd-cli.exe，PID {p.wddm_meta.get('pid','—')}。","按 PID 在 OS 层核对推理进程 GPU 活动。"),
        ("NVIDIA 整卡采样","测量利用率、显存、温度的时间序列。","数据包含桌面和驱动。"),
    ],[36,73,57])
    if p.wddm_3d:
        positive = sum(v > 0 for v in p.wddm_3d)
        r.text(f"Windows GPU Engine 在 {p.wddm_meta.get('active_run')} 上记录 {len(p.wddm_3d)} 个约 1 秒间隔的 3D 引擎样本，其中 {positive} 个非零，采样最大值 {max(p.wddm_3d):.2f}%。3D 是驱动暴露的引擎名称，Windows 可将 Vulkan 工作记入该引擎。")
        r.picture(p.charts/"wddm-sd-cli.png",f"图 2  Windows GPU Engine 按 PID {p.wddm_meta.get('pid')} 归属的样本",high=63)
    r.text("CPU 仍承担磁盘读取、权重准备、CPU RNG、调度与部分临时缓冲区。实验使用本机 GPU 加速的混合执行链路。")

    r.page("4  推理链路与存储层次")
    r.table(["阶段","输入与输出","主要成本"],[
        ("条件编码","提示词进入 Qwen2.5-VL，输出文本条件序列。CFG 构造正负条件。","一次性文本前向及初始化。"),
        ("潜变量初始化","CPU RNG 按固定 seed 生成初始噪声。","保持不同配置的初始条件一致。"),
        ("迭代去噪","MMDiT 结合文本条件、步位置及潜变量预测更新方向。Euler 执行步进。","层权重调入、GPU 算子及同步重复发生。"),
        ("VAE 与写出","解码潜变量得到 RGB，保存为 PNG。","解码图缓冲区、编码和写入。"),
    ],[35,66,65])
    r.text("权重从磁盘进入主机缓冲区，再复制到 GPU 权重缓冲区。分段策略决定何时载入和腾退权重。较小预算可减少常驻 GPU 内存，也可能增加置换和等待。文件缓存与设备读写吞吐影响单步成本。")
    r.text("容量推算","sub")
    r.text("20B 参数乘以 BF16 每参数 2 字节，仅扩散权重约 40 GB。Q3_K_S GGUF 为 8,952,609,312 B，Q2_K 为 7,062,518,304 B，减少 1,890,091,008 B（21.11%）。另有文本编码器约 3.25 GiB、VAE 约 0.24 GiB，以及激活和计算工作区。位宽降低会改变权重搬运和反量化开销。")
    r.text("端到端可拆成初始化、条件编码、N 次去噪、VAE 和写入。若各步耗时固定且可忽略一次性开销，20 步降到 8 步的理想速度比为 2.5。实际运行受读取、调度和背景负荷影响。")

    r.story.append(Spacer(1,4*mm))
    r.text("5  优化配置及对照","head")
    r.table(["配置","扩散 GGUF","Euler 步数","预算","测量用途"],[
        (CONFIGS[c["id"]],"Q3_K_S" if c["weight"]=="q3" else "Q2_K",c["steps"],f"{c['max_vram']} GiB",
         ["可运行参照","B 与 S 看步数","B 与 Q 看位宽","Q 与 SQ 看步数，S 与 SQ 看位宽","SQ 与 M 看显存预算"][i])
        for i,c in enumerate(p.plan["configs"])
    ],[30,33,28,28,47])
    r.text("低位宽量化降低扩散权重体积。两个 GGUF 文件来自同一发布者及修订。固定文本编码器与 VAE，在 20 与 8 步下分别检查量化效果。")
    r.text("采样加速固定 Euler、CFG 和 flow shift，将去噪从 20 降到 8 步。配对计时之外，逐图对照内容或文字变化。")
    r.text("显存优化固定 Q2_K、8 步，仅改变最大受管理预算。显式采用磁盘参数后端且禁用异步预取。本机先试过自动放置和 mmap，容量故障和替代路径见第 12 节。")

    r.page("6  输入与图像检查规则")
    checks = [
        "红杯、蓝瓶、黄柠檬、红杯在蓝瓶左侧、柠檬在前景。",
        "面包店外观、玻璃入口、暖色室内、门两侧各有植物、店招完整拼作 BREAD。",
        "雪山、蓝湖、山体倒影、右岸木屋、浅橙色日出。",
    ]
    for i,case in enumerate(p.plan["cases"]):
        r.text(f"{CASES[case['id']]}   种子 {case['seed']}","sub")
        r.text(case["prompt"])
        r.text(checks[i],"small")
    r.text("预先固定内容检查项，每项记 0 或 1。文字以肉眼能辨认的完整字符串为准。分数反映提示词遵循情况，也保留成图供复核。")
    r.text("固定 384×384、单张出图、Euler、CFG 2.5、flow shift 3、CPU RNG。三条提示词为项目自编。")

    r.story.append(Spacer(1,4*mm))
    r.text("7  测量协议与数据复核","head")
    r.table(["指标","定义"],[
        ("端到端耗时","Python 单调计时包住子进程启动与退出，包含准备、推理、解码和保存。"),
        ("阶段耗时","引擎的采样秒数、正负文本条件图秒数之和、VAE 解码秒数。"),
        ("整卡峰值","每 200 ms 轮询一次，取 CLI 执行窗口最高的 memory.used。"),
        ("峰值减空闲","减去启动前最后一个样本。Windows 整卡为共享资源，差值只供比较。"),
        ("配对速度比","同场景、同 seed 计算参照耗时除以调整后耗时，再取中位数。"),
        ("串行吞吐","60 × 成功图像数 ÷ 成功耗时之和，单位张/分钟。"),
    ],[41,125])
    r.text("每次使用新 CLI 进程，整批串行。静物、店招、风景依序运行，每换场景将配置顺序移动一位。重启进程后，操作系统文件缓存仍可能保留。")
    r.text(f"批次 {p.data['batch']}。统计脚本核对退出码、PNG 像素尺寸、文件 SHA-256、运行窗口内峰值及样本数。失败运行保留原始记录，出图和计量符合规则才汇入表格。11 月 23 日试跑保存在独立目录。")

    r.page("8  端到端耗时与吞吐")
    r.table(["配置","成功/记录","中位数 s","范围 s","吞吐 张/分钟"],[
        (CONFIGS[key],f"{item['valid']}/{item['recorded']}",s(item["wall_median_s"]),
         f"{s(item['wall_min_s'])}–{s(item['wall_max_s'])}",s(item["images_per_min"],3))
        for key,item in p.data["configs"].items()
    ],[32,27,30,40,37])
    r.picture(p.charts/"latency-by-case.png","图 3  相同场景的端到端耗时。柱顶标为取整后的秒数",high=95)
    r.text("范围是已完成场景的最小与最大值。并列展示原始时延和相同场景速度比，以复核优化趋势。场景较少，跨度反映场景和运行条件的共同影响。")
    if p.data["attempts"] > p.data["recorded"]:
        r.text("补跑只接受首轮失败记录，并逐一核对推理参数。补跑点在逐次记录中标记。成功耗时用于速度比，首轮失败同时计入成功率。")

    r.page("9  配对分析与主要耗时阶段")
    r.table(["改动","配对数","速度比中位数","峰值差中位数 MiB"],[
        (EFFECTS[key],item["n_pairs"],s(item["speedup_median"]),s(item["board_peak_delta_median_mib"],0))
        for key,item in p.data["pairs"].items()
    ],[69,22,36,39])
    r.picture(p.charts/"phase-breakdown.png","图 4  各配置按端到端耗时排序后选取居中样本，展示阶段时间",high=81)
    r.text(f"基线端到端时间中的去噪占比中位数为 {s(p.data['configs']['baseline']['sample_share_median_pct'],1)}%。采样阶段包含去噪图执行与权重准备，耗时还受传输和同步影响。量化与减步作用于同一执行路径，组合效果以实测为准。")

    r.page("10  整卡显存与 GPU 时间序列")
    r.picture(p.charts/"vram-by-config.png","图 5  整卡显存峰值。柱为中位数，点为逐次观测",high=86)
    r.picture(p.charts/"live-nvidia-smi.png","图 6  组合配置首个成功场景的 nvidia-smi 采样轨迹",high=91)
    r.text("预算约束后端管理对象，驱动、桌面和额外分配也进入整卡读数。图中台阶和升降说明运行期间存在驻留变化，设备采样本身无法唯一识别某个张量。较低预算的节省量和增加的耗时一起报告。")

    r.page("10.1  结果解释与配置选择")
    r.text("同一场景内的收益", "sub")
    contrast = p.data["pairs"]["combined_vs_baseline"]["rows"]
    low_budget = p.data["pairs"]["budget_at_q2_8"]["rows"]
    limits = {row["case"]:row for row in low_budget}
    r.table(["场景","基线 B s","组合 SQ s","B/SQ","M 比 SQ 多用 s","M 比 SQ 峰值差 MiB"],[
        (CASES[row["case"]],s(row["before_wall_s"]),s(row["after_wall_s"]),s(row["speedup"]),
         s(limits.get(row["case"],{}).get("wall_delta_s")),
         s(limits.get(row["case"],{}).get("board_peak_delta_mib"),0))
        for row in contrast
    ],[24,24,25,19,32,42])
    r.text(f"在相同 Q2_K 下，20 步降到 8 步的速度比为 {s(p.metric('steps_at_q2'))} 倍。若按理论 2.5 倍和固定单步时长估算，结果还要扣除初始化、条件编码、解码以及写入的固定时间。分段读盘可造成额外波动，用真实去噪阶段时间核查。")
    quant_delta = p.metric("quant_at_8","board_peak_delta_median_mib")
    r.text(f"固定 8 步的量化对照中，Q2_K 比 Q3_K_S 的端到端速度比为 {s(p.metric('quant_at_8'))} 倍，整卡峰值差为 {s(quant_delta,0)} MiB。两者共用 5 GiB 管理预算，模型文件减少的约 1.89 GB 不会按同样幅度直接体现在整卡峰值。")
    if low_budget:
        cost = median(row["wall_delta_s"] for row in low_budget)
        r.text(f"显存空间充足时，组合 SQ 在本批次提供较低时延。后台应用较多时，可考虑 M。该对照跨场景的峰值差中位数为 {s(p.metric('budget_at_q2_8','board_peak_delta_median_mib'),0)} MiB，额外端到端耗时中位数为 {s(cost)} 秒。")
        if any(row["is_retry_pair"] for row in low_budget):
            r.text("风景的 M 数据来自补跑。它与风景 SQ 使用同一输入和参数，只改变预算，但不在原始执行顺序内。该点纳入显存配对并注明补跑，解释耗时时需考虑运行顺序。")
    r.text("推理瓶颈的判定范围", "sub")
    r.text("分段加载使磁盘读取、主机缓冲、PCIe 搬运与设备计算交替发生。阶段占比可以指出优化采样循环的优先级。整卡曲线和日志缺少 GPU 算子及 I/O 总线计数，不能分解每类内核或精确计算链路带宽。")

    r.page("11  图像质量与可复核样例")
    for case,label in CASES.items():
        r.text(label,"sub")
        r.image_row([p.png(case,k) for k in CONFIGS],[f"{CONFIGS[k]}  {p.quality_score(case,k)}" for k in CONFIGS])
    r.text("图 7  相同种子下的原始图像及人工内容检查分数","caption")
    for case,label in CASES.items():
        note = p.quality.get(case,{}).get("summary")
        if note:
            r.text(f"{label}  {note}","small")
    results = p.data["pairs"]["budget_at_q2_8"]["rows"]
    if results:
        mae = median(row["image_mae"] for row in results)
        maximum = max(row["image_max_diff"] for row in results)
        pixel_note = "本批三对可用图像的 RGB 逐像素相同。" if maximum == 0 else ""
        r.text(f"组合与低预算的 RGB 平均绝对差中位数为 {mae:.4f}，最大通道差为 {maximum}（取值 0–255）。{pixel_note}语义对照使用内容检查项。","small")

    r.page("12  故障定位与实验边界")
    r.table(["现象","定位证据","处理"],[
        ("自动放置容量失败","RAM weight capacity exceeded 先于扩散输出形状报错。","从第一条错误核对宿主内存。改用磁盘参数后端后成功出图。"),
        ("mmap 波动","映射模式出现成功和失败。主机可用内存会波动。","正式批次关闭 mmap 与预取，降低主机驻留压力。"),
        ("旧基线耗时偏长","11 月 23 日基线为 1093.04 秒，基线与其余组分批。","按同一新批次统计，保留旧数据作为诊断。"),
        ("整卡峰值偏离预算","5 GiB 或 3.5 GiB 管理预算不含所有显卡用量。","同时采集背景值、整卡峰值和进程 GPU 活动。"),
    ],[37,63,66])
    if p.data["attempts"] > p.data["recorded"]:
        r.text(f"风景 M 首轮出现 RAM graph capacity exceeded，发生在第 48/62 个图段准备期间。0 字节指后端容量检查中的可用量。随后按相同模型、提示、seed 和预算补跑。正式批次首次 {p.data['initial_success']}/{p.data['scheduled']} 成功，补跑后结局见附录。")
    r.text("CPU RNG 参数控制噪声产生位置，Vulkan 后端参数控制计算图的执行设备。通过引擎日志与 Windows PID 证据同步核对。")
    r.text("本结果适用于当前 Windows、RTX 4060、384×384 输入和锁定版本。每个配置在各场景各运行一次，未覆盖不同分辨率、模型代际和跨硬件泛化。还可按不同启动顺序复测缓存对时延的影响。")

    r.page("13  复现步骤与校验")
    r.table(["步骤","检查"],[
        ("校验版本","按 assets.json 核对发行包与四个模型文件的 SHA-256。"),
        ("检查设备","运行 sd-cli.exe --list-devices，确认 Vulkan0 与 NVIDIA GPU。"),
        ("运行测试","python -m unittest discover -s benchmarks/qwen_image -v。五项测试覆盖单因素命令、轮换、时段解析、PNG 与失败汇总。"),
        ("运行基准","从两仓库的父目录调用 qwen-image-core/benchmarks/qwen_image/benchmark.py。传入 --cli、--models、--output。"),
        ("分析","使用 tools/analyze_experiment.py 和 plot_experiment.py，复核 PNG、CSV 并输出图表。"),
        ("证据审计","原始目录含 run.json、engine.log、gpu.csv 和 image.png，以及本机 Taskmgr 与 WDDM 记录。"),
    ],[39,127])
    r.text("正式实验使用已校验的固定 Vulkan 发行包。CMake 源码构建脚本在核心仓库，需 Visual Studio C++、Vulkan SDK 与已初始化的上游子模块。")
    r.text("复现命令示例","sub")
    r.text("python qwen-image-core/benchmarks/qwen_image/benchmark.py --cli <sd-cli.exe> --models <模型目录> --output <新数据目录>")
    r.text("python qwen-image-materials/tools/analyze_experiment.py <正式数据目录> <分析目录>")

    r.page("14  数据出处与提交记录")
    r.table(["对象","版本及许可","索引"],[
        ("原版 Qwen-Image","Qwen 团队 20B 文生图，Apache-2.0","Qwen 模型卡和技术报告"),
        ("扩散 GGUF 与 VAE","QuantStack 257f261，Apache-2.0","SOURCES.md 与 assets.json"),
        ("文本编码器","mradermacher cfa2baa，Qwen 源模型 Apache-2.0","SOURCES.md 与 assets.json"),
        ("推理后端","stable-diffusion.cpp 0d71f96，MIT","核心仓库与固定 Release"),
        ("项目原始记录","自编提示及本机输出，课程复现使用","raw/、analysis/、evidence/"),
    ],[39,65,62])
    r.text("核心课程分支为 course/qwen-image-benchmark。上游文档改动在 pr/qwen-image-low-memory，提交 9c9ae8b。资料仓库保留提交历史和独立 PR 草稿。GitHub fork、上游 PR 链接及评审以远端实际状态为准。")
    r.text("参考资料","sub")
    for citation in [
        "［1］《第 8 讲》原课件第 64、68–70 页。",
        "［2］Qwen Team. Qwen-Image Technical Report. arXiv:2508.02324. https://arxiv.org/abs/2508.02324",
        "［3］stable-diffusion.cpp Backend Selection Guide. https://github.com/leejet/stable-diffusion.cpp/blob/0d71f963af9c94941f4a67e8ea145935651dd756/docs/guides/backend.md",
        "［4］Microsoft. GPUs in the Task Manager. https://devblogs.microsoft.com/directx/gpus-in-the-task-manager/",
        "［5］Qwen-Image 模型卡与许可。https://huggingface.co/Qwen/Qwen-Image",
    ]:
        r.text(citation,"small")

    r.page("附录  正式批次逐次记录")
    r.table(["场景与配置","端到端 s","条件 s","采样 s","解码 s","空闲/峰值 MiB"],[
        (CASES[x["case"]]+" "+CONFIGS[x["config"]]+(" 补跑" if x["is_retry"] else "")+(" 失败" if not x["success"] else ""),s(x["wall_s"]),s(x.get("conditioning_s")),
         s(x.get("denoise_s")),s(x.get("decode_s")),f"{s(x['board_idle_mib'],0)}/{s(x['board_peak_mib'],0)}")
        for x in p.rows
    ],[40,25,22,24,22,33],8.6)
    r.text("首轮顺序按 batch.json，补跑列于末尾。各行与 analysis/runs.csv、原始日志、GPU 采样及原图一一对应。")
    r.save()


def make_slides(p, output):
    from pptx import Presentation
    from pptx.dml.color import RGBColor
    from pptx.enum.text import MSO_ANCHOR
    from pptx.util import Inches, Pt

    deck = Presentation()
    deck.slide_width, deck.slide_height = Inches(13.333), Inches(7.5)
    dark = RGBColor.from_string("142b3c")
    muted = RGBColor.from_string("4e6574")
    emphasis = RGBColor.from_string("00796f")
    white = RGBColor.from_string("FFFFFF")
    blue = RGBColor.from_string("E6EFF4")

    def put(slide, value, x,y,w,h, size=22, color=dark, bold=False, gap=10):
        shape = slide.shapes.add_textbox(Inches(x),Inches(y),Inches(w),Inches(h))
        tf = shape.text_frame
        tf.clear()
        tf.word_wrap = True
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        for i,line in enumerate(str(value).split("\n")):
            par = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            par.space_after = Pt(gap)
            run = par.add_run()
            run.text = line
            run.font.name = "Microsoft YaHei"
            run.font.size, run.font.bold, run.font.color.rgb = Pt(size), bold, color
        return shape

    def new(title, notes):
        slide = deck.slides.add_slide(deck.slide_layouts[6])
        slide.background.fill.solid()
        slide.background.fill.fore_color.rgb = white
        put(slide,title,.73,.52,11.9,.73,32,dark,True)
        slide.notes_slide.notes_text_frame.text = notes
        return slide

    def pic(slide,path,x,y,w,h):
        if path is None or not path.exists():
            return
        with PILImage.open(path) as im:
            pw,ph = im.size
        factor = min(w/pw,h/ph)
        slide.shapes.add_picture(str(path),Inches(x+(w-pw*factor)/2), Inches(y+(h-ph*factor)/2),
            width=Inches(pw*factor),height=Inches(ph*factor))

    def table(slide, headers, rows, widths, y=1.55, h=4.7, point=17):
        shape = slide.shapes.add_table(len(rows)+1,len(headers),Inches(.75),Inches(y),
                                      Inches(sum(widths)),Inches(h))
        grid = shape.table
        for i,width in enumerate(widths):
            grid.columns[i].width = Inches(width)
        for ri,row in enumerate([headers]+rows):
            for ci,value in enumerate(row):
                cell = grid.cell(ri,ci)
                cell.text = str(value)
                cell.fill.solid()
                cell.fill.fore_color.rgb = dark if ri == 0 else blue if ri % 2 else white
                cell.vertical_anchor = MSO_ANCHOR.MIDDLE
                for para in cell.text_frame.paragraphs:
                    for run in para.runs:
                        run.font.name,run.font.size = "Microsoft YaHei",Pt(point)
                        run.font.color.rgb = white if ri == 0 else dark

    def foot(slide,text):
        put(slide,text,.75,6.84,11.95,.43,14,muted,gap=0)

    slide = deck.slides.add_slide(deck.slide_layouts[6])
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = dark
    put(slide,"计算机组成原理课程设计",.80,1.04,7.1,.5,20,blue)
    put(slide,"Qwen-Image\n单机推理优化",.79,1.87,7.45,2.5,48,white,True)
    put(slide,"题目二  多模态与语音\nWindows 11 · RTX 4060 Laptop",.83,5.02,7.4,1.25,23,blue)
    if p.identity:
        put(slide,"  ".join(p.identity.get(field,"") for field in ("姓名","学号","班级")),.83,6.42,7.3,.54,16,blue)
    pic(slide,p.png("still-life","combined"),8.13,1.47,4.42,4.42)
    slide.notes_slide.notes_text_frame.text = "选用原版 Qwen-Image。右图来自正式批次的静物组合运行。答辩顺序为证据、方案、数据与结论。"

    slide = new("8 GB 显卡上的三个实验问题",
        "课件题目二要求量化、采样加速和显存优化。优化占 35%，复现占 30%，报告占 25%，提交占 10%。以可运行的 Q3_K_S 为参照。")
    put(slide,"量化能节省多少存储与运行时间？\n减少 Euler 步数后，耗时和图像如何变化？\n降低显存预算会增加多少等待？",.78,1.59,11.65,3.8,30,dark,True,gap=20)
    put(slide,f"同一台电脑 · 三个场景 · 五类配置 · {p.data['success']} 张校验通过的正式输出",.80,6.01,11.75,.63,20,emphasis)

    slide = new("任务管理器拍到本机 RTX 4060 活动",
        "截图来自 Windows Graphics Capture 对真实 Taskmgr 窗口的直接采集。画面反映整卡活动。捕获时的运行编号可通过 UTC 对齐核对。")
    pic(slide,p.snapshot,.76,1.40,7.33,5.14)
    time_text = china_time(p.snapshot_meta["captured_utc"]) if p.snapshot_meta else "—"
    put(slide,"Windows 原生性能窗口\nNVIDIA RTX 4060 Laptop\n3D、Copy 和独显占用随时间更新",8.36,1.68,4.2,3.22,22,dark,True)
    put(slide,time_text+" 北京时间\n"+(p.snapshot_run or "捕获时间见元数据"),8.36,5.08,4.28,1.05,15,muted)
    foot(slide,"原始截图及 SHA-256 见资料仓库 evidence")

    slide = new("进程级数据确认 sd-cli 在 GPU 上执行",
        "显卡窗口为整卡证据。按 Windows GPU Engine 计数器的 PID 过滤，得到明确的 sd-cli 活动归属。驱动的 3D 引擎可以执行 Vulkan 工作。来源 Microsoft GPUs in the Task Manager。")
    pic(slide,p.charts/"wddm-sd-cli.png",.73,1.6,7.58,4.5)
    put(slide,f"PID {p.wddm_meta.get('pid','—')}\n{len(p.wddm_3d)} 个 3D 样本\n最大 {s(max(p.wddm_3d) if p.wddm_3d else None)}%",8.58,1.84,4.02,2.22,25,emphasis,True)
    put(slide,"编码、去噪与 VAE 的日志均显示 Vulkan0",8.60,4.33,4.1,1.45,22)
    foot(slide,"CPU 处理读盘、准备、调度与随机数。执行设备以日志和系统计数为准")

    slide = new("采样循环决定重复计算和权重调入",
        "文本编码为正负提示生成条件。MMDiT 在 Euler 时间步执行预测，最后 VAE 生成 RGB。CPU 生成初始噪声不会改变推理后端。参考 Qwen-Image Technical Report，arXiv:2508.02324。")
    table(slide,["阶段","输入和输出","主要计算或数据搬运"],[
        ("文本编码","提示词到条件序列","Qwen2.5-VL 文本条件图"),
        ("初始潜变量","固定种子到初始噪声","CPU RNG，一次初始化"),
        ("反复去噪","含噪潜变量到去噪潜变量","MMDiT 权重分段调入和 Euler 更新"),
        ("解码与写图","潜变量到 PNG","VAE 图、CPU 封装和写盘"),
    ],[2.3,3.65,5.97],h=3.92,point=18)
    put(slide,"磁盘文件  →  主机内存  →  Vulkan 权重缓冲区  →  GPU 执行",.76,5.89,11.9,.65,23,emphasis,True)

    slide = new("量化减少扩散权重 21.11%",
        "20B 乘每参数两字节得到 BF16 扩散权重估算。GGUF 精确文件大小 8952609312 和 7062518304 字节。编码器和 VAE 另占内存，整卡峰值需要实测。")
    numbers = [("约 40 GB","BF16 扩散权重估算"),("8.953 GB","Q3_K_S 扩散文件"),("7.063 GB","Q2_K 扩散文件")]
    for i,(value,label) in enumerate(numbers):
        x = .84 + i*4.15
        put(slide,value,x,2.08,4.05,.77,39,emphasis if i==2 else dark,True)
        put(slide,label,x,3.18,3.95,.8,20,muted)
    put(slide,"显存预算还需容纳部分文本编码、VAE 与图执行工作区。\n磁盘后端按需读取 GGUF，可在显存不足时分段计算。",.86,5.01,11.85,1.55,22)

    slide = new("五种配置支持单变量比较",
        "基线和 S 比较 Q3_K_S 的步数，Q 和 SQ 比较 Q2_K 的步数，B 和 Q 或 S 和 SQ 比较量化，SQ 和 M 比较预算。不同输入按相同场景成对。")
    table(slide,["配置","扩散 GGUF","Euler 步数","管理预算","对照变量"],[
        (CONFIGS[c["id"]],"Q3_K_S" if c["weight"]=="q3" else "Q2_K",c["steps"],f"{c['max_vram']} GiB",label)
        for c,label in zip(p.plan["configs"],["基线","采样步数","权重量化","量化 + 减步","显存预算"])
    ],[2.15,2.42,2.10,2.19,3.06],h=4.68,point=18)
    foot(slide,"固定编码器、VAE、384×384、CFG 2.5、flow shift 3 与 CPU RNG")

    slide = new("三类输入覆盖构图、文字和环境",
        "结果以场景和种子配对。使用自编提示词，逐项检查物体、相对空间关系、英文文字和环境细节。完整提示词在报告与 workloads.json。")
    table(slide,["场景","固定种子","五项检查对象"],[
        ("静物","4217","颜色、杯子相对瓶子的位置、柠檬前景"),
        ("店招","1372","店面、玻璃入口、暖光、植物与 BREAD"),
        ("风景","9063","雪山、湖水、倒影、木屋与日出"),
    ],[2.0,1.8,8.12],h=3.09,point=18)
    put(slide,"端到端包含启动与保存。GPU 每 200 ms 采样，整批串行。",.77,5.42,11.9,1.0,23,emphasis)
    foot(slide,"各场景移动配置顺序一位，按配对速度比的中位数汇报")

    slide = new("组合方案与基线的端到端对照",
        "端到端从每次进程启动计到进程退出。相同场景和 seed 的可用结果求比值，再取中位数。早期诊断批次与本页正式批次分开。")
    pic(slide,p.charts/"latency-by-case.png",.72,1.52,8.10,4.95)
    put(slide,f"{s(p.metric('combined_vs_baseline'))}×",9.14,2.0,3.17,1.0,46,emphasis,True)
    put(slide,"从 B 基线到 SQ 组合\n跨场景配对中位数",9.16,3.24,3.66,1.85,20)
    foot(slide,"耗时单位为秒/图。单项样本和串行吞吐见报告及 analysis/runs.csv")

    slide = new("减步与量化的收益由配对实验给出",
        "四个单变量对照避免把步数和量化混为一个原因。差值定义为新配置减旧配置，负值表示峰值下降。结果均按场景配对汇总。")
    table(slide,["改动","样本对","端到端速度比","整卡峰值差"],[
        (EFFECTS[key],p.count(key),s(p.metric(key))+"×",s(p.metric(key,"board_peak_delta_median_mib"),0)+" MiB")
        for key in EFFECTS
    ],[5.45,1.25,2.65,2.57],h=4.89,point=17)
    foot(slide,"每个配对来自相同输入。跨场景列为中位数，完整逐对结果在 analysis/summary.json")

    slide = new("采样阶段占据主要推理时间",
        "图中每一行选取同配置按运行耗时排序的居中样本，确保各阶段来自同一次运行。采样计时包含图计算、权重准备和同步。")
    pic(slide,p.charts/"phase-breakdown.png",.72,1.55,8.15,4.8)
    share = p.data["configs"]["baseline"]["sample_share_median_pct"]
    put(slide,s(share,1)+"%",9.1,2.19,3.31,.96,43,emphasis,True)
    put(slide,"基线的采样耗时占比中位数\n减步直接减少采样轮数",9.15,3.43,3.52,2.0,20)
    foot(slide,"采样耗时包括分段加载与调度，日志给出的阶段时间用于定位")

    slide = new("低预算以耗时换取显存余量",
        "固定 Q2_K、8 步，比较预算 5 GiB 与 3.5 GiB。整卡峰值含桌面。点为各场景，柱为中位数。速度比小于 1 表示低预算耗时更长。")
    pic(slide,p.charts/"vram-by-config.png",.74,1.6,8.05,4.83)
    delta = p.metric("budget_at_q2_8","board_peak_delta_median_mib")
    put(slide,f"{s(delta,0)} MiB",9.0,2.0,3.59,.97,37,emphasis,True)
    put(slide,"M 相对 SQ 的整卡峰值差中位数\n低预算需要更多分段调入",9.07,3.17,3.46,2.15,21)
    foot(slide,"NVIDIA 记录为整卡占用。风景 M 首轮失败，汇总使用同参数补跑的成功记录")

    slide = new("同种子原图揭示内容变化",
            "逐图按既定五项要求进行人工核对。列对应基线 B、减步 S、量化 Q、组合 SQ、低预算 M。每图均保存原始 PNG 供复核。")
    for col,(config,label) in enumerate(CONFIGS.items()):
        x = 2.22+col*1.97
        put(slide,label,x,1.34,1.89,.36,14,muted,True,gap=0)
    for row,(case,label) in enumerate(CASES.items()):
        y = 1.72+row*1.66
        put(slide,label,.78,y+.43,1.1,.45,20,dark,True,gap=0)
        for col,config in enumerate(CONFIGS):
            x = 2.22+col*1.97
            pic(slide,p.png(case,config),x,y,1.37,1.37)
            put(slide,p.quality_score(case,config),x+1.41,y+.65,.48,.3,11,muted,gap=0)

    slide = new("错误日志定位到主机内存保护",
        "早期试跑先出现 RAM weight capacity exceeded，随后出现扩散张量形状报错。改用磁盘参数后端，正式运行省略 mmap 并禁用预取。旧日志保留。")
    put(slide,"首条错误报告主机内存不足\n后续异常发生在分段输出缺失时\n显式磁盘后端减少长期驻留\n关闭 mmap 与预取用于正式对照",.81,1.72,7.6,4.88,26,dark,True,gap=17)
    put(slide,"保留失败记录\nraw/pilot-auto-fit\nraw/pilot-mmap",8.65,2.22,3.96,2.84,19,muted)
    foot(slide,"故障分析依据原始引擎日志，正式对照使用可运行的基线")

    slide = new("从版本和原始文件复现同一结果",
        "在资源目录验证四个模型文件与 Vulkan 发行包的 SHA-256。运行 Windows 环境下的五项单元测试。使用原始日志按场景、配置和种子复核。")
    table(slide,["步骤","命令或材料"],[
        ("设备检查","sd-cli.exe --list-devices，确认 Vulkan0"),
        ("版本校验","assets.json，模型、发行包、SHA-256"),
        ("基准执行","benchmark.py 与 workloads.json"),
        ("数据复核","analyze_experiment.py、gpu.csv、run.json 与 PNG"),
        ("交付与许可证","两个仓库的提交、原始记录、SOURCES.md、上游 PR 候选"),
    ],[2.60,9.32],h=4.74,point=19)
    foot(slide,"五项基准测试通过。正式运行与数据校验可分别复核")

    slide = new("部署结论和结果适用范围",
        "组合配置在本实验条件下提供速度收益，低预算用于需要更多整卡余量的情况。分辨率、软件版本和输入质量都有限定。上游合并额外分按真实状态。")
    put(slide,f"组合配置   {s(p.metric('combined_vs_baseline'))}× 端到端加速\n低预算组   {s(delta,0)} MiB 整卡峰值差\n正式实验   {p.data['success']}/{p.data['scheduled']} 张 PNG 通过校验",
        .78,1.68,11.77,3.25,29,dark,True,gap=16)
    put(slide,f"首轮 {p.data['initial_success']}/{p.data['scheduled']} 成功，共运行 {p.data['attempts']} 次。\n结论适用于本机 RTX 4060、384×384、固定版本与三条提示词。",.80,5.29,11.7,1.28,19,muted)

    deck.save(output/"Qwen-Image-答辩.pptx")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("analysis", type=Path)
    parser.add_argument("charts", type=Path)
    parser.add_argument("--identity", type=Path, help="Optional UTF-8 JSON with 姓名, 学号 and 班级")
    parser.add_argument("--output", type=Path, default=ROOT)
    args = parser.parse_args()
    project = Project(args.analysis,args.charts,read_json(args.identity) if args.identity else {})
    args.output.mkdir(parents=True,exist_ok=True)
    make_pdf(project,args.output)
    make_slides(project,args.output)


if __name__ == "__main__":
    main()
