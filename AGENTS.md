# 仓库局部代理规则

当前目录通常是项目的 Git 仓库根目录。项目事实不写在这里，必须从上一级项目文档读取。

## 必读上下文

1. 先读 `../repo_readme_for_ai.md`，获取项目事实、命令、文档路径和归档路由。
2. 再读仓库内与任务相关的 README、配置、源码和测试。
3. 如果上级项目根目录有 `AGENTS.md` 或 `AGY.md`，它们提供通用工作流规则。

## 仓库操作

- Git 操作只在当前仓库根目录内进行。
- 不把项目根目录、知识库目录、原始材料目录纳入本仓库提交，除非项目事实文档明确说明。
- 不提交 `.env`、密钥、证书、数据文件、缓存、构建产物和临时文件。
- 如果仓库存在未提交改动，先区分用户改动和本次任务改动，不要回滚用户改动。

## 代码变更收尾

- 使用 `../repo_readme_for_ai.md` 中的测试/验证命令。
- 代码变更结束后，按通用规则生成 Archive Event，并判断 changelog 索引、月度 changelog、主规格和验收清单影响。
- 不再创建或人工维护 `change_log_temp.md`；完成的 code/debugging/tests/refactor 任务通过完整 Archive Event 的 `code_change.changelog_entry` 自动写入月度 changelog。
- 后续任务必须写入 `summary.next_actions`，不要只留在对话总结里。
- 总结、风险、验证和任务描述中文优先；字段名、路径、命令、agent key、schema 保持英文。
- 不要在仓库内复制公共工作流脚本；调度、归档、模型配置、知识库维护统一使用 `/home/gawain/projects/company_project_workflow/03_code/app/company_workflow`。
- 整套系统统一称为 company 工作流 / Company Project Workflow；旧 `gawain-workflow` 和 `workflow_system` 只作为历史兼容别名，Hermes 是调度和归档组件。
- Archive Event 必须记录 `execution.models_used`；任务影响工作流、模型、飞书、归档、调度或环境入口时，必须记录 `knowledge_sync` 并标记相关知识页进入 review。
- 如果任务涉及模型切换，只能通过已验证的 `agent_dispatch.yml` catalog 或飞书模型卡片完成，不能把未验证模型写入代码或文档默认值。
- 如果当前代理在仓库内完成了归档型任务，使用统一入口提交事件，例如：

```bash
python3 /home/gawain/projects/company_project_workflow/03_code/app/company_workflow/agent_task_finish.py <archive_event.yml> --agent codex_cli --process
```

Codex App 使用 `--agent codex_app`，agy CLI 使用 `--agent agy_cli`。
