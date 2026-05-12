# RepoAudit Agent

RepoAudit Agent 是一个本地项目交付审查 Agent。它面向个人开发者、学生和小团队，在提交作业、交付项目或发布开源仓库前，自动完成项目目录扫描、风险检查、交付说明生成和证明材料生成。

## 解决的问题

很多小项目在交付前容易出现这些问题：

- 文件结构混乱，不知道哪些文件应当提交
- README、运行说明、依赖说明缺失
- 源码中残留 TODO、占位符、疑似密钥
- 成果截图、运行日志和交付说明分散，难以作为证明材料

RepoAudit Agent 将这些步骤组织为一个多 Agent 工作流，自动生成可阅读的审查报告和证明页面。

## Agent 工作流

1. Planner Agent：根据目标目录制定检查计划
2. Scanner Agent：扫描文件结构、语言分布和关键文件
3. Risk Reviewer Agent：检查占位符、TODO、疑似密钥、过大文件和交付缺口
4. Deliverable Writer Agent：生成审查报告、交付说明和后续建议
5. Proof Builder Agent：生成 HTML 证明页和 PNG 截图材料

## 运行

```powershell
python run_agent.py --target sample_project
```

输出会生成到 `outputs/` 目录。

