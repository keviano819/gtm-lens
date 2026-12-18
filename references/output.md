# 制作报告

在技能目录运行，使用 Python 3.9+ 标准库。输出已存在时默认拒绝，主动传 --force 才替换，仍会保护输入文件。以下用当前任务的合成案例示范。

    python3 scripts/render.py examples/public.json coffee.html
    python3 scripts/render.py examples/notion.json software.html
    python3 scripts/operations.py examples/synthetic.csv --mode synthetic --out metrics.json
    python3 scripts/render.py examples/synthetic.json ledger.html --metrics metrics.json --csv examples/synthetic.csv
    python3 scripts/render.py examples/gtm.json plan.html --metrics metrics.json --csv examples/synthetic.csv

真实内部数据使用 private。将原表、计算结果与报告保存在本地工作目录之外的受控位置，不放入发布目录。--metrics 直接填入数值，--csv 额外执行原表复算，两者一起用能发现被修改的计算结果。用不同路径保存公开版与内部版。

## 默认完整版

复制 references/blueprint.json 到本次工作目录，例如 brand.json。填入当前品牌与查阅日，保留 coverage 为 full。先把 30 项 body 填成证据和分析，再写每章末尾的分析推断。用具体结论替换示意章标题。question 可填一句最重要的发现。三个 brief 分别链接到解释该判断的章节。boundary 只列影响结论的缺口及资料口径。

    python3 scripts/render.py brand.json brand.html

- 每章结构是 [短目录名, 标题, 内容块数组]。研究项包含 study、head、body，保留骨架的 study 键和所在章。body 是下述内容块的数组，每项至少一处 [^key] 引用。综合诊断可以回引前文的原始证据。章节总结使用 evidence。标题不放引用。模型写人类可读的小标题，别把字段名或框架代码直接放进报告。
- model 和 swot 使用骨架内的九格与四格，每格填 [名称, 解释]。可加 map 定位图，格式为 [标题, 货币符号, 分组, 图注]。每组为 [实际场景或规格, 商品行数组]，商品行与 bars 相同。在同一市场同一币种内横向按价格定位，纵向分组。图注明确采集时间和口径。
- 来源不足时以该项实际查到的邻近证据说明边界。若确无资料，交阶段性调查并标明缺口，不拿无关链接凑数。检查器提示反复使用的限制语，编辑时逐句判断。交付前读 review.md。
- 只有用户明确限定专题才用 coverage 为 focus，标题含“专题”。examples/public.json 与 notion.json 是专题短例。明确要求策略用 strategy 为 true，按 fieldwork.md 的行动提案规范制作。内部版参考 synthetic.json 的结构并把 mode 改为 private，换掉全部示例数据。

## 报告数据

- 完整版以 blueprint.json 为准。mode 为 public、private 或 synthetic；theme 可选 research、software、ledger 或 strategy。明确请求 GTM 时设置 strategy 为 true。asof 为 ISO 日期。brand、category、report_type、scope、intro、question 分别写品牌名、品类、报告种类、范围、简介和研究问题。先介绍产品，禁止用行动口号替代题名。
- snapshot 为概览的 [字段, 值] 数组，summary_title 为摘要标题，brief 为 [主题, 发现, 正文章节序号] 数组。序号从 1 开始。sections 为 [目录名, 标题, 内容数组] 列表。内容支持纯文本、二维表、head、detail、evidence、bars、timeline 和 stock。参照示例使用。表头仅用纯文本。
- evidence 填写 [类型, 文本]。类型有公开事实、分析推断、待补数据、合成数据、实验假设、行动建议。公开事实需给外部来源。图表 bars 填 [标题, 货币符号, 行数组, 图注]，每行 [项目, 非负金额, 引用]。timeline 每项为 [时间, 事件]。
- sources 每个键依次为名称、地区、币种、发布或统计期、ISO 查阅日、依据与限制、原始 HTTPS 网址。内部与合成来源最后一项留空。正文引用写 [^key]，保留 [500ml] 等普通文本。boundary 说明资料边界。
- 使用内表时 metric_scope 须与计算结果 scope 完全相同。摘要、表格、正文用 {{款名:字段}} 或 {{total:字段}}，例如 {{分格盒:cover_days}}。stock 图从同一份计算结果直接生成。缺关键值时删去相应断言，写明尚缺什么。不要把原表数据放进公开调查。私有资料仅在获准处理它们的环境中使用。
- 仓库展示只在 README 中嵌入桌面端报告截图。截图、案例和测试数据只使用公开或明确标注的合成材料，私有报告另存。
