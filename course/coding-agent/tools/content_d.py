#!/usr/bin/env python3
"""内容片段 D：m7 资源控制 · m8 命令行与运维入口 · m9 构建测试与调试 + 术语表 / 自检清单 / 对照表。"""
from refs import R, T, P, S
from common import P_, UL, note, f, pit, mp, cp, step, module

m7 = module(
    "m7", "LIMITS · 资源控制",
    "资源控制：迭代预算、超时、卡死检测、上下文压缩与人工确认",
    "让 Agent 不失控需要三层刹车：<b>时间</b>（单条命令超时、LLM 超时、整轮总时长）、<b>数量</b>（迭代次数、重试次数、反思次数、预算金额）、"
    "<b>空间</b>（上下文长度与输出截断），最后再加一道<b>人</b>的确认。OpenHands 做得最细：有状态机级别的预算与迭代上限、"
    "五模式的卡死检测、滚动摘要压缩器、确认策略与安全分析器；SWE-agent 更硬：单命令 30 秒、总时长 1800 秒、连超 3 次就终止；"
    "Aider 把刹车交给用户：每次都问、改完提交、随时 /undo，同时用 token 预算与历史摘要控制输入长度。",
    "三辆车的限速装置：OpenHands 是一整套仪表盘——里程表（max_iteration_per_run）、油量表（max_budget_per_run）、"
    "防呆报警（卡死检测：先提醒一次，再犯就靠边停车）、后备箱整理（上下文压缩）、副驾的确认按钮（确认策略）；"
    "SWE-agent 是硬限速器——每条命令 30 秒、整趟 30 分钟、连续三次超时直接熄火并开事故单；"
    "Aider 是手动挡——你自己踩刹车（确认、Ctrl+C），车上有计步器（token 统计）和自动挡的小抄（历史摘要）。",
    "资源控制是围绕「一次运行」的一组硬边界与软保护：<b>硬边界</b>到达即改变会话状态（ERROR / STUCK / 抛异常退出）；"
    "<b>软保护</b>则是先给模型纠偏机会（nudge、reflected_message、重问配额）。判断一个限制属于哪类，看它触发后是"
    "「状态迁移 + ConversationErrorEvent」还是「追加一条提示消息继续跑」。",
    purpose=[
        P_("OpenHands 的硬边界在 <code>LocalConversation._run()</code> 的每一轮开头检查：<code>iteration &gt;= max_iteration_per_run</code>（默认 500）"
           "时调用 <code>_emit_run_limit_error()</code> 把状态迁到 ERROR 并写一条 <code>ConversationErrorEvent</code>（code 为 MaxIterationsReached）；"
           "<code>_budget_exceeded_detail()</code> 用 <code>conversation_stats</code> 的累计成本与 <code>max_budget_per_run</code> 比较，"
           "超限同样迁 ERROR 并发 MaxBudgetReached。源码 docstring 特意说明：预算约束的是整轮所有 LLM（含压缩器）的总花费，"
           "与「只数步数」的迭代上限互补。"),
        note("src", "<code>_budget_exceeded_detail()</code> 的返回文案与 docstring 都写在源码里："
                    "「Agent reached maximum budget limit ($X); accumulated cost $Y.」，且明确写了 "
                    "<i>Bounds total spend across all of the run's LLMs (agent, condenser, ...), complementing the iteration cap which only bounds step count.</i>",
             R("sdk/conversation/impl/local_conversation.py:LocalConversation._budget_exceeded_detail")),
        note("src", "卡死检测在 <code>_check_stuck_or_nudge()</code>：先问 <code>StuckDetector.get_action_error_nudge()</code>，"
                    "如果检测到「重复的动作-错误」连续出现，就写一条 source=environment 的 user 消息提醒模型（nudge），本轮返回 False 继续跑；"
                    "只有 <code>is_stuck()</code> 判定五种模式之一命中时才 <code>transition(STUCK)</code> 并让循环停止。",
             R("sdk/conversation/impl/local_conversation.py:LocalConversation._check_stuck_or_nudge")),
        note("src", "五种卡死模式由 <code>StuckDetector.is_stuck()</code> 判定，阈值来自 <code>StuckDetectionThresholds</code>："
                    "重复 action-observation 4 次、重复 action-error 3 次、独白（连续无工具调用的文本）3 次、交替模式 6 次、"
                    "以及上下文窗口错误；只扫描最近 <code>MAX_EVENTS_TO_SCAN_FOR_STUCK_DETECTION</code>（20）条事件。",
             R("sdk/conversation/stuck_detector.py:StuckDetector.is_stuck")),
        note("src", "上下文空间由压缩器控制：<code>LLMSummarizingCondenser</code> 的字段 <code>max_size</code>（默认 240）"
                    "是事件数上限、<code>max_tokens</code> 是可选的 token 上限、<code>keep_first</code>（默认 2）是开头保留数；"
                    "校验器要求 <code>events_from_tail = max_size // 2 - keep_first - 1</code> 不为负，否则构造直接报错。",
             R("sdk/context/condenser/llm_summarizing_condenser.py:LLMSummarizingCondenser")),
        note("src", "时间边界分两处：LLM 侧由 <code>LLM._make_retry_decorator()</code> 组合 num_retries / retry_min_wait / retry_multiplier / retry_max_wait "
                    "与 timeout；终端侧由 <code>TerminalAction</code> 的 <code>timeout</code>（硬超时）与全局 <code>no_change_timeout</code>（30 秒无新输出的软超时）共同约束，"
                    "软超时不杀进程、只把控制权交回模型。",
             R("sdk/llm/llm.py:LLM._make_retry_decorator")),
        note("src", "人工控制有两个方法：<code>pause()</code> 把运行中的会话置为 PAUSED（当前步跑完后循环退出），"
                    "<code>interrupt()</code> 取消驱动 arun 的 asyncio 任务并写 InterruptEvent，同步 run() 期间会退化为 pause；"
                    "确认环节则由 <code>ConfirmRisky.should_confirm()</code> 按 <code>risk.is_riskier(threshold)</code> 与 confirm_unknown 判断。",
             R("sdk/conversation/impl/local_conversation.py:LocalConversation.interrupt")),
        P_("<b>SWE-agent 的资源控制</b>全部写在配置里：<code>ToolConfig.execution_timeout=30</code>（单条命令）、"
           "<code>total_execution_timeout=1800</code>（整实例，在 <code>forward()</code> 开头检查并抛 _TotalExecutionTimeExceeded）、"
           "<code>max_consecutive_execution_timeouts=3</code>（连续超时上限）、<code>install_timeout=300</code>（环境安装）、"
           "<code>max_requeries=3</code>（单步重问）；模型侧有每实例/总成本上限与 <code>RetryConfig(retries=20, min_wait=10, max_wait=120)</code>。"),
        note("src", "<code>DefaultAgent.forward()</code> 第一件事就是看 <code>self._total_execution_time &gt; self.tools.config.total_execution_timeout</code>，"
                    "超过就抛 <code>_TotalExecutionTimeExceeded</code>；它会被 forward_with_handling 归类为 exit_total_execution_time 并自动提交收尾。",
             R("swe/agent/agents.py:DefaultAgent.forward")),
        note("src", "模型侧的成本限制在 <code>AbstractModel.instance_cost_limit()</code> 与 <code>LiteLLMModel</code> 的查询里："
                    "每实例成本超过 per_instance_cost_limit 时抛 CostLimitExceededError；总成本限制由全局统计控制（total_cost_limit）。"
                    "这些异常在 forward_with_handling 里统一变成 exit_cost 结束。",
             R("swe/agent/models.py:AbstractModel.instance_cost_limit")),
        note("src", "Aider 的空间控制：<code>Coder.check_tokens()</code> 在每次发送前按模型窗口检查消息是否超限，"
                    "超了先触发 <code>ChatSummary.summarize_all()</code> 递归压缩旧对话到 <code>max_chat_history_tokens</code>（默认 1024）；"
                    "repo map 的预算则被 map_tokens_floor / cap 夹住。",
             R("aider/coders/base_coder.py:Coder.check_tokens")),
        note("src", "Aider 的软刹车：<code>run_one()</code> 用 <code>max_reflections</code>（默认 3）限制反思重试；"
                    "<code>InputOutput.confirm_ask()</code> 对危险操作逐个询问，<code>--yes-always</code> 才会全部自动同意；"
                    "<code>--dry-run</code> 让 <code>io.write_text()</code> 与 <code>auto_commit()</code> 直接返回。",
             R("aider/io.py:InputOutput.confirm_ask")),
    ],
    files=[
        f(R("sdk/conversation/impl/local_conversation.py:LocalConversation._run"), "循环头五道闸门：暂停 / 停止 hook / 卡死 / 预算 / 最大迭代"),
        f(R("sdk/conversation/impl/local_conversation.py:LocalConversation._check_stuck_or_nudge"), "先 nudge 一次，再 is_stuck 判 STUCK"),
        f(R("sdk/conversation/impl/local_conversation.py:LocalConversation._budget_exceeded_detail"), "预算检查：按整轮所有 LLM 的累计成本比较"),
        f(R("sdk/conversation/impl/local_conversation.py:LocalConversation._emit_run_limit_error"), "到达硬边界：迁 ERROR + 写 ConversationErrorEvent"),
        f(R("sdk/conversation/impl/local_conversation.py:LocalConversation.pause"), "暂停：请求暂停，当前步结束后退出循环"),
        f(R("sdk/conversation/impl/local_conversation.py:LocalConversation.interrupt"), "中断：取消 arun 任务、写 InterruptEvent，同步 run 时退化为 pause"),
        f(R("sdk/conversation/stuck_detector.py:StuckDetector.is_stuck"), "卡死检测：重复动作-观察 / 动作-错误 / 独白 / 交替模式 / 上下文错误"),
        f(R("sdk/conversation/stuck_detector.py:StuckDetector.get_action_error_nudge"), "动作-错误连击时的提醒文案（软保护）"),
        f(R("sdk/security/confirmation_policy.py:ConfirmRisky.should_confirm"), "按阈值与 confirm_unknown 决定是否要人工确认"),
        f(R("sdk/context/condenser/llm_summarizing_condenser.py:LLMSummarizingCondenser"), "滚动摘要压缩器：max_size / max_tokens / keep_first"),
        f(R("sdk/context/condenser/llm_summarizing_condenser.py:LLMSummarizingCondenser.condensation_requirement"), "压缩触发条件（事件数 or token）"),
        f(R("sdk/llm/llm.py:LLM._make_retry_decorator"), "LLM 重试装饰器：num_retries、退避等待、超时"),
        f(R("swe/agent/agents.py:DefaultAgent.forward"), "总时长检查（total_execution_timeout）与采样入口"),
        f(R("swe/agent/agents.py:DefaultAgent.handle_action"), "连续超时计数与超时提示"),
        f(R("swe/agent/models.py:AbstractModel.instance_cost_limit"), "每实例成本上限（超限抛 CostLimitExceededError）"),
        f(R("swe/tools/tools.py:ToolConfig"), "SWE-agent 超时与配额配置：execution/install/total/连续超时"),
        f(R("aider/coders/base_coder.py:Coder.check_tokens"), "Aider 发送前 token 检查（超限触发历史摘要）"),
        f(R("aider/history.py:ChatSummary.summarize_all"), "历史摘要递归压缩到 max_tokens"),
        f(R("aider/io.py:InputOutput.confirm_ask"), "交互确认：每次危险操作询问，--yes-always 可全局同意"),
    ],
    params=[
        cp("oh.conversation.max_iteration_per_run", "单次 run 内允许的最大 Agent 步数（默认 500）",
           "每轮 run 重新计数，不是会话总步数；超限时状态迁 ERROR 并写 code=MaxIterationsReached 的错误事件。",
           3, 3, True),
        cp("oh.state.stuck_detection", "是否开启卡死检测（默认 True）",
           "关掉后卡死检测与 nudge 都不会发生，重复动作会让会话一直烧 token 直到迭代上限或预算上限。",
           2, 2, True),
        cp("oh.stuck.max_events", "卡死检测每次回看的事件窗口大小（默认 20）",
           "只扫描最近 20 条事件；调大能识别更长的重复模式，也更慢、更可能把正常的重复操作误判。",
           1, 1, False),
        cp("oh.stuck.action_observation", "重复「动作 + 同样观察」多少次判定卡死（默认 4）",
           "同一动作得到同样结果说明环境没有变化，模型在做无效循环；调小更敏感但可能对重试型工具误报。",
           2, 1, True),
        cp("oh.stuck.action_error", "重复「动作 + 同样错误」多少次判定卡死（默认 3）",
           "动作-错误连击还会先触发一次 nudge 提醒，仍不改才判 STUCK。",
           2, 1, False),
        cp("oh.stuck.monologue", "连续多少条纯文本独白（无工具调用）判定卡死（默认 3）",
           "模型自言自语而不动手时触发；对「先解释方案再动手」的模型可能偏敏感。",
           2, 1, False),
        cp("oh.stuck.alternating_pattern", "交替模式（A-B-A-B…）多少次判定卡死（默认 6）",
           "两个动作来回切换、谁也不解决问题时触发；阈值较大是为了避免把正常的「读-改-读」当成卡死。",
           1, 1, False),
        cp("oh.condenser.max_size", "压缩器允许的最大事件数（默认 240）",
           "视图里事件数超过它就触发摘要；调小省 token 但更早丢失细节，调大反之；必须与 keep_first 满足校验关系。",
           3, 3, True),
        cp("oh.condenser.keep_first", "压缩时保留开头多少个事件（默认 2）",
           "通常是系统提示与最初的任务描述；校验器要求 max_size//2 - keep_first - 1 ≥ 0，否则构造报错。",
           2, 2, True),
        cp("oh.condenser.max_tokens", "按 token 数触发压缩的可选上限（默认 None）",
           "为 None 时只看事件数；设置后满足任一条件即压缩，适合上下文窗口小但事件多的场景。",
           2, 2, False),
        cp("swe.tools.total_execution_timeout", "SWE-agent 单个实例的总执行时长上限秒数（默认 1800）",
           "每次 forward 开头累加检查；超限抛 _TotalExecutionTimeExceeded，归类为 exit_total_execution_time 并自动提交。",
           3, 2, False),
        cp("swe.tools.max_consecutive_execution_timeouts", "连续命令超时的上限次数（默认 3）",
           "单次超时只是 interrupt_session 后把提示返回给模型；连续达到这个次数才终止实例（exit_command_timeout）。",
           2, 1, False),
        cp("swe.model.retries", "模型调用的重试次数（RetryConfig.retries 默认 20）",
           "配合 min_wait / max_wait 做指数退避；次数用完抛 RetryError 由 forward_with_handling 归为 exit_api。",
           1, 1, False),
        cp("swe.model.min_wait", "模型重试的最小等待秒数（默认 10）",
           "首次重试至少等这么久；评测里常被调小以缩短失败恢复时间。",
           1, 1, False),
        cp("swe.model.max_wait", "模型重试的最大等待秒数（默认 120）",
           "退避等待不会超过它；决定了配额耗尽时最坏能拖多久。",
           1, 1, False),
        cp("swe.model.delay", "两次模型调用之间的固定延迟秒数（默认 0.0）",
           "用于限速场景：每次 query 前额外 sleep，代价是整轮时间变长。",
           1, 1, False),
        cp("aider.model.max_chat_history_tokens", "Aider 压缩聊天历史时的 token 预算（默认 1024）",
           "它在 Model 里被定义为 min(max(max_input_tokens/16, 1024), 8192) 的下界常量；决定摘要压缩的目标大小。",
           2, 2, True),
        cp("aider.model.retry_timeout", "Aider 对可重试异常的总重试时限秒数（RETRY_TIMEOUT=60）",
           "Coder.send 里的重试延迟从 0.125 秒起指数增长，一旦超过这个时限就不再重试、把错误交给上层。",
           1, 1, False),
    ],
    flow=[
        step(1, "硬边界", "LocalConversation._run（循环头）",
             "每轮先看迭代数与预算，超限即 ERROR",
             "输入：iteration 计数、conversation_stats 累计成本；输出：继续本步，或迁 ERROR + ConversationErrorEvent(MaxIterationsReached / MaxBudgetReached)",
             "预算比较的是整轮所有 LLM 的累计成本（含压缩器），迭代上限只数步数，两者互补。",
             R("sdk/conversation/impl/local_conversation.py:LocalConversation._emit_run_limit_error")),
        step(2, "软保护", "LocalConversation._check_stuck_or_nudge → StuckDetector",
             "先提醒一次，再判定卡死",
             "输入：最近 20 条事件；输出：先写一条环境提醒（nudge）继续跑，或把状态置 STUCK 并退出循环",
             "五模式：重复 action-observation(4)、action-error(3)、独白(3)、交替模式(6)、上下文窗口错误；命中即停。",
             R("sdk/conversation/stuck_detector.py:StuckDetector.get_action_error_nudge")),
        step(3, "空间控制", "condense_if_needed → LLMSummarizingCondenser",
             "事件数或 token 超阈值时压缩中段",
             "输入：事件视图；输出：Condensation（summary、forgotten_event_ids、summary_offset）",
             "keep_first 保留开头、尾部保留约一半，中段摘要；磁盘事件不删除，只从 LLM 视图跳过。",
             R("sdk/context/condenser/llm_summarizing_condenser.py:LLMSummarizingCondenser.condensation_requirement")),
        step(4, "时间边界（终端）", "TerminalSession.execute",
             "软超时交回控制权，硬超时结束命令",
             "输入：action.timeout 与 no_change_timeout(30s)；输出：exit_code=-1 的软超时观察，或带 timeout 标记的硬超时观察",
             "软超时让模型决定「继续等 / 看日志 / 发 C-c」，硬超时直接结束本轮命令。",
             R("tools/terminal/definition.py:TerminalAction")),
        step(5, "时间边界（LLM）", "LLM._make_retry_decorator",
             "按重试次数与指数退避包装每次模型调用",
             "输入：num_retries=5、min=8s、multiplier=8、max=64s、timeout=300s；输出：成功响应或超时/重试耗尽异常",
             "流式场景另有 stream_idle_timeout（默认 300 秒）约束两块数据之间的最大静默。",
             R("sdk/llm/llm.py:LLM._make_retry_decorator")),
        step(6, "人工介入", "LocalConversation.pause / interrupt",
             "暂停与中断：一个等当前步跑完，一个尽量取消当前等待",
             "输入：外部调用；输出：状态迁 PAUSED 或写 InterruptEvent；arun 的 LLM 等待被取消",
             "同步 run() 持有状态锁，interrupt 无法取消阻塞调用，因此退化为 pause。",
             R("sdk/conversation/impl/local_conversation.py:LocalConversation.pause")),
        step(7, "SWE-agent 时间", "DefaultAgent.forward + handle_action",
             "总时长 1800 秒、单命令 30 秒、连续超时 3 次",
             "输入：_total_execution_time 与 _n_consecutive_timeouts；输出：抛 _TotalExecutionTimeExceeded 或继续；命令超时先 interrupt_session",
             "超时不是立即终止：只有连续超时达到上限才终止实例，并由 forward_with_handling 归为 exit_command_timeout。",
             R("swe/agent/agents.py:DefaultAgent.handle_action")),
        step(8, "SWE-agent 成本", "AbstractModel.instance_cost_limit / RetryConfig",
             "每实例成本上限 + 模型调用重试退避",
             "输入：per_instance_cost_limit、total_cost_limit、retries/min_wait/max_wait；输出：CostLimitExceededError 或 RetryError，最终归为 exit_cost / exit_api",
             "成本与重试都是「必须停」的类别，不占 max_requeries 配额。",
             R("swe/agent/models.py:AbstractModel.instance_cost_limit")),
        step(9, "Aider 空间", "Coder.check_tokens → ChatSummary.summarize_all",
             "发送前检查 token，超限先摘要历史",
             "输入：已格式化消息；输出：压缩后的 done_messages 或警告",
             "max_chat_history_tokens 默认 1024；repo map 的预算另有 floor/cap 夹住。",
             R("aider/coders/base_coder.py:Coder.check_tokens")),
        step(10, "Aider 人工", "InputOutput.confirm_ask + Coder.run_one",
             "逐个确认 + 反思上限",
             "输入：用户回答与 reflected_message 次数；输出：是否继续编辑/提交；反思超过 3 次警告并停止本轮",
             "--yes-always 全自动同意，--dry-run 不写文件不提交；max_reflections 防止在不会写该格式的模型上无限循环。",
             R("aider/coders/base_coder.py:Coder.run_one")),
    ],
    why=[
        {"t": "为什么 OpenHands 同时要有 max_iterations（状态字段）和 max_iteration_per_run（本地会话参数）？",
         "x": "<code>ConversationState.max_iterations</code> 是可持久化、可随请求下发的<b>配置</b>（默认 500），"
              "服务端从 base_state 恢复会话时读的就是它；<code>LocalConversation</code> 构造参数 <code>max_iteration_per_run</code> 则是"
              "「这一轮 run 最多跑多少步」的<b>运行时配额</b>，每轮 run 重新计数。两者名字相近但语义不同：前者是会话级配置，后者是单轮预算。",
         "loc": R("sdk/conversation/impl/local_conversation.py:LocalConversation.__init__")},
        {"t": "为什么卡死检测要分五种模式，而不是只看「重复了几次」？",
         "x": "Agent 的无效循环有很多形状：重复同一个动作得到同样观察（环境没变）、重复动作得到同样错误（参数错）、"
              "连续独白不调工具（模型在空转）、两个动作交替（A-B-A-B 谁也不解决问题）、以及反复撞上下文窗口错误。"
              "只数重复会把正常的「读-改-读」误判，所以每种模式各有阈值（4/3/3/6），并且动作-错误模式还会先 nudge 一次再判定。",
         "loc": R("sdk/conversation/stuck_detector.py:StuckDetector")},
        {"t": "为什么压缩要「保留开头 + 保留尾部 + 摘要中段」，而不是简单截断最早的消息？",
         "x": "开头的事件通常是系统提示与最初任务描述，截掉它会让模型忘记自己在干什么；尾部是最新进展，截掉它无法继续。"
              "中间那段是「已经完成的过程」，把过程换成一段摘要（<code>Condensation.summary</code>）既省 token 又保留结论；"
              "被遗忘的事件仍在磁盘上，审计不受影响。",
         "loc": R("sdk/context/condenser/llm_summarizing_condenser.py:LLMSummarizingCondenser.get_condensation")},
        {"t": "为什么 SWE-agent 对命令超时是「连续 3 次才退出」，而不是每次超时就终止？",
         "x": "真实仓库里编译、装依赖、跑测试经常超过 30 秒，模型看到超时提示后会换更合理的命令（比如加 timeout 参数或缩短范围）；"
              "一次超时就放弃太浪费。但也不能无限重试——连续 3 次超时说明环境或策略有问题，直接以 exit_command_timeout 结束更省成本。",
         "loc": R("swe/agent/agents.py:DefaultAgent.handle_action")},
        {"t": "为什么 OpenHands 默认 NeverConfirm 不问人，而 Aider 默认每次确认？",
         "x": "OpenHands 面向无人值守与平台集成：会话由程序或服务端驱动，默认不应该卡在等人上；需要人工把关时显式配 ConfirmRisky 或 AlwaysConfirm + "
              "SecurityAnalyzer，并由状态的 WAITING_FOR_CONFIRMATION 承接。Aider 的用户就坐在终端前，"
              "本地没有沙箱，确认是它最主要的安全边界，所以 <code>confirm_ask</code> 贯穿编辑、提交、执行命令等环节。",
         "loc": R("sdk/security/confirmation_policy.py:NeverConfirm")},
        {"t": "为什么 Aider 要把聊天历史摘要压到 1024 token 这么小？",
         "x": "旧对话只是「之前聊过什么」的上下文，真正要改的文件内容在 cur_messages 与文件提及里。把很长的历史压成一段小摘要，"
              "既保证模型知道上下文，又不会挤占上下文窗口与 repo map 的预算；max_chat_history_tokens 还被用作下界常量夹住自动推导值，"
              "防止小窗口模型被历史占满。",
         "loc": R("aider/history.py:ChatSummary")},
    ],
    pitfalls=[
        pit("OpenHands 的 max_iterations=500 是整段对话（跨多次 run）的总步数上限。",
            "它是<b>单轮 run</b> 的步数预算：<code>_run()</code> 里的 iteration 每轮从 0 开始；状态字段 max_iterations 是创建/恢复会话时读的配置值，"
            "会被复制给本地会话的 max_iteration_per_run。要限制总花费应该用 max_budget_per_run。",
            R("sdk/conversation/impl/local_conversation.py:LocalConversation._run")),
        pit("卡死检测一命中就直接把会话置为 STUCK。",
            "动作-错误连击会先走 nudge 分支：<code>get_action_error_nudge()</code> 返回提醒文案时，会话写一条环境消息后继续跑；"
            "只有 <code>is_stuck()</code> 判定的五种模式之一命中才迁 STUCK 并退出循环。",
            R("sdk/conversation/impl/local_conversation.py:LocalConversation._check_stuck_or_nudge")),
        pit("上下文压缩会把旧事件从事件日志里删掉，以减少磁盘占用。",
            "压缩只新增一条 Condensation 事件（记录被遗忘的 id、摘要与偏移），磁盘上的事件一条不少；被压缩影响的只是 LLM 视图投影。",
            R("sdk/event/condenser.py:Condensation")),
        pit("终端观察里 timeout=True 表示命令被杀了。",
            "软超时（30 秒无新输出）不杀进程，只把控制权交回模型并给出 exit_code=-1；硬超时（显式 timeout）才会结束命令。"
            "所以 timeout=True 只说明「超时了」，是否还在跑要看 exit_code 与 metadata。",
            R("tools/terminal/definition.py:TerminalObservation")),
        pit("SWE-agent 单条命令超时一次，这个实例就结束了。",
            "单次超时只调用 <code>interrupt_session()</code> 并把超时提示作为 observation 返回；只有 <code>_n_consecutive_timeouts</code> 达到 "
            "<code>max_consecutive_execution_timeouts</code>（默认 3）才抛出并由上层归为 exit_command_timeout。",
            R("swe/agent/agents.py:DefaultAgent.handle_action")),
        pit("Aider 的 --auto-test 默认开启。",
            "类属性与 CLI 里 auto_test 默认都是 False，而且需要配置 test_cmd；同样，--auto-lint 虽默认 True，但前提是开了 --lint（默认 False）。",
            R("aider/coders/base_coder.py:Coder")),
    ],
)

