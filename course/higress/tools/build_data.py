#!/usr/bin/env python3
"""人工讲解 + scan.py 事实 → assets/data.js；引用失效即构建失败。"""
import json
import os
from refs import FACTS, R, T, P, S, C

OUT = os.path.join(os.path.dirname(__file__), "..", "assets", "data.js")
M = FACTS["meta"]
MR = "plugins/wasm-go/extensions/model-router/main.go"
MM = "plugins/wasm-go/extensions/model-mapper/main.go"
AI = "plugins/wasm-go/extensions/ai-proxy/main.go"
PC = "plugins/wasm-go/extensions/ai-proxy/provider/provider.go"
FO = "plugins/wasm-go/extensions/ai-proxy/provider/failover.go"
RT = "plugins/wasm-go/extensions/ai-proxy/provider/retry.go"
CF = "plugins/wasm-go/extensions/ai-proxy/config/config.go"
RL = "plugins/wasm-go/extensions/ai-token-ratelimit/main.go"
AC = "plugins/wasm-go/extensions/ai-cache/main.go"
ACC = "plugins/wasm-go/extensions/ai-cache/core.go"
BS = "pkg/bootstrap/server.go"
IC = "pkg/ingress/config/ingress_config.go"
SV = "pkg/cmd/server.go"
ARS = C("backend/sdk/src/main/java/com/alibaba/higress/sdk/service/ai/AiRouteServiceImpl.java")
LPS = C("backend/sdk/src/main/java/com/alibaba/higress/sdk/service/ai/LlmProviderServiceImpl.java")
ARM = C("backend/sdk/src/main/java/com/alibaba/higress/sdk/model/ai/AiRoute.java")
AFC = C("backend/sdk/src/main/java/com/alibaba/higress/sdk/model/ai/AiRouteFallbackConfig.java")
FT = C("backend/sdk/src/main/resources/templates/envoyfilter-route-fallback.yaml")
HC = C("backend/sdk/src/main/java/com/alibaba/higress/sdk/constant/HigressConstants.java")


def P_(x): return dict(t="p", x=x)
def UL(x): return dict(t="ul", x=x)
def note(kind, x, loc=None): return dict(t="note", kind=kind, x=x + (f'<br><code>{loc}</code>' if loc else ""))
def f(loc, what): return dict(loc=loc, what=what)
def pit(wrong, right, loc=None): return dict(wrong=wrong, right=right, loc=loc)
def mp(name, note_text):
    q = P(name)
    return dict(name=name, default=q["default"], note=note_text, loc=q["loc"])
def cp(name, c, x, I=2, F=1, trap=False):
    q = P(name)
    return dict(n=name, d=q["default"], c=c, x=x, I=I, F=F, T=trap, loc=q["loc"])
def module(id, tag, title, lead, analogy, definition, purpose, files, params, flow, why, pitfalls):
    return dict(id=id, tag=tag, title=title, lead=lead, analogy=analogy, **{"def": definition},
                purpose=purpose, files=files, params=params, flow=flow, why=why, pitfalls=pitfalls)
def step(n, phase, actor, title, io, why, loc, fast=False, modes=None, fastNote=None):
    return dict(n=n, phase=phase, actor=actor, title=title, io=io, why=why, loc=loc,
                fast=fast, modes=modes or ["normal", "stream"], fastNote=fastNote)


m1 = module(
    "m1", "ARCHITECTURE", "整体架构：不是 AI Router 进程，而是控制面 + Envoy + Wasm",
    "先抓住边界：Higress 的 AI 路由能力主要落在 Gateway 内的 Wasm 插件回调里。Console/CRD 负责表达配置，Controller 负责监听与转换，xDS 负责下发，Envoy 才承载真实 HTTP 流量。",
    "把它想成机场：<b>Console 与 Kubernetes 资源是航班计划系统</b>，<b>Controller/xDS 是调度广播</b>，<b>Envoy 是跑道与塔台</b>，<b>model-router、ai-proxy 等 Wasm 插件是登机口工作人员</b>。工作人员会检查登机牌、换登机口，但他们不是一架独立的“AI Router 飞机”。",
    "数据面（Data Plane）处理每个请求；控制面（Control Plane）把期望配置转换成数据面可消费的配置。Proxy-Wasm 是宿主代理解埋 Wasm 插件的 ABI；xDS 是 Istio/Envoy 的配置发现协议族。当前 Helm 模板中 Controller Pod 有运行 higress serve 的 .Chart.Name 主容器和 discovery 容器，Gateway Pod 有 higress-gateway 容器。",
    [
        note("src", "Controller 的 NewServer 初始化 Kubernetes Client、xDS Server、HTTP Server、ConfigController、注册中心事件和认证器；启动时等待缓存同步后再启动 xDS 与 HTTP 服务。", R(BS+":NewServer")),
        note("src", "主仓库注册的 xDS 生成器覆盖 WasmPlugin、DestinationRule、EnvoyFilter、Gateway、VirtualService、ServiceEntry。", R(BS+":NewServer")),
        note("src", "AI 插件通过 wrapper.SetCtx 注册请求头、请求体、响应头、流式/普通响应体回调，并没有 main 函数中的服务循环。", R(AI+":init")),
        note("warn", "Envoy 主线程、worker 线程、Wasm VM 的完整线程模型不在这个 Go 仓库中实现；本课不凭经验写 worker 数或线程切换细节。Envoy 侧精确调度时序标为未在本仓库源码中确认。"),
    ],
    [f(R("cmd/higress/main.go:main"), "Controller 二进制入口"), f(R(SV+":getServerCommand"), "higress serve 命令与默认参数"),
     f(R(BS+":NewServer"), "控制面组件初始化与 xDS 生成器"), f(R(BS+":Start"), "缓存同步与服务启动顺序"),
     f(T("helm/core/templates/controller-deployment.yaml", '"serve"'), "Helm 中 .Chart.Name 主容器（args 含 serve）"),
     f(T("helm/core/templates/controller-deployment.yaml", "name: discovery"), "同一 Pod 的 discovery 容器"),
     f(T("helm/core/templates/_pod.tpl", "name: higress-gateway"), "Gateway 数据面容器"),
     f(R(AI+":init"), "ai-proxy 的 Proxy-Wasm 回调注册")],
    [mp("serve.grpcAddress", "Controller 默认 gRPC/xDS 监听地址；Helm 模板可覆盖"), mp("serve.httpAddress", "Controller HTTP 运维地址"),
     mp("serve.debug", "调试 HTTP API 开关，生产暴露面需要主动审视"), mp("wasm.target", "AI 插件本地构建的 Go 目标，不是 Linux ELF")],
    ["用户/Console 写入路由、Provider、WasmPlugin 等期望配置", "Controller 监听并转换 Ingress/Gateway/CRD 配置", "生成 xDS 资源并 ConfigUpdate 推送",
     "Gateway 中的 Envoy 按监听器、路由、过滤器链接收请求", "Wasm VM 执行 model-router / model-mapper / ai-proxy 回调", "请求按选定 Cluster 发往模型上游，响应再穿过滤链返回"],
    [note("infer", "控制面与数据面解耦的直接收益是配置更新不必把 AI 请求处理逻辑改成独立微服务；故障域与扩缩容边界也更清晰。这个动机是由部署与代码结构推得，并非源码注释原话。", R(BS+":NewServer")),
     note("src", "插件以声明式回调接入宿主，避免在 Go 代码里另起 socket server；请求暂停、恢复、替换正文通过 Proxy-Wasm host call 完成。", R(AI+":onHttpRequestHeader"))],
    [pit("Higress AI Router 是一个独立 Go 进程", "本课分析的模型路由是 Gateway 内 Wasm 插件；Controller 是另一套控制面进程。", R(MR+":init")),
     pit("Controller Pod 只有一个容器", "当前 Helm 模板明确列出 .Chart.Name 主容器（args 含 serve）与 discovery；不要把逻辑组件名误当成硬编码容器名。", T("helm/core/templates/controller-deployment.yaml", "name: discovery")),
     pit("主仓库能证明 Envoy 的 worker 线程数", "不能。部署参数和插件调用可核实，Envoy C++ 内部实现需另查对应上游 commit。")])

