#!/usr/bin/env python3
"""内容片段 C：m5 底层执行引擎 · m6 高性能路径与加速。"""
from refs import R, T, P, S
from common import P_, UL, note, f, pit, mp, cp, step, module

m5 = module(
    "m5", "EXEC · 底层执行引擎",
    "底层执行引擎：文件怎么改、命令怎么跑、补丁怎么贴",
    "解析出动作之后，真正碰文件系统和进程的是执行引擎。OpenHands 的引擎是「一个工具一个 Executor」："
    "file_editor 用唯一匹配 + 原子写 + 历史栈，terminal 用 tmux 面板池 + PS1 标记判断命令结束，apply_patch 用自研补丁格式；"
    "SWE-agent 的引擎是「命令字符串进、输出字符串出」：ToolHandler 负责拦截与包装，SWEEnv 把命令送进容器；"
    "Aider 的引擎是一把文本手术刀：在文件里找到最像的那段，原地替换。",
    "三种动手方式：OpenHands 像带电动助力与夹具的机床——每种加工有专门工位（Executor），刀头位移有刻度（唯一匹配校验），"
    "写盘可回退（历史栈），换刀前先清场（原子写）；SWE-agent 像伸进集装箱的机械臂——只认「命令」这一种输入，"
    "夹爪（容器）里面的情况靠输出文本汇报；Aider 像老练的校对编辑——你说「把这段改成那段」，他在稿纸上找到最像的一段划掉重写，"
    "找不到就退回来让你重说（reflected_message）。",
    "执行引擎是把 Action（结构化动作）或模型文本（编辑块 / 命令）施加到文件系统与进程的那一层代码，并负责产出可观察的反馈："
    "OpenHands 产出 <code>Observation</code>（<code>TerminalObservation</code> / <code>FileEditorObservation</code> / "
    "<code>ApplyPatchObservation</code>）；SWE-agent 产出命令输出字符串与退出码；Aider 产出新的文件内容与 lint 结果。"
    "它同时承担「护栏」职责：参数校验、路径校验、命令黑名单、输出截断、超时处理。",
    purpose=[
        P_("OpenHands 的执行链路从 <code>ToolDefinition.set_executor()</code> 绑定 <code>ToolExecutor</code> 开始："
           "Agent 的 <code>_execute_action_event()</code> 调用 <code>tool(action, conversation)</code>，实际进入 Executor 的 "
           "<code>__call__()</code>。工具自己决定要不要读写 conversation（例如中断终端、切换 LLM），线程安全由工具自己保证。"),
        note("src", "文件编辑的核心是 <code>FileEditor.str_replace()</code>：先用 <code>_occurrence_starts()</code> 找出 "
                    "<code>old_str</code> 在文件中的全部出现位置（含重叠出现）；0 次则用 <code>old_str.strip()</code> 再试一次，仍没有就抛 "
                    "<code>ToolError</code>（提示 old_str 未逐字出现）；多于 1 次抛 <code>ToolError</code>（要求更大上下文）；"
                    "恰好 1 次才替换，并把旧/新内容交给 <code>_atomic_write()</code> 写盘、<code>_history_manager.add_history()</code> 记历史。",
             R("tools/file_editor/editor.py:FileEditor.str_replace")),
        note("src", "写盘不是直接覆盖：<code>FileEditor._atomic_write()</code> 先写同目录临时文件再原子替换，避免写一半留下坏文件；"
                    "<code>undo_edit()</code> 从每个文件的历史栈里弹出上一版内容。",
             R("tools/file_editor/editor.py:FileEditor._atomic_write")),
        note("src", "终端执行 <code>TerminalSession.execute()</code> 把命令送进 shell 并等 PS1 标记："
                    "<code>_get_command_output()</code> 靠提示符前后包裹的一段边界与 <code>###PS1JSON###</code> 元数据判断命令是否完成；"
                    "<code>_handle_completed_command()</code> 正常收尾，<code>_handle_nochange_timeout_command()</code> 处理「30 秒无输出」的软超时，"
                    "<code>_handle_hard_timeout_command()</code> 处理显式 timeout 的硬超时。",
             R("tools/terminal/terminal/terminal_session.py:TerminalSession.execute")),
        note("src", "终端后端由 <code>create_terminal_session()</code> 选：强制类型先校验可用性，Windows 用 PowerShell，"
                    "Unix 有 tmux 就用 <code>TmuxTerminal</code>，否则退回 <code>SubprocessTerminal</code> 并发 warning。"
                    "上层 <code>TerminalExecutor</code> 在 tmux 可用时建一个 <code>TmuxPanePool</code>（<code>DEFAULT_MAX_PANES=4</code>），"
                    "并发工具调用各自占一个 pane。",
             R("tools/terminal/terminal/factory.py:create_terminal_session")),
        note("src", "<code>TerminalExecutor.__call__()</code> 先做两道短路保护：<code>reset=True</code> 与 <code>is_input=True</code> 互斥（抛 ValueError）；"
                    "若命令看起来像 Python/JSON 字面量（<code>looks_like_python_literal_argument</code>），不执行而是返回一条结构化提示让模型改写法；"
                    "之后按是否有 pane pool 走 <code>_execute_pooled</code> 或 <code>_execute_single_session</code>。",
             R("tools/terminal/impl.py:TerminalExecutor.__call__")),
        note("src", "补丁工具 <code>apply_patch</code> 的核心在 <code>process_patch()</code>：解析 <code>*** Begin Patch</code> 块为 Patch，"
                    "再 <code>assemble_changes()</code> 合并成 Commit 应用；模块头注释写明它改编自 OpenAI GPT-5.1 cookbook 的参考实现，"
                    "只做了「类型供 ApplyPatch 执行器使用、文件 IO 通过可调用对象注入以便执行器强制工作区安全」两处小改动。",
             R("tools/apply_patch/core.py:process_patch")),
        note("src", "搜索类工具的加速在「选后端」：<code>GrepExecutor._select_search_backend()</code> 在 ripgrep、系统 grep 与纯 Python 搜索之间选，"
                    "<code>GlobExecutor._execute_with_ripgrep()</code> 同理；选不到外部二进制时退回 Python 实现，保证功能不缺席。",
             R("tools/grep/impl.py:GrepExecutor._select_search_backend")),
        note("src", "SWE-agent 的执行全在 <code>DefaultAgent.handle_action()</code>：先 <code>should_block_action()</code> 拦黑名单命令，"
                    "再 <code>guard_multiline_input()</code> 包多行输入，然后 <code>self._env.communicate(input=run_action, timeout=...)</code>；"
                    "CommandTimeoutError 会累计连续超时次数，<code>RETRY_WITHOUT_OUTPUT_TOKEN</code> 等令牌转成对应的重试/退出异常，"
                    "最后 <code>handle_submission()</code> 处理 submit 命令并提取补丁。",
             R("swe/agent/agents.py:DefaultAgent.handle_action")),
        note("src", "SWE-agent 的护栏在 <code>ToolHandler.should_block_action()</code>：<code>blocklist</code> 按命令前缀匹配（如 vim、nohup、tail -f），"
                    "<code>blocklist_standalone</code> 精确匹配单独命令（如 python、bash），<code>block_unless_regex</code> 给少数工具开口子（如 radare2/r2）；"
                    "命中即抛 <code>_BlockedActionError</code>，由 forward_with_handling 转成 <code>blocklist_error_template</code> 重问。",
             R("swe/tools/tools.py:ToolHandler.should_block_action")),
        note("src", "Aider 的 diff 格式匹配在 <code>replace_most_similar_chunk()</code>：先 <code>perfect_or_whitespace()</code>（精确 → 忽略前导空白），"
                    "再去掉 part 首行多余空行重试，再 <code>try_dotdotdots()</code> 处理用 <code>...</code> 省略中间段的块；"
                    "这三步都不成时函数在 <code>try_dotdotdots</code> 之后直接 <code>return</code>（返回 None），"
                    "后面那段 <code>replace_closest_edit_distance()</code> 是<b>不可达代码</b>。",
             R("aider/coders/editblock_coder.py:replace_most_similar_chunk")),
        note("src", "udiff 格式的替换先走结构化 hunk 应用（<code>apply_hunk</code> / <code>directly_apply_hunk</code>），"
                    "对不上时 <code>flexi_just_search_and_replace()</code> 退回 <code>search_replace.flexible_search_and_replace()</code>，"
                    "那里用 diff-match-patch（<code>dmp_apply</code> / <code>dmp_lines_apply</code>）做模糊定位。",
             R("aider/coders/udiff_coder.py:flexi_just_search_and_replace")),
        note("src", "Aider 的写盘在 <code>InputOutput.write_text()</code>：<code>dry_run</code> 直接返回；写文件只对 <code>PermissionError</code>（文件被锁）重试，"
                    "最多 5 次、初始延迟 0.1 秒并每次翻倍；其他 <code>OSError</code> 直接报错抛出。",
             R("aider/io.py:InputOutput.write_text")),
    ],
    files=[
        f(R("sdk/tool/tool.py:ToolDefinition.set_executor"), "把 ToolDefinition 与一个 ToolExecutor 实例绑定"),
        f(R("sdk/tool/tool.py:ToolExecutor.__call__"), "Executor 调用协议：输入 (Action, conversation)，输出 Observation"),
        f(R("tools/file_editor/editor.py:FileEditor.str_replace"), "str_replace：唯一匹配校验 + 替换 + 写盘 + 记历史"),
        f(R("tools/file_editor/editor.py:FileEditor._atomic_write"), "原子写：临时文件 + rename 替换，避免半写文件"),
        f(R("tools/file_editor/editor.py:FileEditor.undo_edit"), "撤销上一次编辑：从每文件历史栈弹出旧内容"),
        f(R("tools/file_editor/impl.py:FileEditorExecutor"), "文件编辑执行器：把 Action 分派到 FileEditor 各命令并包成 Observation"),
        f(R("tools/terminal/definition.py:TerminalAction"), "终端动作：command / is_input / timeout / reset 四个字段"),
        f(R("tools/terminal/definition.py:TerminalObservation"), "终端观察：exit_code=-1 表示软超时仍在运行，timeout 标记是否超时"),
        f(R("tools/terminal/terminal/terminal_session.py:TerminalSession.execute"), "终端会话主循环：发命令、等 PS1 标记、区分三种结束状态"),
        f(R("tools/terminal/terminal/terminal_session.py:TerminalSession._handle_nochange_timeout_command"), "软超时：no_change_timeout 秒无新输出时返回带提示的观察"),
        f(R("tools/terminal/terminal/factory.py:create_terminal_session"), "终端后端选择：tmux / subprocess / powershell"),
        f(R("tools/terminal/impl.py:TerminalExecutor.__call__"), "终端执行器入口：字面量拦截 + 池模式/单会话模式分派"),
        f(T("tools/terminal/terminal/tmux_pane_pool.py", "class TmuxPanePool"), "tmux 面板池：并发终端调用各自占一个 pane（默认上限 4）"),
        f(R("tools/apply_patch/core.py:process_patch"), "apply_patch 核心：解析补丁文本 → Commit → 应用到文件"),
        f(R("tools/apply_patch/definition.py:ApplyPatchExecutor"), "补丁执行器：注入文件读写、强制工作区路径安全"),
        f(R("tools/grep/impl.py:GrepExecutor._select_search_backend"), "grep 后端选择：ripgrep / 系统 grep / 纯 Python"),
        f(R("swe/tools/tools.py:ToolHandler.should_block_action"), "SWE-agent 命令黑名单：前缀匹配 / 精确匹配 / 正则例外"),
        f(R("swe/tools/tools.py:ToolHandler.guard_multiline_input"), "SWE-agent 多行命令保护：用结束标记把多行输入包成可执行的一条命令"),
        f(R("swe/tools/tools.py:ToolHandler.check_for_submission_cmd"), "识别提交标记 <<SWE_AGENT_SUBMISSION>> 与 submit 命令"),
        f(R("swe/agent/agents.py:DefaultAgent.handle_action"), "SWE-agent 执行总入口：护栏 → communicate → 超时/令牌/提交处理"),
        f(R("aider/coders/editblock_coder.py:EditBlockCoder.apply_edits"), "diff 格式落盘：逐块 do_replace，出错收集后统一返回"),
        f(R("aider/coders/editblock_coder.py:replace_most_similar_chunk"), "diff 格式匹配策略：精确 → 空白容忍 → 去首空行 → 省略号（之后 return）"),
        f(R("aider/coders/udiff_coder.py:UnifiedDiffCoder.apply_edits"), "udiff 格式落盘：hunk 应用 + 失败退回模糊搜索替换"),
        f(R("aider/coders/patch_coder.py:PatchCoder.apply_edits"), "patch 格式落盘：按文件头定位 + 逐 chunk 应用"),
        f(R("aider/coders/wholefile_coder.py:WholeFileCoder.apply_edits"), "whole 格式落盘：把代码块整段写回文件"),
        f(R("aider/linter.py:Linter.lint"), "Aider lint：按语言选命令、把错误文本与代码上下文拼给模型"),
    ],
    params=[
        cp("oh.terminal.max_cmd_output_size", "终端输出进入观察前的截断长度（30000 字符）",
           "超出部分会被截断；若执行器配置了 full_output_save_dir，全文另存文件并在观察里给路径。注意它与 LLM 层的 max_message_chars 是两道闸。",
           3, 2, True),
        cp("oh.terminal.no_change_timeout", "命令无新输出多少秒后按软超时返回（默认 30 秒）",
           "不是杀掉进程，而是把当前输出和超时提示交回给模型，命令仍在 shell 里跑；模型可发空 command 查看追加输出，或 is_input=True 发 C-c。",
           3, 2, True),
        cp("oh.terminal.history_limit", "终端历史保留的行数上限（10000 行）",
           "限制会话里保留的历史行数，避免长时间交互把内存撑爆；历史用于拼接与状态判断，不影响已返回给模型的观察。",
           2, 1, False),
        cp("oh.terminal.poll_interval", "等待命令输出时的默认轮询间隔（0.5 秒）",
           "轮询越密越灵敏但越费 CPU；它是「读终端屏幕」的节奏，不是命令超时。",
           1, 1, False),
        cp("oh.terminal.min_poll_interval", "轮询间隔的下限（0.02 秒）",
           "输出很快变化时轮询间隔会自适应缩短，但不会短于这个值，避免忙等。",
           1, 1, False),
        cp("oh.terminal.tmux_width", "tmux 会话宽度（列，默认 256）",
           "给模型看的终端宽度；太窄会让换行把输出切碎，太宽会改变一些 CLI 的输出格式。",
           1, 1, False),
        cp("oh.terminal.tmux_height", "tmux 会话高度（行，默认 200）",
           "决定单屏能捕获多少行输出；配合 history_limit 共同影响观察的完整性。",
           1, 1, False),
        cp("swe.tools.execution_timeout", "SWE-agent 单条命令的执行超时秒数（默认 30）",
           "每次 env.communicate 的 timeout；超时抛 CommandTimeoutError，连续达到上限次数会直接终止实例。",
           3, 3, False),
        cp("swe.filter.blocklist_error_template", "命中命令黑名单时返回给模型的纠错模板（含 {{action}} 占位）",
           "默认文案是 Operation '{{action}}' is not supported by this environment.；模板会作为 observation 写回历史，让模型换写法重试。",
           2, 2, False),
        cp("swe.env.communicate_timeout", "SWEEnv.communicate 的默认超时参数（25 秒）",
           "函数签名里的默认值；DefaultAgent.handle_action 会显式传 tools.config.execution_timeout，所以这里只影响直接调用 communicate 的场景。",
           2, 2, False),
        cp("aider.coder.auto_lint", "编辑后是否自动跑 linter（类属性默认 True）",
           "对应 CLI 的 --auto-lint；注意 CLI 里的 --lint 默认 False 是「是否开启 lint 功能」，两个开关要一起看。",
           2, 2, False),
        cp("aider.coder.auto_test", "编辑后是否自动跑测试（类属性默认 False）",
           "需要配置 test_cmd 才有意义；开启后每次编辑完成会调用 commands.cmd_test，失败也走 reflected_message 反馈。",
           2, 2, True),
    ],
    flow=[
        step(1, "分派", "Agent._execute_action_event → ToolExecutor.__call__",
             "把 ActionEvent 交给已绑定的执行器",
             "输入：ActionEvent（action 已通过 pydantic 校验）+ conversation；输出：Observation 或异常",
             "工具抛 ValueError 会被转成 AgentErrorEvent 写回；工具返回的 Observation 可带 follow_up_events（例如级联事件）。",
             R("sdk/agent/agent.py:Agent._execute_action_event")),
        step(2, "文件编辑", "FileEditor.str_replace",
             "唯一匹配校验 → 替换 → 原子写 → 记历史 → 返回 diff 观察",
             "输入：path、old_str、new_str；输出：FileEditorObservation（prev_exist、old_content、new_content）",
             "0 次出现先试 strip 后再试，仍没有就 ToolError；多次出现要求模型给更大上下文；恰好 1 次才动手。",
             R("tools/file_editor/editor.py:FileEditor.str_replace")),
        step(3, "终端执行", "TerminalExecutor.__call__ → TerminalSession.execute",
             "字面量检查 → 选池/单会话 → 发命令 → 等 PS1 标记",
             "输入：TerminalAction（command、is_input、timeout、reset）；输出：TerminalObservation（exit_code、timeout、metadata）",
             "命令完成靠 PS1 前后标记与套在命令外层的元数据块判断，不依赖退出码轮询；元数据里有 cwd、pid、退出码。",
             R("tools/terminal/impl.py:TerminalExecutor.__call__")),
        step(4, "终端超时", "TerminalSession._handle_nochange_timeout_command / _handle_hard_timeout_command",
             "两种超时两种处理：软超时交回控制权，硬超时杀掉",
             "输入：超时时的终端屏幕内容；输出：带超时后缀与提示的观察（exit_code=-1 表示仍在跑）",
             "软超时（无新输出超过 no_change_timeout）不杀进程，模型可空命令轮询或发 Ctrl+C；硬超时（显式 timeout）结束命令。",
             R("tools/terminal/terminal/terminal_session.py:TerminalSession._handle_nochange_timeout_command")),
        step(5, "补丁", "ApplyPatchExecutor → process_patch",
             "解析 *** Begin Patch 文本并原子应用",
             "输入：ApplyPatchAction.patch 文本；输出：ApplyPatchObservation（message、fuzz、commit）",
             "补丁格式源自 OpenAI cookbook，文件 IO 由执行器注入，因此所有路径都要过工作区安全校验。",
             R("tools/apply_patch/core.py:text_to_patch")),
        step(6, "SWE-agent 护栏", "ToolHandler.should_block_action / guard_multiline_input",
             "黑名单拦截 + 多行输入包装",
             "输入：模型解析出的 action 字符串；输出：放行（可能已改写为 heredoc 形式）或抛 _BlockedActionError",
             "vim/nano/nohup/tail -f 这类交互或常驻命令会卡住会话；多行命令用 end_name 标记包成一条可执行命令。",
             R("swe/tools/tools.py:ToolHandler.guard_multiline_input")),
        step(7, "SWE-agent 执行", "SWEEnv.communicate → deployment.runtime.run_in_session",
             "跨进程执行：BashAction 交给 SWE-ReX 运行时",
             "输入：命令 + timeout + check 模式；输出：输出字符串；check='raise' 且非零退出码时抛 RuntimeError",
             "rex_check 把 check 翻译成 SWE-ReX 的退出码策略；check != ignore 时会把非零退出码记日志，raise 时还会关闭环境。",
             R("swe/environment/swe_env.py:SWEEnv.communicate")),
        step(8, "SWE-agent 收尾", "DefaultAgent.handle_action → handle_submission",
             "处理输出：超时计数、重试令牌、提交提取",
             "输入：带 observation 的 StepOutput；输出：处理后的 StepOutput 或抛重试/退出异常",
             "RETRY_WITHOUT_OUTPUT_TOKEN / RETRY_WITH_OUTPUT_TOKEN / EXIT_FORFEIT_TOKEN 三个令牌决定是重问、带输出重问还是弃权结束。",
             R("swe/agent/agents.py:DefaultAgent.handle_submission")),
        step(9, "Aider diff", "EditBlockCoder.get_edits → apply_edits → do_replace",
             "解析 SEARCH/REPLACE 块并逐块替换",
             "输入：模型文本；输出：修改后的文件内容写盘；失败块汇总成错误文本返回",
             "do_replace 处理新建空文件、追加（before 为空）与替换；匹配顺序为精确 → 空白容忍 → 去首空行 → 省略号。",
             R("aider/coders/editblock_coder.py:EditBlockCoder.apply_edits")),
        step(10, "Aider udiff", "UnifiedDiffCoder.get_edits → apply_edits → do_replace",
             "应用 unified diff hunk，失败时退回模糊搜索替换",
             "输入：--- / +++ / @@ 块；输出：新文件内容或错误",
             "hunk 直接应用失败时走 flexi_just_search_and_replace → search_replace.flexible_search_and_replace（diff-match-patch）。",
             R("aider/coders/udiff_coder.py:UnifiedDiffCoder.apply_edits")),
        step(11, "Aider 收尾", "Coder.lint_edited → Linter.lint",
             "对改动文件跑 linter，把错误上下文喂回模型",
             "输入：edited 文件集合；输出：错误文本（带 tree_context 代码上下文）写入 reflected_message",
             "错误文本前缀是 # Fix any errors below, if possible. 加上带行号高亮的代码片段；auto_test 打开时还会跑测试命令。",
             R("aider/linter.py:Linter.lint")),
    ],
    why=[
        {"t": "为什么 OpenHands 的终端要跑在 tmux 里，并靠 PS1 标记判断命令结束？",
         "x": "Coding Agent 的命令经常是交互式的（cd、export、需要保持环境的构建）。用一个持久 shell 会话（tmux 或 subprocess 的 PTY）才能保留 "
         "<code>cd</code> 与环境变量；而「命令何时结束」不能只看进程退出码，因为 shell 是常驻的。于是实现把命令和一段元数据脚本一起发进去，"
         "输出里出现前后边界标记并带上 <code>###PS1JSON###</code> 块就说明本轮命令结束，块里还有 cwd、pid、退出码。",
         "loc": R("tools/terminal/terminal/terminal_session.py:TerminalSession._get_command_output")},
        {"t": "为什么 str_replace 要求 old_str 在文件里恰好出现一次？",
         "x": "模型只能看到它给出的片段，如果同一段文本在文件里出现多次，「替换第一处」很可能改错位置。强制唯一匹配把「上下文不足」"
         "变成一条清晰的错误让模型补上下文，比默默改错安全得多；先试 <code>old_str.strip()</code> 只是对首尾空白的小让步。",
         "loc": R("tools/file_editor/editor.py:FileEditor.str_replace")},
        {"t": "为什么 OpenHands 不直接用 git apply / diff 工具，而要做 apply_patch？",
         "x": "模型（尤其 GPT-5 系列）在训练里见过一种带 <code>*** Begin Patch</code> / <code>*** Update File:</code> 的补丁格式，"
         "输出它比输出严格 unified diff 更稳定。OpenHands 把 OpenAI cookbook 的参考实现搬进来，并把文件读写做成可注入的回调，"
         "这样执行器可以在应用前统一做路径与工作区安全校验。",
         "loc": T("tools/apply_patch/core.py", "OpenAI GPT-5.1 guide")},
        {"t": "为什么 SWE-agent 要拦截 vim / nohup / tail -f 这类命令，并给多行输入加包装？",
         "x": "SWE-agent 的环境是非交互的批量执行：打开 vim 会让会话卡在编辑器里再也出不来，nohup 或后台常驻进程会占住会话；"
         "所以用 blocklist 前缀与 blocklist_standalone 精确匹配提前拦下。多行输入若直接敲进 shell 会被逐行执行，"
         "guard_multiline_input 用结束标记把它包成一段 heredoc，保证作为一条命令执行。",
         "loc": R("swe/tools/tools.py:ToolHandler.should_block_action")},
        {"t": "为什么 Aider 的 diff 格式要做多级匹配回退？",
         "x": "模型给的 SEARCH 块经常和文件内容差一点空白或缩进。Aider 的匹配从严格到宽松逐级尝试：精确匹配 → 忽略前导空白 → "
         "去掉首行多余空行 → 用 <code>...</code> 省略段分段匹配。注意 <code>replace_most_similar_chunk()</code> 在 try_dotdotdots 之后"
         "直接 <code>return</code>，所以更激进的编辑距离回退（<code>replace_closest_edit_distance</code>）目前不可达——这是读源码才会发现的细节。",
         "loc": R("aider/coders/editblock_coder.py:replace_most_similar_chunk")},
        {"t": "为什么 Aider 的 write_text 只对 PermissionError 重试？",
         "x": "Aider 面对的是用户自己的编辑器、IDE、监视进程可能正占着文件的情况，这类失败是暂时的（文件锁），指数退避重试有意义；"
         "而磁盘满、路径不存在之类的 OSError 重试多少次都一样，直接报错更快。",
         "loc": R("aider/io.py:InputOutput.write_text")},
    ],
    pitfalls=[
        pit("TerminalObservation.exit_code == -1 表示命令执行失败。",
            "字段说明写明 -1 表示「命中了软超时且尚未结束」——命令还在 shell 里跑。模型可以发空 command 查看追加输出，"
            "或用 is_input=True 发 C-c 等方式继续交互；判断失败要看 timeout 标记与 metadata 里的真实动作。",
            R("tools/terminal/definition.py:TerminalObservation")),
        pit("TerminalAction.reset=True 只是清屏或重启当前 shell，环境变量还在。",
            "文档原话是 reset 会创建新会话，所有之前设置的环境变量与会话状态都会丢失；且 reset 不能与 is_input=True 同用"
            "（TerminalExecutor.__call__ 会直接抛 ValueError）。",
            R("tools/terminal/definition.py:TerminalAction")),
        pit("OpenHands 的 file_editor 直接用 open(path, 'w') 覆盖文件。",
            "写入走 <code>_atomic_write()</code>（同目录临时文件 + 原子替换），并且每次编辑会把旧内容压入历史栈，"
            "<code>undo_edit</code> 才能按文件撤销。",
            R("tools/file_editor/editor.py:FileEditor._atomic_write")),
        pit("apply_patch 底层调用的是 git apply。",
            "它是纯 Python 的文本补丁解析与应用（Parser → Patch → assemble_changes → Commit），不依赖 git；"
            "格式是 <code>*** Begin Patch</code> 这一套，不是 unified diff。",
            R("tools/apply_patch/core.py:process_patch")),
        pit("Aider 的 diff 格式匹配失败后还会尝试编辑距离模糊匹配。",
            "<code>replace_most_similar_chunk()</code> 在 <code>try_dotdotdots()</code> 之后紧跟一个裸 <code>return</code>，"
            "后面的 <code>replace_closest_edit_distance()</code> 调用永远不会执行；真正用编辑距离/diff-match-patch 的是 "
            "udiff 与 patch 等格式走的 search_replace 路径。",
            R("aider/coders/editblock_coder.py:replace_most_similar_chunk")),
        pit("Aider 的 io.write_text 遇到任何写文件异常都会重试。",
            "只有 <code>PermissionError</code> 会重试（最多 5 次、延迟从 0.1s 翻倍）；其他 <code>OSError</code> 打印错误后直接抛出；"
            "<code>dry_run</code> 模式下根本不写。",
            R("aider/io.py:InputOutput.write_text")),
        pit("SWE-agent 的黑名单是子串匹配，命令里带 vim 就会被拦。",
            "源码分三类规则：<code>blocklist</code> 前缀匹配、<code>blocklist_standalone</code> 整条命令精确匹配、"
            "<code>block_unless_regex</code> 放行匹配该正则的命令（例如某些 radare2 调用）。",
            R("swe/tools/tools.py:ToolFilterConfig")),
    ],
)

