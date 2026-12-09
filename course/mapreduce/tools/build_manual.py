#!/usr/bin/env python3
"""从 facts.json 生成参数手册 + 数据结构表（网页消费）。
筛选标准（写进网页）：影响大=改变并行度/正确性/容错语义；常调=CLI可调或实验必改；易误解=命名/注释与实际行为不符。"""
import json, os

facts = json.load(open(os.path.expanduser("~/git/mapreduce-course/facts.json")))

def sf(key):
    return facts["special_facts"][key]

# 每条参数: name, repo, value(从facts取), loc, criteria[], why, misconception
P = []
def add(name, repo, default, loc, criteria, effect, trap=""):
    P.append({"name": name, "repo": repo, "default": default, "loc": loc,
              "criteria": criteria, "effect": effect, "trap": trap})

sk = "6.5840骨架"; fu = "BWbwchen完整版"

# ---- 骨架 ----
add("nReduce", sk, "10（硬编码）",
    f"src/main/mrcoordinator.go:{sf('nReduce_hardcode')[0]['line']}",
    ["影响大","易误解"],
    "决定 reduce 任务数=输出文件数 mr-out-0..N-1，也决定每个 mapper 要写几个中间桶。",
    "以为是命令行参数——其实是 main 里写死的第三个实参，改它要改代码重编译。")
add("任务重派超时", sk, "10 秒（lab 文档要求）",
    "官方 lab-mr.html 文档（源码未实现，需学生自己写）",
    ["影响大","常调","易误解"],
    "worker 领任务后 10s 未完成，coordinator 应把同一任务发给别的 worker。",
    "这不是框架自带的：骨架里没有任何超时逻辑，是作业要求；文档原话 'for this lab, use ten seconds'。")
add("crash 插件崩溃概率", sk, "33% 崩溃 + 33% 延迟0~10s + 34% 正常",
    f"src/mrapps/crash.go:{sf('crash_prob')[1]['line']}-{sf('crash_prob')[3]['line']}",
    ["易误解"],
    "crypto/rand 取 [0,1000)：<330 直接 os.Exit(1)；330~659 随机睡最多 10000ms；否则正常返回。",
    "以为 crash.so 必崩——它是概率性的，测试靠反复重启 worker 兜底（mr_test.go:130 TestCrashWorker）。")
add("ihash 分区函数", sk, "FNV-1a 32bit & 0x7fffffff",
    f"src/mr/worker.go:{sf('ihash')[2]['line']}-{sf('ihash')[4]['line']}",
    ["影响大","易误解"],
    "ihash(key)%nReduce 决定 key 进哪个 reduce 桶；同一 key 无论哪个 mapper 产出都进同一桶。",
    "& 0x7fffffff 不是装饰：清掉符号位保证非负，否则 % 可能得负数导致数组越界。")
add("Done() 轮询间隔", sk, "1 秒",
    "src/main/mrcoordinator.go:24-26",
    ["常调"],
    "main 每秒问一次 Done()，全部任务完成后再睡 1s 退出。",
    "最后多睡 1s 是给还在途的 RPC 留收尾时间，不是随手写的。")
add("RPC 通道", sk, "Unix domain socket /tmp/5840-mr-<20位随机>",
    "src/mr/util.go:73-78 coordinatorSock()",
    ["易误解"],
    "coordinator 与 worker 走本机 Unix socket + net/rpc(HTTP+gob)，不是 TCP 网络。",
    "注释写 /var/tmp 但代码实际是 /tmp——注释与实现不一致的活例子（util.go:71 vs :75）。")

# ---- 完整版 ----
flags = next(f["flags"] for f in facts["full"]["files"] if f["file"]=="util.go")
fmap = {f["flag"]: f for f in flags}
add("-r/--reduce", fu, fmap['reduce']['default'],
    f"util.go:{fmap['reduce']['line']}",
    ["影响大","常调"],
    "reducer 个数=输出文件数；也决定每个 map worker 的中间桶数 imdKV[nReduce]。",
    "nWorker < nReducer 时直接 panic('Need more worker!')（util.go:69-71）。")
add("-w/--worker", fu, fmap['worker']['default'],
    f"util.go:{fmap['worker']['line']}",
    ["影响大","常调","易误解"],
    "master 模式下=worker 总数，决定 map 任务切分数；worker 模式下同一个 flag 却是 worker 的 ID。",
    "一个 flag 两种语义（usage 原文写明），多进程模式容易传错。")
add("--port", fu, fmap['port']['default'],
    f"util.go:{fmap['port']['line']}",
    ["常调"],
    "master gRPC 监听端口；worker 端口是 :1000<id+1> 字符串拼接（util.go:82,118）。",
    "worker 端口不是 port+id 算术，是 ':1000'+fmt(id+1)——id≥9 时端口变成 :100010，六位数。")