STEPS = [
    step(1, "进门", "Client → Envoy", "OpenAI / Claude 请求进入 Gateway", "POST /v1/chat/completions 或 /v1/messages + JSON → HTTP Connection Manager → 路由与过滤器链", "先把客户端协议、HTTP 路由、AI 插件三件事分开；路径稍后还会用于 API 类型识别。", R(AI+":getApiName"), True),
    step(2, "路由", "Controller 产物", "VirtualService / WasmPlugin 已生效", "Ingress/Gateway 配置 → VirtualService、DestinationRule、WasmPlugin 等 xDS 对象 → 当前路由的规则级插件配置", "IngressConfig 按资源类型调用转换函数；ai-proxy 还支持全局配置与路由级覆盖。", R(IC+":listFromIngressControllers"), True),
    step(3, "选模型", "model-router", "路径门控与请求体缓冲", ":path 去 query → 后缀匹配 → 设置请求体上限、移除 Content-Length → HeaderStopIteration", "只有启用后缀且有 body 才读 body；不满足时 DontReadRequestBody，避免无谓处理。", R(MR+":onHttpRequestHeaders"), True),
    step(4, "选模型", "model-router", "拒绝重复 model，再提取模型", "JSON body → DuplicateTopLevelMember(model) → gjson 读取 model；重复时 400 + ActionPause", "防止路由层取第一个字段、上游取最后一个字段而看到不同模型；这是安全边界，不只是格式校验。", R(MR+":handleJsonBody"), True),
    step(5, "选模型", "model-router", "自动路由或 provider/model 拆分", "model=higress/auto → 最后一条 user 文本 → 首个 Go 正则命中/defaultModel → 写 Header 与 body；普通模型则按配置写路由 Header", "正则规则按配置顺序，首个命中即返回；自动路由不是语义embedding分类器。", R(MR+":matchAutoRoutingRule"), True),
    step(6, "映射", "model-mapper（可选）", "模型名精确/前缀/默认映射", "原始 model → 精确匹配 → 排序后的前缀匹配 → * 默认映射 → x-higress-llm-model-final", "这是独立可选插件，不是 model-router 的下一步必执行；修改 Header 前调用 DisableReroute。", R(MM+":onHttpRequestHeaders"), False),
    step(7, "Provider", "ai-proxy", "确定活动 Provider", "全局 PluginConfig + 路由 override → providers + activeProviderId（或旧 provider）→ CreateProvider", "没有活动 Provider 时跳过正文处理；路由级配置从全局副本开始再覆盖。", R(CF+":Complete"), True),
    step(8, "协议", "ai-proxy", "识别 API，必要时 Claude → OpenAI", "URL path → ApiName；若 /v1/messages 且 Provider 不原生支持 → /v1/chat/completions + 标记响应回转", "协议转换有方向与状态：请求改成上游方言，响应必须再转回客户端方言。", R(AI+":onHttpRequestHeader"), True),
    step(9, "凭证", "Provider handler", "选择 API Token 并改写请求头", "可用 Token 列表 → 随机/亲和选择 → 保存原始 Host/Path/Auth → OnRequestHeaders", "ai-proxy 此时 DisableReroute；同时删除 Accept-Encoding，让上游不要返回插件无法检查的压缩响应。", R(AI+":onHttpRequestHeader"), True),
    step(10, "正文", "Provider handler", "自定义参数、模型映射与流式 usage", "原始 body → customSettings → modelMapping → OpenAI chat/completion 可注入 stream_options.include_usage=true → OnRequestBody", "Generic Provider 与禁用 usage 统计时不注入；保存原始 body 供可能的同 Provider 重试。", R(AI+":onHttpRequestBody"), True),
    step(11, "上游", "Envoy router → LLM", "按已选 Cluster 发出上游请求", "改写后的 Host/Path/Auth/body → 当前 Route Cluster → Provider HTTPS API", "插件改的是当前 HTTP stream；具体 Envoy C++ 发送与连接池内部不在本仓库，图中只画已证实边界。", R(AI+":onHttpRequestHeader"), True),
    step(12, "失败分支", "ai-proxy", "非 200 进入失败处理", "上游 status ≠ 200 → OnRequestFailed → 先按 failoverOnStatus 记录 Token，再按 retryOnStatus 决定是否重试", "失败治理入口在响应头阶段；非失败状态才重置连续失败计数。", R(FO+":OnRequestFailed"), True, ["failure"]),
    step(13, "失败分支", "retry + failover", "同 Provider 换 Token 重试 / 摘除恢复", "移除失败 Token → 剩余列表随机选 → RouteCluster.Post；耗尽则 Resume 原响应。失败计数到阈值摘除，健康检查或冷却恢复", "这是 API Token Retry/Failover，不等于跨 Provider 或跨模型 Fallback；重试响应会被缓冲。", R(RT+":sendRetryRequest"), True, ["failure"], "日志会把 token 写到 Debug 级日志的隐患也应纳入生产审查。"),
    step(14, "响应", "ai-proxy", "成功响应头处理并区分 JSON / SSE", "status=200 → 重置失败计数 → TransformResponseHeaders → Content-Type 判断：非 text/event-stream 才 BufferResponseBody", "SSE 是事件流，不能当一整份 JSON 等连接结束再解析。", R(AI+":onHttpResponseHeaders"), True),
    step(15, "普通回程", "TransformResponseBody", "完整 JSON 转换后返回", "上游 JSON → Provider 响应转换 → 可选 thinking 提升 → 可选 OpenAI→Claude → ReplaceResponseBody", "普通响应路径允许整体转换，但有 100 MiB 缓冲上限；错误日志另有更小限制。", R(AI+":onHttpResponseBody"), True, ["normal"]),
    step(16, "流式回程", "Streaming handlers", "逐 chunk 重组 SSE 事件并转换", "任意 byte chunk → ExtractStreamingEvents 缓冲半事件 → 每个 event 调 handler → 拼接输出 → [DONE]", "回调的 chunk 边界不等于 SSE event 边界；没有完整事件时返回空 bytes，等待后续数据。", R(AI+":onStreamingResponseBody"), True, ["stream"]),
]

m2 = module(
    "m2", "MAIN FLOW", "AI 请求主流程：16 步，分清路由、映射、代理与失败治理",
    "这是全课最重要的一节。先点“普通响应”走一遍，再切“SSE 流式”和“失败治理”。“快速”只缩短播放间隔，场景按钮负责过滤路径，都不代表真实插件被跳过。",
    "把请求当作国际包裹：<b>model-router 看收件城市</b>（选模型/写路由 Header），<b>model-mapper 改地址别名</b>（模型名映射），<b>ai-proxy 做海关翻译与换运单</b>（协议、Host、Path、Token、body）。包裹被退回时，<b>retry 是同一快递公司换一张运单重寄</b>，不是自动换国家、换公司。",
    "主链路由多个可独立配置的 Wasm 插件与 Envoy 路由共同组成，不是所有请求都启用所有插件。动画展示一条典型 OpenAI/Claude 请求路径；步骤 6 的 model-mapper 是可选旁支，失败步骤只在非 200 且配置匹配时发生。",
    [note("src", "model-router 的自动模型选择只使用最后一条 user 消息文本和 Go 正则；未命中用 defaultModel。", R(MR+":handleJsonBody")),
     note("comment", "重复 model 防护的注释原话指出：gjson 保留首个重复成员，而上游解析器可能保留最后一个，路由与实际上游模型会分叉。", T(MR, "gjson keeps the first occurrence")),
     note("src", "ai-proxy 非 200 先进入 OnRequestFailed；只有状态匹配 retryOnStatus 且 enabled 时才发起 RouteCluster 重试。", R(FO+":OnRequestFailed")),
     note("warn", "完整 Envoy 路由首次匹配、Header 修改后的 route re-calculation、不同插件优先级的全局执行顺序，需要结合实际 WasmPlugin/EnvoyFilter 配置与上游 Envoy 源码；本课不把一条典型配置误写成无条件时序。")],
    [f(R(MR+":handleJsonBody"), "模型提取、自动路由、重复字段拒绝"), f(R(MM+":onHttpRequestBody"), "独立模型映射实现"),
     f(R(AI+":onHttpRequestHeader"), "Provider、协议、凭证与请求头"), f(R(AI+":onHttpRequestBody"), "正文转换"),
     f(R(FO+":OnRequestFailed"), "非 200 的失败处理分叉"), f(R(AI+":onStreamingResponseBody"), "SSE 流式转换"),
     f(R(AI+":onHttpResponseBody"), "普通响应转换")],
    [mp("model-router.autoModel", "触发自动正则路由的特殊模型名"), mp("model-router.maxBodyBytes", "model-router 请求体缓冲上限"),
     mp("ai-proxy.maxBodyBytes", "ai-proxy 请求/普通响应缓冲上限"), mp("retry.maxRetries", "同一 Provider 的额外重试次数上限，不是跨模型次数"),
     mp("retry.timeout", "每次重试 HTTP 调用的超时，单位 ms")],
    ["输入：OpenAI/Claude HTTP 请求与已下发路由配置", "模型选择：安全解析 body → Header/模型名 → 可选自动路由/映射", "Provider：活动 Provider → ApiName → Token → Header/body 转换",
     "上游：Envoy Route Cluster → 模型服务", "成功：普通 JSON 整体转换，或 SSE 事件流增量转换", "失败：Token 状态记账 → 可选同 Provider 重试 → 成功直接响应/耗尽恢复原响应",
     "输出：客户端始终收到自己所用的协议方言，除非配置为 original 或无需转换"],
    [note("src", "请求头阶段在需要读 body 时返回 HeaderStopIteration，为后续 OnRequestBody 改 Host/Path/Body 留出机会。", R(AI+":onHttpRequestHeader")),
     note("src", "非 SSE 响应才整体 BufferResponseBody；SSE 走 streaming handler，按事件输出，这是内存与首字节延迟上的结构性差异。", R(AI+":checkStream")),
     note("infer", "把路由选择与协议适配拆成不同插件，可以分别复用“只按模型分流”和“只做上游代理”的能力；这是按插件边界归纳的设计动机。", R(MR+":init"))],
    [pit("model-router、model-mapper、ai-proxy 是同一个插件的三个函数", "它们是三个独立插件入口，可分别配置；ai-proxy 内部也有 modelMapping，但语义发生在 Provider 适配层。", R(MM+":init")),
     pit("chunk 就是一条 SSE data 事件", "不是。网络/Wasm chunk 可切在任意字节，代码先 ExtractStreamingEvents 再处理完整事件。", R(AI+":onStreamingResponseBody")),
     pit("retryOnFailure 会跨 Provider 切换模型", "当前实现使用同一个 activeProvider 和 RouteCluster，只从剩余 API Token 中选择。", R(RT+":sendRetryRequest"))])

