#!/usr/bin/env python3
"""内容片段 B：m2 主流程（篇幅加倍）· m3 持久化/配置存储层 · m4 对外协议栈。"""
from refs import R, T, P, S
from common import P_, UL, note, f, pit, mp, cp, step, module

m2 = module(
    "m2", "FLOW · 一轮对话的完整旅程",
    "主流程：一句用户消息进来，三家各自怎么走到「文件被改了 / 命令跑完了」",
    "这一节把三个框架的主循环摊开逐层看：OpenHands 是「会话循环 → Agent 单步 → 动作批次」三层；"
    "SWE-agent 是「step → forward_with_handling → forward → handle_action」四层；"
    "Aider 是「run_one → send_message → send → apply_updates → auto_commit / lint」一条流水线。"
    "上一节的全景图回答「谁在哪里」，这一节回答「先做什么、后做什么、哪一步会停下来等谁」。",
    "一顿饭从点单到上菜：OpenHands 像有前厅和后厨的餐厅——前厅（Conversation）只管接单、排号、叫停，"
    "后厨（Agent）决定这一单做什么菜，传菜口（ActionBatch）把同一单里的几道菜一起做完再按顺序端出去；"
    "SWE-agent 像只有一位厨师的小馆——厨师自己看单、自己炒、炒糊了（格式错）就重炒，但锅和灶（容器）在隔壁；"
    "Aider 像自助厨房——你写单、它切配（编辑格式）、做完一道就拍照存证（git 提交），发现切坏了就重新切（反思重试）。",
    "主流程指一次用户输入触发的完整推进链条：<b>会话循环</b>（谁在反复调用单步、何时停）→ <b>单步</b>"
    "（组装上下文、调用 LLM、解析响应）→ <b>动作批次</b>（校验、护栏、执行工具、写回事件）→ <b>收尾</b>"
    "（提交、lint、保存轨迹）。三条链条共享同一组概念：输入（用户消息）→ 上下文（消息历史投影）→ 采样（LLM）→ "
    "解析（工具调用或文本）→ 执行（工具 / 命令 / 编辑）→ 回填（observation 或消息）→ 终止条件。",
    purpose=[
        P_("OpenHands 的一轮由三层拼成，层层只做一件事：<code>LocalConversation</code> 负责「循环与状态机」"
           "（什么时候停、什么时候等确认、什么时候压缩上下文）；<code>Agent</code> 负责「单步决策」"
           "（把事件翻译成消息、调 LLM、把响应分流成工具调用或文本）；<code>_ActionBatch</code> 负责「一批动作的纪律」"
           "（截断、去重、并发、按序发事件）。SWE-agent 没有独立的会话循环层：<code>DefaultAgent.run()</code> "
           "就是一个 while 循环，每轮调用 <code>step()</code>，错误处理全压在 <code>forward_with_handling()</code> 里。"
           "Aider 的循环更薄：<code>Coder.run()</code> 反复 <code>get_input()</code> → <code>run_one()</code>，"
           "每一轮里可能因为 <code>reflected_message</code> 再循环最多 3 次。"),
        note("src", "OpenHands 的循环头在 <code>LocalConversation._run()</code>：while True 每轮先看暂停标记、"
                    "FINISHED 时跑停止 hook（可否决并把反馈写回用户消息）、调用 <code>_check_stuck_or_nudge()</code> 做卡死检测，"
                    "再检查预算与最大迭代，然后才 <code>_run_one_step()</code>；ERROR 与 WAITING_FOR_CONFIRMATION 都直接 break 出循环。",
             R("sdk/conversation/impl/local_conversation.py:LocalConversation._run")),
        note("src", "<code>_run_one_step()</code> 先调用 <code>condense_if_needed()</code>：如果返回的是 Condensation，"
                    "本轮就只写一条压缩事件并 return，不调用 Agent；否则才 <code>agent.step()</code>。"
                    "也就是说「压缩」是插在两步之间的独立一拍，而不是塞在 LLM 请求里偷偷做。",
             R("sdk/conversation/impl/local_conversation.py:LocalConversation._run_one_step")),
        note("src", "Agent 的单步在 <code>Agent._step()</code>：先看 <code>ConversationState.get_unmatched_actions()</code> "
                    "有没有挂起动作（例如刚被批准确认的批次），有就直接执行并 return；否则把 <code>agent_view</code> "
                    "经 <code>prepare_llm_messages()</code> 转成消息，调用 <code>llm.generate()</code>（异步路径是 <code>_astep</code> "
                    "里的 <code>llm.agenerate()</code>），再用 <code>classify_response()</code> 分流。",
             R("sdk/agent/agent.py:Agent._step")),
        note("src", "一次响应里的多个工具调用被收进 <code>_ActionBatch</code>：<code>prepare()</code> 先截断 Finish 之后的调用、"
                    "把被拦截的动作分区、交给 <code>ParallelToolExecutor</code> 执行、再检查同一批里对同一条消息的重复编辑；"
                    "<code>emit()</code> 按动作顺序发事件，<code>finalize()</code> 处理 ends_turn 与 iterative refinement，"
                    "并由 <code>mark_finished</code> 决定是否把会话置为 FINISHED。",
             R("sdk/agent/agent.py:_ActionBatch.prepare")),
        note("src", "动作批次执行前还有一道确认闸门：<code>_handle_tool_calls()</code> 里先判断 "
                    "<code>_requires_user_confirmation()</code>，再看 <code>_analyze_for_confirmation()</code> 产出的风险，"
                    "由 <code>_set_confirmation_status()</code> 在需要时把状态迁到 WAITING_FOR_CONFIRMATION 并让循环 break；"
                    "用户 <code>respond_to_confirmation()</code> 之后，下一次 <code>_run()</code> 的 step 开头会先执行挂起的动作。",
             R("sdk/agent/response_dispatch.py:ResponseDispatchMixin._handle_tool_calls")),
        note("src", "SWE-agent 的单步在 <code>DefaultAgent.step()</code>：调用 <code>forward_with_handling()</code> 拿到 StepOutput，"
                    "写回历史、收集提交信息与被改文件、记录模型统计，最后 <code>add_step_to_trajectory()</code> 追加轨迹。"
                    "真正的「调模型 → 解析动作 → 执行 → 处理输出」都在 <code>forward()</code> 与 <code>handle_action()</code> 里。",
             R("swe/agent/agents.py:DefaultAgent.step")),
        note("src", "SWE-agent 的 <code>forward_with_handling()</code> 是一个 <code>while n_format_fails &lt; self.max_requeries</code> "
                    "循环：格式错、黑名单命中、bash 语法错都会转成一条纠错消息重问；而成本超限、上下文超限、连续超时、"
                    "环境异常走 <code>handle_error_with_autosubmission()</code> 直接给出 exit_status 结束——「能重问的」与「必须停的」在这里分岔。",
             R("swe/agent/agents.py:DefaultAgent.forward_with_handling")),
        note("src", "Aider 的一轮在 <code>Coder.run_one()</code>：先 <code>init_before_message()</code> 清空本轮状态并记录当前 HEAD，"
                    "再预处理输入（命令 / 文件提及 / URL），然后 <code>while message</code> 循环调用 <code>send_message()</code>；"
                    "若本轮产生了 <code>reflected_message</code>（格式错、lint 错、测试错），就把反馈当新消息重来，"
                    "超过 <code>max_reflections</code>（默认 3）就警告并停止。",
             R("aider/coders/base_coder.py:Coder.run_one")),
        note("src", "Aider 的落盘在 <code>apply_updates()</code>：<code>get_edits()</code> 解析模型文本 → "
                    "<code>apply_edits_dry_run()</code> 试运行 → <code>prepare_to_edit()</code> 过滤掉不允许编辑的文件并对已有脏改动先做 "
                    "<code>dirty_commit()</code> → <code>apply_edits()</code> 真正写盘；解析出错会设置 <code>reflected_message</code> 而不是抛异常。",
             R("aider/coders/base_coder.py:Coder.apply_updates")),
    ],
    files=[
        f(R("sdk/conversation/impl/local_conversation.py:LocalConversation.send_message"),
          "OpenHands 入口：把用户消息写成 MessageEvent（持锁时先进 inbox，FINISHED/STUCK 时把状态拉回 IDLE）"),
        f(R("sdk/conversation/impl/local_conversation.py:LocalConversation._run"),
          "会话主循环：暂停 / 停止 hook / 卡死 / 预算 / 最大迭代五道闸门，决定何时 break"),
        f(R("sdk/conversation/impl/local_conversation.py:LocalConversation._run_one_step"),
          "单步封装：先 condense_if_needed，触发压缩则只写 Condensation 事件并跳过本轮"),
        f(R("sdk/agent/agent.py:Agent._step"),
          "Agent 单步（同步）：挂起动作检查、prepare_llm_messages、llm.generate、classify_response"),
        f(R("sdk/agent/response_dispatch.py:ResponseDispatchMixin._handle_tool_calls"),
          "工具调用分支：把 tool_call 变成 ActionEvent、判断是否需要确认、交给 _ActionBatch"),
        f(R("sdk/agent/agent.py:_ActionBatch.prepare"),
          "动作批次：截断 Finish 之后调用、分区 blocked 动作、并发执行、同批重复编辑检测"),
        f(R("sdk/agent/agent.py:_ActionBatch.finalize"),
          "批次收尾：按序发事件、判定 ends_turn、处理 iterative refinement 与 finished 标记"),
        f(R("swe/agent/agents.py:DefaultAgent.step"),
          "SWE-agent 单步：forward_with_handling → 写历史 → 收提交与被改文件 → 记轨迹"),
        f(R("swe/agent/agents.py:DefaultAgent.handle_action"),
          "SWE-agent 执行：黑名单、多行保护、env.communicate、超时计数、提交命令与重试令牌"),
        f(R("aider/coders/base_coder.py:Coder.run_one"),
          "Aider 单轮：预处理输入 + reflected_message 反思循环（max_reflections 默认 3）"),
        f(R("aider/coders/base_coder.py:Coder.send_message"),
          "Aider 发送：拼接消息、check_tokens、warm_cache、send、回复后处理（文件提及/应用编辑/自动提交/lint）"),
        f(R("aider/coders/base_coder.py:Coder.apply_updates"),
          "Aider 落盘：get_edits → dry_run → prepare_to_edit → apply_edits，异常转 reflected_message"),
    ],
    params=[
        cp("oh.confirm.threshold", "ConfirmRisky 策略的确认阈值（默认 HIGH）",
           "比较用 <code>risk.is_riskier(threshold)</code>：HIGH 与阈值相等也要确认，所以默认阈值下 HIGH 会被询问、MEDIUM 不会。",
           3, 3, True),
        cp("oh.confirm.confirm_unknown", "风险等级为 UNKNOWN 时是否也要人工确认（默认 True）",
           "没配 <code>security_analyzer</code> 时所有动作都是 UNKNOWN；所以「只设 ConfirmRisky 不配分析器」实际等于「每个动作都问」。",
           3, 2, True),
        cp("oh.agent.include_security_risk_prediction", "调用 LLM 时是否让它顺带预测每个动作的风险与解释（默认 True）",
           "这是 <code>LLMSecurityAnalyzer</code> 的数据来源：预测结果写进 ActionEvent.security_risk，供确认策略判断；关掉后默认全是 UNKNOWN。",
           2, 2, True),
        cp("oh.agent.include_action_summary", "调用 LLM 时是否要求为每个工具调用生成一句话摘要（默认 True）",
           "摘要写进 ActionEvent.summary，只是给人看的可读性信息，不参与执行或安全判断；关掉能省一点输出 token。",
           1, 1, False),
        cp("oh.llm.num_retries", "LLM 请求失败后的最大重试次数（默认 5）",
           "重试等待由 retry_min_wait / retry_multiplier / retry_max_wait 控制（指数退避，8s 起、64s 封顶）。",
           2, 2, False),
        cp("oh.llm.retry_multiplier", "重试等待的指数退避倍数（默认 8.0）",
           "配合 min_wait=8：第一次约 8s，第二次 64s 封顶；调小能更快失败，调大适合配额紧张的账号。",
           1, 1, False),
        cp("oh.llm.retry_min_wait", "重试等待的下限秒数（默认 8）",
           "决定第一次重试要等多久；评测脚本里常被调小以便快速失败或快速恢复。",
           1, 2, False),
        cp("oh.llm.retry_max_wait", "重试等待的上限秒数（默认 64）",
           "退避时间不会超过这个值；它决定了最坏情况下一次失败请求会拖多久。",
           1, 2, False),
        cp("oh.llm.timeout", "单次 LLM 请求的硬超时秒数（默认取常量 DEFAULT_LLM_TIMEOUT_SECONDS）",
           "与 stream_idle_timeout 不同：前者是整次请求的上限，后者是流式时两块数据之间的最大静默。",
           2, 2, True),
        cp("oh.llm.timeout_default", "DEFAULT_LLM_TIMEOUT_SECONDS 常量的值（300 秒）",
           "这是 timeout 字段的默认值来源；它定义在 llm.py 模块级，改它会影响所有未显式设置 timeout 的 LLM 实例。",
           2, 2, False),
        cp("swe.agent.max_requeries", "单步内允许重问（纠错重试）的次数上限（默认 3）",
           "只管「格式错 / 黑名单 / 语法错」这类可重问错误；成本、上下文、连续超时等直接走自动提交退出，不占这个配额。",
           3, 3, False),
        cp("aider.coder.max_reflections", "每轮对话允许的反思重试次数（默认 3）",
           "触发条件是 apply_updates 产生 reflected_message（格式不符）或 lint/测试失败后用户选择修复；次数用尽就打印警告并结束本轮。",
           3, 3, False),
    ],
    flow=[
        step(1, "任务进入", "LocalConversation.send_message / Coder.run_one / RunSingle.run",
             "三家入口：先落一条用户输入，再进入各自的循环",
             "输入：用户文本（OpenHands 为 str/Message；Aider 为一行输入；SWE-agent 为 problem_statement）；输出：一条消息事件 / 一条待处理消息 / 一个实例任务",
             "OpenHands 的 send_message 只写事件（必要时先入 inbox），真正的推进在 run()/arun()；Aider 的 run_one 会立刻进入反思循环；SWE-agent 在 RunSingle.run 里先起环境再 agent.run。",
             R("sdk/conversation/impl/local_conversation.py:LocalConversation.send_message")),
        step(2, "循环控制", "LocalConversation._run",
             "OpenHands 循环头：暂停 / 停止 hook / 卡死检测 / 预算 / 最大迭代",
             "输入：当前 ConversationState；输出：继续 _run_one_step，或 break 出循环（PAUSED / ERROR / WAITING_FOR_CONFIRMATION / FINISHED）",
             "FINISHED 时还会跑 stop hook：hook 可以否决并把反馈写成用户消息，把状态拉回 RUNNING；预算超限写 ConversationErrorEvent(code=MaxBudgetReached)，迭代超限写 MaxIterationsReached。",
             R("sdk/conversation/impl/local_conversation.py:LocalConversation._run")),
        step(3, "上下文装配", "LocalConversation._run_one_step",
             "压缩优先：condense_if_needed 返回 Condensation 就只发事件、不调 Agent",
             "输入：当前事件日志；输出：要么一条 Condensation 事件并结束本轮，要么进入 Agent 的一步",
             "压缩是独立的一拍：写成事件后，LLM 视图（View）会跳过被遗忘的事件，但磁盘上的事件日志一条不少。",
             R("sdk/conversation/impl/local_conversation.py:LocalConversation._run_one_step")),
        step(4, "LLM 采样", "Agent._step / Agent._astep",
             "组装消息并调用 LLM：prepare_llm_messages → generate / agenerate",
             "输入：agent_view 事件 → LLM 消息 + tools_map；输出：LLMResponse（message 里可能带 tool_calls）",
             "同步步用 generate，异步步用 agenerate 并在等待时释放状态锁；消息转义、图片降级、密钥脱敏都在这一步前后完成。",
             R("sdk/agent/agent.py:Agent._step")),
        step(5, "响应分类", "classify_response → ResponseDispatchMixin",
             "按响应类型分流：TOOL_CALLS / CONTENT / REASONING_ONLY / EMPTY",
             "输入：LLMResponse.message；输出：走 _handle_tool_calls，或走文本回复 / 纠偏提示",
             "工具调用解析失败（FunctionCallValidationError）会写一条用户纠错消息让模型重来；内容策略拦截则发纠偏提示，而不是直接终止会话。",
             R("sdk/agent/response_dispatch.py:classify_response")),
        step(6, "护栏与确认", "Agent._handle_tool_calls → _analyze_for_confirmation",
             "确认闸门：需要确认就把状态迁到 WAITING_FOR_CONFIRMATION 并退出循环",
             "输入：ActionEvent 批次 + confirmation_policy + security_analyzer；输出：直接执行，或发 SecurityAnalysisEvent 后等待用户答复",
             "单个 Finish/Think 或只读且 ends_turn 的工具调用免确认；默认 NeverConfirm 下不判断；ConfirmRisky 按阈值与 confirm_unknown 判断。",
             R("sdk/agent/agent.py:Agent._analyze_for_confirmation")),
        step(7, "工具执行", "_ActionBatch.prepare → emit → finalize",
             "整批执行：截断、分区、并发调用、按序发事件、判定结束",
             "输入：ActionEvent 列表；输出：每个动作对应的 ObservationEvent / AgentErrorEvent，以及是否 ends_turn / finished",
             "同一响应只让第一个 ends_turn 工具生效；同批对同一条消息的第二次编辑会被拒绝；事件按动作原始顺序发出。",
             R("sdk/agent/agent.py:_ActionBatch.prepare")),
        step(8, "SWE-agent 主线", "DefaultAgent.step → forward_with_handling → forward",
             "SWE-agent 的 step：取历史 → 采样 → 解析 → 执行 → 写回",
             "输入：self.messages（历史）；输出：StepOutput 与写回的 history / trajectory",
             "forward_with_handling 负责纠错重试（最多 max_requeries 次），forward 只负责一次干净的采样 + 解析 + 执行。",
             R("swe/agent/agents.py:DefaultAgent.forward_with_handling")),
        step(9, "SWE-agent 执行", "DefaultAgent.handle_action → ToolHandler → SWEEnv.communicate",
             "护栏 + 执行：黑名单、多行保护、提交检测、送进容器",
             "输入：解析出的 action 字符串；输出：observation 字符串，或抛出重试/退出令牌",
             "should_block_action 命中抛 _BlockedActionError；guard_multiline_input 把多行命令包成 heredoc；communicate 通过 SWE-ReX 的 run_in_session 执行。",
             R("swe/agent/agents.py:DefaultAgent.handle_action")),
        step(10, "Aider 主线", "Coder.run_one → send_message → format_chat_chunks → send",
             "Aider 的一轮：拼上下文、调模型、流式渲染、处理重试",
             "输入：user_message；输出：assistant 文本 + 可能的 reflected_message",
             "上下文按 system / examples / done / repo / readonly / chat / cur / reminder 分块组装；重试延迟从 0.125s 指数增长，超过 RETRY_TIMEOUT=60s 就放弃。",
             R("aider/coders/base_coder.py:Coder.send_message")),
        step(11, "Aider 落盘", "Coder.apply_updates → auto_commit → lint_edited",
             "解析并应用编辑：dry_run → prepare_to_edit → apply_edits，然后提交与 lint",
             "输入：模型输出文本；输出：edited 文件集合、git 提交、lint 结果（失败则 reflected_message）",
             "prepare_to_edit 里会先 <code>allowed_to_edit</code> 过滤，并对这些文件里用户已有的脏改动调用 <code>dirty_commit()</code>；auto_commit 只提交本次 edited 文件。",
             R("aider/coders/base_coder.py:Coder.apply_updates")),
    ],
    why=[
        {"t": "为什么 OpenHands 要把「写消息」和「跑循环」拆成 send_message 与 run 两个方法？",
         "x": "send_message 只负责把 MessageEvent 追加到事件日志（若正有一步持锁则先放进 inbox，由 <code>_drain_inbox()</code> 在本步结束后写入），"
              "run 才真正驱动循环。这样调用方可以在两次 run 之间做别的事：改确认策略、切换 LLM、查看统计，远程模式（RemoteConversation）"
              "也才能把一条消息单独发成 HTTP 请求（payload 里直接写 <code>run: False</code>）。",
         "loc": R("sdk/conversation/impl/local_conversation.py:LocalConversation.send_message")},
        {"t": "为什么 _ActionBatch 要截断 Finish 之后的调用、并禁止同一批重复编辑同一条消息？",
         "x": "模型一次可能吐出多个 tool_call，它们是「基于同一份旧上下文」同时生成的。如果已经调用了结束工具（ends_turn），"
              "其后的调用没有意义，<code>_truncate_at_finish()</code> 会丢弃；如果同一批里对同一条消息做了两次编辑，"
              "第二次编辑基于的是旧文本，<code>_one_edit_per_message()</code> 会拒绝它并给出「第一处编辑后的文本」，避免覆盖。",
         "loc": R("sdk/agent/agent.py:_ActionBatch._one_edit_per_message")},
        {"t": "为什么 SWE-agent 把所有「可重问的错误」集中到 forward_with_handling，而不是在 forward 里处理？",
         "x": "forward 只做一次干净的「采样 → 解析 → 执行」，异常向上抛；forward_with_handling 用 while 循环区分两类异常："
              "FormatError、_BlockedActionError、BashIncorrectSyntaxError 等转成纠错模板重新问模型（消耗 max_requeries 配额），"
              "而成本超限、上下文超限、连续超时、环境异常走 handle_error_with_autosubmission 直接结束。",
         "loc": R("swe/agent/agents.py:DefaultAgent.forward_with_handling")},
        {"t": "为什么 Aider 用 reflected_message 重试，而不是解析失败就直接报错退出？",
         "x": "Aider 把「编辑格式」当作模型要遵守的协议，模型偶尔写歪是常态。apply_updates 捕获 ValueError、git 错误与其它异常后，"
              "把错误文本写进 <code>reflected_message</code>，run_one 把它当作下一条用户消息重来；上限是 <code>max_reflections</code>（默认 3），"
              "避免在一个不会写这个格式的模型上无限循环。",
         "loc": R("aider/coders/base_coder.py:Coder.run_one")},
        {"t": "为什么 Aider 在真正写盘前要先 prepare_to_edit（过滤 + dirty_commit）？",
         "x": "prepare_to_edit 做两件事：一是对每个目标文件调用 <code>allowed_to_edit()</code>，不在 chat 里的文件会被警告并拒绝编辑；"
              "二是对允许编辑的文件调用 <code>check_for_dirty_commit()</code>，把你之前未提交的改动先交给 <code>dirty_commit()</code> "
              "单独提交，这样 /undo 时可以干净地只回滚 aider 这一次的修改。",
         "loc": R("aider/coders/base_coder.py:Coder.prepare_to_edit")},
        {"t": "为什么 SWE-agent 每一步结束都立刻 save_trajectory？",
         "x": "SWE-agent 面向批量评测：一条实例可能因为超时、成本、容器异常在任何一步中断。每步 <code>save_trajectory()</code> "
              "把当前 <code>trajectory</code> 与 <code>history</code> 整体写盘，保证了「崩溃也能事后回放」，"
              "RunBatch 还能靠 <code>should_skip()</code> 看已有 .traj 跳过已完成实例。",
         "loc": R("swe/agent/agents.py:DefaultAgent.save_trajectory")},
    ],
    pitfalls=[
        pit("OpenHands 的 send_message() 会立刻触发一次 LLM 调用。",
            "它只负责写 MessageEvent（或放进 inbox），推进循环的是 run()/arun()；远程模式下 send_message 的 HTTP payload 明确写着 "
            "<code>run: False</code>，要不要跑由单独的 run 决定。",
            R("sdk/conversation/impl/local_conversation.py:LocalConversation.send_message")),
        pit("_ActionBatch 只是把一批工具调用丢进线程池并发跑完。",
            "prepare 里还有截断（Finish 之后的调用丢弃）、blocked 动作分区、同批同消息重复编辑检查；emit 负责按动作原始顺序发事件，"
            "finalize 负责判定 ends_turn、iterative refinement 与 finished。并发只是其中一步。",
            R("sdk/agent/agent.py:_ActionBatch.prepare")),
        pit("SWE-agent 的 model.query() 返回的字符串就是命令，直接执行。",
            "返回的文本要先经 <code>self.tools.parse_actions()</code> 解析成 (thought, action)，默认解析器 FunctionCallingParser 要求恰好 1 个 tool call；"
            "解析结果还要先过 should_block_action 与 guard_multiline_input 才会送进环境。",
            R("swe/agent/agents.py:DefaultAgent.forward")),
        pit("Aider 的 apply_updates 一旦失败就会抛异常并把整个进程弄崩。",
            "ValueError（格式不符）与 ANY_GIT_ERROR 都被捕获，转成 tool_error 与 reflected_message，由 run_one 带着反馈重试，"
            "最多 max_reflections=3 次；dry_run 模式下只打印不落盘。",
            R("aider/coders/base_coder.py:Coder.apply_updates")),
        pit("Aider 的 auto_commit 会把工作区里所有未提交的改动一起提交。",
            "auto_commit 只提交本次被编辑的文件（fnames=edited）；你之前已有的脏改动由 prepare_to_edit 阶段的 dirty_commit() 单独提交，"
            "两者用不同的提交信息，方便 /undo 只撤销 aider 的那一下。",
            R("aider/coders/base_coder.py:Coder.dirty_commit")),
        pit("SWE-agent 里命令超时了，下一轮重试就行，不需要特殊处理。",
            "handle_action 会累计 <code>_n_consecutive_timeouts</code>，达到 <code>max_consecutive_execution_timeouts</code>（默认 3）就抛出，"
            "由 forward_with_handling 归类为 exit_command_timeout 结束；单次超时则 interrupt_session 后把超时提示当 observation 返回。",
            R("swe/agent/agents.py:DefaultAgent.handle_action")),
    ],
)

