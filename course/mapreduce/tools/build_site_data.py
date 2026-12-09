#!/usr/bin/env python3
"""组装网页数据：facts.json + manual.json + 模块讲解 + 术语表 + 自检清单 → 注入 index.html"""
import json, os, re

BASE = os.path.expanduser("~/git/mapreduce-course")
facts = json.load(open(f"{BASE}/facts.json"))
manual = json.load(open(f"{BASE}/manual.json"))

def L(p): return f'<span class="loc">{p}</span>'
SRC='<span class="tag src">源码</span>'; CMT='<span class="tag cmt">注释/文档</span>'; INF='<span class="tag inf">推断</span>'; UNK='<span class="tag unk">未确认</span>'

MODULES=[
{"title":"整体架构与进程/线程模型","html":f"""
<div class="card"><dl class="six">
<dt>① 作用是什么</dt><dd>把「一个人算不动的作业」拆成任务表，由一个大脑（Coordinator/Master）+ 多个干活的进程（Worker）协作完成。类比：馆长派活，馆员干活。</dd>
<dt>② 关键文件·结构体·函数</dt><dd>
骨架：{L('src/mr/coordinator.go:10 Coordinator')}（空结构体，作业留白 {UNK}）、{L('src/mr/coordinator.go:52 MakeCoordinator')}、{L('src/mr/worker.go:28 Worker')}。每个 worker 是<b>独立 OS 进程</b>——测试用 exec.Command 逐个拉起 {L('src/mr/util.go:18-32 startWorker')} {SRC}<br>
完整版：{L('master/master.go:14-26 Master')}（Workers/MapTasks/ReduceTasks 三张表 + mux + crashChan）、{L('worker/worker.go:20-33 Worker')}。单机模式下 worker 是 <b>goroutine</b>（每个仍占独立 TCP 端口）{L('util.go:79-85')}；多进程模式由 cmd/master.go + cmd/worker.go 分别启动 {SRC}</dd>
<dt>③ 关键参数与默认值</dt><dd>nReduce=10 硬编码 {L('src/main/mrcoordinator.go:23')} {SRC}；完整版 -w 默认 4、-r 默认 1、--port 默认 10000 {L('util.go:56-58')} {SRC}</dd>
<dt>④ 调用链</dt><dd>完整版：cmd/main.go → ParseArg {L('util.go:15')} → StartSingleMachineJob {L('singleMachine.go:9')} → 两个 goroutine：startMaster（gRPC serve → waitForEnoughWorker → distributeWork → distributeMapTask → distributeReduceTask → endWorkers {L('master/mainInterface.go:27-54')}）与 startSingleMachineWorker {SRC}</dd>
<dt>⑤ 为什么这样设计</dt><dd>单 master 换全局视野简单：任务状态一份、加锁即可，不需要共识协议。进程隔离（骨架）让 crash 测试能真的 kill 进程；goroutine（完整版单机）省进程开销但崩溃只能模拟。{INF}</dd>
<dt>⑥ 常见误区</dt><dd>「worker 越多越快」——完整版 map 任务数=worker 数 {L('master/master.go:104 newMapTasks(numWorkers)')}，加 worker 同时改变了切分粒度；且 master 忙等所有 worker 注册齐才开工 {L('master/master.go:83-90')}，有一个起不来全作业卡死 {SRC}</dd>
</dl></div>"""},
{"title":"主流程（Map→Shuffle→Reduce）","html":f"""
<div class="card"><p>本模块篇幅加倍——已做成独立的 <a href="#flow" data-goto="flow">12 步交互动画</a>（含崩溃慢路径）。此处补充动画之外的三个深层细节：</p>
<h3>1. 顺序版是「协议的标准答案」</h3>
<p>mrsequential.go 单进程跑完全部：读文件→Map→全局 sort→双指针分组→Reduce→写 mr-out-0 {L('src/main/mrsequential.go:38-86')} {SRC}。注释原话："a big difference from real MapReduce is that all the intermediate data is in one place, intermediate[], rather than being partitioned into NxM buckets." {L('src/main/mrsequential.go:53-57')} {CMT}。测试拿它当 oracle：分布式结果 sort 后必须与它 cmp 一致 {L('src/mr/util.go:81-102 mkCorrectOutput')} {SRC}</p>
<h3>2. 分组不需要 hashmap——排序+双指针</h3>
<p>sort 之后同 key 必相邻，i..j 扫一段就是一个 key 的全部 values {L('src/main/mrsequential.go:68-84')}。C 程序员的直觉：这就是 qsort 后线性扫描去重，O(n log n) 排序换 O(1) 额外空间的分组。BWbwchen 同款 {L('worker/worker.go:212-228')} {SRC}</p>
<h3>3. 中间数据的编码差异</h3>
<p>骨架文档建议 JSON 逐条编码（json.NewDecoder 循环 Decode）{CMT}；BWbwchen 整个桶一次 json.Marshal {L('worker/worker.go:170')}，KV 字段 tag 是 <code>k</code>/<code>v</code> {L('worker/kv.go:4-5')} {SRC}。整桶编码意味着读取端必须等整个文件传完才能解析——流式性差 {INF}</p></div>"""},
{"title":"状态存储层（任务表与持久化）","html":f"""
<div class="card"><dl class="six">
<dt>① 作用</dt><dd>记住「哪个任务在谁手里、完成没有、中间文件在哪」。这是容错的全部依据。</dd>
<dt>② 关键文件·结构体</dt><dd>
{L('master/mapTaskInfo.go:9-19 MapTaskInfo/FileInfo')}：Files=[]FileInfo{{FileName,From,To}}（行区间分片）+ TaskState + UUID {SRC}<br>
{L('master/reduceTaskInfo.go:8-17 ReduceTaskInfo/IMDInfo')}：IMDs=[]IMDInfo{{IP,FileName}}——reduce 任务的输入是「去谁那里拿哪个文件」的地址清单 {SRC}<br>
状态常量：TASK_IDLE/INPROGRESS/COMPLETED 与 WORKER_IDLE/BUSY/UNKNOWN，iota 枚举 {L('master/mainInterface.go:11-21')} {SRC}</dd>
<dt>③ 关键参数</dt><dd>无持久化参数——所有状态都在内存。唯一「落盘」的是中间数据文件本身。</dd>
<dt>④ 数据流</dt><dd>distributeWork 按行数均分：totalLine/numWorkers，余数前几个 worker 各多 1 行 {L('master/master.go:108-122')} {SRC} → MapTasks[i].addFile → toRPC 转 protobuf {L('master/mapTaskInfo.go:45')} → worker 端 partialContent 按 [From,To) 行号截取 {L('worker/worker.go:113-136')} {SRC}</dd>
<dt>⑤ 设计动机</dt><dd>master 状态不持久化：lab 尺度作业短，master 挂了直接重跑整个作业比实现 WAL 便宜 {INF}。论文里 master 有 checkpoint，这里刻意简化。</dd>
<dt>⑥ 常见误区</dt><dd>「按行切分=按字节切分」——不是。worker 拿到行号区间后仍要从头 scan 整个文件数行 {L('worker/worker.go:126-133')}，每个 worker 都读全文件，I/O 是 O(文件数×worker 数) {SRC}。论文按 64MB 字节块切分才有真正的读放大控制 {INF}</dd>
</dl></div>"""},
{"title":"对外协议栈（RPC）","html":f"""
<div class="card"><dl class="six">
<dt>① 作用</dt><dd>coordinator 与 worker 之间的唯一对话通道：要任务/交任务/报位置/拉数据/健康检查。</dd>
<dt>② 关键文件·函数</dt><dd>
骨架：net/rpc + HTTP + gob，Unix socket {L('src/mr/coordinator.go:27-36 server')}；客户端每次 call 新建连接 {L('src/mr/worker.go:70-83 call')}；RPC 消息定义 {L('src/mr/rpc.go:14-20')}（仅示例，字段必须大写开头才能被 gob 序列化 {CMT}）{SRC}<br>
完整版：gRPC/protobuf。Master 服务 2 个方法 {L('rpc/master.proto:4-8')}；Worker 服务 5 个 {L('rpc/worker.proto:4-12')} {SRC}</dd>
<dt>③ 关键参数与默认值</dt><dd>注册 2s {L('worker/rpcClient.go:35')}；Map/Reduce 20s {L('master/rpcClient.go:40,65')}；UpdateIMD/GetIMD/End 1s {L('worker/rpcClient.go:61,89; master/rpcClient.go:90')}；Health 5ms {L('master/rpcClient.go:116')}。全部脚本提取，见参数手册 {SRC}</dd>
<dt>④ 调用链（拉数据）</dt><dd>reducer → GetIMDData(ip,filename) → 对端 worker 读文件返回 JSON 字符串 {L('worker/worker.go:236-252')} → json.Unmarshal 成 []KV {L('worker/rpcClient.go:108')} {SRC}</dd>
<dt>⑤ 设计动机</dt><dd>骨架用 Unix socket：单机实验免端口冲突，20 位随机名支持并行测试 {L('src/mr/util.go:73-78')} {SRC}。完整版 pull 数据走 worker↔worker 直连而不经 master 中转——数据面与控制面分离，master 只传元数据 {INF}（结构上如此 {SRC}）。</dd>
<dt>⑥ 常见误区</dt><dd>「gRPC Dial 失败会报错」——grpc.Dial 默认非阻塞，连接错误到调用时才暴露 {L('worker/rpcClient.go:26-32')} 只 log.Warn {SRC}。「健康检查在保命」——checkWorkersHealth 函数体全部被注释 {L('master/workerhealth.go:22-33')}，1s Ticker 空转 {SRC}；注释宣称的『连续 3 次 unknown 判死』{L('master/workerhealth.go:9')} 未实现 {UNK}</dd>
</dl></div>"""},
{"title":"底层执行引擎（插件与并发）","html":f"""
<div class="card"><dl class="six">
<dt>① 作用</dt><dd>把用户业务逻辑（Map/Reduce 函数）安全地装进框架进程并跑起来。</dd>
<dt>② 关键文件·函数</dt><dd>
plugin.Open + Lookup("Map")/Lookup("Reduce") + 类型断言 {L('src/main/mrworker.go:32-49 loadPlugin')}；完整版签名多一个 MrContext 参数 {L('worker/mainInterface.go:53-73')} {SRC}<br>
发射通道：MrContext{{Chan chan KV}} 缓冲 100 {L('worker/emit.go:3-11')}，EmitIntermediate/Emit 都是往 channel 投递 {L('worker/emit.go:13-19')} {SRC}</dd>
<dt>③ 关键参数</dt><dd>channel 缓冲=100 {L('worker/emit.go:9')}；done channel 缓冲=100 {L('worker/worker.go:56')}；filenameChan 缓冲=20 {L('worker/worker.go:141')} {SRC}</dd>
<dt>④ 调用链（Map 内部并发）</dt><dd>每个输入分片一个 goroutine 跑 Mapf {L('worker/worker.go:58-64')} → 主 select 循环：收 KV 就 round-robin 进桶、收 done 计数、凑齐分片数 close(mapChan) {L('worker/worker.go:75-93')} → 每桶一个 goroutine 并行写文件 {L('worker/worker.go:143-147')} {SRC}</dd>
<dt>⑤ 设计动机</dt><dd>channel 缓冲=有界队列：生产快消费慢时自然背压，防止 KV 无限堆积撑爆内存 {INF}。C 类比：这就是个带锁环形缓冲 + 条件变量，Go 用 select 把「等数据/等完成」合成一个事件循环。</dd>
<dt>⑥ 常见误区</dt><dd>「select 两个 case 同时就绪会先处理 KV」——Go select 随机选。done 全部到齐但 channel 里还有存货时 close，靠 range/channel 关闭后仍可读完缓冲的语义保证不丢 {L('worker/worker.go:78-91')} {SRC}。另一个：done 计数==len(in.Files) 才 close，若某 goroutine panic 则永远不 close，主循环卡死——未见 recover {UNK}</dd>
</dl></div>"""},
{"title":"高性能路径","html":f"""
<div class="card"><dl class="six">
<dt>① 作用</dt><dd>让慢环节（磁盘 I/O、串行计算）不拖垮整体吞吐。</dd>
<dt>② 机制清单（每条都有源码落点，拒绝空话）</dt><dd>
1. <b>tmpfs 中间存储</b>：inRAM=true 时写 /dev/shm，跳过磁盘 I/O {L('worker/worker.go:175')}，默认开启 {L('util.go:59')} {SRC}<br>
2. <b>桶级并行写</b>：nReduce 个 goroutine 同时写各自的中间文件 {L('worker/worker.go:143-147')} {SRC}<br>
3. <b>分片级并行 Map</b>：每文件分片一个 goroutine {L('worker/worker.go:60-63')} {SRC}<br>
4. <b>任务级并行派发</b>：每任务一个 goroutine 发 RPC，master 不串行等待 {L('master/master.go:215-228')} {SRC}<br>
5. <b>数据面直连</b>：reducer 直接从 mapper 拉文件，master 不中转大数据 {L('worker/rpcClient.go:84-114')} {SRC}</dd>
<dt>③ 关键参数</dt><dd>-m/--inRAM 默认 true {L('util.go:59')} {SRC}</dd>
<dt>④ 数据流</dt><dd>Map goroutines →(chan 100)→ 分区循环 →(nReduce 桶)→ 并行写 tmpfs → UpdateIMDInfo 只报文件名 → reducer 并行拉取。</dd>
<dt>⑤ 设计动机</dt><dd>MapReduce 瓶颈通常在 shuffle I/O 而非计算——tmpfs 直接消掉中间落盘 {INF}（机制本身 {SRC}）。</dd>
<dt>⑥ 常见误区</dt><dd>「tmpfs 只是快」——它还意味着<b>掉电/重启即丢</b>，且占的是物理内存；大作业会把内存挤爆 {INF}。macOS 无 /dev/shm，此路径不可用（Linux 特性）{INF}。骨架完全没有这些加速——它的「高性能」仅靠多进程并行 {SRC}</dd>
</dl></div>"""},
{"title":"资源控制与容错调度","html":f"""
<div class="card"><dl class="six">
<dt>① 作用</dt><dd>没有 QoS/限流器，但有<b>故障调度</b>：检测坏 worker、把任务倒给好 worker、防止重复计数。</dd>
<dt>② 关键文件·函数</dt><dd>
orDone：完成/崩溃双 channel 合流，数满 numberOfTasks 个完成才退出 {L('master/master.go:175-201')} {SRC}<br>
availableWorkers：扫描 Workers 找 IDLE，全 UNKNOWN 则 log.Panic("No enough worker!") {L('master/master.go:126-156')} {SRC}<br>
重派：taskStates(sync.Map) 按 UUID 存任务副本，crashChan 触发找回重发 {L('master/master.go:206,238-255')} {SRC}</dd>
<dt>③ 关键参数</dt><dd>Map/Reduce RPC 20s 超时=事实上的故障检测窗口 {L('master/rpcClient.go:40,65')}；crashChan 缓冲 100 {L('master/master.go:37')}；骨架契约 10s 重派 {CMT} {SRC}</dd>
<dt>④ 调用链（崩溃恢复）</dt><dd>client.Map 超时/出错 → false → worker.SetState(UNKNOWN) + crashChan←UUID {L('master/master.go:218-222')} → orDone 转发 → availableWorkers(1) → taskStates.Load(crashUUID) → go 重发 → 成功 finish←UUID {L('master/master.go:232-256')} {SRC}</dd>
<dt>⑤ 设计动机</dt><dd>用「重算」而非「状态复制」做容错：Map/Reduce 是确定性纯函数，重算代价=一次任务执行，比维护副本便宜。这正是论文的核心思想，也是大模型弹性训练重启 rank 的同一逻辑 {INF}</dd>
<dt>⑥ 常见误区</dt><dd>「Self loop 保护完备」——只挡了重派给同一个崩溃 worker {L('master/master.go:235-237')}，但 Health() 只认 IDLE {L('master/workerInfo.go:27-32')}，BUSY 的健康 worker 不会被选中，可派对象少时可能长时间空转 {SRC}+{INF}。「orDone 能去重」——未见对同一任务重复完成的去重逻辑 {UNK}</dd>
</dl></div>"""},
{"title":"命令行与运维入口","html":f"""
<div class="card"><dl class="six">
<dt>① 作用</dt><dd>三种启动形态：单机一体、多进程 master、多进程 worker；外加顺序参考版。</dd>
<dt>② 关键文件</dt><dd>
骨架：mrcoordinator {L('src/main/mrcoordinator.go:17')}（用法 <code>mrcoordinator sockname pg*.txt</code>）、mrworker {L('src/main/mrworker.go:19')}（<code>mrworker wc.so sockname</code>）、mrsequential {L('src/main/mrsequential.go:25')} {SRC}<br>
完整版：cmd/main.go（单机）/cmd/master.go/cmd/worker.go，cobra 解析 6 个 flag {L('util.go:52-59')} {SRC}</dd>
<dt>③ 关键参数</dt><dd>-i 输入（必填）、-p 插件（必填）、-r=1、-w=4、--port=10000、-m=true {L('util.go:52-59')}，全部脚本提取 {SRC}</dd>
<dt>④ 调用链</dt><dd>ParseArg 里 filepath.Glob 展开输入与插件通配符 {L('util.go:30-46')} → MasterIP=":"+port {L('util.go:48')} → 单机模式 worker 端口=fmt(":1000%d",i+1) {L('util.go:82')} {SRC}</dd>
<dt>⑤ 设计动机</dt><dd>同一二进制三种子命令，部署形态切换零重编译 {INF}（结构 {SRC}）。</dd>
<dt>⑥ 常见误区</dt><dd>-w 在 master 侧是「worker 总数」、在 worker 侧是「自己的 ID」——usage 原文写明但极易传错 {L('util.go:57')} {SRC}。日志级别 init 里硬编码 TraceLevel {L('master/mainInterface.go:23-25')}，生产没法关 {SRC}</dd>
</dl></div>"""},
{"title":"构建、测试与调试","html":f"""
<div class="card"><dl class="six">
<dt>① 作用</dt><dd>骨架的真正价值：一套「验收标准」测试 + 故障注入插件，任何实现都能被它拷打。</dd>
<dt>② 关键文件·函数</dt><dd>
7 个测试 {L('src/mr/mr_test.go')}：TestWc(:9)/TestIndexer(:25)/TestMapParallel(:42)/TestReduceParallel(:62)/TestJobCount(:79)/TestEarlyExit(:97)/TestCrashWorker(:130) {SRC}<br>
构建：make mr → go build -race 三个 main + 8 个 -buildmode=plugin 插件 {L('src/Makefile mr-build')} {SRC}</dd>
<dt>③ 关键参数</dt><dd>-race 竞态检测默认开；go1.17.0~1.17.5 的 x86 Mac 自动关（check-version 分支）{L('src/Makefile')} {SRC}+{CMT}（注释原话："-race with plug-ins on x86 MacOS 12 with go1.17 before 1.17.6 sometimes crash."）</dd>
<dt>④ 测试机制（怎么证明并行/容错）</dt><dd>
并行证明：mtiming/rtiming 插件写 <code>mr-worker-phase-pid</code> 标记文件，扫目录+kill(pid,0) 探活数同伴 {L('src/mrapps/mtiming.go:19-62 nparallel')} {SRC}——C 程序员秒懂：kill 0 信号就是探活。<br>
执行次数证明：jobcount 插件每次 Map 往共享文件追加一行，Reduce 数行数必须=8 {L('src/mr/mr_test.go:90')} {SRC}<br>
崩溃恢复证明：crash.so 分布式 vs nocrash.so 顺序版，cmp 对账 {L('src/mr/mr_test.go:139-156')} {SRC}<br>
早退检测：TestEarlyExit 在第一个进程退出瞬间快照输出，全部退出后再比对——输出不许再变 {L('src/mr/mr_test.go:97-128')} {SRC}</dd>
<dt>⑤ 设计动机</dt><dd>用「文件系统当共享黑板」做进程间观测，不引入任何监控组件——测试自身零依赖 {INF}（机制 {SRC}）。</dd>
<dt>⑥ 常见误区</dt><dd>「测试挂了是实现错」——也可能是插件与主程序 Go 版本/依赖不一致导致 plugin.Open 失败；先跑 mrsequential 排除环境问题 {INF}。完整版测试只有 master 单测（mock RPC 客户端）{L('master/master_test.go')}，无端到端崩溃测试 {SRC}</dd>
</dl></div>"""},
]