m3 = module(
    "m3", "CONFIG & STORAGE", "配置存储：Console 写 Kubernetes 资源，Controller 转换并经 xDS 下发",
    "要排障先问“配置现在在哪一层”：Console 的 AI Route/Provider 输入、Kubernetes 中的 ConfigMap/Route/WasmPlugin、Controller 的转换结果、Gateway 实际收到的插件配置，是不同观察点。",
    "像装修：Console 是设计台，Kubernetes 资源是签字的设计图，Controller 内存是施工深化图，xDS 是发给现场工人的工单，Wasm PluginConfig 是工人手里的施工卡。只改设计台而图纸或工单没更新，现场行为不会按预期改变。",
    "持久化由 Kubernetes API 对象承担。Console SDK 把 AI Route 持久化为带 AI Route 标签的 ConfigMap，同时生成 Route 和相关 Wasm 插件资源；Provider 保存到全局 ai-proxy 的 providers，并按上游 Service 写 activeProviderId。Controller 再监听、转换并推送 xDS。",
    [note("src", "IngressConfig.List 支持 Gateway、VirtualService、DestinationRule、EnvoyFilter、ServiceEntry、WasmPlugin，其他类型直接返回 nil。", R(IC+":List")),
     note("src", "配置变化构造 Full:true 的 model.PushRequest 并调用 xdsServer.ConfigUpdate。", T(BS, "ConfigUpdate(")),
     note("src", "Console 的 AI Route add/update 都先写 Route、模型路由、模型映射、统计和可选 Fallback 资源，再分别 create/replace AI Route ConfigMap。", R(ARS+":add")+"；"+R(ARS+":update")),
     note("src", "Provider save 更新全局 ai-proxy 的 providers，并为对应上游 Service 创建或保留 activeProviderId=Provider 名的 Service 级配置。", R(LPS+":save")),
     note("src", "更新 Provider 时先 mergeExistedSecrets，再 normalizeTokens，避免更新表单未回传的敏感配置被直接清空。", R(LPS+":mergeExistedSecrets")+"；"+R(LPS+":normalizeTokens")),
     note("src", "ai-proxy 新配置遍历 providers 并按 activeProviderId 选择；旧单个 provider 分支仍兼容且提前 return。", R(CF+":FromJson"))],
    [f(R(ARS+":writeAiRouteResources"), "AI Route → Route 与模型相关插件资源"),
     f(R(ARS+":add"), "AI Route ConfigMap 创建"), f(R(ARS+":update"), "AI Route ConfigMap 替换"),
     f(R(LPS+":save"), "Provider 全局/Service 级 ai-proxy 配置"), f(R(LPS+":mergeExistedSecrets"), "敏感字段合并"),
     f(R(IC+":List"), "Controller 对 xDS 配置清单的输出"), f(R(IC+":listFromIngressControllers"), "Ingress 到目标资源的转换分派"),
     f(R(CF+":FromJson"), "providers/activeProviderId 与旧配置兼容"), f(R(CF+":Complete"), "Provider 实例化与 Failover 初始化")],
    [mp("provider.protocol", "对客户端暴露的协议族，默认 openai；original 表示保留原协议"),
     mp("console.singleUpstreamWeight", "Console 对单个 AI 上游自动补齐的权重；多上游需要自行分配"),
     mp("console.proxyNextUpstream", "Console AI Route 的 ProxyNextUpstream 默认构造参数，与 Wasm Token Retry 是不同层"),
     mp("serve.grpcAddress", "xDS 配置通道监听地址"), mp("serve.kubernetesApiQPS", "Controller 访问 Kubernetes API 的 QPS 限制"),
     mp("serve.kubernetesApiBurst", "Kubernetes Client 突发请求上限")],
    ["输入：Console AI Route / Provider，或 Ingress/Gateway API/WasmPlugin 等声明式资源",
     "Console：写 Route、model-router、model-mapper、统计与可选 Fallback 资源，再创建/替换 AI Route ConfigMap",
     "Console：Provider 写入全局 ai-proxy.providers，并按上游 Service 绑定 activeProviderId",
     "Controller watch 与 cache 同步，List(typ) 聚合内存对象，listFromIngressControllers 分派转换",
     "ConfigUpdate(Full PushRequest) 触发 xDS 生成与推送",
     "Gateway 装载 WasmPlugin 配置，parseGlobalConfig/parseOverrideRuleConfig 完成校验和 Provider 实例化"],
    [note("infer", "用声明式 Kubernetes 资源作事实源，可以复用 RBAC、审计、持久化与 GitOps，而不是为 AI Provider 再造一套控制面一致性协议。", R(IC+":List")),
     note("infer", "Console 把 Route、插件和 ConfigMap 的派生写入集中在服务层，减少用户手工维护多份资源时的漂移；这是依据调用结构归纳的动机。", R(ARS+":writeAiRouteResources")),
     note("src", "路由级覆盖先复制全局 PluginConfig，再解析局部 JSON，保证未覆盖项沿用全局值。", R(AI+":parseOverrideRuleConfig"))],
    [pit("AI Route 只保存成一份 ConfigMap，其它资源都是运行时自动猜出来的", "Console 在 ConfigMap 之外还显式写 Route、模型路由/映射、统计和可选 Fallback 资源。", R(ARS+":writeAiRouteResources")),
     pit("Provider 更新时没填敏感字段就应该被清空", "save 会先合并已有敏感配置并规范化 Token；实际是否修改应按字段分支判断。", R(LPS+":mergeExistedSecrets")),
     pit("Wasm Shared Data 就是 Provider 配置数据库", "不是。它在此用于 Token 列表、计数和租约等运行态；Provider 配置来自 PluginConfig。", R(FO+":initVariable")),
     pit("配置写入后 Gateway 一定已生效", "还需经过 Controller 转换、xDS 推送和 Gateway 应用；应逐层核对，而非只看 Kubernetes YAML。", T(BS, "ConfigUpdate(")),
     pit("provider.timeout 就是上游 LLM 请求总超时", "ProviderConfig 字段注释明确它目前只用于上下文信息获取，不影响实际转发的大模型请求。", T(PC, "并不影响实际转发大模型请求"))])

m4 = module(
    "m4", "PROTOCOLS", "对外协议栈：HTTP 路径识别、JSON/Multipart、普通响应与 SSE",
    "Higress 不是只认一个 /v1/chat/completions。当前 ai-proxy 同时维护路径后缀表和正则路径表，覆盖 OpenAI、Anthropic、Cohere、Qwen、Gemini 等 API 名称。",
    "像多语种前台：先看来宾拿的是哪种表格（URL/Content-Type），再决定要不要翻译（协议转换）；如果来宾要求逐句口译（SSE），就不能等整场演讲结束再一次翻译。",
    "ApiName 是插件内部对 API 能力的枚举；pathSuffixToApiName 处理固定后缀，pathPatternToApiName 处理带 ID 的动态路径。JSON 是常见正文，图片编辑等特定 API 可接受 multipart/form-data。",
    [note("src", "getApiName 先遍历固定后缀，再遍历正则；都未命中返回空字符串，请求头阶段随后跳过 path/body 处理。", R(AI+":getApiName")),
     note("src", "Claude Messages 在 Provider 不原生支持时改写成 OpenAI Chat Completions，并设置 needClaudeResponseConversion。", T(AI, "needClaudeResponseConversion", 2)),
     note("src", "multipart 只对 ImageEdit/ImageVariation 在 isSupportedRequestContentType 中放行。", R(AI+":isSupportedRequestContentType")),
     note("comment", "删除 Accept-Encoding 的注释原话：防止 LLM 返回压缩响应，使插件能正确检查或修改响应。", T(AI, "Always remove the Accept-Encoding"))],
    [f(R(AI+":getApiName"), "路径到 ApiName 的两级识别"), f(R(AI+":onHttpRequestHeader"), "Claude→OpenAI 请求协议转换"),
     f(R(AI+":convertResponseBodyToClaude"), "普通响应 OpenAI→Claude"), f(R(AI+":convertStreamingResponseToClaude"), "流式响应状态转换器"),
     f(R(MR+":onHttpRequestBody"), "model-router 的 JSON 与 multipart 分流"), f(R(AI+":checkStream"), "SSE 与普通响应的缓冲差异")],
    [mp("model-router.modelKey", "默认读取 JSON 的 model 字段，也可配置 gjson 路径"), mp("model-router.defaultHeader", "默认写出的模型路由 Header"),
     mp("ai-proxy.streamUsage", "OpenAI 流式 usage 自动注入值；有 Provider/API 前置条件"), mp("provider.protocol", "openai 或 original 的协议模式")],
    ["输入：URL path + Content-Type + Accept/客户端协议", "路径后缀或正则 → ApiName", "非 original 且 Claude 不支持时 → OpenAI 上游路径与转换标记",
     "请求体按 JSON/multipart 规则处理", "响应 Content-Type 分流：JSON 整体转换 / SSE 逐事件转换", "输出：客户端协议对应的 JSON 或 text/event-stream"],
    [note("src", "Claude 流式转换器保存在 HttpContext 中，跨 chunk 保持状态，而不是每个网络包新建一个无状态转换器。", R(AI+":convertStreamingResponseToClaude")),
     note("infer", "固定后缀优先、正则补充能同时覆盖常见静态 API 和带资源 ID 的路径，规则简单且易测试。", R(AI+":getApiName"))],
    [pit("stream=true 就证明响应一定是 SSE", "最终以响应 Content-Type 决定是否 BufferResponseBody；客户端意图和上游实际响应都要看。", R(AI+":checkStream")),
     pit("所有 multipart 请求都会被 ai-proxy 处理", "当前仅 ImageEdit/ImageVariation 通过该内容类型检查。", R(AI+":isSupportedRequestContentType")),
     pit("支持某 Provider 就等于支持所有 API", "Provider 能力由 ApiName、支持列表和 handler 共同决定；路径能识别不保证每个 Provider 都实现相同转换。", R(AI+":onHttpRequestHeader"))])

m5 = module(
    "m5", "EXECUTION ENGINE", "底层执行引擎：Proxy-Wasm 回调 + Provider 接口 + 有状态流转换",
    "这里的“执行引擎”不是模型推理引擎。Higress 不在这个插件里跑神经网络，而是执行请求/响应状态机：读 Host 数据、暂停/恢复 HTTP stream、改写内容、发起有限的外部 HTTP/Redis 调用。",
    "像 C 语言里的回调表：宿主 Envoy 在请求头、请求体、响应头、响应体等事件发生时才调用插件；Provider 接口像一组可选函数指针，某 Provider 实现了某个 handler，宿主就走对应扩展路径。",
    "wrapper.SetCtx 把配置解析与 HTTP 生命周期回调绑定。Provider 用类型断言判断是否实现 RequestHeadersHandler、RequestBodyHandler、StreamingResponseBodyHandler、StreamingEventHandler 等接口；gjson/sjson 用于 JSON 查询与改写。",
    [note("src", "ai-proxy 同时注册 ParseOverrideConfig、请求头/体和三种响应回调；这是整个 AI 代理状态机的入口表。", R(AI+":init")),
     note("src", "CreateProvider 从 providerInitializers 按 type 取 initializer，未知类型返回 error。", R(PC+":CreateProvider")),
     note("src", "请求体重试前保存 CtxRequestBody，之后 sendRetryRequest 再执行同一 Provider 的 transformRequestHeadersAndBody。", R(AI+":onHttpRequestBody")),
     note("warn", "Wasm runtime V8、Envoy worker 与 host call 的 C++ 实现不在本课程核对的 Go 文件中；示例 envoy.yaml 的 runtime 配置不能当作全部生产部署的唯一实现。")],
    [f(R(AI+":init"), "Wasm 回调注册表"), f(R(CF+":Complete"), "Provider 创建与运行态初始化"),
     f(R(PC+":CreateProvider"), "Provider 工厂"), f(R(AI+":onHttpRequestBody"), "请求体处理状态机"),
     f(R(AI+":onStreamingResponseBody"), "流式 handler 类型断言与事件输出"), f(R(RT+":createRetryClient"), "RouteCluster HTTP 客户端"),
     f(R(FO+":createHttpContext"), "健康检查用的合成 HttpContext")],
    [mp("ai-proxy.rebuildMaxMemBytes", "插件配置重建时 wrapper 的内存参数，不是请求 body 上限"), mp("ai-proxy.maxBodyBytes", "实际请求/普通响应体缓冲限制"),
     mp("retry.timeout", "重试 host call 超时"), mp("failover.casMaxRetries", "Shared Data CAS 冲突时的重试上限")],
    ["宿主事件 → wrapper 回调 → 当前 PluginConfig", "活动 Provider → Go interface 类型断言选择 handler", "host call 读写 Header/body/context 或暂停 stream",
     "普通 body 一次性转换；streaming body 由 handler/event 接口增量处理", "外部 HTTP retry/health check 通过 wrapper client 异步回调", "输出新的 Header/body 或 SendHttpResponse/Resume"],
    [note("infer", "可选接口让不同 Provider 只实现自己真正需要的协议转换，公共状态机留在 ai-proxy，避免每个 Provider 复制完整生命周期。", R(AI+":onStreamingResponseBody")),
     note("src", "流式事件转换支持一个输入 event 产生多个 outputEvents，并按顺序写回 HTTP 文本。", R(AI+":onStreamingResponseBody"))],
    [pit("Wasm 插件里执行模型推理", "这里做的是网关协议与治理，不是张量计算；模型在上游 Provider。", R(PC+":CreateProvider")),
     pit("100 MiB 与 200 MiB 是同一个限制", "前者是 HTTP body 缓冲；后者传给 WithRebuildMaxMemBytes，作用域不同。", P("ai-proxy.rebuildMaxMemBytes")["loc"]),
     pit("健康检查复用了原始客户端请求上下文", "它创建新的 CommonHttpCtx，并从 Shared Data 还原 endpoint，再构造探测请求。", R(FO+":createHttpContext"))])