m3 = module(
    "m3", "STORE · 状态落在哪块磁盘上",
    "持久化与配置存储层：事件日志、base_state、轨迹文件与 git 快照",
    "三个项目对「状态存在哪」给了三种答案：OpenHands 把不可变的<b>事件日志</b>按「一条事件一个文件」追加写盘，"
    "另用<b>base_state.json</b> 保存可变的会话状态快照；SWE-agent 把每个实例的轨迹写成 <b>.traj</b> JSON 与配置副本，"
    "按输出目录逐实例落盘；Aider 不建数据库，直接拿 <b>git 提交</b>当持久化，另有两份 markdown 历史与若干缓存文件。",
    "银行流水与对账单：OpenHands 像银行——每一笔交易（事件）只追加、不改写，账户余额（base_state）是随时可以由流水重建的快照；"
    "SWE-agent 像行车记录仪——每一段行程（实例）单独一个视频文件（traj），中途断电也能看已录部分；"
    "Aider 像用 git 当时间机器的记事本——每次改完就拍一张快照，想反悔就 /undo 回到上一张，聊天记录只是旁边的手写笔记。",
    "持久化层回答三个问题：<b>存什么</b>（事件 / 状态快照 / 轨迹 / 对话历史 / 缓存）、<b>存在哪</b>（目录与文件名约定）、"
    "<b>以谁为准</b>（source of truth）。OpenHands 的 source of truth 是事件日志 + 状态快照的组合：事件只追加，"
    "状态快照（<code>base_state.json</code>）记录 leaf_event_id 等指针；SWE-agent 的 source of truth 是内存里的 history 与 trajectory，"
    "每步落盘一份副本；Aider 的 source of truth 是磁盘文件本身与 git 仓库，对话消息只在进程内。",
    purpose=[
        P_("OpenHands 的磁盘布局由 <code>persistence_const.py</code> 三个常量钉死：状态文件叫 <code>base_state.json</code>，"
           "事件目录叫 <code>events/</code>，单个事件文件名是 <code>event-{idx:05d}-{event_id}.json</code>（5 位序号 + 事件 id）。"
           "给 <code>ConversationState</code> 传入 <code>persistence_dir</code> 就会启用 <code>EventLog</code> 磁盘持久化，"
           "不传则退回 <code>InMemoryFileStore</code>。"),
        note("src", "<code>EventLog.append()</code> 的写路径：先拿文件锁、与磁盘同步（长度标记不匹配就 <code>_sync_from_disk()</code>）、"
                    "检查事件 id 不重复且 parent 存在（否则抛 ValueError），再删除旧的长度标记、写事件文件、回写新标记。"
                    "拿到的是「要么完整可见、要么完全看不到」的追加语义。",
             R("sdk/conversation/event_store.py:EventLog.append")),
        note("src", "<code>EventLog._scan_and_build_index()</code> 在初始化时扫描 events 目录、按文件名解析出序号与 id 建立索引；"
                    "<code>_marker_matches_length()</code> 用长度标记文件判断本地索引是否过期，过期就 <code>_sync_from_disk()</code> 增量补齐。"
                    "读事件时按需 <code>_read_event()</code>，读不出来就给一个 <code>_unreadable_stand_in()</code> 占位而不是崩。",
             R("sdk/conversation/event_store.py:EventLog._scan_and_build_index")),
        note("src", "可变状态单独落在 <code>ConversationState._save_base_state()</code>：把 agent、workspace、执行状态等序列化写 "
                    "<code>base_state.json</code>；而事件本身只写 events 目录。两者分工明确：事件是不可变历史，状态是「现在在哪」的指针。",
             R("sdk/conversation/state.py:ConversationState._save_base_state")),
        note("src", "Agent Server 侧每个会话一个目录：<code>ConversationService._base_state_path()</code> 拼出 "
                    "<code>&lt;conversations_dir&gt;/&lt;conversation_id.hex&gt;/base_state.json</code>；"
                    "配置里 <code>conversations_path</code> 默认是 <code>workspace/conversations</code>，"
                    "<code>workspace_path</code> 默认是 <code>workspace/project</code>。",
             R("server/conversation_service.py:ConversationService._base_state_path")),
        note("src", "秘密不落明文：<code>SecretRegistry</code> 维护 <code>secret_sources</code>，服务端用 <code>_cipher_for(conversation_id)</code> "
                    "解析出该会话的 <code>Cipher</code> 做加解密；<code>secrets_encrypted</code> 开关在 <code>ConversationConfig</code> 里（默认 False，"
                    "服务端管理时会打开）。",
             R("sdk/conversation/secret_registry.py:SecretRegistry")),
        note("src", "更大的可选持久化是轨迹采集：<code>TrajectoryCapture.for_conversation()</code> 挂到会话上，"
                    "把 LLM 尝试、流式片段、工具调用与成本写成 journal（<code>JournalWriter</code> 后台线程批量提交）；"
                    "它是「调试与审计专用」的旁路，不是会话恢复所必需。",
             R("sdk/trajectory/capture.py:TrajectoryCapture.for_conversation")),
        note("src", "SWE-agent 在 <code>DefaultAgent.save_trajectory()</code> 里把 <code>get_trajectory_data()</code> 返回的 "
                    "<code>{trajectory, history, info, replay_config, environment}</code> 写到 "
                    "<code>&lt;output_dir&gt;/&lt;instance_id&gt;.traj</code>；<code>RunSingle.run()</code> 还会在实例目录写一份 "
                    "<code>config.yaml</code> 以便回放，并在结束时 <code>save_predictions()</code>。",
             R("swe/agent/agents.py:DefaultAgent.save_trajectory")),
        note("src", "Aider 的持久化就是 git：<code>GitRepo.commit()</code> 只提交传入的 fnames 并生成提交信息，"
                    "<code>aider_edits=True</code> 时默认带 <code>Co-authored-by: aider</code> trailer；"
                    "<code>Coder.auto_commit()</code> 把结果格式化成给模型看的一段话写回对话。",
             R("aider/repo.py:GitRepo.commit")),
    ],
    files=[
        f(T("sdk/conversation/persistence_const.py", "BASE_STATE = "), "持久化常量：base_state.json / events 目录名 / 事件文件名正则与模板"),
        f(R("sdk/conversation/event_store.py:EventLog"), "事件日志：追加写、索引扫描、按序号/ID 读取、path_to_root 回溯"),
        f(R("sdk/conversation/event_store.py:EventLog.append"), "事件写盘入口：文件锁、同步、parent 校验、写文件、更新长度标记"),
        f(R("sdk/conversation/event_store.py:EventLog._sync_from_disk"), "磁盘同步：本地索引与 events 目录不一致时的增量修复"),
        f(R("sdk/conversation/state.py:ConversationState._save_base_state"), "状态快照落盘：把可变状态写成 base_state.json"),
        f(R("sdk/conversation/state.py:ConversationState.env_observation_persistence_dir"), "大块环境观察的落盘目录（<persistence_dir>/observations）"),
        f(R("server/conversation_service.py:ConversationService._base_state_path"), "服务端会话目录约定：conversations_dir/<id.hex>/base_state.json"),
        f(R("sdk/conversation/secret_registry.py:SecretRegistry"), "密钥登记表：按会话加密、脱敏输出、注入环境变量"),
        f(R("sdk/trajectory/capture.py:TrajectoryCapture.for_conversation"), "轨迹采集入口：把 LLM 尝试、流片段、工具调用与成本写进 journal"),
        f(R("sdk/trajectory/journal.py:JournalWriter"), "journal 写线程：后台批量提交、失败降级、关闭时 flush"),
        f(R("swe/agent/agents.py:DefaultAgent.save_trajectory"), "SWE-agent 轨迹落盘：把 trajectory/history/info 写成 .traj"),
        f(R("swe/run/run_single.py:RunSingle.run"), "单实例入口：建实例目录、写 config.yaml、保存 predictions、关环境"),
        f(R("swe/run/run_batch.py:RunBatch.should_skip"), "批量去重：已有非空 .traj 的实例默认跳过"),
        f(R("aider/repo.py:GitRepo.commit"), "Aider 提交：只提交指定文件、生成提交信息、加 aider trailer"),
        f(R("aider/coders/base_coder.py:Coder.auto_commit"), "Aider 自动提交开关与 dry_run 保护"),
        f(R("aider/io.py:InputOutput.append_chat_history"), "聊天历史 .aider.chat.history.md 的追加写入"),
        f(R("aider/repomap.py:RepoMap.load_tags_cache"), "repo map 的 tags 缓存读取（.aider.tags.cache.v*）"),
        f(R("aider/models.py:ModelInfoManager._update_cache"), "模型价格/上下文表缓存（~/.aider/caches，TTL 24 小时）"),
    ],
    params=[
        cp("oh.state.max_iterations", "ConversationState 里的最大迭代数（默认 500）",
           "它被复制给本地会话的 <code>max_iteration_per_run</code>；服务端从持久化的 base_state 恢复会话时也会读回这个值。",
           2, 3, False),
        cp("oh.config.max_iterations", "StartConversationRequest / ConversationConfig 中的 max_iterations（默认 500）",
           "这是创建会话时的配置来源；它会被写进 base_state，所以「改配置」和「改已存在会话的状态」是两件不同的事。",
           2, 3, False),
        cp("oh.state.max_budget_per_run", "单次 run 的预算上限（默认 None，不限）",
           "预算值按 run 累计，超限时发 ConversationErrorEvent(code=MaxBudgetReached) 并把状态置 ERROR；它不持久化到别的会话。",
           2, 2, False),
        cp("aider.args.auto_commits", "aider 是否自动提交每次编辑（默认 True）",
           "关掉它，Aider 就只改文件不提交，持久化只剩文件系统本身（也就没有 /undo 可回滚的 aider 提交）。",
           2, 3, False),
        cp("aider.args.dirty_commits", "编辑前是否先提交目标文件里已有的脏改动（默认 True）",
           "配合 prepare_to_edit：先把你自己的未提交改动单独提交一次，aider 的提交才只包含它的修改。",
           2, 2, True),
        cp("aider.history.max_tokens", "ChatSummary 压缩历史时的目标 token 上限（默认 1024）",
           "超过这个大小的旧对话会被递归摘要压缩；它是「聊天历史太长怎么办」的默认旋钮，不是 LLM 的上下文窗口。",
           2, 2, False),
    ],
    flow=[
        step(1, "写事件", "ConversationState.append_event → EventLog.append",
             "一条事件落盘：拿锁 → 同步 → 校验 → 写 event-xxxxx-id.json → 更新长度标记",
             "输入：一个 frozen 的 Event；输出：events/ 目录下多一个 JSON 文件，内存索引加一项",
             "重复 ID 或 parent 不存在直接抛 ValueError；长度标记是判断「索引是否落后于磁盘」的廉价依据。",
             R("sdk/conversation/event_store.py:EventLog.append")),
        step(2, "读事件", "EventLog._scan_and_build_index / _sync_from_disk",
             "重启恢复：扫描 events 目录建立索引，长度标记不匹配就增量同步",
             "输入：磁盘上的 events/ 目录；输出：可随机访问的索引（序号 ↔ id ↔ 文件路径）",
             "事件文件不可变、文件名带序号，所以扫描只需解析文件名即可排序；读到坏文件时用占位事件兜底。",
             R("sdk/conversation/event_store.py:EventLog._sync_from_disk")),
        step(3, "存状态", "ConversationState._save_base_state",
             "状态快照落盘：base_state.json 记录 agent、workspace、执行状态与 leaf_event_id",
             "输入：ConversationState；输出：base_state.json（下次启动据此恢复会话，再回放事件）",
             "事件日志回答「发生过什么」，base_state 回答「现在在哪条分支、什么策略、什么状态」。",
             R("sdk/conversation/state.py:ConversationState._save_base_state")),
        step(4, "服务端目录", "ConversationService._base_state_path",
             "Agent Server 为每个会话分配目录：<conversations_dir>/<id.hex>/",
             "输入：conversation_id；输出：base_state.json 路径与 events 目录（EventService 用同一个 conversation_dir）",
             "默认 conversations_path 是 workspace/conversations，workspace_path 是 workspace/project；二者都可配置。",
             R("server/conversation_service.py:ConversationService._base_state_path")),
        step(5, "大观察落盘", "ConversationState.env_observation_persistence_dir",
             "环境观察单独存：<persistence_dir>/observations/",
             "输入：persistence_dir；输出：observations 目录路径（事件里只留引用，避免事件文件膨胀）",
             "终端输出等大块内容与事件日志分开存，事件保持小而快，审计时再去 observations 取全文。",
             R("sdk/conversation/state.py:ConversationState.env_observation_persistence_dir")),
        step(6, "SWE-agent 轨迹", "DefaultAgent.save_trajectory",
             "每步落盘：把 trajectory / history / info / replay_config / environment 写成 <instance_id>.traj",
             "输入：当前 trajectory 与 self.info；输出：output_dir 下的 JSON 文件",
             "写盘发生在 step() 末尾，所以异常中断时也能看到最后一步；RunBatch 的 should_skip() 正是靠这个文件判断实例是否已完成。",
             R("swe/agent/agents.py:DefaultAgent.save_trajectory")),
        step(7, "SWE-agent 实例目录", "RunSingle.run",
             "实例级落盘：写 config.yaml、跑 Agent、保存 predictions、关闭环境",
             "输入：RunSingleConfig；输出：<output_dir>/<instance_id>/ 下的 traj、config.yaml、.pred/.patch 等",
             "批量模式下 RunBatch 会把每个实例的预测合并成顶层 preds.json；实例目录是单实例与批量共用的最小单元。",
             R("swe/run/run_single.py:RunSingle.run")),
        step(8, "Aider 提交", "Coder.auto_commit → GitRepo.commit",
             "把本次编辑做成一次 git 提交（带 aider 署名），并生成给模型看的回执",
             "输入：edited 文件集合 + 对话上下文；输出：commit hash 与 message，写回 cur_messages",
             "auto_commits / dry_run / 无 repo 三个条件任一不满足就不提交；提交信息由单独一次 LLM 调用生成。",
             R("aider/coders/base_coder.py:Coder.auto_commit")),
        step(9, "Aider 历史文件", "InputOutput.append_chat_history",
             "聊天历史追加写入 .aider.chat.history.md（给人看）",
             "输入：user / assistant 文本；输出：markdown 追加到 git 根目录的 .aider.chat.history.md",
             "它只是可读记录，不是模型上下文；输入提示历史写在 .aider.input.history，两者都在 git 根目录（可用参数改）。",
             R("aider/io.py:InputOutput.append_chat_history")),
    ],
    why=[
        {"t": "为什么 OpenHands 的事件日志是「一事件一文件 + 长度标记」，而不是一个大 JSONL？",
         "x": "一事件一文件让追加写变成 O(1) 的创建文件操作，不需要重写整个日志，也不怕写到一半崩掉污染已有内容；"
              "文件名带 5 位序号让扫描时无需打开文件就能排序。长度标记（<code>_marker_path</code>）只是一个比对用的计数文件，"
              "本地索引与磁盘数量不一致时触发 <code>_sync_from_disk()</code> 增量补齐，省掉每次启动全量读盘。",
         "loc": R("sdk/conversation/event_store.py:EventLog.append")},
        {"t": "为什么 OpenHands 要区分「不可变事件」与「可变 base_state」？",
         "x": "事件一旦写入就不再修改（frozen），所以可以安全地做分支、回放与审计；而确认策略、当前 leaf 指针、统计等状态是会变的，"
              "把它们放在 <code>base_state.json</code> 里单独原子覆盖，恢复时先读状态快照再按日志重建视图，"
              "既避免每次状态变化都重写历史，也避免历史被就地修改导致无法追溯。",
         "loc": R("sdk/conversation/state.py:ConversationState._save_base_state")},
        {"t": "为什么 SWE-agent 要在内存之外每步写一份 .traj？",
         "x": "SWE-agent 的场景是批量跑成百上千个实例，每一步都可能因容器或网络中断；内存里的 trajectory 一丢就全没了。"
              "每步 <code>save_trajectory()</code> 把 trajectory 与 history 整体写盘，换来三个能力：崩溃后可回放、"
              "RunBatch 可断点续跑（<code>should_skip()</code>）、评测结果可与轨迹逐条核对。",
         "loc": R("swe/agent/agents.py:DefaultAgent.save_trajectory")},
        {"t": "为什么 Aider 敢把 git 仓库当「数据库」？",
         "x": "Aider 的目标用户本来就在用 git 管理代码。把修改做成一次次提交，等于免费获得：可回滚（<code>/undo</code> 只撤销本会话里 aider 做的提交）、"
              "可对比（<code>/diff</code>）、可审计（提交信息带模型署名）；代价是必须小心脏工作区——所以 <code>dirty_commits</code> "
              "默认开启，先把你原有的改动单独提交，再提交 aider 的修改。",
         "loc": R("aider/repo.py:GitRepo.commit")},
        {"t": "为什么密钥要按会话加密，而不是直接存在 base_state.json 里？",
         "x": "服务端会持久化会话状态，如果把 secret 明文写进 base_state.json，任何能读工作目录的人都能拿到密钥。"
              "<code>SecretRegistry</code> 负责登记与脱敏，服务端用 <code>Cipher</code> 加密存储、按需解密并注入工具环境变量，"
              "并在输出里做脱敏替换。",
         "loc": R("server/conversation_service.py:ConversationService._cipher_for")},
    ],
    pitfalls=[
        pit("OpenHands 的事件日志存在内存里，进程重启就没了。",
            "给 <code>ConversationState</code> 传了 <code>persistence_dir</code> 就会用磁盘 <code>EventLog</code>，events/ 目录就是日志本体；"
            "不传时才退回内存实现（InMemoryFileStore）。服务端创建的会话总是带持久化目录。",
            R("sdk/conversation/state.py:ConversationState")),
        pit("base_state.json 里存着全部事件，所以它很大。",
            "它只存状态快照（agent、workspace、执行状态、leaf_event_id 等），事件本体在 events/ 目录；"
            "两者一起才构成完整会话，单独拷贝 base_state 无法恢复历史。",
            R("sdk/conversation/state.py:ConversationState._save_base_state")),
        pit("SWE-agent 的 .traj 文件就是模型看到的对话原文。",
            "<code>get_trajectory_data()</code> 返回的是 <code>{trajectory, history, info, replay_config, environment}</code>："
            "trajectory 是逐步的 action/observation/response/thought，history 是带 message_type 的 prompt 侧消息，info 里才有 exit_status 与 submission。",
            R("swe/agent/agents.py:DefaultAgent.get_trajectory_data")),
        pit("Aider 的 /undo 是随便撤销上一次 git 操作（哪怕是你自己提交的）。",
            "<code>raw_cmd_undo()</code> 会检查当前 HEAD 是否在本会话的 <code>aider_commit_hashes</code> 里，不是 aider 做的提交直接拒绝；"
            "还会检查文件是否有未提交改动、是否是 merge commit、是否在父提交中存在。",
            R("aider/commands.py:Commands.raw_cmd_undo")),
        pit("Aider 的 .aider.chat.history.md 就是模型上下文，重启后自动接着聊。",
            "它只是给人看的追加日志；模型上下文由进程内的 done_messages / cur_messages 维护，"
            "只有显式 <code>--restore-chat-history</code> 才会读回历史并做摘要压缩。",
            R("aider/io.py:InputOutput.append_chat_history")),
        pit("OpenHands 的 observations/ 目录就是 events/ 的副本。",
            "<code>env_observation_persistence_dir</code> 是独立目录（<code>&lt;persistence_dir&gt;/observations</code>），"
            "只存大块环境观察；事件日志里保存的是对它的引用与摘要。",
            R("sdk/conversation/state.py:ConversationState.env_observation_persistence_dir")),
    ],
)