m8 = module(
    "m8", "OPS · 命令行与运维入口",
    "命令行与运维入口：三个项目各自怎么启动、配置、排障",
    "OpenHands 有两个入口：作为库用的 SDK（创建 Conversation → send_message → run）和作为服务的 Agent Server"
    "（<code>agent-server</code> 命令或 <code>python -m openhands.agent_server</code>，默认端口 8000）；"
    "SWE-agent 用 <code>sweagent</code> 一个命令派发十几个子命令（run / run-batch / run-replay / shell / inspect / quick-stats / merge-preds…）；"
    "Aider 用 <code>aider</code> 命令进入 REPL，配置几乎全走命令行参数与 <code>.aider.conf.yml</code>，会话里再靠斜杠命令切换状态。",
    "三家店的开店方式：OpenHands 像有旗舰店（Agent Server）与上门服务（SDK）两种模式——旗舰店要挂牌营业（绑端口）、没安保（凭证）时不接待外客；"
    "SWE-agent 像物流公司调度台，一个总机号码 <code>sweagent</code> 转接到各个部门：发单（run）、批量发单（run-batch）、回放旧单（run-replay）、"
    "现场调货（shell）；Aider 像随叫随到的师傅——进门就问你要改哪些文件、用什么模型、什么改稿格式，中途你还能喊各种口令（斜杠命令）。",
    "运维入口 = 启动进程的命令、配置的来源（CLI 参数 / 环境变量 / 配置文件 / 代码调用）与排障手段（日志、状态查询、回放、查看器）。"
    "三个项目的配置优先级都遵守常见约定：显式参数 &gt; 环境变量 / 配置文件 &gt; 默认值；区别在于 OpenHands 把服务端配置集中在"
    "<code>load_config()</code> 与 <code>OH_*</code> 环境变量，SWE-agent 用 pydantic 配置对象（可从 YAML 加载），Aider 用 argparse + YAML。",
    purpose=[
        P_("<b>OpenHands 的两个入口</b>：库入口就是 <code>Conversation(agent=..., workspace=...) → send_message() → run()</code>，"
           "不需要任何服务进程；服务入口是 <code>agent-server</code>（pyproject 的 <code>[project.scripts]</code> 指向 "
           "<code>openhands.agent_server.__main__:main</code>），本质是 uvicorn 拉起 <code>create_app()</code> 建出来的 FastAPI 应用。"),
        note("src", "Agent Server 启动参数在 <code>__main__.py</code>：<code>--port</code> 默认 8000，<code>--host</code> 默认不填；"
                    "不填时如果没有配置任何凭证（SESSION_API_KEY / OH_SESSION_API_KEYS_0 / 哈希），默认绑 <code>127.0.0.1</code>，"
                    "配了凭证才默认 <code>0.0.0.0</code>；如果显式指定了非 loopback 地址却没有任何凭证，程序直接 <code>sys.exit</code> 拒绝启动，"
                    "除非设了 OH_AUTH_DISABLED 明确表示故意裸奔，或改用环回地址。",
             R("server/api.py:create_app")),
        note("src", "服务端配置集中在 <code>server/config.py</code>：<code>conversations_path</code> 默认 <code>workspace/conversations</code>、"
                    "<code>workspace_path</code> 默认 <code>workspace/project</code>、<code>bash_events_path</code> 默认 "
                    "<code>workspace/bash_events</code>，<code>conversation_runtime</code> 可选 local / docker，会话还有空闲回收 TTL 与租约配置；"
                    "既可从 JSON 配置文件读，也可从 <code>OH_*</code> 环境变量读（<code>load_config()</code>）。",
             T("server/config.py", "class Config")),
        note("src", "路由装配在 <code>_add_api_routes()</code>：它把各 router 挂到同一个 app 上，因而 REST 路径共享 <code>/api</code> 前缀与"
                    "同一套鉴权中间件；WebSocket 的 <code>events_socket</code> / <code>bash_events_socket</code> 另行注册。",
             R("server/api.py:_add_api_routes")),
        note("comment", "排障工具在仓库 <code>scripts/</code> 下：<code>conversation_viewer.py</code> 是一个 Streamlit 应用，"
                        "文件头注释写明它读取「每个会话目录的 base_state.json 加上 events/ 下逐个 *.json 事件文件」，"
                        "并把事件汇总成表、展开看完整 payload；另有 completion_logs_viewer.py 与 websocket_client.html。",
             T("ohroot/scripts/conversation_viewer.py", "Streamlit app to explore OpenHands conversation logs")),
        P_("<b>SWE-agent 的入口</b>是一个多子命令 CLI：<code>sweagent.run.run:get_cli()</code> 定义位置参数 command 的允许值，"
           "<code>main()</code> 按命令延迟导入对应模块并把剩余参数转给它的 <code>run_from_cli</code>；延迟导入的注释写明了"
           "「避免不必要的长加载时间」。"),
        note("src", "子命令清单来自 <code>get_cli()</code>：run/r（RunSingle）、run-batch/b（RunBatch）、run-replay（RunReplay）、"
                    "traj-to-demo、run-api、merge-preds、inspect/inspector、extract-pred、compare-runs/cr、remove-unfinished/ru、"
                    "quick-stats/qs、shell/sh 等；每个子命令的参数由对应的 pydantic 配置类经 BasicCLI 生成帮助文本。",
             R("swe/run/run.py:get_cli")),
        note("src", "<code>RunReplay.main()</code> 是调试利器：先用 <code>_create_actions_file()</code> 从已有 .traj 抽出动作序列，"
                    "再构造一个 RunSingle 把 <code>agent.replay_config</code> 指向新配置后重跑——模型不参与，动作按录制顺序重放，"
                    "用来验证环境或工具链的改动是否改变了结果。",
             R("swe/run/run_replay.py:RunReplay.main")),
        P_("<b>Aider 的入口</b>是 <code>aider = aider.main:main</code>：<code>args.get_parser()</code> 解析命令行（也读 <code>.aider.conf.yml</code> 与 "
           "<code>.env</code>），<code>main()</code> 选模型、算 repo map 预算、构造 <code>Coder</code> 子类并进入 <code>Coder.run()</code> REPL。"
           "REPL 里的输入先经 <code>Commands.is_command()</code> 判断：是斜杠命令就由 <code>Commands.run()</code> 就地执行，不进模型。"),
        note("src", "<code>Commands.run()</code> 分派所有内置斜杠命令：<code>cmd_add</code> / <code>cmd_drop</code> 管理 chat 文件，"
                    "<code>cmd_model</code> / <code>cmd_chat_mode</code> 切换模型与模式，<code>cmd_undo</code> 回滚 aider 提交，"
                    "<code>cmd_diff</code> 看当前改动，<code>cmd_tokens</code> 看 token 用量，<code>cmd_lint</code> / <code>cmd_test</code> 手动跑检查，"
                    "<code>cmd_map</code> / <code>cmd_map_refresh</code> 控制 repo map，<code>cmd_run</code> 执行 shell 命令。",
             R("aider/commands.py:Commands.run")),
        note("src", "常用开关都在 <code>args.get_parser()</code> 里：<code>--stream</code> 默认 True（可用 --no-stream 关）、"
                    "<code>--auto-commits</code> 默认 True、<code>--auto-lint</code> 默认 True、<code>--auto-test</code> 默认 False、"
                    "<code>--watch-files</code> 默认 False、<code>--check-update</code> 默认 True、<code>--yes-always</code> 默认 None（不自动同意）、"
                    "<code>--dry-run</code> 不落盘不提交。",
             R("aider/args.py:get_parser")),
        note("src", "<code>--watch-files</code> 打开后由 <code>FileWatcher.start()</code> 监听文件变化，"
                    "当源码注释里出现 <code>AI!</code> 等触发标记时自动调用 <code>get_ai_comments()</code> 把请求送给模型——这是 Aider 的「运维自动化」入口。",
             R("aider/watch.py:FileWatcher.start")),
    ],
    files=[
        f(T("server/__main__.py", "--port"), "Agent Server 启动参数：--host / --port(8000) / --reload / 绑定安全守卫"),
        f(R("server/api.py:create_app"), "服务应用工厂：加载配置、建 FastAPI、挂路由与异常处理"),
        f(R("server/api.py:_add_api_routes"), "路由装配：conversation / event / file / bash / git 等 router"),
        f(R("server/conversation_router.py:run_conversation"), "触发运行端点（服务端运维最常用的接口）"),
        f(T("server/config.py", "class Config"), "服务端配置对象：conversations_path / workspace_path / conversation_runtime 等"),
        f(T("ohroot/scripts/conversation_viewer.py", "Streamlit app to explore OpenHands conversation logs"), "会话查看器：读 base_state.json + events/*.json 并展示"),
        f(R("sdk/trajectory/capture.py:TrajectoryCapture"), "轨迹采集：给调试/审计用的旁路记录"),
        f(T("sdk/trajectory/__main__.py", "def main"), "轨迹导出 CLI：python -m openhands.sdk.trajectory export <journal>"),
        f(R("swe/run/run.py:get_cli"), "SWE-agent 顶层 CLI：子命令清单与位置参数"),
        f(R("swe/run/run.py:main"), "SWE-agent CLI 分派：按子命令延迟导入并转交 run_from_cli"),
        f(R("swe/run/run_single.py:RunSingle.from_config"), "单实例运行：从配置构造并跑一条实例"),
        f(R("swe/run/run_batch.py:RunBatch.main"), "批量运行：多 worker / 单 worker 调度与预测合并"),
        f(R("swe/run/run_replay.py:RunReplay.main"), "回放调试：按 .traj 里的动作序列重跑环境"),
        f(R("swe/run/run_shell.py:RunShell.run"), "交互式 shell：进容器手工排查环境"),
        f(R("aider/main.py:main"), "Aider 主入口：解析参数、配置模型与仓库、构造 Coder 并进入 REPL"),
        f(R("aider/args.py:get_parser"), "全部命令行参数定义（含默认值）与 .aider.conf.yml 支持"),
        f(R("aider/commands.py:Commands.run"), "斜杠命令分派：/add /drop /model /undo /diff /tokens /lint /test /map /run …"),
        f(R("aider/commands.py:Commands.cmd_undo"), "/undo：只回滚本会话里 aider 做的提交"),
        f(R("aider/watch.py:FileWatcher.start"), "文件监视：监听 AI! 注释触发自动请求"),
    ],
    params=[
        cp("swe.env.post_startup_command_timeout", "环境启动后执行 post_startup_commands 的超时秒数（默认 500）",
           "容器起来后安装依赖、配置代理等初始化命令的时限；装环境慢的镜像要把它调大，否则 start() 直接失败。",
           2, 1, False),
        cp("swe.tools.install_timeout", "在容器里安装工具脚本/环境的超时秒数（默认 300）",
           "ToolHandler.install 上传脚本与执行安装命令的时限；与 post_startup 超时是两段不同的初始化。",
           2, 2, False),
        cp("aider.args.stream", "Aider 是否流式输出（默认 True）",
           "开启后走 assistant_mdstream 增量渲染；在管道/脚本场景或某些终端里常用 --no-stream 关掉。",
           2, 2, False),
        cp("aider.args.auto_lint", "CLI 的 --auto-lint 开关（默认 True）",
           "注意它与 --lint（默认 False）配套：--lint 决定有没有 linter，--auto-lint 决定编辑后要不要自动跑。",
           2, 2, False),
        cp("aider.args.auto_test", "CLI 的 --auto-test 开关（默认 False）",
           "需要同时提供 --test-cmd 才有实际效果；打开后每次编辑完成会跑测试命令。",
           2, 2, False),
        cp("aider.args.watch_files", "是否监视文件并在注释出现 AI! 时自动请求（默认 False）",
           "打开后 FileWatcher 监听仓库文件变化并解析注释触发；适合边写代码边让 AI 补全的流程，默认关闭以免误触发。",
           2, 1, False),
    ],
    flow=[
        step(1, "SDK 入口", "Conversation(...) → send_message() → run()",
             "把 OpenHands 当库用：不需要任何服务进程",
             "输入：Agent（LLM + 工具）与本地/远程工作区；输出：对话结果与事件流",
             "workspace 传本地路径得到 LocalConversation；传 RemoteWorkspace（如 DockerWorkspace）才需要 Agent Server 存在。",
             R("sdk/conversation/conversation.py:Conversation.__new__")),
        step(2, "服务启动", "agent-server 或 python -m openhands.agent_server",
             "uvicorn 拉起 FastAPI 应用，默认端口 8000",
             "输入：--host / --port / --reload / 环境变量里的凭证；输出：监听中的 Agent Server 与 /docs",
             "无凭证默认只绑 127.0.0.1；显式非 loopback 且无凭证会拒绝启动（sys.exit），除非 OH_AUTH_DISABLED=true。",
             R("server/api.py:create_app")),
        step(3, "服务配置", "server/config.py load_config()",
             "集中配置：会话目录、工作区目录、bash 事件目录、运行时类型与 TTL",
             "输入：JSON 配置文件 + OH_* 环境变量；输出：Config 对象",
             "conversations_path 默认 workspace/conversations，workspace_path 默认 workspace/project，默认配置路径 workspace/openhands_agent_server_config.json。",
             T("server/config.py", "class Config")),
        step(4, "排障", "scripts/conversation_viewer.py 与 trajectory export",
             "看会话事件与轨迹 journal",
             "输入：会话目录（base_state.json + events/）或 journal 文件；输出：Streamlit 表格或 NDJSON 行",
             "查看器是独立脚本不随 SDK 分发；轨迹用 python -m openhands.sdk.trajectory export 导出。",
             T("ohroot/scripts/conversation_viewer.py", "Usage:")),
        step(5, "SWE-agent 单实例", "sweagent run（run_from_cli → RunSingle.run）",
             "一条实例：起环境 → 跑 Agent → 保存预测 → 关环境",
             "输入：问题描述、Agent 配置、环境配置；输出：输出目录与 predictions",
             "输出目录默认由 DEFAULT 推导为 trajectories/<user>/<config>__<model>___<source>，含实例子目录。",
             R("swe/run/run_single.py:RunSingle.run")),
        step(6, "SWE-agent 批量", "sweagent run-batch（RunBatch.main）",
             "多实例批量评测：多 worker 并行 + 跳过已完成 + 合并 preds.json",
             "输入：实例列表 + 配置；输出：output_dir 下每实例目录、run_batch.log、preds.json",
             "should_skip() 读已有 .traj 判断是否已完成（可用 evaluate_and_redo 重跑）。",
             R("swe/run/run_batch.py:RunBatch.main")),
        step(7, "SWE-agent 回放与 shell", "sweagent run-replay / sweagent shell",
             "不开模型，重放动作序列或手工进容器排查",
             "输入：.traj 路径（回放）或配置（shell）；输出：重跑结果 / 交互式容器会话",
             "回放把 .traj 里的动作抽成 actions 文件，再用 RunSingle 重放；shell 进到部署好的环境里手工试命令。",
             R("swe/run/run_replay.py:RunReplay.main")),
        step(8, "Aider 启动", "aider.main.main → Coder.create → Coder.run",
             "参数 → 模型设置 → 编辑格式 → REPL",
             "输入：CLI 参数、git 仓库、.aider.conf.yml；输出：一个 Coder 子类实例在循环读输入",
             "main() 决定 map_tokens、缓存开关、流式、lint 配置，再交给 Coder.create 按 edit_format 实例化对应子类。",
             R("aider/main.py:main")),
        step(9, "Aider 斜杠命令", "Commands.is_command → Commands.run",
             "以 / 开头的输入就地执行，不进模型",
             "输入：/add /drop /model /undo /diff /tokens /lint /test /map /run /exit 等；输出：对应的本地操作或切换",
             "cmd_model 会切换模型并可能切 Coder 子类（SwitchCoder 异常由上层捕获）；cmd_undo 只撤销 aider 自己的提交。",
             R("aider/commands.py:Commands.run")),
        step(10, "Aider 自动触发", "FileWatcher.start → get_ai_comments",
             "监视文件变化，注释里的 AI! 触发请求",
             "输入：--watch-files 开启 + 文件修改事件；输出：带文件上下文的用户消息送入 Coder",
             "默认关闭；watch.py 里会过滤 gitignore 并只处理含触发标记的注释行。",
             R("aider/watch.py:FileWatcher.start")),
    ],
    why=[
        {"t": "为什么 Agent Server 在没有凭证时默认只绑 127.0.0.1，甚至拒绝启动？",
         "x": "Agent Server 可以执行任意终端命令与文件修改，默认无鉴权。源码里的注释直说：绑定到 0.0.0.0 且没有认证会把无鉴权的 agent server 暴露到网络。"
              "所以规则是「没配凭证 → 只允许环回；想要对外 → 必须配 SESSION_API_KEY / OH_SESSION_API_KEYS_0 / 哈希，或显式设 OH_AUTH_DISABLED 自担风险」。",
         "loc": T("server/__main__.py", "Refusing to start on")},
        {"t": "为什么 SWE-agent 要把 CLI 拆成 run / run-batch / run-replay / shell 等子命令，而不是一个命令加一堆参数？",
         "x": "这四类用户目标完全不同：跑一条调试、跑一批评测、重放旧轨迹定位环境变化、进容器手工排查。子命令让每类有自己的配置类"
              "（RunSingleConfig / RunBatchConfig / RunReplayConfig）与帮助文本；主入口延迟导入对应模块，避免为了跑一个子命令把整套依赖都加载进来。",
         "loc": R("swe/run/run.py:main")},
        {"t": "为什么 Aider 的斜杠命令不走模型？",
         "x": "斜杠命令是「对会话状态的操作」：往 chat 里加文件、切模型、回滚提交、看 token 用量、跑测试命令。这些操作必须确定、立即生效、不花 token。"
              "<code>preproc_user_input()</code> 先用 <code>commands.is_command()</code> 判断，是命令就直接 <code>commands.run()</code>，"
              "因此不会出现在发给模型的消息里。",
         "loc": R("aider/coders/base_coder.py:Coder.preproc_user_input")},
        {"t": "为什么 OpenHands 的调试查看器放在 scripts/ 而不是 SDK 包里？",
         "x": "它依赖 Streamlit、把会话目录当成只读输入，是面向开发者的辅助工具而不是库 API 的一部分。放在 <code>scripts/</code> 让它跟着仓库走、"
              "又不污染 SDK 的依赖边界（scripts/check_import_rules.py 明确禁止 sdk 反向依赖上层包）；同样的思路还有 completion_logs_viewer 与 websocket_client.html。",
         "loc": T("ohroot/scripts/conversation_viewer.py", "Streamlit app to explore OpenHands conversation logs")},
        {"t": "为什么 SWE-agent 的回放不需要模型？",
         "x": "回放的目的不是重新解题，而是验证「同样的动作序列在改动后的环境/工具链里是否得到同样的观察」。<code>RunReplay._create_actions_file()</code> "
              "从 .traj 里抽出动作，构造一个 RunSingle 并把配置里的模型换成重放模型，于是循环照常跑、只是模型输出被替换成录制好的动作。",
         "loc": R("swe/agent/models.py:ReplayModel")},
    ],
    pitfalls=[
        pit("agent-server 默认监听 0.0.0.0:8000，装好就能对外服务。",
            "默认端口是 8000，但宿主不由你定：没有配置任何凭证时默认绑 127.0.0.1；显式指定非环回地址且无凭证会直接拒绝启动"
            "（除非设 OH_AUTH_DISABLED=true）。配了 SESSION_API_KEY 等凭证才默认绑 0.0.0.0。",
            R("server/api.py:create_app")),
        pit("用 OpenHands SDK 必须先启动 Agent Server。",
            "本地工作区（LocalWorkspace / 本地路径）时 Conversation 返回 LocalConversation，全在同进程里跑，不需要任何服务；"
            "只有 RemoteWorkspace、DockerWorkspace 这类远程工作区才依赖 Agent Server。",
            R("sdk/conversation/conversation.py:Conversation.__new__")),
        pit("sweagent 只有一个 run 命令加若干可选参数。",
            "它是一个多子命令 CLI：run/r、run-batch/b、run-replay、traj-to-demo、run-api、merge-preds、inspect/inspector、"
            "compare-runs/cr、remove-unfinished/ru、quick-stats/qs、shell/sh 等，位置参数决定分派到哪个模块。",
            R("swe/run/run.py:get_cli")),
        pit("Aider 里以 / 开头的内容会当作普通消息发给模型。",
            "preproc_user_input 先用 Commands.is_command 判断，是命令就本地执行（加文件、切模型、撤销、看 token…），不进 LLM；"
            "只有不是命令的输入才会被当作消息发送。",
            R("aider/commands.py:Commands.is_command")),
        pit("Aider 的 --dry-run 只是不自动提交，文件还是会改。",
            "dry_run 贯穿多处：<code>InputOutput.write_text()</code> 直接返回不写盘，<code>Coder.auto_commit()</code> 直接返回不提交，"
            "apply_updates 的 dry-run 阶段也只打印不落盘。",
            R("aider/io.py:InputOutput.write_text")),
        pit("OpenHands 仓库有 make test 可以直接跑全部测试。",
            "Makefile 的目标是 build / format / lint / pre-commit / clean / build-server / test-server-schema / set-package-version，"
            "并没有 test 目标；测试用 dev 依赖里的 pytest 直接跑（另有 test-server-schema 专门校验服务端 OpenAPI 导出的稳定性）。",
            R("server/api.py:create_app")),
    ],
)