m6 = module(
    "m6", "FAST PATHS", "高性能路径：真正有效的是少读 body、少缓冲、可选缓存与批量 Redis",
    "不写“性能高”这种空话。源码能支持的只有具体机制：无需处理时跳过 body、SSE 不整体缓冲、自动路由用预编译正则、缓存命中直接本地响应、限流把多规则合并到 Lua 调用。没有 benchmark 就不写提升百分比。",
    "像高速公路：<b>最省时间的是不必下高速</b>（无 body/无 handler 直接跳过），其次是<b>不把所有货车堵在终点称重</b>（SSE 边到边处理），再才是<b>走缓存专用出口</b>。但专用出口有认证、一致性和正确性成本。",
    "快路径是减少工作与内存占用的条件分支，不等于关闭安全检查。ai-cache 是可选插件，命中时 SendHttpResponse，miss 时 ResumeHttpRequest；它不是 ai-proxy 自动内置的透明缓存。",
    [note("src", "无活动 Provider 时 ai-proxy 调 DontReadRequestBody 并继续；路径不支持时也跳过 path/body 处理。", R(AI+":onHttpRequestHeader")),
     note("src", "checkStream 仅在响应不是 text/event-stream 时开启完整响应缓冲。", R(AI+":checkStream")),
     note("src", "model-router 配置解析阶段 regexp.Compile，请求阶段只执行 Pattern.MatchString。", R(MR+":parseConfig")),
     note("src", "ai-cache 命中时直接 SendHttpResponseWithDetail；未命中且无后续语义搜索时 ResumeHttpRequest。", R(ACC+":processCacheHit")),
     note("src", "ai-token-ratelimit 一次 Eval 检查多个规则，响应阶段另一个多键脚本批量 INCRBY。", R(RL+":onHttpRequestHeaders"))],
    [f(R(MR+":onHttpRequestHeaders"), "不需要 body 时跳过的入口"), f(R(AI+":checkStream"), "避免 SSE 全量缓冲"),
     f(R(MR+":parseConfig"), "正则预编译"), f(R(AC+":onHttpRequestBody"), "缓存 key 生成与查询暂停点"),
     f(R(ACC+":handleCacheResponse"), "命中/未命中/语义搜索分叉"), f(R(RL+":onHttpRequestHeaders"), "多规则单次 Redis Eval")],
    [mp("cache.maxBodyBytes", "AI 缓存请求与非流式响应缓冲上限"), mp("ratelimit.responseBufferBytes", "普通 JSON usage 统计的响应缓冲上限"),
     mp("ai-proxy.maxBodyBytes", "防止转换缓冲无限增长，但大限制本身不等于零拷贝"), mp("model-router.rebuildMaxMemBytes", "配置重建内存参数，勿当吞吐调优旋钮")],
    ["无 Provider/不支持路径/无 body → 不读 body，直接 Continue", "需要转换且响应为 SSE → 不 BufferResponseBody，逐 chunk 处理",
     "自动路由 → 配置加载时编译正则，请求时顺序匹配", "启用 ai-cache 且认证 consumer 存在 → 精确缓存查询，命中直接 200；可继续语义搜索",
     "启用 Token 限流 → 请求阶段单次多读检查，响应阶段按 usage 批量累加"],
    [note("src", "ai-cache 没有认证 consumer 会跳过缓存，避免把客户端伪造身份当缓存命名空间；命中结果也按 consumer 隔离。", R(AC+":onHttpRequestHeaders")),
     note("infer", "合并 Redis 多键脚本主要减少往返与多规则编排开销；真实收益取决于网络、规则和 Redis，当前源码没有性能数字。", R(RL+":onHttpRequestHeaders"))],
    [pit("开启 ai-cache 总是更快", "未命中还要查询缓存，语义缓存还可能调用 embedding 与向量库；只有命中且结果正确才形成捷径。", R(ACC+":performSimilaritySearch")),
     pit("SSE 插件完全不缓冲任何数据", "它不缓冲整份响应，但 ExtractStreamingEvents/转换器会保留不完整事件和协议状态。", R(AI+":convertStreamingResponseToClaude")),
     pit("把 body limit 调大就是性能优化", "它只是允许更大请求/响应被处理，可能增加内存压力；不是加速开关。", P("ai-proxy.maxBodyBytes")["loc"])])

m7 = module(
    "m7", "QOS & RECOVERY", "QoS、限流、重试与调度：Token 治理和可选跨路由 Fallback 是两条链",
    "AI 请求治理至少要区分五种动作：限流拒绝、Token 记账摘除、同 Provider 的 Wasm Retry、Console AI Route 的 ProxyNextUpstream、custom_response 跨路由 Fallback。它们的触发点、状态与风险完全不同。",
    "像店铺限流与售后：<b>门口限流</b>控制进店人数；<b>Token Failover</b>是把失效会员卡暂时收走；<b>Wasm Retry</b>是同一店铺换张卡再结账；<b>ProxyNextUpstream</b>是路由层换上游；<b>Fallback</b>才是按专用 Header 换到另一条备用路线。不能用一个机制证明另一个已启用。",
    "ai-token-ratelimit 用 Redis 窗口统计 Token；ai-proxy 用 Shared Data + CAS 管理 Token，用 RouteCluster 做同 Provider 重试。Console 在 Fallback 启用且有备用上游时生成 fallback Route 与路由级 EnvoyFilter，通过 custom_response RedirectPolicy 和 x-higress-fallback-from 进入备用路由。",
    [note("src", "请求阶段 Redis 脚本读取 threshold/current/ttl，current > threshold 才拒绝；响应阶段按实际 Token usage 累加，因此不是简单的请求数限流。", R(RL+":onHttpRequestHeaders")),
     note("src", "per-IP 规则无法得到可信客户端 IP 时 fail closed，拒绝请求，避免畸形 real-IP 绕过限流。", T(RL, "Fail closed")),
     note("src", "Token 失败处理先于 Retry 判断；重试耗尽通过 ResumeHttpResponse 返回原响应流程。", R(FO+":OnRequestFailed")),
     note("comment", "重试响应会被缓冲：OnRequestFailed 日志原话为“retry response will be bufferd”。", T(FO, "retry response will be bufferd")),
     note("src", "主仓库 Helm 只 INSERT_FIRST 注册全局 custom_response；Console 的路由级模板才给出 RedirectPolicy 和具体匹配路由。两者必须组合理解。", T("helm/core/templates/fallback-envoyfilter.yaml", "operation: INSERT_FIRST")+"；"+T(FT, "RedirectPolicy")),
     note("src", "writeAiRouteFallbackResources 在 Fallback 未启用或没有上游时删除备用资源；启用后创建带 FALLBACK_FROM_HEADER 等值匹配的备用 Route，并写入路由级 EnvoyFilter。", R(ARS+":writeAiRouteFallbackResources")),
     note("src", "RANDOM 分支把备用上游权重都设为 1；SEQUENCE 分支只取列表第一个上游。这里描述的是资源生成逻辑，不额外推断运行期调度算法。", R(ARS+":writeAiRouteFallbackResources"))],
    [f(R(RL+":onHttpRequestHeaders"), "请求阶段限流检查"), f(R(RL+":onHttpResponseBody"), "普通响应 Token usage 入账"),
     f(R(FO+":SetApiTokensFailover"), "定时健康检查、冷却恢复与 VM 租约"), f(R(RT+":retryCall"), "重试成功、继续重试与耗尽分支"),
     f(R(ARS+":writeAiRouteFallbackResources"), "Console 可选 Fallback Route/Header/EnvoyFilter 生成"),
     f(R(AFC+":validate"), "Fallback 策略、上游与响应码校验"), f(T(FT, "max_internal_redirects:"), "具体 RedirectPolicy 默认值"),
     f(T("helm/core/templates/fallback-envoyfilter.yaml", "operation: INSERT_FIRST"), "全局 custom_response 插入点")],
    [mp("failover.failureThreshold", "连续失败达到该阈值后摘除 Token"), mp("failover.healthCheckInterval", "健康检查/冷却扫描周期，单位 ms"),
     mp("failover.onStatus", "触发 Token Failover 的原始响应状态正则"), mp("retry.onStatus", "触发同 Provider Retry 的状态正则"),
     mp("console.proxyNextUpstream", "Console AI Route 的默认路由级重试配置，不是 retry.go 的配置"),
     mp("console.fallback.defaultStrategy", "Fallback 已启用且策略为空时，Console 填 RANDOM"),
     mp("console.fallback.maxInternalRedirects", "Console 模板的最大内部重定向次数"), mp("console.fallback.maxRequestBytes", "重定向读取原始请求体的字节上限"),
     mp("console.fallback.defaultResponseCodes", "模板空值兜底；但已启用 Fallback 的 SDK validate 要求 responseCodes 非空"),
     mp("console.fallback.onlyRedirectUpstreamCode", "false 表示网关自身产生的匹配状态码也可进入重定向"),
     mp("ratelimit.redisPrefix", "Token 限流 Redis key 前缀；规则名 hash tag 保证 Cluster slot")],
    ["请求命中限流规则 → Redis 读窗口状态 → 超限拒绝/未超限 Resume", "上游返回 usage → 普通 JSON 或 SSE 提取 Token → Redis INCRBY 记账",
     "上游非 200 → 匹配 failoverOnStatus 时增加连续失败计数/必要时摘除", "匹配 retryOnStatus 且启用 → 同 Provider 剩余 Token 重试 → 成功 SendHttpResponse / 耗尽 Resume",
     "后台 Tick → VM 租约选主 → 冷却到期恢复或健康检查成功恢复",
     "Console 已启用 Fallback 且有上游 → 备用 Route 以 x-higress-fallback-from=原 Route 名匹配，路由级 EnvoyFilter 写 RedirectPolicy",
     "响应码匹配 → custom_response 按原 URI/body 内部重定向并添加请求/响应 Fallback Header → 备用 Route；外部防伪与原始 Auth 传播仍需结合实际部署验证"],
    [note("src", "健康检查只有拿到 VM 租约的 Wasm VM 执行，租约避免多个 VM 重复探测；Shared Data 修改使用 CAS。", R(FO+":SetApiTokensFailover")),
     note("src", "所有 Token 都不可用但有不可用列表时，当前实现会随机选一个不可用 Token 兜底，而不是必然返回“无 Token”。", R(FO+":GetGlobalRandomToken")),
     note("infer", "Console 同时生成备用 Route、Header 匹配和 RedirectPolicy，能把跨路由 Fallback 所需的关联资源放在同一入口维护；这是按写入结构归纳的设计动机。", R(ARS+":writeAiRouteFallbackResources")),
     note("warn", "Shared Data 在多个 Gateway Pod 副本间是否全局一致，未由本仓库这些调用证明；不要把 VM/宿主内共享误写成跨副本强一致存储。"),
     note("warn", "本课确认了 Console 的可选实现，不等于证明每个部署都使用 Console、都启用 AI Route Fallback，或外部客户端不能伪造 Fallback Header。")],
    [pit("4xx/5xx 默认都会执行 Wasm Retry", "只有 retryOnFailure.enabled 且状态匹配才重试；默认状态正则列表不等于默认启用。", R(RT+":FromJson")),
     pit("ProxyNextUpstream、retryOnFailure 和 Fallback 是同一个开关", "三者分别位于 Console 路由配置、Wasm Provider 重试和 custom_response 内部重定向，必须分别检查。", R(ARS+":fillDefaultValues")+"；"+R(RT+":FromJson")),
     pit("模板允许 responseCodes 留空，所以 Console 启用 Fallback 时也总能留空", "模板有空值兜底，但 AiRouteFallbackConfig.validate 在 enabled=true 时明确拒绝空 responseCodes。", R(AFC+":validate")),
     pit("SEQUENCE 会把所有备用上游同时写入同一条路由", "当前 Console 分支只取备用列表第一个；RANDOM 才把所有项权重设为 1。", R(ARS+":writeAiRouteFallbackResources")),
     pit("主仓库注册了 custom_response，所以默认跨模型 Fallback 已完成", "还需要 Console 生成的路由级 RedirectPolicy、备用 Route 和 Header 匹配；未启用时相关备用资源会删除。", R(ARS+":writeAiRouteFallbackResources")),
     pit("Failover 会立即永久删除 Token", "它会进入 unavailable 列表，可通过健康检查或 cooldownDuration 恢复；配置更新还会重置相关 Shared Data。", R(FO+":SetApiTokensFailover")),
     pit("所有 Token 不可用就拒绝请求", "源码存在随机使用 unavailable Token 的兜底分支，运维上必须知道这个可用性优先选择。", R(FO+":GetGlobalRandomToken"))])

