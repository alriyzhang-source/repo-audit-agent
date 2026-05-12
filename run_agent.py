import argparse
import json
import re
from collections import Counter
from datetime import datetime
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parent
OUT = ROOT / "outputs"
CONFIG = json.loads((ROOT / "agent_config.json").read_text(encoding="utf-8"))


class PlannerAgent:
    def run(self, target):
        return {
            "target": str(target),
            "checks": [
                "扫描目录结构和文件类型",
                "识别关键交付文件",
                "检查 TODO、占位符和疑似敏感信息",
                "生成项目质量评分",
                "生成交付报告和证明材料"
            ]
        }


class ScannerAgent:
    def run(self, target):
        files = [p for p in target.rglob("*") if p.is_file()]
        suffixes = Counter(p.suffix.lower() or "(no extension)" for p in files)
        total_bytes = sum(p.stat().st_size for p in files)
        key_files = {name: (target / name).exists() for name in CONFIG["required_files"]}
        return {
            "file_count": len(files),
            "total_kb": round(total_bytes / 1024, 2),
            "suffixes": suffixes.most_common(),
            "key_files": key_files,
            "files": [str(p.relative_to(target)) for p in files]
        }


class RiskReviewerAgent:
    def run(self, target, scan):
        risks = []
        keyword_hits = []
        large_files = []
        patterns = CONFIG["risk_keywords"]
        max_bytes = CONFIG["large_file_mb"] * 1024 * 1024

        for rel in scan["files"]:
            path = target / rel
            if path.stat().st_size > max_bytes:
                large_files.append(rel)
            if path.suffix.lower() in {".py", ".md", ".txt", ".json", ".html", ".js", ".ts"}:
                text = path.read_text(encoding="utf-8", errors="ignore")
                for kw in patterns:
                    if re.search(re.escape(kw), text, re.IGNORECASE):
                        keyword_hits.append({"file": rel, "keyword": kw})

        missing = [k for k, ok in scan["key_files"].items() if not ok]
        if missing:
            risks.append("缺少关键交付文件：" + "、".join(missing))
        if keyword_hits:
            risks.append(f"发现 {len(keyword_hits)} 处 TODO/占位符/敏感词命中，需要人工复核。")
        if large_files:
            risks.append("发现较大文件：" + "、".join(large_files))
        if not risks:
            risks.append("未发现明显交付风险。")

        score = 100
        score -= 15 * len(missing)
        score -= min(30, 5 * len(keyword_hits))
        score -= min(20, 10 * len(large_files))
        score = max(score, 0)
        return {
            "score": score,
            "risks": risks,
            "keyword_hits": keyword_hits,
            "large_files": large_files
        }


class DeliverableWriterAgent:
    def run(self, target, plan, scan, review):
        report = [
            "# RepoAudit Agent 项目审查报告",
            "",
            f"目标目录：`{plan['target']}`",
            f"生成时间：{datetime.now().isoformat(timespec='seconds')}",
            "",
            "## 一、检查计划",
            "\n".join(f"- {item}" for item in plan["checks"]),
            "",
            "## 二、项目扫描结果",
            f"- 文件总数：{scan['file_count']}",
            f"- 总大小：{scan['total_kb']} KB",
            "- 文件类型分布：" + "；".join(f"{suffix}: {count}" for suffix, count in scan["suffixes"]),
            "- 关键文件：" + "；".join(f"{k}: {'存在' if v else '缺失'}" for k, v in scan["key_files"].items()),
            "",
            "## 三、风险审查",
            f"- 质量评分：{review['score']} / 100",
            "\n".join(f"- {risk}" for risk in review["risks"]),
            "",
            "## 四、命中明细",
        ]
        if review["keyword_hits"]:
            report.extend(f"- {hit['file']} 命中 `{hit['keyword']}`" for hit in review["keyword_hits"])
        else:
            report.append("- 无关键词命中。")

        report.extend([
            "",
            "## 五、交付建议",
            "- 提交前保留 README、源码、运行日志和截图证明。",
            "- 对 TODO 项进行说明：如果是计划功能，应在报告中标注为后续工作。",
            "- 若存在 token、secret、password 等字段，必须确认不是实际密钥。",
        ])
        return "\n".join(report) + "\n"