m9 = module(
    "m9", "DEV · 构建、测试与调试",
    "构建、测试与调试：三套工程守卫，以及各自定位问题的手段",
    "三个仓库的工程化风格差别很大：OpenHands 用 uv workspace 管四个包，有 Makefile、pre-commit、ruff、PyInstaller 二进制构建、"
    "一组放在 scripts/ 下的静态守卫脚本（分层依赖、密钥字段、工具注册、执行状态写入……），以及 OpenAPI 确定性测试；"
    "SWE-agent 用 pytest + 真实/假部署夹具，靠 run-replay 与轨迹检查器定位问题；"
    "Aider 用 pytest 的 testpaths 分组（basic / help / browser / scrape），大量以函数为粒度的单元测试覆盖编辑格式。",
    "三家的体检流程：OpenHands 像有全套自动化产线——进料前先过安检（scripts/check_* 静态检查），装配后做契约复检（OpenAPI 导出两次比对），"
    "最后还能打包成独立机器（PyInstaller）；SWE-agent 像带着录影带回放的飞行试验——每次试飞都录（.traj），出问题就按录像重放（run-replay）"
    "并逐帧看（inspector）；Aider 像老裁缝的自测——每一针（每个编辑格式）都有自己的样布测试，量体和成衣前量一遍。",
    "构建与测试关注四类资产：<b>依赖与环境</b>（uv workspace / pyproject 约束 / dev 依赖组）、<b>入口构建</b>（服务端二进制、CLI 脚本）、"
    "<b>测试分层</b>（单元测试、集成测试、契约测试、回放测试）、<b>可观测与调试</b>（结构化日志、轨迹、查看器、事件导出）。"
    "三者共同的原则是：把「不能靠约定，只能靠自动检查」的规则写成脚本或测试，让回归在合并前就被拦住。",
    purpose=[
        P_("<b>OpenHands 的构建</b>：顶层 <code>pyproject.toml</code> 声明 <code>[tool.uv.workspace]</code> 的四个成员包，"
           "并用 <code>[tool.uv]</code> 的 <code>constraint-dependencies</code> 把 litellm、starlette、cryptography 等关键依赖钉在安全版本上；"
           "<code>Makefile</code> 的 <code>build</code> 目标是 <code>uv sync --dev</code> 加 <code>pre-commit install</code>，"
           "<code>format</code>/<code>lint</code> 走 ruff，<code>build-server</code> 用 PyInstaller 按 <code>agent-server.spec</code> 打二进制到 <code>dist/agent-server/</code>。"),
        note("src", "<code>make test-server-schema</code> 是一个契约测试：把 Agent Server 的 OpenAPI 导出两次到临时文件并 <code>cmp</code> 比较，"
                    "再跑质量检查脚本并用 swagger-cli 校验；导出的确定性保证了客户端 SDK 的契约不会因字段顺序等噪声漂移。",
             T("ohroot/Makefile", "test-server-schema: check-uv-version")),
        note("src", "分层依赖的自动守卫在 <code>scripts/check_import_rules.py</code>：文件头注释列出规则——"
                    "<code>openhands.sdk</code> 不得导入 tools / workspace / agent_server；tools 可以导入 sdk 但不得导入 workspace / agent_server；"
                    "workspace 可以导入 sdk 与 tools 但不得导入 agent_server；agent_server 可以在最上层依赖其他三个。",
             T("ohroot/scripts/check_import_rules.py", "Check import dependency rules across openhands packages")),
        note("src", "同一目录下还有一组同风格守卫脚本：<code>check_secret_fields.py</code>（密钥字段必须用 Secret 类型）、"
                    "<code>check_tool_registration.py</code>（工具注册一致性）、<code>check_execution_status_writes.py</code>（执行状态只能经受控入口写）、"
                    "<code>check_async_store_access.py</code>、<code>check_forbidden_dynamic_attributes.py</code> 等，配套基线与测试在同一仓库。",
             T("ohroot/scripts/check_tool_registration.py", "Check")),
        note("src", "测试目录按包分层：<code>tests/sdk</code>、<code>tests/tools</code>、<code>tests/workspace</code>、<code>tests/agent_server</code>，"
                    "另有 <code>integration</code>、<code>cross</code>、<code>examples</code>；dev 依赖组里同时装了 pytest、pytest-asyncio、pytest-xdist、"
                    "pyright、ruff、pre-commit，说明单测要覆盖异步路径并且静态检查是 CI 的一部分。",
             T("ohroot/pyproject.toml", "members = ")),
        note("src", "调试侧：<code>TrajectoryCapture</code> 把每次 LLM 尝试、流式片段、工具调用与成本写入 journal，"
                    "<code>python -m openhands.sdk.trajectory export &lt;journal&gt;</code> 能把 journal 导出成 NDJSON；"
                    "而会话层面直接用 <code>base_state.json</code> + <code>events/</code> 两个产物就能离线检查。",
             R("sdk/trajectory/capture.py:TrajectoryCapture")),
        P_("<b>SWE-agent 的测试与调试</b>：<code>tests/conftest.py</code> 用 <code>DockerDeploymentConfig</code> 与 <code>DummyDeploymentConfig</code> "
           "提供真实与假的部署夹具，测试文件按主题拆分（test_agent.py、test_parsing.py、test_history_processors.py、test_batch_instance.py…）；"
           "调试主路径是「录下 .traj → sweagent run-replay 重放 → 用轨迹检查器查看每一步」，"
           "以及 <code>sweagent shell</code> 直接进容器手工验证环境。"),
        note("src", "<code>tests/conftest.py</code> 的顶部把仓库根与包目录插入 sys.path，并提供 <code>test_data_path</code> 等夹具；"
                    "导入的 <code>DummyDeploymentConfig</code> 让大量测试不需要真实 Docker 也能跑。",
             T("sweroot/tests/conftest.py", "DummyDeploymentConfig")),
        note("src", "轨迹检查器在 <code>sweagent/run/inspector_cli.py</code>：<code>TrajectoryInspectorApp</code> 列出可用轨迹、"
                    "切换展示模式（简化 / YAML）、逐条查看步骤并对照 gold patch，是回放之外最直接的排障手段。",
             R("swe/run/inspector_cli.py:TrajectoryInspectorApp")),
        P_("<b>Aider 的测试与调试</b>：根目录 <code>pytest.ini</code> 指定 <code>testpaths</code> 为 tests/basic / tests/help / tests/browser / tests/scrape，"
           "并设置 <code>env = AIDER_ANALYTICS=false</code> 让测试不发遥测；<code>tests/basic</code> 里按模块对应了 test_editblock.py、test_udiff.py、"
           "test_repomap.py、test_commands.py、test_linter.py、test_models.py、test_watch.py 等，编辑格式的匹配策略都有直接的单测。"),
        note("src", "<code>pytest.ini</code> 里还设了 <code>addopts = -p no:warnings</code> 与 <code>norecursedirs</code>（排除 tmp.*、build、benchmark、_site、OLD）；"
                    "环境变量由 pytest-env 注入，因此不需要在每个测试里手动 monkeypatch 关闭分析。",
             T("aiderroot/pytest.ini", "testpaths")),
        note("comment", "Aider 源码里留了大量可直接运行的模块级 <code>main()</code>（editblock_coder.py、search_replace.py、mdstream.py 等），"
                        "写明了「把文件路径当参数传进去就能单独跑这个算法」——这是它调试解析/替换逻辑的土办法，与 pytest 单测互补。",
             R("aider/coders/search_replace.py:main")),
    ],
    files=[
        f(T("ohroot/Makefile", "build: check-uv-version"), "OpenHands 开发环境入口：uv sync --dev + pre-commit install"),
        f(T("ohroot/Makefile", "test-server-schema: check-uv-version"), "服务端 OpenAPI 契约测试：导出两次比对 + 质量检查 + swagger 校验"),
        f(T("ohroot/Makefile", "build-server: check-uv-version"), "PyInstaller 打包 agent-server 到 dist/agent-server/"),
        f(T("ohroot/pyproject.toml", "members = "), "uv workspace 四包声明与依赖约束（litellm 等钉版本）"),
        f(T("ohroot/scripts/check_import_rules.py", "Check import dependency rules across openhands packages"), "分层依赖守卫：四包之间允许的导入方向"),
        f(T("ohroot/scripts/check_secret_fields.py", "secret"), "密钥字段守卫脚本（位于 scripts/ 下）"),
        f(R("sdk/trajectory/journal.py:iter_rows"), "读取轨迹 journal 的行迭代器（export 命令的核心）"),
        f(T("sdk/trajectory/__main__.py", "def main"), "python -m openhands.sdk.trajectory export 的实现"),
        f(T("ohroot/scripts/conversation_viewer.py", "Streamlit app to explore OpenHands conversation logs"), "会话事件查看器（排障入口）"),
        f(R("swe/run/inspector_cli.py:TrajectoryInspectorApp"), "SWE-agent 轨迹检查器 TUI"),
        f(T("sweroot/tests/conftest.py", "DummyDeploymentConfig"), "测试夹具：真实 Docker 与假部署"),
        f(R("swe/run/run_replay.py:RunReplay"), "回放调试入口：按 .traj 动作序列重跑"),
        f(R("swe/run/run_shell.py:RunShell"), "交互式 shell：直接进部署环境排查"),
        f(T("aiderroot/pytest.ini", "testpaths"), "Aider 测试路径与环境变量配置"),
        f(R("aider/coders/editblock_coder.py:main"), "可直接单独运行的匹配算法调试入口"),
        f(R("aider/coders/search_replace.py:main"), "可直接单独运行的搜索替换算法调试入口"),
        f(R("aider/linter.py:lint_python_compile"), "用 compile() 做语法检查的轻量 linter（无外部依赖）"),
    ],
    params=[
        cp("aider.args.check_update", "启动时是否检查新版本（默认 True）",
           "离线环境、CI 或固定版本部署时常被关掉：否则每次启动都会去查一次发布接口，拖慢启动并在无网络时告警。",
           1, 2, False),
        cp("oh.agent.tool_concurrency_limit", "并发工具上限（默认 1，顺序执行）",
           "写复现测试时保持 1：大于 1 时多个工具共享 conversation、文件系统与工作目录，竞争会让失败时好时坏。",
           3, 2, True),
        cp("swe.model.temperature", "模型采样温度（默认 0.0）",
           "评测与回归测试默认 0 求可复现；调高会引入随机性，让轨迹对比与回放断言变得不稳定。",
           2, 2, True),
    ],
    flow=[
        step(1, "环境", "make build（Makefile）",
             "uv sync --dev 装齐四个包与 dev 依赖，再装 pre-commit 钩子",
             "输入：pyproject.toml workspace 定义与 uv.lock；输出：可编辑安装的四包与 pre-commit 钩子",
             "代码分层由 scripts/check_import_rules.py 自动守卫；依赖版本由 constraint-dependencies 钉住安全下限。",
             T("ohroot/Makefile", "build: check-uv-version")),
        step(2, "静态检查", "make format / make lint / make pre-commit",
             "ruff format、ruff check --fix 与 pre-commit 钩子",
             "输入：全仓库 Python 代码；输出：格式化后的代码与 lint 结果",
             "ruff 配置 target-version=py313、line-length=88；pre-commit 里还会跑那批 scripts/check_* 守卫脚本。",
             T("ohroot/Makefile", "lint:")),
        step(3, "测试", "uv run pytest tests/",
             "按包分层的单元与集成测试",
             "输入：tests/sdk、tests/tools、tests/workspace、tests/agent_server、integration、cross；输出：pytest 报告",
             "Makefile 里没有 test 目标：测试直接用 uv run pytest 或 pytest-xdist 并行；异步路径由 pytest-asyncio 支持。",
             T("ohroot/pyproject.toml", "pytest-asyncio")),
        step(4, "契约测试", "make test-server-schema",
             "导出两次 OpenAPI 比对，再做质量检查与 swagger 校验",
             "输入：Agent Server 应用；输出：确定性检查结果与校验报告",
             "两次导出必须逐字节相同，防止字段顺序/默认值变化破坏客户端契约；随后用 swagger-cli validate 验 schema 合法性。",
             T("ohroot/Makefile", "test-server-schema: check-uv-version")),
        step(5, "构建产物", "make build-server",
             "PyInstaller 按 agent-server.spec 打独立可执行文件",
             "输入：openhands-agent-server 包及其依赖；输出：dist/agent-server/ 下的二进制",
             "让服务端可以在没有 Python 环境的目标机器上运行；spec 文件在 openhands/agent_server/agent-server.spec。",
             T("ohroot/Makefile", "build-server: check-uv-version")),
        step(6, "OpenHands 排障", "conversation_viewer.py / trajectory export",
             "离线看会话事件与轨迹 journal",
             "输入：会话目录（base_state.json + events/*.json）或 journal 文件；输出：事件表 / NDJSON",
             "查看器用 Streamlit 起本地页面；轨迹导出把 journal 里的行写到 stdout 或文件。",
             T("ohroot/scripts/conversation_viewer.py", "Usage:")),
        step(7, "SWE-agent 测试与回放", "pytest tests/ + sweagent run-replay",
             "夹具跑测试；轨迹回放验证环境改动",
             "输入：.traj 与配置；输出：重放轨迹与退出状态",
             "回放不走模型：动作从录制文件来，观察来自当前环境，用来判断「结果变了」是模型问题还是环境问题。",
             R("swe/run/run_replay.py:RunReplay.main")),
        step(8, "SWE-agent 排查", "sweagent shell + inspector",
             "进容器手工试命令；用 TUI 逐帧看轨迹",
             "输入：环境配置 / 轨迹目录；输出：交互式 shell / 轨迹查看界面",
             "shell 与 run 共用同一套 Deployment 配置，所以复现的就是评测用的环境。",
             R("swe/run/inspector_cli.py:TrajectoryInspectorApp")),
        step(9, "Aider 测试", "pytest（pytest.ini 的 testpaths）",
             "按主题分组的单元测试，编辑格式各有覆盖",
             "输入：tests/basic、tests/help、tests/browser、tests/scrape；输出：pytest 结果",
             "AIDER_ANALYTICS=false 由 pytest-env 注入；单测直接调用 parse/edit 函数并断言结果。",
             T("aiderroot/pytest.ini", "testpaths")),
        step(10, "Aider 排障", "模块级 main() / --dry-run / /tokens / /diff",
             "单独跑算法、预演不落盘、查看用量与差异",
             "输入：样本文件与模型输出；输出：匹配结果、token 统计、diff 预览",
             "dry_run 下 apply_updates 只打印，write_text 直接返回，auto_commit 不提交；/diff 展示当前未提交改动。",
             R("aider/coders/editblock_coder.py:main")),
    ],
    why=[
        {"t": "为什么 OpenHands 要把分层依赖规则写成脚本，而不是靠开发者自觉？",
         "x": "四个包是分层架构：sdk 是内核，tools 与 workspace 依赖 sdk，agent_server 在最上层。一旦 sdk 里 import 了 tools，"
              "就会出现循环依赖、SDK 无法单独安装、打包体积膨胀等问题。把规则写进 <code>scripts/check_import_rules.py</code> 并挂到 pre-commit，"
              "违规在提交前就被拦下，比 code review 可靠。",
         "loc": T("ohroot/scripts/check_import_rules.py", "Check import dependency rules across openhands packages")},
        {"t": "为什么 Agent Server 要做「OpenAPI 导出两次比对」这种测试？",
         "x": "Agent Server 的 REST 契约由 FastAPI 自动生成 OpenAPI，客户端 SDK 与前端都依赖它。两次导出 <code>cmp</code> 相同，"
              "才能保证同一份代码生成的 schema 是确定的（不因字典顺序、默认值渲染差异抖动），这样下游生成客户端的 diff 才只反映真实变更。",
         "loc": T("ohroot/Makefile", "test-server-schema: check-uv-version")},
        {"t": "为什么 SWE-agent 要维护 run-replay 和回放模型，而不是只在测试里 mock？",
         "x": "mock 只能覆盖局部函数，而 SWE-agent 的很多问题来自「真实容器 + 真实命令 + 真实输出」的组合（依赖版本、权限、locale、超时）。"
              "回放把真实轨迹里的动作序列当成脚本在当前环境重放，能直接回答「同样的动作在新的环境里结果是否一致」，这是单测替不了的。",
         "loc": R("swe/agent/models.py:ReplayModel")},
        {"t": "为什么 Aider 要保留那么多带 main() 的算法文件？",
         "x": "编辑格式的匹配（如 SEARCH/REPLACE 的逐级回退、diff-match-patch 的模糊定位）是纯字符串算法，最容易出边界 bug。"
              "让每个模块都能 <code>python xxx_coder.py 文件 原文 替换</code> 这样单独跑，开发者拿到用户报的样本就能在 REPL 外加一行命令复现，"
              "再把样本固化成 tests/basic 下的单测。",
         "loc": R("aider/coders/search_replace.py:main")},
        {"t": "为什么三家的测试都如此强调「可复现」？",
         "x": "Agent 的行为带随机性：模型的输出、工具的输出、文件系统状态。所以工程上要主动消除噪声——SWE-agent 把 temperature 默认设 0、"
              "每步把轨迹写盘以便回放；OpenHands 把并发工具默认设为 1、把 OpenAPI 导出做成确定性测试；Aider 关掉遥测、把算法变成纯函数测试。"
              "可复现的失败才是能被修复的失败。",
         "loc": R("swe/agent/models.py:GenericAPIModelConfig")},
    ],
    pitfalls=[
        pit("OpenHands 的 Makefile 有 make test 目标可以跑全部测试。",
            "Makefile 只有 build / build-server / test-server-schema / format / lint / pre-commit / clean / help / set-package-version，"
            "测试用 dev 依赖里的 pytest 直接跑；其中 test-server-schema 只校验 OpenAPI 契约，不是全量单测。",
            T("ohroot/Makefile", "test-server-schema: check-uv-version")),
        pit("四个 OpenHands 包可以随便互相 import，反正都在同一个仓库。",
            "scripts/check_import_rules.py 定义了严格的分层方向：sdk 不能导入 tools/workspace/agent_server，tools 不能导入 workspace/agent_server，"
            "workspace 不能导入 agent_server，只有 agent_server 可以在最上层整合。",
            T("ohroot/scripts/check_import_rules.py", "Check import dependency rules across openhands packages")),
        pit("SWE-agent 的测试都要启动 Docker。",
            "tests/conftest.py 同时提供 DockerDeploymentConfig 与 DummyDeploymentConfig 夹具，大量单测用假部署跑，不需要真实容器。",
            T("sweroot/tests/conftest.py", "DummyDeploymentConfig")),
        pit("Aider 的测试会像正常使用那样发出遥测请求。",
            "pytest.ini 里通过 env 配置把 AIDER_ANALYTICS 设为 false，测试期间不会上报分析数据；测试的 testpaths 也只包含四个分组目录。",
            T("aiderroot/pytest.ini", "testpaths")),
        pit("调试 OpenHands 会话必须起 Agent Server 才能看事件。",
            "会话持久化就是磁盘上的 <code>base_state.json</code> 加 <code>events/</code> 目录下的 JSON 文件；scripts/conversation_viewer.py 直接读这些文件，"
            "不需要任何服务进程。",
            T("ohroot/scripts/conversation_viewer.py", "Streamlit app to explore OpenHands conversation logs")),
        pit("pyproject 的依赖约束只是建议，装不上会自动降级。",
            "OpenHands 顶层 pyproject.toml 的 constraint-dependencies 是硬约束（如 litellm==1.108.3、cryptography 的 Darwin 例外），"
            "uv 解析依赖时若无法满足会直接失败，不会悄悄换成别的版本。",
            T("ohroot/pyproject.toml", "litellm==1.108.3")),
    ],
)