m8 = module(
    "m8", "CLI & OPERATIONS", "CLI 与运维入口：沿配置链和请求链定位，而不是只看 Pod Running",
    "运维要回答两个问题：配置是否到了 Gateway？请求究竟在哪一步被改写、拒绝或重试？Controller 的 /ready 与 watcherStatus 只能回答前一个问题的一部分。",
    "像排查物流：仓库接单不等于货车已经到货。先看设计图是否入库（Kubernetes），再看工单是否发出（xDS），最后看包裹轨迹（Envoy/Wasm 日志、响应 Header、上游状态）。",
    "higress serve 是 Controller 入口，默认同时有 gRPC 与 HTTP 地址。HTTP 服务注册 /ready 和 /registry/watcherStatus；Gateway 的 Envoy admin/指标取决于具体部署配置，不能与 Controller 端口混用。",
    [note("src", "serve 命令启动顺序为 NewServer → Start → 等待停止信号 → 等待组件退出。", R(SV+":getServerCommand")),
     note("src", "HTTP 服务注册 /ready 与 /registry/watcherStatus。", T(BS, '"/registry/watcherStatus"')),
     note("src", "上游错误日志包含 provider、apiName、status、request_id、原始/最终 model、是否截断和正文；正文最多保留设定字节并转义换行。", R(AI+":logUpstreamErrorResponse")),
     note("warn", "Debug 默认 true 是源码默认，不代表应在不可信网络直接开放调试端口；生产暴露需结合监听地址、容器端口和网络策略审查。", P("serve.debug")["loc"])],
    [f(R("cmd/higress/main.go:main"), "进程入口"), f(R(SV+":getServerCommand"), "serve 参数注册与启动"),
     f(R(BS+":initHttpServer"), "Controller HTTP 运维服务"), f(R(BS+":Start"), "缓存同步与就绪顺序"),
     f(R(AI+":logUpstreamErrorResponse"), "结构化上游错误日志"), f(R(AI+":errorResponseBodyForLog"), "错误正文截断与转义")],
    [mp("serve.httpAddress", "Controller HTTP 地址，默认 :8888"), mp("serve.certHttpAddress", "自动 HTTPS 相关 HTTP 地址"),
     mp("serve.gatewayHttpPort", "Controller 需要知道的 Gateway HTTP 端口"), mp("serve.gatewayHttpsPort", "Gateway HTTPS 端口"),
     mp("serve.enableAutomaticHttps", "自动 HTTPS 默认关"), mp("ai-proxy.errorBufferBytes", "上游错误响应日志读取缓冲"),
     mp("ai-proxy.errorLogBytes", "真正写入日志的最大正文字节数")],
    ["kubectl 查看期望资源与事件", "Controller /ready 与 /registry/watcherStatus 检查启动和 watcher 状态", "xDS/实际 WasmPlugin 配置核对活动 Provider、路由覆盖与插件优先级",
     "Gateway/Wasm 日志按 apiName、provider、status、model、request_id 追踪", "错误响应正文按 64 KiB 缓冲、16 KiB 日志截断，注意敏感数据与 Token Debug 日志"],
    [note("infer", "分层排障比笼统重启有效：配置未下发、路由未命中、插件拒绝、上游失败和响应转换错误发生在不同边界。", R(AI+":onHttpResponseHeaders")),
     note("src", "errorResponseBodyForLog 使用 ToValidUTF8 与换行转义，避免非法 UTF-8 和原始多行正文直接破坏日志行结构。", R(AI+":errorResponseBodyForLog"))],
    [pit(":15051 是客户端调用 LLM 的端口", "它是 Controller gRPC/xDS 地址；客户端流量进入 Gateway 监听端口。", P("serve.grpcAddress")["loc"]),
     pit("上游错误日志一定包含完整响应", "普通错误日志有 64 KiB 读取缓冲与 16 KiB 正文截断，并带 body_truncated 标记。", R(AI+":errorResponseBodyForLog")),
     pit("看到 Pod Ready 就证明 AI 请求成功", "Ready 只覆盖控制面就绪的一部分，仍需验证 Gateway 配置和真实上游请求。", R(BS+":Start"))])

m9 = module(
    "m9", "BUILD & DEBUG", "构建、测试与调试：Go 源码如何变成 plugin.wasm",
    "AI 插件不是直接编译成 macOS/Linux 可执行文件运行。plugins/wasm-go/Makefile 的 local-build 明确设置 GOOS=wasip1、GOARCH=wasm、-buildmode=c-shared；容器构建则输出 plugin.wasm/OCI 镜像。",
    "像把 C 程序交叉编译到另一台机器：源码还是 Go，但目标 ABI、系统调用和宿主都变了。你不能把生成的 Wasm 当成普通 ./main 运行；它需要 Envoy 的 Proxy-Wasm 宿主。",
    "WASI（WebAssembly System Interface）提供受限系统接口；Proxy-Wasm 提供代理解生命周期 host call。当前 Makefile 可用标准 Go 构建，也保留 TinyGo builder 版本参数，两者不能混为同一条命令。",
    [note("src", "local-build 在插件目录执行 GOOS=wasip1 GOARCH=wasm go build -buildmode=c-shared -o ./main.wasm .", T("plugins/wasm-go/Makefile", "GOOS=wasip1 GOARCH=wasm")),
     note("src", "默认 build 通过 Docker BuildKit 构建并向插件目录输出 plugin.wasm；build-image/build-push 用于 OCI 分发。", T("plugins/wasm-go/Makefile", "output wasm file")),
     note("src", "ai-proxy 有 main_test、parse_config_test、streaming_matrix_test，Provider 还有 retry/failover 等测试，可优先跑窄包测试而非全仓。", "plugins/wasm-go/extensions/ai-proxy/*_test.go"),
     note("comment", "WAF 的 mage.go 标有 //go:build ignore，表示常规包构建排除该 Mage 入口；它不是 ai-proxy 的条件编译开关。", "plugins/wasm-go/extensions/waf/mage.go://go:build ignore"),
     note("warn", "本课程核对的 model-router/model-mapper/ai-proxy 文件没有 go:build 条件分支；因此实际行为差异主要来自 JSON 配置和 Provider 类型断言，而不是某个隐藏 #ifdef。")],
    [f(T("plugins/wasm-go/Makefile", "local-build:"), "本机 Wasm 交叉编译"), f(T("plugins/wasm-go/Makefile", "build-image:"), "插件 OCI 镜像构建"),
     f(T("plugins/wasm-go/Makefile", "local-run:"), "本地 Envoy 调试入口"), f(R(AI+":parseGlobalConfig"), "配置解析/Validate/Complete 调试点"),
     f(R(AI+":onStreamingResponseBody"), "流式转换调试点"), f(R(RT+":retryCall"), "重试状态调试点")],
    [mp("wasm.goVersion", "Wasm builder 的 Go 版本参数"), mp("wasm.tinygoVersion", "builder 的 TinyGo 版本参数；local-build 当前用 go build"),
     mp("wasm.target", "本地构建实际目标"), mp("ai-proxy.rebuildMaxMemBytes", "配置重建内存参数，不是 Go 编译参数")],
    ["修改/选择 PLUGIN_NAME 与 PLUGIN_ROOT", "go test 跑目标插件和 Provider 测试", "local-build 生成 main.wasm 或 Docker build 输出 plugin.wasm",
     "local-run 生成配置并启动 envoy --concurrency 0 --log-level info --component-log-level wasm:debug", "用真实普通/SSE/错误响应验证 Header、body 和状态转换", "发布 OCI 镜像后由 WasmPlugin 引用，不靠把 .go 文件挂进 Gateway"],
    [note("src", "local-run 的 --concurrency 0 是本地调试命令参数，不应被读成生产 Gateway 的默认 worker 配置。", T("plugins/wasm-go/Makefile", "--concurrency 0")),
     note("infer", "先跑目标包测试再做 Hexo/页面事实构建，能分别发现源码行为回归和教程引用漂移；两类检查不能互相替代。")],
    [pit("main() {} 说明插件什么也没做", "真正入口是 init() 中的 wrapper.SetCtx；宿主按 ABI 调用回调。", R(AI+":init")),
     pit("TinyGo 参数意味着 local-build 永远使用 TinyGo", "当前 local-build 明确执行 go build；TinyGo 版本主要服务于 builder 镜像构建。", T("plugins/wasm-go/Makefile", "local-build:")),
     pit("go:build ignore 会改变 ai-proxy 功能", "它出现在 WAF Mage 构建入口等其他文件；本课核心 AI 文件没有此条件编译。")])