m4 = module(
    "m4", "WIRE · 对外协议栈",
    "对外协议栈：会话服务 API、模型调用契约与三条「执行边界」",
    "每个 Coding Agent 都要在三类边界上说清楚话：<b>对调用方</b>（REST/WebSocket 会话 API）、"
    "<b>对模型</b>（消息格式、工具 schema、流式与重试）、<b>对执行环境</b>（命令怎么送、编辑怎么表达）。"
    "OpenHands 的三条边界分别是 Agent Server 的 HTTP/WS、litellm 的 Chat/Responses API + 三种工具 schema、以及 ToolDefinition/Executor；"
    "SWE-agent 的边界是 OpenAI function calling 风格的命令声明 + SWE-ReX 的 BashAction；"
    "Aider 没有服务端，它的核心协议是「编辑格式」（SEARCH/REPLACE 块、unified diff、整文件、补丁）。",
    "三家快递公司的面单体系：OpenHands 像有标准 API 的大公司——前台（HTTP/WS）、内部工单（工具 schema）、外部承运商（工作区）各有各的单据格式，"
    "还能把同一件货同时翻译成三种面单（OpenAI / MCP / Responses）；"
    "SWE-agent 像只发一种面单的公司——面单就是「命令名 + 签名 + docstring」，贴在箱子上运到集装箱（容器）；"
    "Aider 根本没有快递网络，它和你约定的是一种「改稿符号」——用 <<<<<<< SEARCH / ======= / >>>>>>> REPLACE 告诉它把哪段话换成哪段话。",
    "协议栈是分层的：<b>传输层</b>（HTTP / WebSocket / stdio 管道 / litellm 调用）→ <b>消息层</b>（事件、Message、LLM 消息）→ "
    "<b>语义层</b>（tool_call、Action/Observation、SEARCH/REPLACE 块）。每层都有自己的 schema 与校验点："
    "OpenHands 在 HTTP 边界用 Pydantic 模型校验请求、在工具边界用 <code>ToolDefinition</code> 推导 Action 类型再反序列化、"
    "在模型边界用 <code>to_openai_tool() / to_mcp_tool() / to_responses_tool()</code> 三种 schema 描述同一个工具。",
    purpose=[
        P_("先看<b>会话服务边界</b>（OpenHands 独有）：<code>create_app()</code> 建 FastAPI 应用并调用 <code>_add_api_routes()</code> "
           "把 conversation / event / file / bash / git / skills / hooks 等 router 统一挂到 <code>/api</code> 前缀下；"
           "同时还有 WebSocket 端点（<code>events_socket</code>）负责把新事件推给订阅者。客户端侧的 <code>RemoteConversation</code> "
           "就是这套 API 的 SDK 封装。"),
        note("src", "HTTP 侧的关键端点：<code>start_conversation()</code> 创建会话，<code>run_conversation()</code> 触发/等待运行，"
                    "<code>pause_conversation()</code> 与 <code>interrupt_conversation()</code> 对应暂停与中断，"
                    "<code>set_conversation_confirmation_policy()</code> / <code>set_conversation_security_analyzer()</code> "
                    "在运行时改确认策略；发消息与答复确认分别在 event_router 的 <code>send_message()</code> / <code>respond_to_confirmation()</code>。",
             R("server/conversation_router.py:start_conversation")),
        note("src", "WebSocket 侧：<code>events_socket</code> 为每个连接建一个 <code>_WebSocketSubscriber</code>，"
                    "先补发历史事件（<code>send_replayed</code>），再转实时推送（<code>go_live</code>）；"
                    "bash_events_socket 是另一个订阅流，专门推终端输出。",
             R("server/sockets.py:events_socket")),
        note("src", "客户端默认走 HTTP：<code>RemoteConversation.send_message()</code> 把消息 POST 到 "
                    "<code>/conversations/{id}/events</code>，payload 里明确写 <code>run: False</code>；"
                    "<code>run()</code> 再通过 <code>_start_run()</code> 触发服务端运行，并按 <code>poll_interval</code> 轮询状态、"
                    "通过 WebSocket 收事件。",
             R("sdk/conversation/impl/remote_conversation.py:RemoteConversation.send_message")),
        P_("再看<b>模型调用边界</b>（三家都有，只是形状不同）：OpenHands 的 <code>LLM.generate() / agenerate()</code> 统一走 litellm，"
           "把 <code>LLMConvertibleEvent</code> 经 <code>to_llm_message()</code> 转成消息、用 <code>events_to_messages()</code> 批量合并；"
           "工具以 OpenAI function schema 形式随请求发出（<code>native_tool_calling</code> 默认 True），响应里的 tool_calls 再被解析回 ActionEvent。"
           "同时 <code>ToolDefinition</code> 还能导出 MCP 与 Responses API 两种 schema，一个工具定义适配三家模型提供商。"),
        note("src", "<code>LLMConvertibleEvent.events_to_messages()</code> 是事件 → 消息的翻译器：ActionEvent 变成带 tool_calls 的 assistant 消息，"
                    "ObservationEvent 变成 role=tool 的观察消息，MessageEvent 变成普通 user/assistant 消息；"
                    "相邻的 user 消息会被 <code>_can_merge_user_messages()</code> 合并，避免部分提供商拒收连续 user 角色。",
             R("sdk/event/base.py:LLMConvertibleEvent.events_to_messages")),
        note("src", "工具 schema 的三种出口：<code>ToolDefinition.to_openai_tool()</code>（chat completions 的 function）、"
                    "<code>to_mcp_tool()</code>（MCP 的 inputSchema/outputSchema）、<code>to_responses_tool()</code>（Responses API 的扁平工具定义）；"
                    "它们都由同一个 pydantic Action 模型推导，参数校验因此在模型侧与服务侧完全一致。",
             R("sdk/tool/tool.py:ToolDefinition.to_openai_tool")),
        P_("<b>SWE-agent 的模型边界</b>是「命令行工具即协议」：每个工具在 <code>config.yaml</code> 里声明 name、signature、docstring 与参数，"
           "<code>ToolHandler.install()</code> 会把对应的 shell 脚本上传进容器并把 <code>generate_command_docs()</code> 渲染的命令文档写进系统提示；"
           "<code>ToolConfig.tools</code> 则把这些 Command 转成 OpenAI function calling 的工具定义给模型用。"),
        note("src", "<code>ToolConfig.tools</code> 属性在 <code>use_function_calling()</code> 为真时，把每个 <code>Command</code> 经 "
                    "<code>get_function_calling_tool()</code> 转成工具定义；模型返回 tool_call 后由 "
                    "<code>FunctionCallingParser._parse_tool_call()</code> 校验参数（command / invalid_json / missing_arg / unexpected_arg），"
                    "再用 <code>Command.invoke_format</code> 拼出真正要执行的命令行。",
             R("swe/tools/tools.py:ToolConfig.tools")),
        note("src", "SWE-agent 的执行边界是 SWE-ReX：<code>SWEEnv.communicate()</code> 把命令包成 <code>BashAction(command=..., timeout=...)</code> "
                    "交给 <code>deployment.runtime.run_in_session()</code>；环境侧的 <code>start()</code>/<code>reset()</code> 也走同一个运行时。",
             R("swe/environment/swe_env.py:SWEEnv.communicate")),
        P_("<b>Aider 的模型边界</b>由「编辑格式」承担：每种 <code>edit_format</code> 对应一个 <code>Coder</code> 子类，"
           "子类用 <code>gpt_prompts</code> 里的示例文本告诉模型该怎么写；<code>WholeFileCoder</code> 期待整文件代码块，"
           "<code>EditBlockCoder</code> 期待 SEARCH/REPLACE 块，<code>UnifiedDiffCoder</code> 期待 unified diff，<code>PatchCoder</code> 期待 *** Begin Patch 风格。"
           "流式输出经 <code>MarkdownStream</code> 增量渲染，推理模型的 &lt;think&gt; 段由 <code>remove_reasoning_content()</code> 剥离。"),
        note("src", "<code>find_original_update_blocks()</code> 是 SEARCH/REPLACE 协议的词法分析器：用三个正则 "
                    "（HEAD 匹配 <code>&lt;&lt;&lt;&lt;&lt;&lt;&lt; SEARCH</code>、DIVIDER 匹配 <code>=======</code>、UPDATED 匹配 "
                    "<code>&gt;&gt;&gt;&gt;&gt;&gt;&gt; REPLACE</code>）切出 (filename, before, after) 三元组；"
                    "顺便把 <code>```bash</code> 代码块识别成要执行的 shell 命令。",
             R("aider/coders/editblock_coder.py:find_original_update_blocks")),
    ],
    files=[
        f(R("server/api.py:create_app"), "Agent Server 应用工厂：建 FastAPI、装上下文、挂路由、装异常处理"),
        f(R("server/api.py:_add_api_routes"), "路由装配点：把 conversation / event / file / bash / git 等 router 挂到 /api"),
        f(R("server/conversation_router.py:start_conversation"), "创建会话端点（返回会话信息与事件流地址）"),
        f(R("server/conversation_router.py:run_conversation"), "触发运行的端点（可阻塞等待，直到会话进入终态）"),
        f(R("server/event_router.py:send_message"), "发用户消息端点：写 MessageEvent，可选 run=true 直接开跑"),
        f(R("server/event_router.py:respond_to_confirmation"), "答复确认端点：批准或拒绝挂起的动作"),
        f(R("server/sockets.py:events_socket"), "WebSocket 事件流：补发历史 + 实时推送"),
        f(R("sdk/conversation/impl/remote_conversation.py:RemoteConversation.send_message"), "客户端发消息：POST /conversations/{id}/events（run: False）"),
        f(R("sdk/conversation/impl/remote_conversation.py:RemoteConversation._start_run"), "客户端触发运行：POST 运行端点 + 轮询/WS 等终态"),
        f(R("sdk/llm/llm.py:LLM.generate"), "OpenHands 模型调用入口：消息格式化、参数准备、重试、流式合并"),
        f(R("sdk/event/base.py:LLMConvertibleEvent.to_llm_message"), "单个事件 → LLM 消息的翻译方法（各事件子类各自实现）"),
        f(R("sdk/event/base.py:LLMConvertibleEvent.events_to_messages"), "事件列表 → LLM 消息列表：合并相邻 user 消息等规则"),
        f(R("sdk/tool/tool.py:ToolDefinition.to_openai_tool"), "工具 schema 出口之一：OpenAI chat completions 的 function 定义"),
        f(R("sdk/tool/tool.py:ToolDefinition.to_mcp_tool"), "工具 schema 出口之二：MCP 的 inputSchema / outputSchema"),
        f(R("swe/tools/tools.py:ToolConfig.tools"), "SWE-agent 工具声明：由 Command 生成 function calling 工具定义"),
        f(R("swe/tools/commands.py:Command.invoke_format"), "SWE-agent 命令调用格式：signature 或 cmd {arg} 模板"),
        f(R("swe/tools/parsing.py:FunctionCallingParser._parse_tool_call"), "tool_call 参数校验与命令行拼装（错误类型化）"),
        f(R("swe/tools/utils.py:generate_command_docs"), "把 Command 渲染成写进系统提示的命令文档"),
        f(R("swe/environment/swe_env.py:SWEEnv.communicate"), "执行边界：命令 → BashAction → deployment.runtime.run_in_session"),
        f(R("aider/coders/editblock_coder.py:find_original_update_blocks"), "SEARCH/REPLACE 协议解析器：切出 (文件, 原文, 替换) 三元组"),
        f(R("aider/coders/udiff_coder.py:UnifiedDiffCoder.get_edits"), "unified diff 协议的解析入口"),
        f(R("aider/coders/wholefile_coder.py:WholeFileCoder.get_edits"), "整文件协议的解析入口（filename 代码块）"),
        f(R("aider/mdstream.py:MarkdownStream.update"), "流式 markdown 渲染：只重绘变化的后缀"),
        f(R("aider/reasoning_tags.py:remove_reasoning_content"), "剥离推理模型的思考段，只把正文交给后续处理"),
    ],
    params=[
        cp("oh.llm.native_tool_calling", "是否用模型原生的工具调用（function calling）接口（默认 True）",
           "为 True 时工具以 schema 随请求发出、模型返回结构化 tool_calls；为 False 时退化为把工具说明写进提示词、让模型输出文本约定格式。",
           2, 2, True),
        cp("oh.llm.max_message_chars", "单条消息文本进入 LLM 前的截断上限（默认 30000 字符）",
           "终端输出可能很长，超过这个长度的消息会被截断后再送给模型；它是「模型边界」上的护栏，与终端侧的 max_cmd_output_size 是两道不同的闸。",
           3, 2, True),
        cp("swe.tools.submit_command", "SWE-agent 的提交命令名（默认 submit）",
           "模型输出这个命令表示「我做完了」；handle_action 检测到后走 handle_submission 提取 diff 作为 patch，并结束本步。",
           2, 1, False),
        cp("swe.tools.enable_bash_tool", "是否额外提供自由 bash 工具（默认 True）",
           "它和 config.yaml 里按工具声明的命令并存：为 True 时模型可以直接给任意命令文本，此时解析器与护栏承担全部约束。",
           2, 1, True),
        cp("swe.model.temperature", "SWE-agent 调用模型的采样温度（默认 0.0）",
           "评测默认用 0 追求可复现；调高会让多次采样结果分散，在配合 action_sampler 做候选比较时才有意义。",
           2, 2, True),
    ],
    flow=[
        step(1, "会话 API", "客户端 → conversation_router.start_conversation",
             "POST 创建会话：请求体经 Pydantic 校验后由 ConversationService 建目录、写 base_state",
             "输入：StartConversationRequest（agent、workspace、confirmation_policy、max_iterations…）；输出：会话信息（含 id 与事件流地址）",
             "远端客户端拿到的是会话句柄而不是内存对象；后续所有操作都通过 HTTP/WS 打到这个会话目录上。",
             R("server/conversation_router.py:start_conversation")),
        step(2, "会话 API", "event_router.send_message → conversation_router.run_conversation",
             "消息与运行分离：可以先发多条消息再触发一次运行",
             "输入：消息内容 + 可选 run 标记；输出：MessageEvent 落盘；run 端点负责推进循环并在阻塞模式下等终态",
             "RemoteConversation 的 send_message 固定 run=False，run() 通过 _start_run 触发并轮询；WS 订阅者会先补历史再转实时。",
             R("server/sockets.py:events_socket")),
        step(3, "模型边界", "Agent._step → LLM.generate / agenerate",
             "把事件投影成消息、把工具导出成 schema，交给 litellm",
             "输入：LLMConvertibleEvent 列表 → messages；tools_map → function 定义列表；输出：LLMResponse",
             "native_tool_calling 决定工具是走 schema 还是走提示词约定；工具定义由 pydantic 模型推导，三种 schema 共享同一份参数定义。",
             R("sdk/event/base.py:LLMConvertibleEvent.to_llm_message")),
        step(4, "模型边界", "LLM._prepare_completion_params / _build_completion_result",
             "模型参数整理（温度、超时、缓存、请求参数）与响应规整",
             "输入：LLM 配置 + 消息；输出：litellm 调用参数；响应里 tool_calls / content / reasoning 被拆成统一结构",
             "max_message_chars 在这一侧做文本截断；非原生工具调用时，模型输出文本会走文本解析分支。",
             R("sdk/llm/llm.py:LLM._prepare_completion_params")),
        step(5, "工具协议", "ToolDefinition.to_openai_tool / to_mcp_tool / to_responses_tool",
             "一个工具定义，三种对外 schema",
             "输入：ToolDefinition（Action 类型 + 描述 + 注解）；输出：OpenAI function / MCP tool / Responses tool",
             "三种 schema 都由 Action 的 pydantic 定义生成，因此模型侧看到的参数说明与服务侧反序列化校验永远一致。",
             R("sdk/tool/tool.py:ToolDefinition.to_openai_tool")),
        step(6, "SWE-agent 协议", "ToolHandler.install → generate_command_docs → parse_actions",
             "命令文档写进系统提示；模型输出经解析器变成命令行",
             "输入：config.yaml 里每个工具的 signature/docstring；输出：容器里的命令脚本 + 系统提示里的命令文档；解析出 action 字符串",
             "FunctionCallingParser 要求恰好 1 个 tool_call，校验 command 必填与参数枚举，再把参数按 argument_format 拼进 invoke_format。",
             R("swe/tools/tools.py:ToolHandler.parse_actions")),
        step(7, "SWE-agent 执行边界", "SWEEnv.communicate → deployment.runtime.run_in_session",
             "命令跨进程边界：Agent 进程 → SWE-ReX 运行时 → 容器 shell",
             "输入：命令字符串 + timeout；输出：输出字符串；check='raise' 时非零退出码抛错",
             "协议就是 BashAction 这一条：模型永远看不到 SWE-ReX 的存在，只看到像终端一样的字符串输出。",
             R("swe/environment/swe_env.py:SWEEnv.communicate")),
        step(8, "Aider 协议", "find_original_update_blocks → EditBlockCoder.apply_edits",
             "按当前编辑格式解析模型输出",
             "输入：模型文本；输出：(filename, before, after) 列表或报错文本",
             "同一个模型换一种 edit_format 就是换一种输出协议：whole 要整文件代码块、diff 要 SEARCH/REPLACE 块、udiff 要 ---/+++/@@ 块。",
             R("aider/coders/editblock_coder.py:find_original_update_blocks")),
        step(9, "Aider 模型边界", "Coder.send → Model.send_completion",
             "通过 litellm 发请求，流式时逐块渲染",
             "输入：格式化好的 messages + tools/functions；输出：assistant 文本（推理内容被剥离）",
             "重试由 Model.simple_send_with_retries 与 Coder.send 里的退避循环共同承担；流式内容经 MarkdownStream 增量渲染到终端。",
             R("aider/coders/base_coder.py:Coder.send")),
    ],
    why=[
        {"t": "为什么 OpenHands 的会话服务要同时提供 REST 和 WebSocket 两套接口？",
         "x": "REST 适合「命令式」操作：建会话、发消息、触发运行、改策略，每个请求都有明确的结果或错误码；"
              "但运行中的 token 增量与事件流是持续推送的，轮询又慢又贵。于是 WS 订阅者先 <code>send_replayed</code> 补历史再 "
              "<code>go_live</code> 转实时，客户端用 REST 发命令、用 WS 收事件，各取所长。",
         "loc": R("server/sockets.py:_WebSocketSubscriber")},
        {"t": "为什么工具定义要同时导出 OpenAI / MCP / Responses 三种 schema？",
         "x": "OpenHands 的 LLM 层通过 litellm 支持多家提供商，每家对工具声明的形状不同；而 MCP 侧又要把同一批工具暴露给外部客户端。"
              "既然三者的参数约束都来自同一个 pydantic Action 模型，导出函数只做形状转换（<code>to_openai_tool</code> / "
              "<code>to_mcp_tool</code> / <code>to_responses_tool</code>），模型侧与服务侧的校验规则就不会分叉。",
         "loc": R("sdk/tool/tool.py:ToolDefinition")},
        {"t": "为什么 SWE-agent 用「命令行工具的 docstring + signature」当协议，而不是给每个工具写 JSON schema？",
         "x": "SWE-agent 的工具本质上都是「往容器 shell 里敲一条命令」。command 的 signature 直接决定调用格式（<code>invoke_format</code>），"
              "docstring 就是给模型看的参数文档（<code>generate_command_docs</code>）；需要 function calling 时再由 "
              "<code>get_function_calling_tool()</code> 从同一份声明自动推导 schema。一套声明同时服务提示词与原生工具调用。",
         "loc": R("swe/tools/commands.py:Command")},
        {"t": "为什么 Aider 要把「编辑格式」当成协议，并且每种格式配一个 Coder 子类？",
         "x": "不同模型对「怎么改文件」的指令服从度差别很大：有的擅长写整文件，有的擅长 diff 块，有的擅长 unified diff。"
              "把格式独立成 Coder 子类，就等于把「提示词示例 + 解析器 + 应用器」打包成可切换的协议实现；"
              "<code>Coder.create()</code> 按 edit_format 选类，同一模型换个格式会得到完全不同的解析路径。",
         "loc": R("aider/coders/base_coder.py:Coder.create")},
        {"t": "为什么 SWE-agent 的默认解析器是 FunctionCallingParser 而不是正则抽取命令？",
         "x": "正则解析宽松但容易把模型的解释性文字误认成命令；函数调用让模型在结构化字段里给命令与参数，"
              "<code>_parse_tool_call()</code> 能区分「不是 JSON」「缺必填参数」「多出未知参数」并给出可纠错的错误类型，"
              "再由 forward_with_handling 转成纠错模板重问。自定义解析器（ThoughtActionParser、XMLFunctionCallingParser 等）仍可按模型切换。",
         "loc": R("swe/tools/parsing.py:FunctionCallingParser")},
    ],
    pitfalls=[
        pit("OpenHands Agent Server 只是给前端用的，用 SDK 就不需要它。",
            "<code>RemoteConversation</code> 走的就是同一套 HTTP/WS API：send_message 是 POST 事件、run 是 POST 运行端点并轮询、"
            "确认与中断也各有端点。选了 DockerWorkspace 或远程工作区，就必须有 Agent Server 在运行。",
            R("sdk/conversation/impl/remote_conversation.py:RemoteConversation.send_message")),
        pit("OpenHands 的 tool_call 是被直接当 Python 函数调用的。",
            "模型返回的 tool_call 参数先经 pydantic Action 模型反序列化（校验失败会写 AgentErrorEvent），"
            "再由 <code>_execute_action_event()</code> 调工具的 executor；工具声明同时还能导出 MCP 与 Responses 两种 schema。",
            R("sdk/tool/tool.py:ToolDefinition.to_openai_tool")),
        pit("SWE-agent 的工具是独立进程或插件，需要单独安装注册。",
            "工具就是 config.yaml 里的 Command 声明 + tools 目录下的脚本，<code>ToolHandler._install_commands()</code> 把它们上传进容器，"
            "在容器 shell 里调用；对模型来说它只是「一条按规定格式写的命令」。",
            R("swe/tools/tools.py:ToolHandler._install_commands")),
        pit("Aider 解析失败说明模型不会写代码。",
            "多数时候是「格式没对上」：模型没用当前 edit_format 要求的块结构。apply_updates 把解析错误写进 reflected_message 反馈给模型重来，"
            "换成更适合该模型的 edit_format 往往就能解决。",
            R("aider/coders/base_coder.py:Coder.apply_updates")),
        pit("Aider 的 diff 格式就是 git diff / unified diff。",
            "<code>EditBlockCoder</code>（edit_format=diff）要的是 <code>&lt;&lt;&lt;&lt;&lt;&lt;&lt; SEARCH</code> / <code>=======</code> / "
            "<code>&gt;&gt;&gt;&gt;&gt;&gt;&gt; REPLACE</code> 块；真正的 unified diff（---/+++/@@）由 <code>UnifiedDiffCoder</code>（edit_format=udiff）处理；"
            "两者是不同的协议，解析器完全不一样。",
            R("aider/coders/udiff_coder.py:UnifiedDiffCoder.get_edits")),
        pit("SWE-agent 的提交命令 submit 是模型自己猜出来的。",
            "它由 <code>ToolConfig.submit_command</code> 定义（默认 submit），对应的命令行与状态重置由 submit bundle 的 config.yaml 声明，"
            "<code>handle_action()</code> 会检测提交命令并走 <code>handle_submission()</code> 提取补丁。",
            R("swe/tools/tools.py:ToolHandler.check_for_submission_cmd")),
    ],
)
