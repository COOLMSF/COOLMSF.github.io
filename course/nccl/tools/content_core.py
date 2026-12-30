# -*- coding: utf-8 -*-
"""模块内容 A：m1 架构与线程模型 / m2 主流程动画 / m3 初始化与配置 / m4 拓扑与调优 / m5 计划与入队"""
from content_util import p, h, ul, code, src, cmt, inf, unk, warn, tbl, f, pm

MODULES_A = [
# =====================================================================
{
 "id": "m1", "tag": "ARCHITECTURE", "nav": "架构与进程/线程模型",
 "title": "整体架构：一个库、一次入队、两个世界",
 "lead": "NCCL 不是一个后台服务，而是被每个进程 dlopen 进来的一个库。它把「多卡怎么一起算」拆成两个世界：CPU 上把活排好队（enqueue / planner / proxy），GPU 上把队排的活干完（device kernel）。先看清这两个世界和夹在中间的线程，后面所有细节才有位置感。",
 "analogy": "把一次集合通信想成<b>工厂赶一批货</b>：用户的 Python/C++ 进程是客户，只负责下单（调 <code>ncclAllReduce</code>）；CPU 侧的 planner 是<b>生产计划科</b>，把订单拆成若干工序单，按机器（channel）排产；GPU 上的 kernel 是<b>流水线工人</b>，拿着工序单在环上传零件（数据）；而 <b>proxy 线程</b>是「外包物流专员」——只有需要跨机器/网卡或拷贝引擎时，才由它去开车（驱动 NIC/CE），在本机 NVLink/PCIe 内存直接拷贝时它根本不参与数据面。整个工厂没有厂长办公室（没有 daemon 进程），每份订单的公司（communicator）自带计划科和物流专员。",
 "def": "NCCL（NVIDIA Collective Communications Library）是一个<b>进程内</b>的集合通信库：每个参与进程各自加载 <code>libnccl.so</code>，通过 <code>ncclCommInitRank</code> 用同一个 <code>ncclUniqueId</code> 组成一个 communicator（通信域），之后每个 rank 调用相同的集合 API（AllReduce 等），库内部把它翻译成 GPU 上的 kernel + 必要的 host 侧 proxy 操作，在各自用户的 CUDA stream 上完成数据交换。",
 "purpose": [
   p("NCCL 要解决的问题是：<b>n 个 GPU 上的 n 份数据，怎样用尽可能少的主机干预、尽可能高的链路利用率，得到一个所有 GPU 都看得到的结果（规约、广播、全收集……）</b>。源码的组织就是围绕这个目标分了四层，外加四个横切模块："),
   tbl(["层", "代码位置", "在 CPU 还是 GPU 跑", "一句话职责"], [
     ["公开 API 层", "{@ncclAllReduce}、{@ncclGetUniqueId} 等 <code>src/collectives.cc</code> / <code>src/init.cc</code>", "CPU", "把用户参数打包成 <code>ncclInfo</code>，做合法性检查，塞进 planner 队列"],
     ["计划与入队层", "<code>src/group.cc</code>、<code>src/enqueue/</code>", "CPU", "把队列里的任务按 channel 切分、选算法/协议、生成 <code>ncclDevWorkColl</code> 与 proxy op，最后启动 kernel"],
     ["传输与 proxy 层", "<code>src/transport*.cc</code>、<code>src/proxy.cc</code>", "CPU（独立线程）", "建立连接（P2P/SHM/NET/CollNet）；网络与拷贝引擎搬运、NVLS 操作由 proxy 线程推进"],
     ["设备执行层", "<code>src/device/*.h</code>、<code>src/device/common.cu</code>", "GPU", "一个 block 对应一个 channel，按 workload 类型跑 ring/tree/nvls… 的循环"],
   ]),
   p("四个横切模块：<b>初始化</b>（<code>src/init.cc</code>、<code>src/bootstrap.cc</code>）、<b>拓扑与调优</b>（<code>src/graph/</code>、<code>src/tuning/</code>）、<b>参数与调试</b>（<code>src/param/*</code>、<code>src/debug.cc</code>）、<b>插件</b>（<code>src/plugin/*</code>：net/tuner/profiler/env/gin/rma）。"),
   p("先记住一句话：<b>数据面只有两个执行者——GPU kernel 和 proxy 线程</b>。用户线程只做控制面（入队 + 启动），bootstrap 线程只在初始化时存在。"),
 ],
 "files": [
   f("ncclAllReduce", "集合 API 的样板：构造 <code>ncclInfo</code> 后直接交给 <code>ncclEnqueueCheck</code>；所有集合 API 都是这个骨架", "ncclEnqueueCheck"),
   f("ncclEnqueueCheck", "控制面总入口：分诊 <code>ncclInfo</code>（集合 / P2P / RMA），决定立刻入队还是等 group 结束", "ncclInfo"),
   f(struct_ncclComm_placeholder := "struct_ncclComm", "一个 communicator 的全部状态：channel、拓扑、调优上下文、planner 队列、proxyState 指针、devComm", "ncclDevCommRequirements"),
   f("ncclProxyCreate", "为 communicator 创建 proxy 线程（service + UDS）；注意 <code>refCount == 1</code> 时才真的起线程，split 出来的子 comm 共享父的线程", "refCount"),
   f("ncclGroupEndInternal", "group 语义的收口：阻塞模式直接在当前线程 launch，非阻塞模式起一个异步 job 线程", "ncclAsyncJobMain"),
   f("ncclKernelMain", "GPU 侧唯一入口模板：一个 block 认领一个 channel，循环取 work batch 并调用 <code>ncclDevFuncTable[funcId]()</code>", "ncclDevFuncTable"),
   f("ncclComputeBuffSizes", "决定三种协议各自的 FIFO 缓冲区大小与 P2P chunk 大小——这是「缓冲区」这一层的核心", "p2pChunkSize"),
 ],
 "params": [
   pm("NCCL_BUFFSIZE", "4 MiB（默认宏 <code>1&lt;&lt;22</code>；环境变量 <code>-2</code> 表示未设置）", "SIMPLE 协议的 FIFO 环形缓冲区大小；每个 channel × 每条连接都要占，直接决定显存占用和单次能塞多大的 chunk", "param:NCCL_BUFFSIZE"),
   pm("NCCL_LL_BUFFSIZE", "按宏计算（LL 行数 × 线程数 × 步数 × 行大小）", "LL 协议缓冲区，通常几十 KB 量级；改大通常无益", "param:NCCL_LL_BUFFSIZE"),
   pm("NCCL_NTHREADS", "-2（按架构与算法推导）", "每个 block 的线程数，决定一个 channel 上有多少 warp 在搬运；不是越多越好", "param:NCCL_NTHREADS"),
   pm("NCCL_MAX_NCHANNELS", "默认 MAXCHANNELS = 64（-2 表示未设置，走内部推导）", "channel 上限；GPU 越大、链路越多，自动给的 channel 越多", "param:NCCL_MAX_NCHANNELS"),
 ],
 "flow": [
   "<b>用户调用</b>：<code>ncclAllReduce(send, recv, count, dtype, SUM, comm, stream)</code> → <code>ncclAllReduceConfigImpl</code> 填 <code>ncclInfo</code>（函数、指针、字节数、stream、chunkSteps/sliceSteps 常量）→ <code>ncclEnqueueCheck(&amp;info)</code>（{@ncclAllReduce}）。",
   "<b>入队</b>：<code>taskAppend</code> 调 <code>collTaskAppend</code>，把这次调用变成 <code>comm-&gt;planner.collTaskQueue</code> 上的一个 <code>ncclTaskColl</code>（{@taskAppend}）。此刻还没选算法、也没碰 GPU。",
   "<b>组提交</b>：若用户没有 <code>ncclGroupStart/End</code>，API 内部用一次隐式 group 立刻调用 <code>ncclGroupEndInternal</code>；若在 group 里，则等到 <code>ncclGroupEnd</code> 才统一提交（{@ncclGroupEndInternal}）。",
   "<b>计划</b>：<code>groupLaunchLegacy</code> → <code>ncclPrepareTasks</code>（对每个任务选算法/协议/通道数）→ <code>ncclLaunchPrepare</code> → <code>scheduleCollTasksToPlan</code> 把任务拆到 channel、生成 devWork 与 proxyOp → <code>finishPlan</code>（{@ncclPrepareTasks}）。",
   "<b>上传并启动</b>：<code>uploadWork</code> 把 work 拷到 GPU 可见的 FIFO/参数区；<code>ncclLaunchKernel</code> 用 <code>cuLaunchKernelEx</code> 启动 <code>grid = {nChannels,1,1}</code> 的 kernel（{@ncclLaunchKernel}）。",
   "<b>执行</b>：GPU 上 <code>ncclKernelMain</code> 按 <code>blockIdx.x</code> 认领 channel，加载 work batch，查 <code>ncclDevFuncTable</code> 找到对应的特化函数（如 AllReduce+RING+SIMPLE），进入 <code>runRing</code> 的发送/规约/拷贝循环（{@ncclKernelMain}）。",
   "<b>收尾</b>：kernel 退出后由 <code>ncclLaunchFinish</code> 归还 plan；网络/CE/NVLS 路径上 proxy 线程继续推进，直到 proxy op 全部完成（{@ncclLaunchFinish}）。",
 ],
 "why": [
   p("<b>为什么把计划放在 CPU、执行放在 GPU？</b> 因为 GPU 上的 SM 很贵，而且 kernel 一旦启动最好就别再回 CPU 问「下一步干嘛」。NCCL 把所有需要做决定的事（选算法、切 chunk、分 channel、建连接）在 host 侧一次算好，GPU 只拿现成的 <code>devWork</code> 死循环执行。这样 kernel 内部没有分支去查拓扑或环境变量，只有一个函数指针表跳转。"),
   p("<b>为什么要有 channel？</b> 一条 GPU-GPU 链路的能力有限，单条 TCP/PCIe 风格的顺序流吃不满 NVLink/IB 带宽，也难以并行不同步的协议。NCCL 把一个 communicator 切成最多 <code>MAXCHANNELS</code>=64 个 channel（{@c_MAXCHANNELS}），每个 channel 有自己独立的 ring/tree 连接、独立的 FIFO 缓冲区，kernel 里每个 block 负责一个 channel。这让「多流并行」和「按 channel 分配带宽」都变成自然的事。"),
   p("<b>为什么 proxy 是独立线程而不是在用户调用里同步做？</b> 因为网络收发（<code>ibv_post_send</code> / socket）和拷贝引擎操作需要持续的轮询与重试，且必须与 GPU kernel <b>并发</b>——GPU 在等数据时，CPU 得在后台把数据搬进来。放进用户线程会阻塞调用；放进 GPU 又做不到（GPU 不能直接操作 NIC）。所以 NCCL 起常驻线程，用共享内存里的环形 op 池与启动路径通信（{@ncclProxySaveOp}、{@ncclProxyGetPostedOps}）。"),
   p("<b>为什么共享资源、支持 split？</b> 一个作业里经常要建很多子通信域（TP/DP/EP 各一个）。<code>ncclCommSplit</code> 会复用父 communicator 的 proxy 线程与部分资源，避免每个子域都起一套线程、重连一次网络（{@ncclCommSplit}、{@ncclProxyCreate} 里的 <code>refCount == 1</code> 注释）。"),
   cmt("proxy.cc 中 <code>ncclProxyCreate</code> 的注释原文：<i>“proxyState is shared among parent comm and split comms. comm-&gt;proxyState-&gt;thread is join()'d by commFree() in init.cc when the refCount reduces down to 0.”</i>"),
 ],
 "pitfalls": [
   {"wrong": "NCCL 是像 MPI 的 mpirun 那样的守护进程 / 服务，通信靠它中转。", "right": "没有常驻进程。每个进程各自加载 <code>libnccl.so</code>，状态在各进程内存里；数据在 GPU 与网卡之间直接流动，CPU 侧只有入队和 proxy 线程。", "loc": "ncclProxyCreate"},
   {"wrong": "proxy 线程负责所有数据搬运。", "right": "NVLink/PCIe 上 GPU 到 GPU 的 P2P/SHM 传输是 GPU kernel 自己读写的（用内存映射/对端显存指针），proxy 线程不参与数据面；proxy 只在 NET（网卡）、CollNet/SHARP、NVLS 设置与部分拷贝引擎路径上推进。", "loc": "ncclProxyService"},
   {"wrong": "每个 communicator 一定有自己的 proxy 线程。", "right": "只有 <code>proxyState-&gt;refCount == 1</code> 的那个（通常是父 comm）创建线程；split 出来的子 comm 共享父的 <code>proxyState</code>。", "loc": "ncclProxyCreate"},
   {"wrong": "一个 channel 就是一个 CUDA stream，channel 越多越快。", "right": "channel 是 NCCL 内部的并行单位（对应 kernel 的一个 block、一套 FIFO 连接）；它与用户 stream 没有一一对应。channel 数受 GPU SM 数、链路带宽、缓冲区显存限制，超过后反而调度不开。", "loc": "c_MAXCHANNELS"},
 ],
 "svg": "arch",
},
# =====================================================================
{
 "id": "m2", "tag": "MAIN FLOW", "nav": "主流程：一次 AllReduce 的 18 步",
 "title": "主流程：从 ncclAllReduce 到 GPU 环上的 18 步接力",
 "lead": "这一节是整份报告的主干。上排 9 步只在建群时发生一次（uniqueId、bootstrap、拓扑、连接、proxy）；下排 9 步是每次调用都要走的（入队、计划、上传、启动、kernel 内循环）。两个按钮可以切换视角：看完整的大消息多机路径，或只看小消息、单机、LL 协议的快路径。",
 "analogy": "建群像<b>给一群同事拉一个微信群</b>：群主生成群号（uniqueId），大家凭群号加进来并互相自报「我在几楼、走哪条通道」（peerInfo + 拓扑），然后两两交换门禁卡（connect 信息），再各自开一条内部热线（channel 的 FIFO 与连接）。之后每次 AllReduce 就像<b>发一轮文件传阅</b>：你把要传的文件放到自己的托盘，每个人按顺序把收到的和手里的拼在一起再传给下一个人，转 n-1 圈每个人都拿到完整结果。大文件要分卷（chunk），还要提前通知快递（proxy）；小文件直接塞进环里转一圈就完事。",
 "def": "一次集合通信调用的生命周期分为<b>控制面</b>（API → planner → 启动参数）与<b>数据面</b>（GPU kernel 或 proxy 的搬运）。控制面的产物是一个 <code>ncclKernelPlan</code>：它同时包含给 GPU 的 <code>ncclDevWorkColl</code> 数组和给 proxy 的 <code>ncclProxyOp</code> 队列；数据面在 <code>ncclLaunchKernel</code> 之后才真正开始。",
 "purpose": [
     p("下面的分步动画在页面中段。这里先给一张路线图，方便你在动画里定位："),
     tbl(["阶段", "CPU 在做什么", "GPU / proxy 在做什么", "产物"], [
       ["建群（一次）", "生成/交换 uniqueId 与 peerInfo；探测拓扑；选算法；建连接", "无（devComm 还没拷）", "<code>ncclComm</code> 完整初始化"],
       ["入队（每次）", "<code>ncclAllReduce</code> → <code>ncclEnqueueCheck</code> → <code>collTaskAppend</code>", "无", "planner 队列里的 <code>ncclTaskColl</code>"],
       ["计划（每次）", "<code>ncclPrepareTasks</code> → <code>scheduleCollTasksToPlan</code> → <code>finishPlan</code>", "无", "<code>ncclKernelPlan</code> + <code>ncclProxyOp</code>"],
       ["启动（每次）", "<code>uploadWork</code> → <code>cuLaunchKernelEx</code>", "kernel 上电", "GPU 开始读写 FIFO"],
       ["执行（每次）", "（CPU 基本不看）", "kernel 内 <code>runRing</code>/<code>runTree…</code>；proxy 推网络", "allreduce 结果"],
     ]),
     warn("动画是<b>串行讲解</b>，真实执行是<b>流水</b>：host 在启动本次 kernel 后立刻可以回去处理下一次调用，而 proxy 线程可能还在搬上一次的数据；GPU kernel 也可能在等网络数据时主动让出 SM。"),
 ],
 "files": [
   f("ncclAllReduce", "API 入口；构造 <code>ncclInfo</code>，其中 <code>ALLREDUCE_CHUNKSTEPS</code>/<code>ALLREDUCE_SLICESTEPS</code> 两个常量决定流水深度", "ALLREDUCE_CHUNKSTEPS"),
   f("collTaskAppend", "把一个 <code>ncclInfo</code> 变成 <code>ncclTaskColl</code> 并入队；这里做首次分诊（是否走 copy engine、是否注册 buffer 等）", "ncclTaskColl"),
   f("ncclPrepareTasks", "对每个任务调用 <code>ncclGetAlgoInfo</code> 选算法，并生成按 channel 划分的 devWork", "algoNeedConnect"),
   f("scheduleCollTasksToPlan", "把任务拆到 0..nChannels-1 的 <code>ncclDevWorkColl</code>，计算 chunk/element 偏移，为需要 proxy 的任务生成 <code>ncclProxyOp</code>", "channelLo"),
   f("finishPlan", "收尾：压缩 work 存储、决定 <code>workStorageType</code>（FIFO 或持久 args）、设置 <code>kernelFn</code> 与 <code>threadPerBlock</code>", "workStorageType"),
   f("uploadWork", "把 work 从 host 内存拷贝到 GPU 可见存储（FIFO 环形缓冲或 <code>kernelArgs</code> 缓冲区）", "kernelArgs"),
   f("ncclLaunchKernel", "计算 grid/block/smem，组装 <code>CUlaunchConfig</code>（含 cluster、mem sync domain），带参数缓冲区启动 kernel", "CU_LAUNCH_PARAM_BUFFER_POINTER"),
   f("ncclKernelMain", "GPU 端主循环：channel 映射 → 加载 → 查表执行 → 下一个 batch", "nextBatchIx"),
   f("runRing", "AllReduce 的 ring 数据面：先发后收、边收边规约，共 <code>nranks</code> 拍", "loopCount"),
 ],
 "params": [
   pm("NCCL_ALGO", "未设置（由调优自动选；可设 Ring / Tree / CollNetDirect / CollNetChain / NVLS / NVLS_Tree / PAT）", "强制算法；设了会跳过对应候选的自动选择，调试时最常用", "env:NCCL_ALGO"),
   pm("NCCL_PROTO", "未设置（自动；Simple / LL / LL128）", "强制协议：LL 低延迟、LL128 折中、Simple 高带宽", "env:NCCL_PROTO"),
   pm("NCCL_P2P_LL_THRESHOLD", "16384 字节", "纯 P2P（点对点）走 LL 协议的阈值，和集合通信的协议选择不是同一个逻辑", "param:NCCL_P2P_LL_THRESHOLD"),
   pm("NCCL_MIN_NCHANNELS / NCCL_MAX_NCHANNELS", "-2（未设置）", "手动夹逼每个集合可用的 channel 数区间；NCCL_MAX_NCHANNELS 上限不超过 MAXCHANNELS=64", "param:NCCL_MAX_NCHANNELS"),
 ],
 "flow": [
   "动画每一步的卡片里都给出「输入 → 处理 → 输出」与源码位置，这里不再重复；读的顺序：先 1–10 建立初始化心智模型，再 11–18 看每次调用的数据路径。",
 ],
 "why": [
   p("<b>把初始化和调用拆成两段</b>：初始化代价高（拓扑探测、bootstrap 交换、连接建立、调优），但只需一次；调用路径必须极短。所以 NCCL 在 init 阶段就把所有能预计算的都算了，存进 <code>comm-&gt;tuningContext</code>、<code>comm-&gt;channels[]</code>、<code>comm-&gt;graphs[]</code>，调用时只查表与切分。"),
   p("<b>快慢路径的分界不是「消息大小」而是「谁搬数据」</b>：单机/小消息时数据完全由 kernel 在环上直接读写 FIFO，CPU 只负责启动一次 kernel（快路径）；跨机或走 NVLS/SHARP 时必须有 proxy 线程驱动网卡/拷贝引擎，而且 proxy op 要先入队、等 host 回调或提前启动，CPU 侧的编排步骤更多（慢路径的另一层含义：延迟更高、需要预连接）。"),
   inf("上面「快慢路径」的划分是对源码路径的归纳，并非 NCCL 官方的术语；源码里的硬分界是 <code>plan-&gt;hasProxyOps</code> 是否为空（决定是否设置 <code>hostStreamPlanTask</code> 回调、是否调用 <code>ncclProxyStart</code>），见 {@ncclLaunchPrepare}、{@hostStreamPlanTask}。"),
 ],
 "pitfalls": [
   {"wrong": "每次 ncclAllReduce 都会重新建连接、重新选算法。", "right": "连接与拓扑在建群阶段完成；每次调用只做调优查表 + 切分 + 启动。调优结果也不是每次都算，而是按 (func, bytes 区间, 管道深度) 缓存。", "loc": "ncclTuningCompute"},
   {"wrong": "没有 GroupStart/GroupEnd 的调用不会入队。", "right": "单次调用会走一次隐式 group（<code>ncclGroupEndInternal</code>），同样经过 planner；group 的作用是把多次调用的计划合并、减少 kernel 启动次数与同步点。", "loc": "ncclGroupEndInternal"},
   {"wrong": "小消息用 LL 是因为「小消息用简单协议慢」这种直觉，阈值是固定按字节数一刀切的。", "right": "协议选择是调优过程在候选集合里按代价模型（加 plugin 覆盖）比较的结果；LL 的候选通常在小字节数上胜出，但并无一条写死的「小于 X 字节用 LL」的分支。", "loc": "ncclTuningCompute"},
   {"wrong": "kernel 在 GPU 上一跑，CPU 就没事了。", "right": "有 proxy 操作的计划还需要 CPU（proxy 线程）推进到 ops 完成；仅 NVLink P2P/SHM 的计划才是纯 GPU 自转。", "loc": "ncclProxyProgress"},
 ],
 "svg": "flow",
},
]