MODULES = [m1, m2, m3, m4, m5, m6, m7, m8, m9]

PARAMS = [
    cp("model-router.modelKey", "model-router", "JSON 中读取模型名的 gjson 路径；嵌套路径与顶层重复字段检查边界不同。", 3, 2, True),
    cp("model-router.defaultHeader", "model-router", "默认模型路由 Header；后续路由必须实际匹配它才有意义。", 3, 2, True),
    cp("model-router.autoModel", "model-router", "触发最后 user 消息 + 正则自动选模型的特殊值。", 3, 2),
    cp("model-router.maxBodyBytes", "model-router", "读取模型前的 body 缓冲上限；大请求需同时评估内存。", 3, 1),
    cp("model-router.rebuildMaxMemBytes", "model-router", "配置重建内存参数，不是 body limit。", 1, 0, True),
    cp("model-mapper.modelToHeader", "model-mapper", "映射结果 Header，默认带 final；与 model-router 默认 Header 不同。", 3, 2, True),
    cp("model-mapper.modelKey", "model-mapper", "映射插件读取的模型字段。", 2, 1),
    cp("ai-proxy.maxBodyBytes", "ai-proxy", "请求和普通响应转换的缓冲上限；已知 Content-Length 超限可 413。", 3, 2, True),
    cp("ai-proxy.errorBufferBytes", "ai-proxy", "错误响应为日志读取时的缓冲上限。", 2, 1),
    cp("ai-proxy.errorLogBytes", "ai-proxy", "实际写入日志的错误正文截断长度，敏感信息仍需单独治理。", 2, 2),
    cp("ai-proxy.rebuildMaxMemBytes", "ai-proxy", "wrapper 配置重建参数，不要与 100 MiB body limit 混淆。", 1, 0, True),
    cp("ai-proxy.streamUsage", "ai-proxy", "适用 OpenAI 流式请求自动写 include_usage，影响 Token 统计能力。", 3, 2, True),
    cp("provider.protocol", "provider", "openai 与 original 决定对外协议转换策略。", 3, 2, True),
    cp("provider.timeout", "provider", "单位 ms；注释明确目前只用于上下文获取，不是实际上游 LLM 总超时。", 2, 1, True),
    cp("failover.failureThreshold", "failover", "连续失败到阈值才摘除 Token。", 3, 2),
    cp("failover.successThreshold", "failover", "健康检查恢复成功阈值。", 2, 1),
    cp("failover.healthCheckInterval", "failover", "后台 Tick 周期，单位 ms，也驱动冷却扫描。", 3, 2),
    cp("failover.healthCheckTimeout", "failover", "健康检查 host call 超时，单位 ms。", 2, 2),
    cp("failover.onStatus", "failover", "状态正则列表；默认值不代表 failover 已启用。", 3, 2, True),
    cp("failover.casMaxRetries", "failover", "Shared Data CAS 写冲突重试上限。", 2, 0),
    cp("retry.maxRetries", "retry", "同 Provider 剩余 Token 的额外重试次数。", 3, 2, True),
    cp("retry.timeout", "retry", "重试调用超时，单位 ms；重试响应会缓冲。", 3, 2),
    cp("retry.onStatus", "retry", "原始响应状态匹配后才进入 Retry。", 3, 2, True),
    cp("ratelimit.responseBufferBytes", "ai-token-ratelimit", "普通 JSON usage 提取所需响应缓冲。", 2, 1),
    cp("ratelimit.redisPrefix", "ai-token-ratelimit", "Redis key 前缀，规则名使用 hash tag 适配 Cluster。", 2, 1),
    cp("cache.maxBodyBytes", "ai-cache", "缓存插件请求/普通响应体上限；命中路径直接响应。", 2, 1),
    cp("serve.httpAddress", "controller", "Controller HTTP 运维监听地址。", 2, 2),
    cp("serve.certHttpAddress", "controller", "自动 HTTPS 相关 HTTP 地址。", 1, 1),
    cp("serve.grpcAddress", "controller", "xDS/gRPC 地址，不是客户端 LLM 入口。", 3, 2, True),
    cp("serve.debug", "controller", "调试 API 开关，默认 true 带来暴露面审查要求。", 3, 2, True),
    cp("serve.kubernetesApiQPS", "controller", "Kubernetes API Client QPS。", 2, 1),
    cp("serve.kubernetesApiBurst", "controller", "Kubernetes API 突发额度。", 2, 1),
    cp("serve.gatewayHttpPort", "controller", "Gateway HTTP 端口配置。", 2, 1),
    cp("serve.gatewayHttpsPort", "controller", "Gateway HTTPS 端口配置。", 2, 1),
    cp("serve.enableAutomaticHttps", "controller", "自动 HTTPS 开关，默认关。", 2, 1),
    cp("wasm.goVersion", "build", "Wasm builder 的 Go 版本。", 1, 1),
    cp("wasm.tinygoVersion", "build", "builder 的 TinyGo 版本，不等于 local-build 使用 TinyGo。", 1, 1, True),
    cp("wasm.target", "build", "本地 go build 的 WASI/Wasm 目标。", 2, 1, True),
    cp("console.proxyNextUpstream", "console", "AI Route 默认的路由级 ProxyNextUpstream 构造参数；与 Wasm Token Retry 分层。", 3, 2, True),
    cp("console.fallback.defaultStrategy", "console-fallback", "已启用 Fallback 且策略为空时填 RANDOM；未启用不会因此自动开启。", 3, 2, True),
    cp("console.singleUpstreamWeight", "console", "单个上游自动补权重 100；AiRoute.validate 要求主上游权重总和为 100。", 2, 1),
    cp("console.fallback.randomWeight", "console-fallback", "RANDOM 资源生成分支把每个备用上游权重改为 1。", 1, 0, True),
    cp("console.fallback.header", "console-fallback", "备用 Route 等值匹配与 RedirectPolicy 添加的专用 Header。", 3, 1, True),
    cp("console.fallback.maxInternalRedirects", "console-fallback", "限制 custom_response 内部重定向次数，防止无界回退。", 3, 1, True),
    cp("console.fallback.maxRequestBytes", "console-fallback", "为重定向保留原始请求体的上限；大正文需要评估内存与可重放性。", 3, 2, True),
    cp("console.fallback.defaultResponseCodes", "console-fallback", "模板空值兜底为 4xx/5xx；已启用 Fallback 的 Java validate 仍要求非空。", 3, 2, True),
    cp("console.fallback.useOriginalRequestUri", "console-fallback", "内部重定向使用原始 URI，而非把备用路径当成新客户端路径。", 2, 1),
    cp("console.fallback.useOriginalRequestBody", "console-fallback", "内部重定向使用原始请求体；与 maxRequestBytes 共同约束。", 3, 1, True),
    cp("console.fallback.keepOriginalResponseCode", "console-fallback", "false 表示保留新请求响应码，而不是最初失败响应码。", 2, 1, True),
    cp("console.fallback.onlyRedirectUpstreamCode", "console-fallback", "false 使网关本地产生的匹配状态码也可进入重定向，需审查限流等交互。", 3, 2, True),
]

CRITERIA = [
    dict(k="影响大（I=3）", x="会改变模型/Provider 选择、请求是否接受、正文内存、重试与凭证等核心行为；排障时优先核对。"),
    dict(k="常调（F≥2）", x="部署、联调、协议适配和失败治理中经常需要设置；F=0 表示通常只需理解，不建议随手调。"),
    dict(k="易误解（T）", x="默认值或作用域容易与另一个参数混淆，例如 body limit vs rebuild memory、Retry vs Fallback、provider.timeout vs LLM 总超时。"),
]