# ---------------------------------------------------------------- 术语表
GLOSSARY = [
    ("Coding Agent / 编码智能体", "能读写代码仓库、执行命令、根据测试反馈迭代的 LLM 驱动系统；本课三家都属此类。", R("sdk/conversation/conversation.py:Conversation")),
    ("Conversation / 会话", "OpenHands 中一次完整交互的容器：持有事件日志、状态、工作区与 Agent，由工厂按工作区类型选实现。", R("sdk/conversation/base.py:BaseConversation")),
    ("Event Sourcing / 事件溯源", "把系统状态变化记录为不可变事件序列，状态可由回放事件重建的设计风格。", R("sdk/conversation/event_store.py:EventLog.append")),
    ("EventLog / 事件日志", "OpenHands 的追加式事件存储：一条事件一个 JSON 文件，带长度标记与索引，支持按 id / 序号 / 父链回溯。", R("sdk/conversation/event_store.py:EventLog")),
    ("base_state.json / 状态快照", "保存会话可变状态的文件（执行状态、leaf_event_id、确认策略等），与事件日志互补。", R("sdk/conversation/state.py:ConversationState._save_base_state")),
    ("View / LLM 视图", "由事件日志派生的只读投影：会合并相邻消息、按 Condensation 跳过被遗忘事件，再转成 LLM 消息。", R("sdk/conversation/state.py:ConversationState.rebuild_view")),
    ("Event / 事件基类", "所有事件的 frozen 基类：id、timestamp、source、parent_id；父指针让日志成为可按分支回溯的树。", R("sdk/event/base.py:Event")),
    ("ActionEvent / 动作事件", "Agent 决定调用某工具时写入的事件：tool_name、tool_call_id、action、security_risk、summary 等。", R("sdk/event/llm_convertible/action.py:ActionEvent")),
    ("ObservationEvent / 观察事件", "工具执行完成后写入的事件：observation、action_id、tool_name 等，作为下一步输入给模型。", R("sdk/event/llm_convertible/observation.py:ObservationEvent")),
    ("AgentErrorEvent / 错误事件", "框架级错误（工具不存在、参数校验失败、工具抛错）写成的事件，带 classification 与 validation_errors。", R("sdk/event/llm_convertible/observation.py:AgentErrorEvent")),
    ("ToolDefinition / 工具定义", "声明一个可调用工具的 pydantic 类：name、描述、Action/Observation 类型、注解、ends_turn，并能导出三种 schema。", R("sdk/tool/tool.py:ToolDefinition")),
    ("ToolExecutor / 工具执行器", "真正执行动作的对象：输入 (Action, conversation)，输出 Observation；可带 interrupt/close 生命周期。", R("sdk/tool/tool.py:ToolExecutor")),
    ("Action Batch / 动作批次", "一次 LLM 响应里的全部工具调用的执行单元：截断、分区、并发、重编辑检查、按序发事件都在这里。", R("sdk/agent/agent.py:_ActionBatch")),
    ("Confirmation Policy / 确认策略", "决定某风险等级的动作是否需要人工确认：NeverConfirm / AlwaysConfirm / ConfirmRisky。", R("sdk/security/confirmation_policy.py:ConfirmationPolicyBase")),
    ("Security Analyzer / 安全分析器", "给动作打风险等级的分析器抽象：LLMSecurityAnalyzer 读模型预测，Ensemble 可组合多个分析器。", R("sdk/security/analyzer.py:SecurityAnalyzerBase")),
    ("SecurityRisk / 风险等级", "UNKNOWN / LOW / MEDIUM / HIGH 四级风险枚举，比较用 is_riskier（UNKNOWN 不可比较会抛错）。", R("sdk/security/risk.py:SecurityRisk")),
    ("Condensation / 压缩事件", "记录被遗忘事件 id、摘要与偏移的事件；视图据此跳过旧事件但磁盘不删。", R("sdk/event/condenser.py:Condensation")),
    ("Condenser / 压缩器", "触发与生成上下文压缩的抽象；LLMSummarizingCondenser 是滚动摘要实现。", R("sdk/context/condenser/base.py:CondenserBase")),
    ("Stuck Detection / 卡死检测", "识别五种无效循环模式（重复动作-观察、动作-错误、独白、交替、上下文错误）并在命中时置 STUCK。", R("sdk/conversation/stuck_detector.py:StuckDetector")),
    ("ConversationState / 会话状态", "聚合 agent、workspace、事件日志、执行状态、确认策略、安全分析器、统计与标签的可变状态对象。", R("sdk/conversation/state.py:ConversationState")),
    ("ConversationConfig / 会话配置", "创建会话请求里的公共配置：workspace、worktree、confirmation_policy、max_iterations、secrets 等。", R("sdk/conversation/request.py:ConversationConfig")),
    ("RemoteConversation / 远程会话", "通过 HTTP/WebSocket 连 Agent Server 的会话实现：发消息、触发运行、订阅事件。", R("sdk/conversation/impl/remote_conversation.py:RemoteConversation")),
    ("Agent Server / 智能体服务", "把会话暴露成 REST + WebSocket 的 FastAPI 服务，也是 DockerWorkspace 容器里运行的服务端。", R("server/api.py:create_app")),
    ("Workspace / 工作区", "Agent 操作文件与命令的抽象：execute_command、file_upload/download、git_diff、pause/resume。", R("sdk/workspace/base.py:BaseWorkspace")),
    ("DockerWorkspace / Docker 工作区", "在容器里运行 Agent Server 的远程工作区：working_dir、host、server_image、host_port、volumes 等。", R("ws/docker/workspace.py:DockerWorkspace")),
    ("SecretRegistry / 密钥登记表", "按会话登记与加密密钥、脱敏模型输出、把密钥注入工具环境变量的组件。", R("sdk/conversation/secret_registry.py:SecretRegistry")),
    ("TerminalSession / 终端会话", "持久 shell 会话：发命令、等 PS1 标记、区分完成/软超时/硬超时三种状态。", R("tools/terminal/terminal/terminal_session.py:TerminalSession")),
    ("TmuxPanePool / tmux 面板池", "并发终端调用的 pane 池：最多 DEFAULT_MAX_PANES(4) 个 pane，坏池可重建。", T("tools/terminal/terminal/tmux_pane_pool.py", "class TmuxPanePool")),
    ("PS1 标记 / PS1 marker", "套在命令输出前后的边界标记；输出里出现匹配的数量与元数据块即可判断命令是否结束。", T("tools/terminal/constants.py", "CMD_OUTPUT_PS1_BEGIN")),
    ("str_replace / 唯一匹配编辑", "file_editor 的替换命令：old_str 必须恰好出现一次，替换后原子写盘并压入历史栈。", R("tools/file_editor/editor.py:FileEditor.str_replace")),
    ("ApplyPatch / 补丁工具", "基于 *** Begin Patch 文本格式的补丁工具，改编自 OpenAI GPT-5.1 cookbook 参考实现。", R("tools/apply_patch/definition.py:ApplyPatchTool")),
    ("ParallelToolExecutor / 并行执行器", "按 tool_concurrency_limit 并发执行同批工具，并用 declared_resources 推导锁键。", R("sdk/agent/parallel_executor.py:ParallelToolExecutor")),
    ("LLM / 模型封装", "OpenHands 的模型调用层：消息格式化、工具 schema、重试、超时、提示缓存、流式与指标统计。", R("sdk/llm/llm.py:LLM")),
    ("Trajectory / 轨迹", "对 LLM 尝试、流片段、工具调用与成本的旁路记录（journal），用于调试与审计。", R("sdk/trajectory/capture.py:TrajectoryCapture")),
    ("SWE-ReX / 远端运行时", "SWE-agent 背后的执行框架：deployment.runtime.run_in_session(BashAction) 在容器里跑命令。", R("swe/environment/swe_env.py:SWEEnv.communicate")),
    ("SWEEnv / 执行环境", "SWE-agent 的环境封装：start/reset/close/communicate/read_file/write_file 都转给 SWE-ReX。", R("swe/environment/swe_env.py:SWEEnv")),
    ("ToolBundle / 工具包", "tools/*/config.yaml 定义的命令集合：工具名、签名、docstring、state_command。", R("swe/tools/bundle.py:Bundle")),
    ("ToolHandler / 工具处理器", "安装工具脚本、生成命令文档、解析模型输出、拦截黑名单、保护多行输入。", R("swe/tools/tools.py:ToolHandler")),
    ("Blocklist / 命令黑名单", "禁止交互/常驻命令的规则：blocklist 前缀匹配、blocklist_standalone 精确匹配、block_unless_regex 例外。", R("swe/tools/tools.py:ToolFilterConfig")),
    ("History Processor / 历史处理器", "每步 query 前裁剪或标记历史消息的可插拔处理器链（LastNObservations、CacheControl 等）。", R("swe/agent/history_processors.py:AbstractHistoryProcessor")),
    ("Action Sampler / 动作采样器", "一次采多个候选动作并选优：AskColleagues（自采样）与 BinaryTrajectoryComparison（两两比较）。", R("swe/agent/action_sampler.py:AbstractActionSampler")),
    ("FunctionCallingParser / 函数调用解析器", "解析模型 tool_call 的默认解析器：要求恰好一个调用，校验必填与未知参数后拼命令行。", R("swe/tools/parsing.py:FunctionCallingParser")),
    ("Edit Format / 编辑格式", "Aider 与模型约定的输出协议，每种格式对应一个 Coder 子类与自己的解析/应用逻辑。", R("aider/coders/base_coder.py:Coder")),
    ("SEARCH/REPLACE 块", "Aider diff 格式的编辑单元：<<<<<<< SEARCH / ======= / >>>>>>> REPLACE 夹住原文与替换文本。", R("aider/coders/editblock_coder.py:find_original_update_blocks")),
    ("Coder / 编码器", "Aider 所有编辑格式的基类：REPL、消息分块、应用编辑、自动提交、lint 与测试。", R("aider/coders/base_coder.py:Coder.create")),
    ("Repo Map / 仓库地图", "基于 tree-sitter 抽取符号并用 PageRank 排序生成的代码大纲，受 token 预算约束。", R("aider/repomap.py:RepoMap")),
    ("Reflected Message / 反思消息", "Aider 把格式错/lint 错/测试错写成的反馈文本，由 run_one 当新消息重试（上限 max_reflections）。", R("aider/coders/base_coder.py:Coder.run_one")),
    ("auto_commit / 自动提交", "每次编辑后只对 edited 文件做 git 提交（带 aider 署名），dry_run 时不提交。", R("aider/coders/base_coder.py:Coder.auto_commit")),
    ("dirty_commit / 脏改动提交", "编辑前先把目标文件里用户自己的未提交改动单独提交，保证 /undo 只回滚 aider 的修改。", R("aider/coders/base_coder.py:Coder.dirty_commit")),
    ("Prompt Caching / 提示缓存", "把稳定的提示前缀标记为可缓存以降低重复计费与延迟；前缀一改缓存即失效。", R("sdk/llm/llm.py:LLM._apply_prompt_caching")),
    ("Native Tool Calling / 原生工具调用", "通过 OpenAI function calling 等原生接口传工具 schema 与结构化 tool_calls，而非在提示词里约定格式。", R("sdk/tool/tool.py:ToolDefinition.to_openai_tool")),
]