add("-m/--inRAM", fu, fmap['inRAM']['default'],
    f"util.go:{fmap['inRAM']['line']}",
    ["影响大","易误解"],
    "true 时中间文件写 /dev/shm（tmpfs 内存盘），false 写 output/ 目录（worker.go:175,177）。",
    "默认 true 意味着崩溃后中间数据全丢（tmpfs 掉电即空）；且 /dev/shm 是 Linux 特性，macOS 没有。")
add("Map/Reduce RPC 超时", fu, "20 秒",
    f"master/rpcClient.go:{sf('map_call_timeout')[0]['line']},65",
    ["影响大","易误解"],
    "master 调 worker.Map/Reduce 的 gRPC context 超时 20s，超时即认为 worker 失败进入重派。",
    "这是硬编码不是任务大小自适应：处理大文件超过 20s 会被误判为崩溃、任务被重复执行。")
add("Health RPC 超时", fu, "5 毫秒",
    f"master/rpcClient.go:{sf('map_call_timeout')[2]['line']}",
    ["易误解"],
    "健康检查 RPC 只等 5ms，超时按 WORKER_UNKNOWN 处理。",
    "5ms 在本机都紧张，稍有调度抖动就误报；且 checkWorkersHealth 整个函数体被注释掉了（workerhealth.go:22-33），健康巡检实际是空转。")
add("健康巡检周期", fu, "1 秒 Ticker",
    "master/workerhealth.go:13",
    ["易误解"],
    "PeriodicHealthCheck 每秒 tick 一次调 checkWorkersHealth。",
    "注释说'连续3次unknown判死'（workerhealth.go:9），但函数体全被注释，未实现——真正的故障检测靠 Map/Reduce RPC 的 20s 超时。")
add("MrContext channel 缓冲", fu, "100",
    "worker/emit.go:9",
    ["影响大"],
    "EmitIntermediate 往缓冲 100 的 chan KV 投递；分区循环消费。缓冲让 map 计算与分区写入流水线化。",
    "缓冲满时 Emit 阻塞——这是天然的背压（backpressure），不是 bug。")
add("中间文件分区方式", fu, "round-robin（i=(i+1)%nReduce）",
    f"worker/worker.go:{sf('round_robin_partition')[0]['line']}",
    ["影响大","易误解"],
    "按 KV 到达顺序轮流发进 nReduce 个桶，与 key 无关。",
    "这是与论文最大的偏差：同一 key 会散进不同 reducer！所以 mrapps 里要配 merge.go 做二阶段求和，wc 单跑结果不对账。")
add("worker 注册超时", fu, "2 秒",
    "worker/rpcClient.go:35",
    ["常调"],
    "WorkerRegister 的 gRPC 超时 2s，失败 log.Panic 直接崩。",
    "worker 启动早于 master 监听时会直接 panic，没有重试。")
add("UpdateIMD/GetIMD/End 超时", fu, "1 秒",
    "worker/rpcClient.go:61,89; master/rpcClient.go:90",
    ["常调","易误解"],
    "中间文件元数据上报、拉取中间数据、结束通知的 RPC 超时都是 1s。",
    "GetIMDData 拉整个中间文件也只给 1s——大文件跨机必超时 panic。")

manual = {
 "criteria_doc": {
   "影响大": "改变并行度、正确性或容错语义的参数",
   "常调": "CLI 暴露、或做实验必须改动的参数",
   "易误解": "命名/注释/文档与实际实现不一致，或默认值有坑"},
 "params": P}

# 数据结构浏览器：从 facts types 提取字段（重新解析字段行）
import re
def struct_fields(root, rel, tname):
    lines = open(os.path.join(root, rel)).readlines()
    out=[]; inside=False; start=0
    for i,l in enumerate(lines,1):
        m0 = re.match(rf'^type\s+{tname}\s+struct\s*\{{(.*)$', l)
        if m0:
            start=i
            rest = m0.group(1).strip()
            if rest.startswith('}'):  # 空结构体 struct{}
                break
            inside=True; continue
        if inside:
            if l.strip()=="}": break
            s=l.strip()
            if not s or s.startswith("//"): continue
            m=re.match(r'(\w+)\s+(.+?)(?:\s+`(.*)`)?$', s)
            if m: out.append({"field":m.group(1),"type":m.group(2).strip(),"line":i})
    return {"name":tname,"file":rel,"line":start,"fields":out}

structs=[]
for side,key in (("skeleton","6.5840骨架"),("full","BWbwchen完整版")):
    root=facts[side]["root"]
    for f in facts[side]["files"]:
        for t in f["types"]:
            if t["kind"]=="struct":
                s=struct_fields(root,f["file"],t["name"])
                s["repo"]=key
                structs.append(s)
manual["structs"]=structs
out=os.path.expanduser("~/git/mapreduce-course/manual.json")
json.dump(manual,open(out,"w"),ensure_ascii=False,indent=1)
print(f"OK -> {out}: {len(P)} params, {len(structs)} structs")