GLOSSARY = [
    dict(en="Control Plane", cn="控制面", x="监听、转换并下发期望配置；Higress Controller 属于这一层。"),
    dict(en="Higress Console", cn="Higress 管理控制台", x="本课另核对 higress-console SDK：它把 AI Route/Provider 写入 Kubernetes 资源和 ai-proxy 插件配置。"),
    dict(en="Data Plane", cn="数据面", x="真正转发每个 HTTP 请求的 Envoy/Gateway 层。"),
    dict(en="xDS (x Discovery Service)", cn="配置发现协议族", x="Controller 向 Envoy 下发监听器、路由、集群与扩展配置的协议族统称。"),
    dict(en="Wasm (WebAssembly)", cn="WebAssembly", x="可嵌入宿主运行的二进制指令格式；AI 插件编译为 Wasm，由 Envoy 加载。"),
    dict(en="Proxy-Wasm", cn="代理 Wasm ABI", x="Envoy 等代理解埋 Wasm 插件的宿主接口，包含 Header、Body、Shared Data、HTTP call 等。"),
    dict(en="WASI", cn="WebAssembly 系统接口", x="wasip1 是 Go 构建目标之一，提供受限系统接口，不等于普通 Linux 可执行文件。"),
    dict(en="HTTP filter chain", cn="HTTP 过滤器链", x="请求/响应依次经过的 Envoy 扩展链，Wasm 插件挂接其中。"),
    dict(en="VirtualService", cn="虚拟服务", x="Istio 路由配置对象，描述匹配与转发目标。"),
    dict(en="DestinationRule", cn="目标规则", x="描述上游 Cluster 的负载均衡、TLS 等策略。"),
    dict(en="WasmPlugin", cn="Wasm 插件资源", x="Istio 扩展资源，向 Gateway 提供插件镜像、配置与选择器。"),
    dict(en="ConfigMap", cn="Kubernetes 配置映射", x="Console 用带 AI Route 标签的 ConfigMap 持久化 AI Route；Route 和插件资源仍另行写入。"),
    dict(en="EnvoyFilter", cn="Envoy 原始扩展配置", x="对 Envoy 配置做底层 patch；本课 custom_response 就通过它插入。"),
    dict(en="model-router", cn="模型路由插件", x="从请求提取/选择模型并写路由 Header，支持 higress/auto 正则选择。"),
    dict(en="model-mapper", cn="模型映射插件", x="独立插件，将模型名按精确、前缀、默认规则映射到另一个名字。"),
    dict(en="ai-proxy", cn="AI 代理插件", x="选择 Provider，转换协议/凭证/正文，并处理普通与流式响应。"),
    dict(en="Provider", cn="模型服务提供方", x="上游模型 API 的适配对象，如 OpenAI 兼容服务、Claude 等。"),
    dict(en="ApiName", cn="API 能力枚举", x="ai-proxy 内部标识 ChatCompletion、Embeddings、Messages 等 API 类型。"),
    dict(en="modelMapping", cn="Provider 模型映射", x="ai-proxy Provider 配置中的模型名转换，与独立 model-mapper 插件不是同一入口。"),
    dict(en="activeProviderId", cn="活动 Provider ID", x="在 providers 列表中选择本路由当前使用的 Provider。"),
    dict(en="Route override", cn="路由级覆盖", x="从全局 PluginConfig 复制后叠加当前路由 JSON 配置。"),
    dict(en="HeaderStopIteration", cn="请求头暂停迭代", x="请求头先不继续向上游发送，等待请求体处理完成。"),
    dict(en="ActionPause", cn="动作暂停", x="暂停当前 HTTP 处理，常见于已发送本地响应或等待异步操作。"),
    dict(en="ResumeHttpRequest", cn="恢复请求", x="异步缓存/Redis 等处理结束后让原请求继续。"),
    dict(en="SSE (Server-Sent Events)", cn="服务器发送事件", x="text/event-stream 文本事件流，LLM 常用 data: {...} 与 [DONE]。"),
    dict(en="chunk", cn="字节块", x="一次流式回调拿到的任意字节片段，不保证等于一条 SSE event。"),
    dict(en="event", cn="SSE 事件", x="以空行分隔的协议事件，可能需要跨多个 chunk 重组。"),
    dict(en="gjson / sjson", cn="JSON 查询 / 改写库", x="gjson 读取字段，sjson 修改 JSON；重复字段解释差异带来安全风险。"),
    dict(en="duplicate model member", cn="重复模型字段", x="顶层 model 出现多次会被相关插件拒绝，避免路由与上游解析不一致。"),
    dict(en="Shared Data", cn="Proxy-Wasm 共享数据", x="宿主提供的 key/value 与 CAS 接口；这里用于 Token 状态和租约，不等于跨 Pod 数据库。"),
    dict(en="CAS (Compare-And-Swap)", cn="比较并交换", x="写入时校验版本，避免并发读改写覆盖；冲突后有限重试。"),
    dict(en="API Token Failover", cn="API 令牌故障切换", x="失败 Token 达阈值后摘除，再通过健康检查或冷却恢复。"),
    dict(en="retryOnFailure", cn="失败请求重试", x="同一 activeProvider 下移除失败 Token 并选择剩余 Token 重发。"),
    dict(en="ProxyNextUpstream", cn="路由级上游重试", x="Console AI Route 的独立默认配置，不能与 ai-proxy 的 retryOnFailure 混为一个开关。"),
    dict(en="Fallback", cn="回退", x="换路由/上游/模型的泛称；Console 可生成备用 Route 与 RedirectPolicy，但不等于默认启用或 Token Retry。"),
    dict(en="RedirectPolicy", cn="自定义响应重定向策略", x="Console 的 custom_response 动作，按状态码触发 internal_redirect，并可使用原始 URI/body。"),
    dict(en="internal_redirect", cn="内部重定向", x="Envoy 内部重新路由的机制；本课模板添加 x-higress-fallback-from，备用 Route 据此匹配。"),
    dict(en="Token rate limit", cn="Token 用量限流", x="请求时检查窗口状态，响应后按实际 usage 累加 Redis 计数。"),
    dict(en="ai-cache", cn="AI 响应缓存插件", x="可选精确/语义缓存，命中直接返回；按认证 consumer 隔离。"),
    dict(en="Semantic cache", cn="语义缓存", x="通过 embedding/向量相似度寻找可复用答案，未命中会增加外部调用。"),
    dict(en="Redis Lua", cn="Redis Lua 脚本", x="把多键读取或计数逻辑放到 Redis 端执行，减少多规则往返。"),
    dict(en="Fail open / fail closed", cn="失败开放 / 失败关闭", x="依赖异常时放行或拒绝；per-IP 无法可信解析时当前限流选择拒绝。"),
    dict(en="original protocol", cn="原始协议模式", x="尽量保留客户端与 Provider 原协议，不走默认 OpenAI 适配。"),
    dict(en="stream_options.include_usage", cn="流式用量字段", x="OpenAI 兼容流式响应中返回 Token usage 的选项，部分场景由 ai-proxy 自动注入。"),
    dict(en="OCI image", cn="开放容器镜像", x="Wasm 插件可分发的镜像格式，WasmPlugin 通过 URL 引用。"),
    dict(en="build tag", cn="Go 构建标签", x="//go:build 控制文件是否参与构建；核心 AI 文件未用其切换行为。"),
    dict(en="Source-backed / inference", cn="源码支撑 / 推断", x="前者能定位到代码行为；后者是作者根据结构作出的解释，不冒充源码原话。"),
]