class ProofBuilderAgent:
    def font(self, size, bold=False):
        candidates = [
            "C:/Windows/Fonts/msyhbd.ttc" if bold else "C:/Windows/Fonts/msyh.ttc",
            "C:/Windows/Fonts/simhei.ttf" if bold else "C:/Windows/Fonts/simsun.ttc",
        ]
        for p in candidates:
            if Path(p).exists():
                return ImageFont.truetype(p, size)
        return ImageFont.load_default()

    def wrap(self, draw, text, font, width):
        lines = []
        for para in str(text).splitlines():
            current = ""
            for ch in para:
                if draw.textlength(current + ch, font=font) <= width:
                    current += ch
                else:
                    lines.append(current)
                    current = ch
            lines.append(current)
        return lines

    def make_png(self, path, title, items):
        width, height = 1280, 1500
        image = Image.new("RGB", (width, height), "#f7f4ec")
        draw = ImageDraw.Draw(image)
        margin = 56
        y = 46
        draw.rectangle([28, 28, width - 28, height - 28], fill="white", outline="#dedede", width=2)
        draw.text((margin, y), title, fill="#111827", font=self.font(34, True))
        y += 58
        draw.text((margin, y), "Applicant: 张君鹏 | Project: RepoAudit Agent", fill="#6b7280", font=self.font(19))
        y += 46
        for heading, body in items:
            draw.text((margin, y), heading, fill="#111827", font=self.font(25, True))
            y += 38
            for line in self.wrap(draw, body, self.font(21), width - margin * 2):
                draw.text((margin, y), line, fill="#1f2937", font=self.font(21))
                y += 31
            y += 20
        image.crop((0, 0, width, min(height, y + 40))).save(path)

    def run(self, scan, review, report):
        html = f"""<!doctype html>
<html lang="zh-CN">
<meta charset="utf-8">
<title>RepoAudit Agent Proof</title>
<style>
body {{ font-family: "Microsoft YaHei", Arial, sans-serif; background:#f7f4ec; margin:32px; color:#111827; }}
main {{ max-width:980px; margin:auto; background:white; border:1px solid #ddd; padding:30px; }}
pre {{ white-space:pre-wrap; background:#111827; color:#f9fafb; padding:18px; line-height:1.6; }}
</style>
<main>
<h1>RepoAudit Agent 运行证明</h1>
<p>申请人：张君鹏</p>
<p>多 Agent 流程：Planner → Scanner → Risk Reviewer → Deliverable Writer → Proof Builder</p>
<h2>扫描结果</h2>
<ul>
<li>文件总数：{scan['file_count']}</li>
<li>总大小：{scan['total_kb']} KB</li>
<li>质量评分：{review['score']} / 100</li>
</ul>
<h2>报告摘要</h2>
<pre>{report[:1800]}</pre>
</main>
</html>
"""
        (OUT / "proof_page.html").write_text(html, encoding="utf-8")
        self.make_png(
            OUT / "01_reoaudit_result.png",
            "RepoAudit Agent 成果证明",
            [
                ("项目目标", "自动审查本地项目目录，生成文件盘点、风险检查、交付说明和证明材料。"),
                ("多 Agent 流程", "Planner 制定检查计划；Scanner 扫描文件结构；Risk Reviewer 识别风险；Deliverable Writer 生成报告；Proof Builder 生成证明页。"),
                ("运行结果", f"扫描文件 {scan['file_count']} 个，总大小 {scan['total_kb']} KB，质量评分 {review['score']} / 100。"),
            ],
        )
        self.make_png(
            OUT / "02_reoaudit_report.png",
            "RepoAudit Agent 审查报告证明",
            [
                ("风险审查", "\n".join(review["risks"])),
                ("输出文件", "audit_report.md；audit_result.json；delivery_note.md；proof_page.html；run_log.txt；PNG 证明图。"),
                ("可证明性", "该项目不是单次问答，而是完整的读取、规划、扫描、审查、写作和证明材料生成闭环。"),
            ],
        )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--target", default="sample_project", help="要审查的项目目录")
    args = parser.parse_args()

    target = (ROOT / args.target).resolve()
    OUT.mkdir(exist_ok=True)

    plan = PlannerAgent().run(target)
    scan = ScannerAgent().run(target)
    review = RiskReviewerAgent().run(target, scan)
    report = DeliverableWriterAgent().run(target, plan, scan, review)
    ProofBuilderAgent().run(scan, review, report)

    result = {
        "plan": plan,
        "scan": scan,
        "review": review,
        "generated_at": datetime.now().isoformat(timespec="seconds")
    }
    (OUT / "audit_result.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    (OUT / "audit_report.md").write_text(report, encoding="utf-8")
    (OUT / "delivery_note.md").write_text(
        "# 项目交付说明\n\n本交付包由 RepoAudit Agent 自动生成，包含项目审查报告、风险检查结果、证明页面和运行日志。\n",
        encoding="utf-8",
    )
    log = [
        f"Run time: {datetime.now().isoformat(timespec='seconds')}",
        "Project: RepoAudit Agent",
        f"Target: {target}",
        "Agents: Planner -> Scanner -> Risk Reviewer -> Deliverable Writer -> Proof Builder",
        f"Files scanned: {scan['file_count']}",
        f"Quality score: {review['score']} / 100",
        "Generated outputs: audit_report.md, audit_result.json, delivery_note.md, proof_page.html, run_log.txt, proof PNGs",
        "Status: completed"
    ]
    (OUT / "run_log.txt").write_text("\n".join(log) + "\n", encoding="utf-8")
    print("\n".join(log))


if __name__ == "__main__":
    main()

