# Repository Guidelines

## 项目结构
（根据项目实际情况和代码修改）

## Git 仓库范围
- `$APP_ROOT` 表示当前目录，也就是唯一 Git 仓库根目录。
- `$PROJECT_ROOT` 表示项目根目录，从 `$APP_ROOT` 访问时等价于 `../..`。
- GitHub 远端仓库根目录对应当前目录，提交和推送只包含当前目录下被 Git 跟踪的文件。
- 不要尝试把项目根目录 `$PROJECT_ROOT` 初始化为 Git 仓库。
- 不要移动 `.gitignore`、`.dockerignore`、Docker 配置或应用入口来适配项目根目录。
- 所有 Git 命令默认在当前目录执行。

## 上级资料读取规则
- 需要理解业务背景时，可以读取项目根目录下的资料目录：
  `../../00_raw/`
  `../../01_knowledge/`
  `../../02_research/`
  `../../04_prompts/`
  `../../05_delivery/`
- 除非用户明确要求，修改代码时只修改当前 Git 仓库内文件。
- 修改 `../../01_knowledge/change_log_temp.md` 仅限于用户要求提交或仓库规则要求提交后追加变更记录时。

## 开发与运行命令
优先使用 docker compose 来部署环境，除非特殊说明使用conda。生产环境中的 docker 配置文件名统一为 docker-compose.prod.yml，开发环境中统一为 docker-compose.dev.yml。
- `docker compose -f docker-compose.dev.yml up -d app`：使用容器启动数据库和应用服务。
- `docker compose -f docker-compose.dev.yml exec app python database/init_db.py`：在应用容器内初始化或补齐数据库表。
- `docker compose -f docker-compose.dev.yml exec app python main.py`：仅在需要临时调试入口时，在应用容器内直接启动主程序；通常优先使用 Compose 服务运行。
- `docker compose -f docker-compose.dev.yml exec app pytest -q`：在应用容器内运行全部测试。
- `docker compose -f docker-compose.dev.yml exec app pytest -q tests/test_xxx.py`：在应用容器内运行相关的测试。
- `docker compose -f docker-compose.dev.yml exec app python -m compileall main.py src database scripts tests`：在应用容器内快速检查语法。
- `docker compose -f docker-compose.dev.yml up -d --build app`：依赖、Dockerfile 或构建上下文变更后，重建镜像并启动应用服务。

## 代码规范
使用 4 空格缩进。函数、变量、模块名使用 `snake_case`，类名使用 `PascalCase`。价格、数量、盈亏统一使用 `Decimal`，不要混用 `float` 做业务计算。涉及网络、数据库、交易所 I/O 的逻辑保持 `async`；纯状态处理尽量保持同步且可测试。修改时优先遵循相邻文件现有风格，不做无关重构。

## 测试要求
测试框架使用 `pytest` 和 `pytest-asyncio`。新增或修复行为时，优先补最小回归测试，文件命名遵循 `test_*.py`。凡是影响订单执行、数据库持久化、状态恢复、轮次切换、交易看板展示的改动，都应至少补一条针对性测试。
测试时如果发现本地没有环境和依赖，则默认直接用 docker 里的环境跑测试。

## 提交与分支
提交信息可沿用当前仓库风格：中文短句或简短 Conventional Commit，例如 `feat: import real demand baseline`、`fix: normalize external data path`。每次提交只做一个明确主题。分支收尾时使用 `merge`，不要使用 `rebase`；涉及 `develop` 同步时，先确保工作区干净。
每次提交完成后，需要整理本次提交的修改内容。要求：
基于本次提交，把所有有改动文件的改动内容，参照 `../../01_knowledge/change_log_temp.md` 的格式，
整理成简单的变更记录，每个变动一句话即可，追加到 `../../01_knowledge/change_log_temp.md` 末尾。
请严格遵守以下规则：
1. 只能基于我提供的资料输出，不要自行发明验收标准，每个字段都要填写，不能缺失。
2. 如果资料中没有明确验收口径，就标记“待确认”，不要擅自补齐。
3. 每个验收项都要尽量可验证、可观察、可记录。
4. 验收项必须避免模糊措辞，例如“体验良好”“差不多完成”“基本可以”等。
5. 对于无法直接验证的内容，要指出需要什么证明材料。
6. 输出必须是 Markdown。
7. 不要写代码，不要写实现方案，不要写开发计划，不要把修改了哪些文件写进去，只要写修改了哪些内容。
8. 不要输出分析过程，只输出最终文档。
9. 验收标准必须尽量能映射到范围、交付物、关键流程、约束条件和风险控制要求。
10. 如果某个验收项依赖前提条件，必须明确写出前提条件。
11. 不要附加“说明”“备注”“我已完成”等额外话术
12. 在保证表述正确的情况下尽量精简字数，不要使变更日志过长

## 配置与安全
不要提交 `.env`、API Key、交易所密钥或数据库凭据。修改 `database/models.py` 后，需要在目标环境重新执行 `python database/init_db.py`。涉及真实下单、碎屑处理、重启恢复、测试重置脚本的变更，都按高风险改动处理，先验证再合并。
修改代码时只能修改 `dev` 环境里的代码，永远不要去修改 `prod` 环境里的代码

## 协作约定
- 开始改代码前先阅读相关文件，先给出简短计划，需向我确认，我同意后再动手。优先小步修改、便于审查。
- 除非明确要求，不要改部署配置、不要大范围格式化、不要执行破坏性命令。

## 输出风格
每次有修改代码之后，都要汇报修改了哪些代码文件，不用列出改了哪几行，只要列出修改的文件即可。