CHECKLIST = [
    dict(i="AI 路由不是独立进程，而是 Gateway 内 Wasm 插件回调", c="源码支撑", loc=R(MR+":init"), n="wrapper.SetCtx 注册配置与 HTTP 回调"),
    dict(i="Controller Pod 包含运行 higress serve 的主容器与 discovery 容器", c="源码支撑", loc=T("helm/core/templates/controller-deployment.yaml", "name: discovery"), n="Helm 部署边界"),
    dict(i="xDS 生成器包含 WasmPlugin/VirtualService 等六类", c="源码支撑", loc=R(BS+":NewServer"), n="注册列表已核对"),
    dict(i="Console AI Route 持久化 ConfigMap，并显式写 Route 与插件资源", c="源码支撑", loc=R(ARS+":writeAiRouteResources"), n="add/update 还分别 create/replace ConfigMap"),
    dict(i="Provider 写入全局 providers 与 Service 级 activeProviderId", c="源码支撑", loc=R(LPS+":save"), n="Console SDK 的保存链"),
    dict(i="Provider 更新会合并已有敏感字段", c="源码支撑", loc=R(LPS+":mergeExistedSecrets"), n="随后 normalizeTokens"),
    dict(i="model-router 默认路径后缀有 /responses", c="源码支撑", loc=T(MR, '"/responses"'), n="当前源码默认列表；README 旧列表不能直接覆盖源码"),
    dict(i="重复顶层 model 会返回 400 duplicate_model_member", c="源码支撑", loc=T(MR, '"duplicate_model_member"'), n="SendHttpResponseWithDetail + ActionPause"),
    dict(i="重复字段防护是为避免首值/末值解析分叉", c="注释说明", loc=T(MR, "gjson keeps the first occurrence"), n="注释解释 gjson 与上游解析器差异"),
    dict(i="自动路由使用最后 user 文本 + 顺序 Go 正则", c="源码支撑", loc=R(MR+":matchAutoRoutingRule"), n="首个命中返回，defaultModel 兜底"),
    dict(i="model-mapper 默认写 x-higress-llm-model-final", c="源码支撑", loc=P("model-mapper.modelToHeader")["loc"], n="与 model-router Header 不同"),
    dict(i="model-mapper 在改 Header 前 DisableReroute", c="源码支撑", loc=R(MM+":onHttpRequestHeaders"), n="显式调用"),
    dict(i="ai-proxy 无活动 Provider 时跳过 body", c="源码支撑", loc=R(AI+":onHttpRequestHeader"), n="DontReadRequestBody + Continue"),
    dict(i="providers + activeProviderId 选择活动 Provider", c="源码支撑", loc=R(CF+":FromJson"), n="旧 provider 配置仍兼容"),
    dict(i="路由级覆盖从全局配置副本开始", c="源码支撑", loc=R(AI+":parseOverrideRuleConfig"), n="*pluginConfig = global"),
    dict(i="Claude Messages 可转换为 OpenAI Chat Completions", c="源码支撑", loc=R(AI+":onHttpRequestHeader"), n="仅非 original 且 Provider 不原生支持"),
    dict(i="ai-proxy 删除 Accept-Encoding", c="注释说明", loc=T(AI, "Always remove the Accept-Encoding"), n="注释说明为避免上游压缩响应妨碍插件处理"),
    dict(i="已知超大 Content-Length 可返回 413", c="源码支撑", loc=T(AI, "http.StatusRequestEntityTooLarge"), n="仅相应 body handler 分支"),
    dict(i="请求/普通响应主要 body 上限是 100 MiB", c="源码支撑", loc=P("ai-proxy.maxBodyBytes")["loc"], n="脚本从常量表达式计算"),
    dict(i="OpenAI 流式请求可自动注入 include_usage=true", c="源码支撑", loc=R(AI+":normalizeOpenAiRequestBody"), n="Generic/禁用/不适用 API 除外"),
    dict(i="普通响应与 SSE 的缓冲方式不同", c="源码支撑", loc=R(AI+":checkStream"), n="仅非 text/event-stream 整体缓冲"),
    dict(i="SSE chunk 不等于 event，需要重组", c="源码支撑", loc=R(AI+":onStreamingResponseBody"), n="ExtractStreamingEvents；限流插件也有同构 framer"),
    dict(i="Claude 流式转换器跨 chunk 保存在上下文", c="源码支撑", loc=R(AI+":convertStreamingResponseToClaude"), n="HttpContext 保存 converter"),
    dict(i="Retry 使用同一 activeProvider", c="源码支撑", loc=R(RT+":sendRetryRequest"), n="transformRequestHeadersAndBody(activeProvider)"),
    dict(i="Retry 移除失败 Token 后随机选剩余 Token", c="源码支撑", loc=R(RT+":sendRetryRequest"), n="removeApiTokenFromRetryList + GetRandomToken"),
    dict(i="Retry 默认 maxRetries=1、timeout=30000ms", c="源码支撑", loc=P("retry.maxRetries")["loc"], n="0 时填默认；timeout 由常量"),
    dict(i="默认 retryOnStatus 列表不代表默认启用重试", c="源码支撑", loc=R(RT+":FromJson"), n="enabled 独立读取 Bool"),
    dict(i="重试耗尽恢复原始响应", c="源码支撑", loc=R(RT+":retryCall"), n="ResumeHttpResponse"),
    dict(i="Failover 默认失败阈值 3、成功阈值 1", c="源码支撑", loc=P("failover.failureThreshold")["loc"], n="FromJson 的 0 值默认"),
    dict(i="健康检查间隔与超时默认均 5000ms", c="源码支撑", loc=P("failover.healthCheckInterval")["loc"], n="两个字段分别解析"),
    dict(i="Failover 至少需要 healthCheckModel 或 cooldownDuration", c="源码支撑", loc=R(FO+":Validate"), n="否则配置校验错误"),
    dict(i="Shared Data 使用 CAS，并有 VM 租约选主", c="源码支撑", loc=R(FO+":SetApiTokensFailover"), n="健康检查仅租约持有者执行"),
    dict(i="所有 Token 不可用时仍可能选 unavailable Token", c="源码支撑", loc=R(FO+":GetGlobalRandomToken"), n="可用性兜底分支"),
    dict(i="Console 仅在 Fallback 启用且有上游时生成备用资源", c="源码支撑", loc=R(ARS+":writeAiRouteFallbackResources"), n="否则删除备用 Route/EnvoyFilter"),
    dict(i="Fallback 专用 Header 是 x-higress-fallback-from", c="源码支撑", loc=T(HC, 'FALLBACK_FROM_HEADER = "x-higress-fallback-from"'), n="常量由扫描器与文本定位共同核对"),
    dict(i="RANDOM 权重设 1，SEQUENCE 只取第一个备用上游", c="源码支撑", loc=R(ARS+":writeAiRouteFallbackResources"), n="只描述资源生成，不扩写未核实调度算法"),
    dict(i="Console RedirectPolicy 默认最大内部重定向 10 次", c="源码支撑", loc=P("console.fallback.maxInternalRedirects")["loc"], n="模板默认值由脚本提取"),
    dict(i="重定向原 URI/body 是模板声明的行为", c="注释说明", loc=T(FT, "# 使用原始的 uri 进行重试"), n="模板原话另有“使用原始的请求 body 进行重试”"),
    dict(i="模板重定向请求体上限由脚本提取", c="源码支撑", loc=P("console.fallback.maxRequestBytes")["loc"], n="原始字节值与 KiB 换算均由脚本生成"),
    dict(i="已启用 Fallback 时 Java validate 拒绝空 responseCodes", c="源码支撑", loc=R(AFC+":validate"), n="不能把模板空值兜底等同于 API 校验允许留空"),
    dict(i="Token 限流是请求检查、响应按 usage 入账", c="源码支撑", loc=R(RL+":onHttpResponseBody"), n="两段 Redis 脚本"),
    dict(i="per-IP 无法可信解析时限流 fail closed", c="注释说明", loc=T(RL, "Fail closed"), n="拒绝避免绕过"),
    dict(i="ai-cache 需要认证 consumer 并隔离缓存", c="源码支撑", loc=R(AC+":onHttpRequestHeaders"), n="无 consumer 跳过"),
    dict(i="缓存命中直接本地响应，miss 可 Resume", c="源码支撑", loc=R(ACC+":processCacheHit"), n="普通与流式模板不同"),
    dict(i="local-build 目标是 wasip1/wasm + c-shared", c="源码支撑", loc=P("wasm.target")["loc"], n="Makefile 实际命令"),
    dict(i="local-run 的 --concurrency 0 不是生产默认证明", c="源码支撑", loc=T("plugins/wasm-go/Makefile", "--concurrency 0"), n="只说明本地调试命令"),
    dict(i="provider.timeout 不是实际 LLM 转发总超时", c="注释说明", loc=T(PC, "并不影响实际转发大模型请求"), n="字段 Description 原话"),
    dict(i="控制面/数据面拆分有利于独立扩缩容", c="推断", loc=R(BS+":NewServer"), n="由部署边界归纳，源码未给收益结论"),
    dict(i="可选 Provider 接口减少协议适配重复代码", c="推断", loc=R(AI+":onStreamingResponseBody"), n="由接口类型断言与公共状态机归纳"),
    dict(i="合并 Redis Lua 可减少多规则网络往返", c="推断", loc=R(RL+":onHttpRequestHeaders"), n="机制明确，收益未 benchmark"),
    dict(i="分层排障比只看 Pod Ready 更有效", c="推断", loc=R(BS+":Start"), n="工程建议，不是源码行为承诺"),
    dict(i="model-router 改 Header 后 Envoy 的完整重算时序", c="未确认", loc=MR, n="需结合实际路由/插件配置和 Envoy 上游源码"),
    dict(i="Wasm Shared Data 是否跨 Gateway Pod 强一致", c="未确认", loc=FO, n="本仓库调用不足以证明跨副本共享域"),
    dict(i="Envoy worker 与 Wasm VM 的完整线程调度", c="未确认", loc="helm/core/templates/_pod.tpl", n="C++ 实现不在本仓库"),
    dict(i="某个实际部署是否启用了 AI Route Fallback", c="未确认", loc=R(ARS+":writeAiRouteFallbackResources"), n="源码只证明可选生成/删除分支；实际状态需读取该集群的 Route 与 EnvoyFilter"),
    dict(i="各项快路径的性能提升百分比", c="未确认", loc="plugins/wasm-go/extensions/ai-proxy/", n="本课程未做 benchmark，不写数字"),
]

STRUCT_SPECS = [(MR, "ModelRouterConfig"), (MR, "AutoRoutingRule"), (CF, "PluginConfig"),
                (PC, "ProviderConfig"), (FO, "failover"), (FO, "Lease"),
                (FO, "HealthCheckEndpoint"), (RT, "retryOnFailure"),
                (RL, "MatchedRule"), (RL, "LimitRedisContext"),
                (ARM, "AiRoute"), (AFC, "AiRouteFallbackConfig")]
STRUCT_NOTES = {
    "ModelRouterConfig": "模型路由解析后的运行配置：字段不导出，JSON 由 parseConfig 显式读取。",
    "AutoRoutingRule": "自动路由规则：编译后的 Go 正则与目标模型。",
    "PluginConfig": "ai-proxy 的 Provider 列表与当前活动 Provider；activeProvider 不直接来自 YAML。",
    "ProviderConfig": "Provider 适配的大配置对象；本表展示全部源码字段，重点看 type/apiTokens/protocol/modelMapping/failover/retry。",
    "failover": "Token 故障切换配置与 Shared Data key；ctx* 字段是运行态键名，不是用户默认值。",
    "Lease": "健康检查选主租约：Wasm VM ID 与时间戳。",
    "HealthCheckEndpoint": "健康检查需要还原的 Host、Path、Cluster。",
    "retryOnFailure": "同 Provider 重试配置：开关、次数、超时和状态码正则。",
    "MatchedRule": "请求阶段命中的单条 Token 限流规则及完整 Redis key。",
    "LimitRedisContext": "在请求与响应回调间传递命中规则，供响应阶段统一入账。",
    "AiRoute": "Console SDK 的 Java AI Route 模型；字段说明直接提取 @Schema，不是 Go struct。",
    "AiRouteFallbackConfig": "Console 的可选 Fallback 输入模型：开关、备用上游、策略与响应码。",
}

commit_parts = M["commit"].split("|")
console_commit_parts = M["consoleCommit"].split("|")
DATA = dict(
    meta=dict(repo="~/git/higress", commit=commit_parts[0][:8], fullCommit=commit_parts[0], date=commit_parts[1].split()[0],
              consoleRepo="~/git/higress-console", consoleCommit=console_commit_parts[0][:8],
              consoleFullCommit=console_commit_parts[0], consoleDate=console_commit_parts[1].split()[0],
              goFiles=M["goFiles"], goLines=M["goLines"], symbolCount=len(FACTS["symbols"]),
              paramCount=len(PARAMS), stepCount=len(STEPS), structCount=len(STRUCT_SPECS), checkCount=len(CHECKLIST),
              configCount=sum(len(s["fields"]) for s in FACTS["structs"]), envCount=0,
              metricCount=0, routeCount=len(FACTS["routes"]), buildTagCount=len(FACTS["buildTags"])),
    modules=MODULES, steps=STEPS,
    structs=[dict(cls=s["cls"], loc=s["loc"], doc="", note=STRUCT_NOTES.get(s["cls"], ""), fields=s["fields"])
             for path, name in STRUCT_SPECS for s in [S(path, name)]],
    params=PARAMS, criteria=CRITERIA,
    configParams=[dict(name=f["json"], cls=s["cls"], type=f["type"], default=f["default"], doc=f["doc"], loc=f'{s["loc"].rsplit(":",1)[0]}:{f["line"]}')
                  for s in FACTS["structs"] for f in s["fields"]],
    envVars=[], metrics=[], routes=FACTS["routes"], buildTags=FACTS["buildTags"],
    glossary=GLOSSARY, checklist=CHECKLIST,
)
os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, "w", encoding="utf-8") as fp:
    fp.write("window.HIGRESS = ")
    json.dump(DATA, fp, ensure_ascii=False, separators=(",", ":"))
    fp.write(";\n")
print(f"data.js: {len(MODULES)} modules, {len(STEPS)} steps, {len(PARAMS)} params, {len(DATA['configParams'])} fields, {len(GLOSSARY)} terms, {len(CHECKLIST)} checks")