m6 = module(
    "m6", "PERF · 高性能路径与加速",
    "高性能路径与加速：流式、并行、缓存与「少花 token」的工程",
    "Coding Agent 的瓶颈通常不是 CPU，而是三样往返：等模型（网络往返与首 token 延迟）、等工具（命令执行与文件 IO）、"
    "以及上下文越来越长带来的 token 成本。三个项目的优化各有侧重：OpenHands 用异步步 + 等待时释放状态锁 + 线程池并行工具 + "
    "提示缓存 + 上下文压缩；SWE-agent 用历史处理器保住 prompt 缓存、用 action_sampler 多采样择优、用多进程批量跑实例；"
    "Aider 用流式渲染、repo map 的 tags 缓存与 PageRank 选文件、prompt 缓存与历史摘要。这一节只讲源码里真实存在的分支，以及它们的代价。",
    "开餐厅的翻台率：OpenHands 像把「点菜」与「做菜」解耦——客人看菜单（等 LLM）时服务员先去下一桌（释放状态锁）；"
    "SWE-agent 像中央厨房一次多炒几份再挑最好的一份（action_sampler），但菜单一改（裁剪历史）就要重新备料（prompt 缓存失效）；"
    "Aider 像只把最可能被点的菜摆在备菜台（repo map），其他留在冰箱；上菜时先端小碟（流式渲染）让客人不觉得等太久。",
    "高性能路径指在不改变语义的前提下减少等待或 token 的分支：<b>流式</b>（边生成边处理，降低首输出延迟）、"
    "<b>异步释放锁</b>（等 I/O 时不挡其他操作）、<b>并发执行</b>（多个工具/实例同时跑）、<b>缓存复用</b>（prompt 前缀缓存、"
    "repo map 的 tags 缓存、模型价格表缓存）、<b>增量更新</b>（只重绘变化的后缀）、<b>采样择优</b>（多候选比较）、"
    "<b>上下文裁剪与压缩</b>（少发 token）。每条都有代价：缓存怕改动、并行怕竞争、裁剪可能丢信息。",
    purpose=[
        P_("OpenHands 的异步快路径：<code>arun</code> → <code>_arun_one_step</code> → <code>Agent._astep</code>，"
           "在调用 <code>llm.agenerate()</code> 时用 <code>conversation._released_state_lock_during_io()</code> 临时释放状态锁，"
           "这样等待模型返回的几十秒里，<code>send_message()</code>、状态快照、interrupt 等操作不用干等。同步的 <code>run()</code> 没有这层收益。"),
        note("src", "异步流式读取有超时保护：<code>LLM._aiter_with_idle_timeout()</code> 对异步迭代器做「两块数据之间最长静默」限制，"
                    "上限由 <code>stream_idle_timeout</code>（默认 300 秒）控制；即使总时长达标，卡住不吐字也会被判定超时。",
             R("sdk/llm/llm.py:LLM._aiter_with_idle_timeout")),
        note("src", "提示缓存（prompt caching）在 <code>LLM._apply_prompt_caching()</code> 里实现，<code>is_caching_prompt_active()</code> "
                    "判断是否生效，开关字段 <code>caching_prompt</code> 默认 True；对支持的提供商，它会把稳定的前缀（系统提示、工具定义）"
                    "标记成可缓存，命中缓存的部分按更低价格计费、也更低延迟。",
             R("sdk/llm/llm.py:LLM._apply_prompt_caching")),
        note("src", "并行工具：<code>ParallelToolExecutor.execute_batch()</code> 同步用线程池，<code>aexecute_batch()</code> 用 "
                    "<code>loop.run_in_executor</code> + <code>asyncio.gather</code>；并行度来自 <code>tool_concurrency_limit</code>（默认 1，即顺序）。"
                    "执行器还会从工具声明的 <code>declared_resources</code> 推导锁键，尽量只让真正共享资源的工具互斥。",
             R("sdk/agent/parallel_executor.py:ParallelToolExecutor.aexecute_batch")),
        note("src", "上下文压缩：<code>condense_if_needed()</code> 在每步之前问压缩器要不要压；<code>LLMSummarizingCondenser.condensation_requirement()</code> "
                    "判断事件数是否超过 <code>max_size</code>（默认 240）或 token 是否超过 <code>max_tokens</code>；"
                    "满足就生成一段摘要并写一条 Condensation 事件——被遗忘的事件仍在磁盘上，只是不再进入 LLM 视图，原始文件由 View 的摘要事件代替。",
             R("sdk/context/condenser/llm_summarizing_condenser.py:LLMSummarizingCondenser.condensation_requirement")),
        note("src", "终端侧并发：tmux 可用时 <code>TerminalExecutor.is_pooled()</code> 为真，并发命令各占 <code>TmuxPanePool</code> 的一个 pane；"
                    "池有容量上限（<code>DEFAULT_MAX_PANES</code> 默认 4），池子坏了还有 <code>_recover_tmux_pool()</code> 重建。"
                    "这让 <code>tool_concurrency_limit &gt; 1</code> 时多个终端命令能真正同时跑。",
             R("tools/terminal/impl.py:TerminalExecutor.is_pooled")),
        P_("SWE-agent 的性能工程集中在「历史怎么给模型看」：<code>DefaultAgent</code> 的 <code>history_processors</code> 是一串可插拔的处理器，"
           "每条 query 前对 messages 做裁剪或标注。最常用的是 <code>LastNObservations</code>（只保留最近 n 条 observation），"
           "它有一个 <code>polling</code> 字段——每隔若干步才更新一次保留数，这样两次更新之间历史前缀不变，prompt 缓存才能命中。"
           "另有 <code>CacheControlHistoryProcessor</code> 给指定消息打 cache_control 标记、<code>ClosedWindowHistoryProcessor</code> 替换旧输出、"
           "<code>RemoveRegex</code> 删除匹配文本。"),
        note("src", "<code>LastNObservations.__call__()</code> 把较早的环境输出替换成 <code>Old environment output: (n lines omitted)</code> 这样的占位；"
                    "<code>polling</code> 默认 1（每步都更新），源码注释明确说调大它是为了缓存友好，同时文档也提醒使用该处理器会破坏 prompt 缓存。",
             R("swe/agent/history_processors.py:LastNObservations")),
        note("src", "采样择优在 <code>DefaultAgent.forward()</code> 里：如果配置了 <code>action_sampler</code>，就不直接 <code>model.query()</code>，"
                    "而是 <code>self._action_sampler.get_action(problem_statement, trajectory, history)</code> 取 best.completion。"
                    "两种实现：<code>AskColleagues</code>（自采样 n_samples 个候选，默认 2）与 <code>BinaryTrajectoryComparison</code>（在 4~10 个候选中两两比较选优）。",
             R("swe/agent/agents.py:DefaultAgent.forward")),
        note("src", "批量并行：<code>RunBatch.main_multi_worker()</code> 把实例分给多个工作进程并行跑，每个实例有独立的环境与输出目录；"
                    "<code>should_skip()</code> 让重启后跳过已完成实例，整体吞吐靠「多进程 + 容器隔离」而不是单实例加速。",
             R("swe/run/run_batch.py:RunBatch.main_multi_worker")),
        note("src", "Aider 的 repo map 走「tags 缓存 + PageRank」：<code>RepoMap.get_repo_map()</code> 先查 tags 缓存（按文件 mtime 增量更新），"
                    "再用 tree-sitter 抽取每个文件的定义与引用，<code>get_ranked_tags()</code> 在图上做 PageRank（chat 文件与提及的文件获得个性化权重），"
                    "最后按 token 预算渲染成大纲式的代码地图。",
             R("aider/repomap.py:RepoMap.get_repo_map")),
        note("src", "Aider 的流式渲染在 <code>Coder.send()</code> 里走 <code>show_send_output_stream()</code> → <code>InputOutput.get_assistant_mdstream()</code>；"
                    "<code>MarkdownStream.update()</code> 每次只找出旧文本与新文本的<b>最小公共后缀</b>（<code>find_minimal_suffix</code>），"
                    "只重绘新增或变化的那部分，避免整个回答每来一块就重画一次。",
             R("aider/mdstream.py:MarkdownStream.update")),
        note("src", "Aider 的提示缓存开关是 <code>--cache-prompts</code>（默认 False）。打开后 <code>Coder.warm_cache()</code> 会在请求前先用一段稳定内容"
                    "把缓存「预热」，<code>format_chat_chunks()</code> 会按块顺序把稳定内容放前面；代价是历史一旦被裁剪或改写，缓存前缀就失效。",
             R("aider/coders/base_coder.py:Coder.warm_cache")),
    ],
    files=[
        f(R("sdk/conversation/base.py:BaseConversation._released_state_lock_during_io"), "异步 I/O 时临时释放状态锁的上下文管理器"),
        f(R("sdk/conversation/impl/local_conversation.py:LocalConversation._arun"), "OpenHands 异步主循环（对应同步的 _run）"),
        f(R("sdk/agent/agent.py:Agent._astep"), "异步单步：agenerate + 等待时释放状态锁 + 密钥脱敏走线程池"),
        f(R("sdk/llm/llm.py:LLM._apply_prompt_caching"), "提示缓存标记的注入点"),
        f(R("sdk/llm/llm.py:LLM._aiter_with_idle_timeout"), "异步流式读取的空闲超时保护"),
        f(R("sdk/llm/llm.py:LLM._process_stream_event"), "流式事件处理：把增量 token 拼成内容并回调 on_token"),
        f(R("sdk/agent/parallel_executor.py:ParallelToolExecutor.aexecute_batch"), "异步并行工具执行：run_in_executor + asyncio.gather"),
        f(R("sdk/agent/parallel_executor.py:ParallelToolExecutor._resolve_lock_keys"), "按工具声明的资源推导锁键，减少不必要的互斥"),
        f(R("sdk/conversation/condensation.py:condense_if_needed"), "步间压缩入口：判断是否需要压缩并生成 Condensation 事件"),
        f(R("sdk/context/condenser/llm_summarizing_condenser.py:LLMSummarizingCondenser.condensation_requirement"), "压缩触发条件：事件数 max_size 或 token 上限"),
        f(R("sdk/context/condenser/llm_summarizing_condenser.py:LLMSummarizingCondenser.get_condensation"), "生成摘要：保留前 keep_first 条，摘要中段，保留尾部"),
        f(R("tools/terminal/impl.py:TerminalExecutor.is_pooled"), "终端是否处于 tmux 面板池模式（并发终端命令的前提）"),
        f(T("tools/terminal/terminal/tmux_pane_pool.py", "class TmuxPanePool"), "tmux 面板池：多 pane 并发、容量上限与恢复"),
        f(R("swe/agent/history_processors.py:LastNObservations.__call__"), "SWE-agent 历史裁剪：只保留最近 n 条 observation，polling 控制更新频率"),
        f(R("swe/agent/history_processors.py:CacheControlHistoryProcessor.__call__"), "给指定消息加 cache_control 标记以利用提示缓存"),
        f(R("swe/agent/history_processors.py:ClosedWindowHistoryProcessor.__call__"), "把旧窗口的输出替换成占位文本（保留结构、省 token）"),
        f(R("swe/agent/action_sampler.py:AskColleagues.get_action"), "自采样多个候选并挑选（AskColleagues）"),
        f(R("swe/agent/action_sampler.py:BinaryTrajectoryComparison.get_action"), "两两比较候选轨迹选优（BinaryTrajectoryComparison）"),
        f(R("swe/run/run_batch.py:RunBatch.main_multi_worker"), "批量评测的多进程并行入口"),
        f(R("aider/repomap.py:RepoMap.get_repo_map"), "repo map 入口：tags 缓存 + 预算控制（无 chat 文件时乘 map_mul_no_files）"),
        f(R("aider/repomap.py:RepoMap.get_ranked_tags"), "PageRank 排序：chat 文件与提及路径加权"),
        f(R("aider/repomap.py:RepoMap.load_tags_cache"), "tags 缓存加载（.aider.tags.cache.v*）"),
        f(R("aider/coders/base_coder.py:Coder.warm_cache"), "提示缓存预热"),
        f(R("aider/coders/base_coder.py:Coder.format_chat_chunks"), "上下文分块：稳定内容在前，便于命中缓存"),
        f(R("aider/mdstream.py:MarkdownStream.update"), "流式 markdown 增量重绘（最小后缀）"),
        f(R("aider/mdstream.py:MarkdownStream.find_minimal_suffix"), "找旧文本与新文本的最小公共后缀"),
        f(R("aider/models.py:Model.get_repo_map_tokens"), "根据模型上下文窗口计算 repo map 的 token 预算"),
        f(R("aider/history.py:ChatSummary.summarize_all"), "历史消息递归摘要压缩"),
    ],
    params=[
        cp("oh.llm.stream", "是否以流式方式请求 LLM（默认 False）",
           "流式降低首 token 延迟并驱动 on_token 回调，但 OpenHands 默认关闭；开启后超时语义由 stream_idle_timeout 补充约束。",
           2, 3, True),
        cp("oh.llm.stream_idle_timeout", "流式响应两块数据之间的最大静默秒数（默认 300）",
           "防止「连接还在、模型不吐字」把会话永久挂住；与请求总超时 timeout 是两套计时。",
           2, 2, True),
        cp("oh.llm.caching_prompt", "是否对支持的提供商启用提示缓存（默认 True）",
           "稳定的系统提示与工具定义可被标记为可缓存前缀；但任何对前缀的改动（换工具、改系统提示、压缩历史）都会让缓存失效。",
           1, 2, False),
        cp("swe.hist.polling", "LastNObservations 每隔多少步才更新一次保留的 observation 数（默认 1）",
           "源码注释说明它用于缓存友好：polling=1 每步都改历史、缓存命中差；调大后两次更新之间前缀稳定。",
           2, 2, True),
        cp("swe.actionsampler.n_samples", "AskColleagues 采样器一次采多少个候选动作（默认 2）",
           "候选越多越可能挑到好动作，但每次 forward 的 token 成本近似翻倍；只在使用 action_sampler 时生效。",
           2, 2, False),
        cp("swe.actionsampler.min_n_samples", "BinaryTrajectoryComparison 的最小候选数（默认 4）",
           "两两比较需要一定数量的候选才能排出有意义的名次；样本太少时比较结果噪声大。",
           1, 1, False),
        cp("swe.actionsampler.max_n_samples", "BinaryTrajectoryComparison 的最大候选数（默认 10）",
           "上限控制比较轮次与成本；候选数越多比较调用次数增长越快。",
           1, 1, False),
        cp("aider.args.cache_prompts", "是否启用提示缓存优化（默认 False）",
           "开启后会在请求前预热缓存并把稳定内容放前面；但它与频繁裁剪历史（如 LastNObservations 风格）天然冲突。",
           2, 2, True),
        cp("aider.args.map_tokens", "repo map 的 token 预算（默认 None，由模型窗口推算）",
           "不填时取 Model.get_repo_map_tokens() 的结果（窗口的 1/8，夹在 1024~4096）；填 0 或负数可关闭 repo map。",
           3, 3, True),
        cp("aider.args.map_refresh", "repo map 的缓存刷新策略（auto / always / files / manual，默认 auto）",
           "auto 只在文件变化或 chat 文件集合变化时重算；always 每次都重算最慢，manual 只能靠 /map-refresh 手动刷。",
           2, 2, False),
        cp("aider.args.map_multiplier_no_files", "没有 chat 文件时 repo map 预算的放大倍数（默认 2）",
           "刚打开会话还没加文件时，把 map 预算乘以它（比如 1024 → 2048）以提供更多上下文；加了文件后就回到正常预算。",
           2, 2, False),
        cp("aider.model.map_tokens_floor", "自动推算 repo map 预算的下限（默认 1024）",
           "窗口很小的模型也不会低于这个值，避免 map 被压没；配合 cap 一起夹住预算。",
           2, 2, True),
        cp("aider.model.map_tokens_cap", "自动推算 repo map 预算的上限（默认 4096）",
           "窗口很大的模型也不会超过这个值，避免 repo map 抢走太多对话预算。",
           2, 2, True),
        cp("aider.model.map_tokens_divisor", "由上下文窗口推算 map 预算时的除数（默认 8）",
           "max_input_tokens / 8 得到初值，再被 floor 与 cap 夹住；调大它会让 repo map 更省 token。",
           1, 1, False),
        cp("aider.model.use_repo_map", "该模型默认是否使用 repo map（ModelSettings 默认 False）",
           "具体模型的设置会覆盖它；它只是「模型级默认值」，运行时还要看 --map-tokens 与是否有 chat 文件。",
           2, 3, True),
        cp("aider.model.streaming", "该模型默认是否流式输出（ModelSettings 默认 True）",
           "流式让输出边生成边渲染（mdstream），关闭后整段返回再渲染；CLI 的 --no-stream 能全局关掉。",
           2, 3, False),
    ],
    flow=[
        step(1, "异步等待", "LocalConversation._arun → Agent._astep → LLM.agenerate",
             "等模型时不挡别人：释放状态锁再 await",
             "输入：当前状态；输出：agenerate 完成后重新拿锁并继续单步",
             "同步 run() 持锁走完整个 LLM 调用，异步 arun() 用 _released_state_lock_during_io 把等待窗口让出来。",
             R("sdk/conversation/base.py:BaseConversation._released_state_lock_during_io")),
        step(2, "流式", "LLM.generate / agenerate → _process_stream_event",
             "流式增量：把每个 chunk 拼成内容并触发 on_token 回调",
             "输入：流式响应分片；输出：完整 LLMResponse + 实时的 token 回调/增量事件",
             "空闲超时由 stream_idle_timeout 约束；Agent 侧还有 _maybe_emit_vllm_tokens 处理特定提供商的 token 事件。",
             R("sdk/llm/llm.py:LLM._process_stream_event")),
        step(3, "并行工具", "ParallelToolExecutor.execute_batch / aexecute_batch",
             "一批工具按并发上限并行执行，再按原顺序汇总",
             "输入：ActionEvent 批次；输出：results_by_id（每个动作的观察或错误）",
             "并发度由 tool_concurrency_limit 控制（默认 1）；执行器用 declared_resources 推锁键，尽量只锁真正共享的资源。",
             R("sdk/agent/parallel_executor.py:ParallelToolExecutor.execute_batch")),
        step(4, "提示缓存", "LLM._apply_prompt_caching → is_caching_prompt_active",
             "给稳定前缀打缓存标记，降低重复计费",
             "输入：消息列表 + 工具定义；输出：带缓存标记的请求参数",
             "系统提示与工具定义越稳定，缓存命中越高；压缩历史或切换工具集合都会改变前缀。",
             R("sdk/llm/llm.py:LLM._apply_prompt_caching")),
        step(5, "上下文压缩", "condense_if_needed → LLMSummarizingCondenser.condense",
             "事件数或 token 超阈值时生成摘要事件，旧事件退出 LLM 视图",
             "输入：当前事件视图；输出：Condensation（forgotten_event_ids、summary、summary_offset）",
             "保留前 keep_first 条与最新 1/2 左右的事件，中段摘要；磁盘事件不删除，只是视图跳过。",
             R("sdk/context/condenser/base.py:RollingCondenser.condense")),
        step(6, "SWE 历史", "LastNObservations.__call__（history_processors）",
             "每次 query 前按 n 与 polling 裁剪旧 observation",
             "输入：history 列表；输出：旧输出被替换成占位文本的历史",
             "polling 让保留数每隔几步才变一次，保护 prompt 缓存；被标记 remove_output / keep_output 的条目按标签特殊处理。",
             R("swe/agent/history_processors.py:LastNObservations.__call__")),
        step(7, "SWE 采样", "DefaultAgent.forward → action_sampler.get_action",
             "一次采多个候选并选出最佳动作",
             "输入：问题描述、轨迹与历史；输出：best.completion 作为本轮模型输出",
             "AskColleagues 自采样，BinaryTrajectoryComparison 两两比较；成本随采样数增长，只在配置了 action_sampler 时启用。",
             R("swe/agent/action_sampler.py:AskColleagues.get_action")),
        step(8, "Aider 上下文", "RepoMap.get_repo_map → get_ranked_tags → render_tree",
             "在 token 预算内生成最相关的代码地图",
             "输入：chat 文件、已提及文件、全部源码文件；输出：带排名的大纲文本",
             "tree-sitter 抽定义与引用建图 → PageRank（chat 文件与提及路径加权）→ 按预算从高到低塞进地图；tags 有磁盘缓存。",
             R("aider/repomap.py:RepoMap.get_ranked_tags")),
        step(9, "Aider 流式与缓存", "Coder.send → show_send_output_stream → MarkdownStream.update",
             "边生成边渲染，同时用 warm_cache 预热提示缓存",
             "输入：流式响应分片；输出：增量重绘的终端文本（只重绘最小后缀）",
             "warm_cache 在请求前发一段稳定内容预热缓存；cache_prompts 关闭时这一步跳过。",
             R("aider/coders/base_coder.py:Coder.show_send_output_stream")),
    ],
    why=[
        {"t": "为什么 OpenHands 的异步路径要在等 LLM 时释放状态锁？",
         "x": "状态锁保护事件日志与状态的写入。如果整个 LLM 请求期间都持锁，<code>send_message()</code> 只能进 inbox 干等、"
              "状态快照与 interrupt 也会被阻塞几十秒。异步路径用 <code>_released_state_lock_during_io()</code> 在 await 期间放开锁，"
              "响应回来再拿回去继续推进；同步路径无法在阻塞调用中途放锁，所以只有异步版本享有这个并发性。",
         "loc": R("sdk/conversation/base.py:BaseConversation._released_state_lock_during_io")},
        {"t": "为什么工具并发默认是 1 而不是尽量并行？",
         "x": "<code>AgentBase.tool_concurrency_limit</code> 的字段说明写得很直白：并发工具共享同一个 conversation、文件系统与工作目录，"
              "对共享状态的修改可能竞争。模型一次吐出的多个工具调用常常是「先读再改」「两个编辑」这种有顺序依赖的组合，"
              "默认顺序执行最安全；确定工具互不干扰时再调大。",
         "loc": R("sdk/agent/agent.py:Agent")},
        {"t": "为什么 SWE-agent 的历史裁剪要加一个 polling 参数？",
         "x": "每次 query 都改历史（每步都减少保留的 observation 数），会让 prompt 前缀每步都不同，提供商的 prompt 缓存几乎无法命中。"
              "polling 让保留数每隔若干步才更新一次，中间步骤历史保持不动、缓存可复用；源码注释明确说这是为缓存服务的，"
              "也承认这类裁剪本身会破坏缓存，需要权衡。",
         "loc": R("swe/agent/history_processors.py:LastNObservations")},
        {"t": "为什么 Aider 用 PageRank 做 repo map，而不是把文件列表或全文塞给模型？",
         "x": "把整个仓库塞进 prompt 既超预算又稀释重点。Aider 先用 tree-sitter 抽出每个文件的定义与引用，形成「谁引用谁」的图，"
              "再用带个性化的 PageRank 排序（当前 chat 里的文件与用户用 @ 提到的文件权重更高），最后只在 token 预算内渲染排名靠前文件的大纲。"
              "既省 token，又能把「模型下一步最可能要改的定义」放在眼前。",
         "loc": R("aider/repomap.py:RepoMap.get_ranked_tags")},
        {"t": "为什么 Aider 的流式渲染要专门找「最小后缀」？",
         "x": "模型输出是逐块到达的，而 markdown 渲染需要整段文本；如果每来一块就清屏重画整段，屏幕会闪、大回答会卡。"
              "<code>find_minimal_suffix()</code> 找到新旧文本的最长公共后缀，<code>update()</code> 只重绘差异部分，"
              "渲染开销与实际变化量成正比而不是与回答长度成正比。",
         "loc": R("aider/mdstream.py:MarkdownStream.find_minimal_suffix")},
        {"t": "为什么 SWE-agent 要 action_sampler 采多个候选？",
         "x": "SWE-agent 的场景是单步不可逆（命令一执行就改了容器状态），采到一条坏命令的代价很高。"
              "<code>AskColleagues</code> 让同一模型自采样多个候选并挑选；<code>BinaryTrajectoryComparison</code> 把候选轨迹两两比较选优。"
              "代价是每次 forward 的 token 成本按候选数增长，因此默认不启用（action_sampler 为 None）。",
         "loc": R("swe/agent/action_sampler.py:AbstractActionSampler.get_action")},
    ],
    pitfalls=[
        pit("打开 stream=True 就能让整个任务变快。",
            "流式只降低首 token 延迟、让 UI 更早出现输出；模型生成的总时间与 token 消耗不变。OpenHands 的 LLM.stream 默认是 False，"
            "Aider 的 --stream 默认 True 只是交互体验取向。",
            R("sdk/llm/llm.py:LLM")),
        pit("工具调用默认就是并发的，所以一次吐多个 tool_call 一定更快。",
            "tool_concurrency_limit 默认 1（顺序）。大于 1 时多个工具共享同一 conversation、文件系统与工作目录，"
            "源码字段说明明确警告对共享状态的修改可能竞争；有依赖关系的调用必须顺序执行。",
            R("sdk/agent/base.py:AgentBase")),
        pit("Aider 的 repo map 每次都会全量重算，所以很慢。",
            "它先把 tree-sitter 抽出的 tags 存进 <code>.aider.tags.cache.v*</code> 缓存并按 mtime 增量更新；"
            "<code>--map-refresh auto</code> 只在文件或 chat 文件集合变化时才重算整张图，always 才每次重算。",
            R("aider/repomap.py:RepoMap.load_tags_cache")),
        pit("SWE-agent 的 polling 是去轮询外部服务或数据库。",
            "<code>polling</code> 是 <code>LastNObservations</code> 的字段：隔多少步才更新一次「保留几条 observation」这个数，"
            "目的是让历史前缀在几步内保持不变，从而提高 prompt 缓存命中率。",
            R("swe/agent/history_processors.py:LastNObservations")),
        pit("上下文压缩会把旧事件从磁盘上删掉。",
            "压缩只写一条 Condensation 事件（记录 forgotten_event_ids、summary、summary_offset），磁盘事件一条不少；"
            "LLM 看到的是视图投影，审计或回放仍可读全部历史。",
            R("sdk/event/condenser.py:Condensation")),
        pit("Aider 的 --cache-prompts 默认就是开的，提示缓存是自动的。",
            "args.py 里 --cache-prompts 的默认值是 False；没开它时 <code>warm_cache()</code> 不会预热，"
            "并且历史被频繁改写（裁剪/压缩）时即便开了缓存也命中不了多少。",
            R("aider/args.py:get_parser")),
    ],
)