GLOSSARY=[
 {"zh":"映射","en":"Map","def":"用户提供的纯函数：输入 (文件名,内容)，输出一组中间 KV。骨架签名 func(string,string)[]mr.KeyValue（src/mrapps/wc.go:19）。"},
 {"zh":"归约","en":"Reduce","def":"用户提供的聚合函数：输入 (key, 该 key 的全部 values)，输出一个字符串。wc 里就是 len(values)（src/mrapps/wc.go:37）。"},
 {"zh":"洗牌","en":"Shuffle","def":"把散在各 mapper 的中间 KV 按分区规则搬运/汇聚到对应 reducer 的过程：写桶（分区）+ 拉取 + 排序。"},
 {"zh":"分区函数","en":"Partitioner","def":"决定 KV 进哪个 reduce 桶。骨架 ihash(key)%nReduce（FNV-1a）；BWbwchen 为 round-robin（worker/worker.go:81），后者需 merge 二阶段补救。"},
 {"zh":"协调者","en":"Coordinator / Master","def":"派任务、管状态、判超时的单点大脑。骨架 coordinator.go，完整版 master/master.go。"},
 {"zh":"工作者","en":"Worker","def":"干活的进程/goroutine：跑 Map 或 Reduce，向 master 汇报。"},
 {"zh":"中间文件","en":"Intermediate File","def":"Map 输出按桶落盘的文件，M×R 个。骨架约定 mr-X-Y；BWbwchen 写 /dev/shm/imd-uuid-task.txt。"},
 {"zh":"幂等","en":"Idempotent","def":"同一操作执行多次效果与一次相同。Map/Reduce 确定性重算安全的前提，是任务重派容错的理论根基。"},
 {"zh":"原子重命名","en":"Atomic Rename","def":"写临时文件再 os.Rename 到最终名。rename 在同一文件系统内是原子的，读者要么看到旧文件要么看到完整新文件，不会看到半截（lab 文档要求）。"},
 {"zh":"远程过程调用","en":"RPC (Remote Procedure Call)","def":"像调本地函数一样调另一进程的方法。骨架用 net/rpc+gob over Unix socket；完整版用 gRPC+protobuf over TCP。"},
 {"zh":"Unix 域套接字","en":"Unix Domain Socket","def":"本机进程间通信通道，走文件系统路径不走网络栈，比 TCP loopback 少一层协议开销（src/mr/coordinator.go:31）。"},
 {"zh":"gob 编码","en":"gob","def":"Go 标准库二进制序列化格式，net/rpc 默认编码。只序列化大写开头的导出字段。"},
 {"zh":"FNV-1a 哈希","en":"FNV-1a Hash","def":"轻量非加密哈希：逐字节异或再乘素数。ihash 用它 & 0x7fffffff 清符号位保证桶号非负（src/mr/worker.go:18-22）。"},
 {"zh":"Go 插件","en":"Go Plugin (-buildmode=plugin)","def":"把 Go 包编译成 .so，运行时 plugin.Open+Lookup 加载，类比 C 的 dlopen/dlsym。仅 Linux/macOS/FreeBSD 支持。"},
 {"zh":"临时内存文件系统","en":"tmpfs (/dev/shm)","def":"用物理内存模拟的文件系统，读写即内存速度，掉电即空。BWbwchen 默认把中间文件写这里（worker/worker.go:175）。"},
 {"zh":"背压","en":"Backpressure","def":"下游消费不动时让上游阻塞的机制。缓冲 100 的 chan KV 满了 Emit 就阻塞，天然限流（worker/emit.go:9,13）。"},
 {"zh":"通道","en":"Go Channel","def":"goroutine 间的类型安全队列，select 可同时等多个 channel。类比 C 的带锁环形缓冲+条件变量。"},
 {"zh":"竞态检测器","en":"Race Detector (-race)","def":"Go 工具链运行时插桩，检测无锁并发读写。make mr 默认开启（src/Makefile）。"},
 {"zh":"探活信号","en":"kill(pid, 0)","def":"发 0 号信号不做任何事，只检查进程是否存在。测试插件用它数活着的同伴（src/mrapps/mtiming.go:45）。"},
 {"zh":"确定性函数","en":"Deterministic Function","def":"同输入必同输出、无副作用的函数。crash 插件 Reduce 先 sort values 就是为了输出确定性（src/mrapps/crash.go:48-53）。"},
]