# ---------------------------------------------------------------- 参数筛选标准
CRITERIA = [
    dict(k="影响大（I：1–3）",
         d="改动会改变语义或资源边界：步数上限、预算、风险阈值、上下文压缩阈值、超时、并发度。I=3 的参数一旦理解错，行为会完全不同。",
         scale="评分来自人工阅读源码后的判断，非自动扫描"),
    dict(k="常调（F：1–3）",
         d="上线、评测或本地调试时经常需要改的旋钮：默认值往往按通用场景设，特定场景必须调（如流式开关、repo map 预算、自动提交）。",
         scale="F 越高，越值得记住它的名字"),
    dict(k="易误解（T：是/否）",
         d="名字或直觉会误导的参数：例如 max_iterations 是单轮预算不是总会话上限、exit_code=-1 不是失败、timeout 软硬两套、map_tokens 为 0 表示关闭。",
         scale="T=是的条目在参数手册里可以单独筛选"),
    dict(k="怎么用这本手册",
         d="全部 81 个参数都来自 AST 扫描并可检索，其中带人工讲解的会标出来源模块；自动扫描的条目只给默认值与定义位置。点击行可展开说明与所在模块。",
         scale="默认值永远是源码里的字面值"),
]

# ---------------------------------------------------------------- 三框架对照
COMPARE = [
    dict(dim="形态与进程模型",
         oh="四包 SDK + 可选 Agent Server 进程（FastAPI）+ 可选 DockerWorkspace 容器；LocalConversation 同进程跑，RemoteConversation 走 HTTP/WS。",
         swe="单 Python 进程跑 Agent 循环；命令经 SWE-ReX 在远端容器执行（默认 DockerDeploymentConfig 镜像 python:3.11）。",
         aider="单进程终端 REPL，直接读写本地 git 仓库；没有服务端、没有容器。"),
    dict(dim="状态与事实来源",
         oh="不可变事件日志（一事件一文件）+ base_state.json 状态快照；LLM 看到的是 View 投影。",
         swe="内存里的 messages 与 trajectory，每步 save_trajectory 写 instance_id.traj。",
         aider="文件系统本身 + git 提交；消息在进程内 done_messages/cur_messages，聊天历史文件仅供人读。"),
    dict(dim="会话循环",
         oh="LocalConversation._run：暂停 / 停止 hook / 卡死检测 / 预算 / 最大迭代五道闸门，确认与 ERROR 会 break。",
         swe="DefaultAgent.run 的 while not done 循环，每轮 step()；错误处理集中在 forward_with_handling。",
         aider="Coder.run 的 REPL 循环；每轮 run_one 内置 reflected_message 反思循环（max_reflections=3）。"),
    dict(dim="单步",
         oh="Agent._step / _astep：挂起动作检查 → prepare_llm_messages → llm.generate/agenerate → classify_response 分流。",
         swe="step → forward_with_handling → forward（model.query 或 action_sampler）→ parse_actions → handle_action。",
         aider="run_one → send_message → format_chat_chunks → check_tokens → warm_cache → send（流式）。"),
    dict(dim="护栏与确认",
         oh="SecurityAnalyzer 打风险 + ConfirmationPolicy 决定是否确认；默认 NeverConfirm 不问人；ConfirmRisky 阈值 HIGH、UNKNOWN 也确认。",
         swe="命令黑名单（blocklist 前缀 / standalone 精确 / 正则例外）+ 多行输入保护 + max_requeries=3 次纠错重问；没有人工确认。",
         aider="confirm_ask 逐个询问（--yes-always 全同意）；只有 chat 里的文件可编辑；dry_run 不落盘不提交。"),
    dict(dim="工具形态",
         oh="ToolDefinition + ToolExecutor：file_editor / terminal / apply_patch / grep / glob / task / browser 等 22 个工具目录。",
         swe="config.yaml 声明的命令行工具 bundle（15 个），每个工具是签名 + docstring + shell 脚本。",
         aider="编辑格式解析器：14 个 edit_format 的 Coder 子类（whole / diff / udiff / patch / diff-fenced / architect …）。"),
    dict(dim="执行环境",
         oh="LocalWorkspace（本机）、DockerWorkspace / Apptainer / remote_api（容器或远端 Agent Server）。",
         swe="SWE-ReX 部署：DockerDeploymentConfig（默认 python:3.11）、本地或远端运行时。",
         aider="本机文件系统，进程直接调用 IO 与 git；无隔离。"),
    dict(dim="终态与失败表达",
         oh="ConversationExecutionStatus 枚举（IDLE/RUNNING/PAUSED/WAITING_FOR_CONFIRMATION/FINISHED/ERROR/STUCK/DELETING），失败写 ConversationErrorEvent。",
         swe="StepOutput.exit_status 字符串（exit_format、exit_cost、exit_context、exit_command_timeout、exit_api、exit_environment_error…）。",
         aider="reflected_message + lint_outcome / test_outcome；异常以 tool_error 文本反馈给模型。"),
    dict(dim="上下文管理",
         oh="LLMSummarizingCondenser：max_size=240 事件、keep_first=2、可选 max_tokens；生成 Condensation 事件。",
         swe="history_processors 链：LastNObservations(n, polling)、CacheControlHistoryProcessor、ClosedWindowHistoryProcessor、RemoveRegex。",
         aider="repo map（PageRank + token 预算）+ check_tokens + ChatSummary 递归摘要（max_chat_history_tokens=1024）。"),
    dict(dim="迭代与预算上限",
         oh="max_iteration_per_run=500（单轮步数）+ max_budget_per_run=None（整轮所有 LLM 成本）。",
         swe="total_execution_timeout=1800s + max_requeries=3 + 每实例/总成本上限 + max_consecutive_execution_timeouts=3。",
         aider="max_reflections=3；没有总步数上限，靠用户中断与 token 预算。"),
    dict(dim="超时与重试",
         oh="LLM num_retries=5、退避 8s 起 ×8、封顶 64s、timeout=300s、stream_idle_timeout=300s；终端软超时 30s 可加显式 timeout。",
         swe="单命令 execution_timeout=30s，总时长 1800s；模型 RetryConfig(retries=20, min_wait=10, max_wait=120)。",
         aider="send 内退避重试，总时限 RETRY_TIMEOUT=60s；流式默认开启。"),
    dict(dim="持久化",
         oh="events/（一事件一文件）+ base_state.json + observations/ + 可选 trajectory journal。",
         swe="output_dir/<instance_id>/<instance_id>.traj + config.yaml + 顶层 preds.json。",
         aider="git 提交（自动提交只含 edited 文件）+ .aider.chat.history.md + .aider.tags.cache.v* + ~/.aider/caches。"),
    dict(dim="对外接口",
         oh="FastAPI REST（/api 前缀的 conversation/event/file/bash/git 等 router）+ WebSocket 事件流 + RemoteConversation 客户端。",
         swe="多子命令 CLI：run / run-batch / run-replay / shell / inspect / quick-stats / merge-preds 等。",
         aider="aider 命令行 + 斜杠命令（/add /drop /model /undo /diff /tokens /lint /test /map /run …）+ --watch-files 的 AI! 注释触发。"),
    dict(dim="流式与缓存",
         oh="LLM.stream 默认 False；caching_prompt 默认 True；异步步等待时释放状态锁。",
         swe="不做流式渲染；靠 history 裁剪的 polling 与 CacheControlHistoryProcessor 保住 prompt 缓存；可选 action_sampler 多采样。",
         aider="stream 默认 True（mdstream 增量渲染）；--cache-prompts 默认 False（warm_cache 预热）。"),
    dict(dim="典型使用场景",
         oh="需要可嵌入、可远程、多前端（REST/WS）的 Agent 平台；需要安全分析与人工确认的严肃场景。",
         swe="SWE-bench 类批量评测：同构容器、可回放、可合并预测、可断点续跑。",
         aider="本地结对编程：你在终端里看它改、改完就提交、不满意 /undo。"),
]

