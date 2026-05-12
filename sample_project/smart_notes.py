from collections import defaultdict


NOTES = [
    "学习 Transformer 注意力机制",
    "修复 Python 脚本的路径问题",
    "整理 Xiaomi MiMo Token 申请材料",
    "TODO: 增加导出 Markdown 功能",
    "项目演示需要运行日志和截图"
]


def classify(note):
    if "学习" in note or "Transformer" in note:
        return "学习"
    if "Python" in note or "脚本" in note:
        return "代码"
    if "项目" in note or "申请" in note:
        return "项目"
    return "待办"


def main():
    buckets = defaultdict(list)
    for note in NOTES:
        buckets[classify(note)].append(note)
    for category, items in buckets.items():
        print(f"[{category}]")
        for item in items:
            print(f"- {item}")


if __name__ == "__main__":
    main()