CHECKS=[
 {"level":"src","text":"骨架 Coordinator 结构体为空，任务表/RPC handler 均为作业留白","loc":"src/mr/coordinator.go:10-13"},
 {"level":"src","text":"nReduce=10 是 main 里的硬编码实参，不是 CLI 参数","loc":"src/main/mrcoordinator.go:23"},
 {"level":"src","text":"骨架 RPC 走 Unix socket + net/rpc(HTTP)，每次 call 新建连接","loc":"src/mr/coordinator.go:31; src/mr/worker.go:70-83"},
 {"level":"src","text":"ihash = FNV-1a 32bit & 0x7fffffff（清符号位）","loc":"src/mr/worker.go:18-22"},
 {"level":"src","text":"顺序版排序+双指针分组，输出格式 '%v %v\\n'","loc":"src/main/mrsequential.go:59-84"},
 {"level":"src","text":"crash 插件：<330/1000 崩溃，330~659/1000 睡 0~10000ms","loc":"src/mrapps/crash.go:20-32"},
 {"level":"src","text":"BWbwchen 分区是 round-robin，与 key 无关","loc":"worker/worker.go:81"},
 {"level":"src","text":"BWbwchen 中间文件默认写 /dev/shm（-m 默认 true）","loc":"worker/worker.go:175; util.go:59"},
 {"level":"src","text":"BWbwchen 中间文件直接 os.Create 覆写，无临时文件+rename","loc":"worker/worker.go:180"},
 {"level":"src","text":"Map/Reduce RPC 超时 20s；Health 5ms；注册 2s；IMD/End 1s","loc":"master/rpcClient.go:40,65,116; worker/rpcClient.go:35,61,89"},
 {"level":"src","text":"checkWorkersHealth 函数体全部被注释，1s Ticker 空转","loc":"master/workerhealth.go:13,22-33"},
 {"level":"src","text":"崩溃重派链：crashChan → orDone → availableWorkers → taskStates.Load → 重发","loc":"master/master.go:218-255"},
 {"level":"src","text":"map 任务数=worker 数；输入按行数均分，余数前几个 worker 各+1 行","loc":"master/master.go:104,108-122"},
 {"level":"src","text":"worker 端按行号截取仍从头 scan 全文件","loc":"worker/worker.go:126-133"},
 {"level":"src","text":"MrContext channel 缓冲 100；每分片/每桶/每任务各一个 goroutine","loc":"worker/emit.go:9; worker/worker.go:60,143; master/master.go:215"},
 {"level":"src","text":"输出文件按 worker ID 命名 mr-out-<ID>.txt","loc":"worker/worker.go:205"},
 {"level":"src","text":"测试用标记文件+kill(pid,0) 证明并行；jobcount 数执行次数；cmp 对账顺序版","loc":"src/mrapps/mtiming.go:19-62; src/mr/mr_test.go:79-93,130-157"},
 {"level":"src","text":"make mr 默认 -race；go1.17.0-5 x86 Mac 自动关闭","loc":"src/Makefile check-version"},
 {"level":"cmt","text":"10 秒重派超时是 lab 文档要求：\"for this lab, use ten seconds\"","loc":"官方 lab-mr.html（骨架源码未实现）"},
 {"level":"cmt","text":"原子写要求文档原话：\"using a temporary file and atomically renaming it once it is completely written\"","loc":"官方 lab-mr.html"},
 {"level":"cmt","text":"『连续 3 次 unknown 判死』注释原话：\"If there are 3 continuous unknow, we thought that that worker is dead.\"——未实现","loc":"master/workerhealth.go:9"},
 {"level":"cmt","text":"顺序版与真实 MapReduce 的差异注释：\"all the intermediate data is in one place … rather than being partitioned into NxM buckets\"","loc":"src/main/mrsequential.go:53-57"},
 {"level":"cmt","text":"coordinatorSock 注释写 /var/tmp，代码实际 /tmp——注释与实现不一致","loc":"src/mr/util.go:71 vs :75"},
 {"level":"inf","text":"单 master 无持久化是刻意简化：短作业重跑比 WAL 便宜","loc":"master/master.go（无持久化代码）"},
 {"level":"inf","text":"tmpfs 加速的代价：掉电即丢、占物理内存、macOS 不可用","loc":"worker/worker.go:175"},
 {"level":"inf","text":"channel 缓冲构成天然背压；数据面直连让 master 只传元数据","loc":"worker/emit.go:9; worker/rpcClient.go:84"},
 {"level":"inf","text":"BWbwchen 输出按 worker ID 命名，worker 复用跑多个 reduce 任务时可能覆盖","loc":"worker/worker.go:205（未见防覆盖处理）"},
 {"level":"inf","text":"大模型映射表（DDP↔Map、MoE all-to-all↔Shuffle、AllReduce↔Reduce）为教学类比","loc":"首页映射表"},
 {"level":"unk","text":"骨架的任务超时/重派/去重逻辑——留白，未在源码中确认","loc":"src/mr/coordinator.go"},
 {"level":"unk","text":"BWbwchen orDone 对同一任务重复完成的去重——未在源码中确认","loc":"master/master.go:175-201"},
 {"level":"unk","text":"Map goroutine panic 后 done channel 永不凑齐的恢复路径——未见 recover","loc":"worker/worker.go:58-93"},
]

data={"facts":{"skeleton":{"baseline":facts["skeleton"]["baseline"],"line_counts":facts["skeleton"]["line_counts"]},
               "full":{"baseline":facts["full"]["baseline"],"line_counts":facts["full"]["line_counts"]}},
      "manual":manual,"modules":MODULES,"glossary":GLOSSARY,"checks":CHECKS}

html=open(f"{BASE}/site/index.html").read()
payload="const DATA="+json.dumps(data,ensure_ascii=False)+";"
assert "/*__DATA__*/" in html
html=html.replace("/*__DATA__*/",payload)
open(f"{BASE}/site/index.html","w").write(html)
print(f"OK: injected {len(payload)} bytes; modules={len(MODULES)}, glossary={len(GLOSSARY)}, checks={len(CHECKS)}")