# ---------------------------------------------------------------- 自检清单
CHECKLIST = [
    dict(k="OpenHands 本课对象是 OpenHands/software-agent-sdk 的四个包，而不是主仓库的 Agent Canvas 前端",
         s="src", d="四个包分别是 openhands-sdk、openhands-tools、openhands-workspace、openhands-agent-server；顶层 pyproject 的 uv workspace members 列出了它们。",
         loc=T("ohroot/pyproject.toml", "members = ")),
    dict(k="四个包之间有严格的分层依赖方向，sdk 不依赖上层", s="src",
         d="scripts/check_import_rules.py 文件头注释逐条列出允许的导入方向。",
         loc=T("ohroot/scripts/check_import_rules.py", "Check import dependency rules across openhands packages")),
    dict(k="Conversation.__new__ 按 workspace 类型返回 LocalConversation 或 RemoteConversation", s="src",
         d="工厂方法在 conversation.py，工作区类型决定实现类。", loc=R("sdk/conversation/conversation.py:Conversation.__new__")),
    dict(k="LocalConversation._run 每轮检查暂停、停止 hook、卡死、预算与最大迭代", s="src",
         d="五道闸门顺序检查，ERROR 与 WAITING_FOR_CONFIRMATION 会直接 break。", loc=R("sdk/conversation/impl/local_conversation.py:LocalConversation._run")),
    dict(k="事件日志是一事件一文件，文件名带 5 位序号；append 时校验 id 不重复且 parent 存在", s="src",
         d="persistence_const 定义 BASE_STATE/EVENTS_DIR/EVENT_FILE_PATTERN，EventLog.append 做文件锁与校验。", loc=R("sdk/conversation/event_store.py:EventLog.append")),
    dict(k="base_state.json 只存状态快照，事件本体在 events/ 目录", s="src",
         d="_save_base_state 写 base_state.json；EventLog 写 events/ 下的独立文件。", loc=R("sdk/conversation/state.py:ConversationState._save_base_state")),
    dict(k="_ActionBatch 执行前会截断 Finish 之后的调用，并拒绝同批对同一条消息的重复编辑", s="src",
         d="_truncate_at_finish 与 _one_edit_per_message 在 prepare 中执行。", loc=R("sdk/agent/agent.py:_ActionBatch.prepare")),
    dict(k="默认 NeverConfirm 下不询问；ConfirmRisky 默认阈值 HIGH 且 UNKNOWN 也要确认", s="src",
         d="ConfirmRisky 字段 threshold=SecurityRisk.HIGH、confirm_unknown=True；比较用 risk.is_riskier。", loc=R("sdk/security/confirmation_policy.py:ConfirmRisky")),
    dict(k="未配置 security_analyzer 时所有动作风险视为 UNKNOWN", s="src",
         d="LLMSecurityAnalyzer 读模型预测；没有分析器时 _analyze_for_confirmation 走 UNKNOWN 分支。", loc=R("sdk/agent/agent.py:Agent._analyze_for_confirmation")),
    dict(k="并发工具默认是 1（顺序执行），大于 1 时共享状态可能竞争", s="src",
         d="AgentBase.tool_concurrency_limit 默认 1，字段说明明确警告。", loc=R("sdk/agent/base.py:AgentBase")),
    dict(k="终端命令靠 PS1 标记判断结束，30 秒无新输出触发软超时", s="src",
         d="terminal_session 的 _get_command_output / _handle_nochange_timeout_command；常量 NO_CHANGE_TIMEOUT_SECONDS=30。", loc=R("tools/terminal/terminal/terminal_session.py:TerminalSession.execute")),
    dict(k="TerminalObservation.exit_code = -1 表示软超时且命令仍在运行", s="src",
         d="字段 description 原话：-1 indicates the process hit the soft timeout and is not yet finished.", loc=R("tools/terminal/definition.py:TerminalObservation")),
    dict(k="file_editor.str_replace 要求 old_str 唯一出现，写盘走原子写，历史栈支持 undo_edit", s="src",
         d="_occurrence_starts 统计出现次数；_atomic_write 写临时文件；undo_edit 弹历史。", loc=R("tools/file_editor/editor.py:FileEditor.str_replace")),
    dict(k="apply_patch 是改编自 OpenAI GPT-5.1 cookbook 的纯 Python 补丁实现，不调用 git", s="comment",
         d="模块 docstring 写明来源与两处改动（类型供执行器使用、文件 IO 通过可调用对象注入）。",
         loc=T("tools/apply_patch/core.py", "OpenAI GPT-5.1 guide")),
    dict(k="Agent Server 无凭证时默认只绑 127.0.0.1；非 loopback 且无凭证会拒绝启动", s="src",
         d="__main__.py 的注释与 sys.exit 文案写明「Refusing to start on ... without a credential」。",
         loc=T("server/__main__.py", "Refusing to start on")),
    dict(k="SWE-agent 命令经 SWEEnv.communicate → deployment.runtime.run_in_session 在容器执行", s="src",
         d="communicate 构造 BashAction 交给运行时，rex_check 把 check 翻译成退出码策略。", loc=R("swe/environment/swe_env.py:SWEEnv.communicate")),
    dict(k="SWE-agent 用黑名单拦截 vim/nano/nohup/tail -f 等命令，多行输入用结束标记包装", s="src",
         d="ToolHandler.should_block_action 查 blocklist / blocklist_standalone；guard_multiline_input 包装多行。", loc=R("swe/tools/tools.py:ToolHandler.should_block_action")),
    dict(k="SWE-agent 每步结束都会 save_trajectory 写 .traj，RunBatch 靠它跳过已完成实例", s="src",
         d="DefaultAgent.save_trajectory 写 output_dir/<instance_id>.traj；RunBatch.should_skip 读它。", loc=R("swe/agent/agents.py:DefaultAgent.save_trajectory")),
    dict(k="SWE-agent 的 action_sampler 默认不启用", s="src",
         d="DefaultAgentConfig.action_sampler 默认 None；配置后才在 forward 中调用 get_action。", loc=R("swe/agent/agents.py:DefaultAgentConfig")),
    dict(k="LastNObservations 的 polling 是为了 prompt 缓存友好", s="comment",
         d="字段注释原话说明 polling 用于减少历史改动频率，文档也提醒该处理器会破坏 prompt 缓存。", loc=R("swe/agent/history_processors.py:LastNObservations")),
    dict(k="Aider 有 14 个带 edit_format 的 Coder 子类（含 architect、ask、context、help 等非编辑类）", s="src",
         d="tools/scan.py 遍历 aider/coders/*.py 类体里的 edit_format 赋值统计得到 14 条，详见「三框架对照与清单」页。", loc=R("aider/coders/base_coder.py:Coder.create")),
    dict(k="Aider diff 格式的 replace_closest_edit_distance 分支不可达（前面有裸 return）", s="src",
         d="editblock_coder.py 的 replace_most_similar_chunk 在 try_dotdotdots 之后直接 return，后两行是死代码。", loc=R("aider/coders/editblock_coder.py:replace_most_similar_chunk")),
    dict(k="Aider /undo 只撤销本会话里 aider 做的提交，并检查脏文件与 merge 情况", s="src",
         d="raw_cmd_undo 检查 HEAD 是否在 aider_commit_hashes 中、文件是否 dirty、是否为多父提交。", loc=R("aider/commands.py:Commands.raw_cmd_undo")),
    dict(k="Aider 的 auto_commit 只提交本次 edited 文件；用户已有脏改动由 dirty_commit 单独提交", s="src",
         d="auto_commit 传 fnames=edited；prepare_to_edit 里 check_for_dirty_commit + dirty_commit()。", loc=R("aider/coders/base_coder.py:Coder.prepare_to_edit")),
    dict(k="Aider 的 write_text 只对 PermissionError 重试，最多 5 次、延迟从 0.1s 翻倍", s="src",
         d="write_text 源码里 except PermissionError 分支退避重试，其他 OSError 直接 raise。", loc=R("aider/io.py:InputOutput.write_text")),
    dict(k="OpenHands 本地模式的终端直接操作宿主机，不提供隔离", s="infer",
         d="由 create_terminal_session 直接在本机起 tmux/子进程推断；隔离只在选择 DockerWorkspace 等远程工作区时存在。",
         loc=R("tools/terminal/terminal/factory.py:create_terminal_session")),
    dict(k="Aider 的整体安全边界是用户确认加 git 回滚，而非隔离", s="infer",
         d="源码里没有沙箱层；confirm_ask、dry_run、自动提交与 /undo 构成主要保护。", loc=R("aider/io.py:InputOutput.confirm_ask")),
    dict(k="SWE-agent 的批量吞吐主要来自多进程与容器隔离，而非单实例加速", s="infer",
         d="RunBatch.main_multi_worker 把实例分给多个工作进程；单实例仍受 30s 命令超时与 1800s 总时长约束。", loc=R("swe/run/run_batch.py:RunBatch.main_multi_worker")),
    dict(k="Agent Server 的 JWT 鉴权与密钥哈希校验细节未逐行核对", s="unknown",
         d="config.py 中出现 AuthPublicKey、session_key_hash 等引用，但本次没有逐行阅读 jwt_auth.py 与 auth.py 的校验流程。", loc=None),
    dict(k="openhands-workspace 的 Apptainer / remote_api / agent_sandbox / cloud 后端未展开", s="unknown",
         d="本课只精读了 LocalWorkspace 与 DockerWorkspace 的行为，其余工作区后端仅在目录层面确认存在。", loc=None),
    dict(k="SWE-agent 的 reviewer / retry loop（reviewer.py）未展开", s="unknown",
         d="reviewer.py 里 Chooser / ScoreRetryLoop 等类存在，但不在本课主流程范围内，未核对细节。", loc=None),
    dict(k="Aider 的 browser / voice / analytics 功能未核对", s="unknown",
         d="这些模块存在于 aider 目录，但与主流程无关，本课未深入。", loc=None),
    dict(k="OpenHands 的 LLM 路由与降级（router、fallback_strategy）未展开", s="unknown",
         d="sdk/llm 下有 router 与 fallback_strategy，本课只覆盖 LLM.generate/agenerate 主路径。", loc=None),
]
