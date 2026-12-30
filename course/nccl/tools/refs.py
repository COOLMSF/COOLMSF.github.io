#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
NCCL 全景源码课 · 锚点解析器

内容里不手写行号：所有 `loc` 都写成锚点名（例如 initTransportsRank），
由本脚本在源码里按正则定位到真实行号，再拼成 "路径:行号"。
源码版本漂移时行号会自动跟着变；锚点找不到时构建直接失败。

用法：
  python3 tools/refs.py            # 列出全部锚点及其解析结果
  from refs import resolve, render # 构建时使用
"""
import os
import re
import sys

REPO = os.environ.get("NCCL_REPO", os.path.expanduser("~/git/nccl"))

# name -> (relative file, regex for the defining line)
ANCHORS = {
    # ---- init / lifecycle -------------------------------------------------
    "commFree": ("src/init.cc", r"^static ncclResult_t commFree\("),
    "ncclGetUniqueId": ("src/init.cc", r"^ncclResult_t ncclGetUniqueId\("),
    "commAlloc": ("src/init.cc", r"^static ncclResult_t commAlloc\("),
    "devCommSetup": ("src/init.cc", r"^static ncclResult_t devCommSetup\("),
    "fillInfo": ("src/init.cc", r"^static ncclResult_t fillInfo\("),
    "setupChannel": ("src/init.cc", r"^static ncclResult_t setupChannel\("),
    "ncclComputeBuffSizes": ("src/init.cc", r"^ncclResult_t ncclComputeBuffSizes\("),
    "ncclP2pSchedule": ("src/init.cc", r"^static ncclResult_t ncclP2pSchedule\("),
    "initTransportsRank": ("src/init.cc", r"^static ncclResult_t initTransportsRank\("),
    "ncclCommInitRankFunc": ("src/init.cc", r"^static ncclResult_t ncclCommInitRankFunc\("),
    "envConfigOverride": ("src/init.cc", r"^static ncclResult_t envConfigOverride\("),
    "ncclParseCommConfig": ("src/init.cc", r"^ncclResult_t ncclParseCommConfig\("),
    "ncclCommInitRankDev": ("src/init.cc", r"^static ncclResult_t ncclCommInitRankDev\("),
    "ncclCommInitRank": ("src/init.cc", r"^ncclResult_t ncclCommInitRank\("),
    "ncclCommInitAll": ("src/init.cc", r"^ncclResult_t ncclCommInitAll\("),
    "ncclCommInitRankScalable": ("src/init.cc", r"^ncclResult_t ncclCommInitRankScalable\("),
    "ncclCommFinalize": ("src/init.cc", r"^ncclResult_t ncclCommFinalize\("),
    "ncclCommDestroy": ("src/init.cc", r"^ncclResult_t ncclCommDestroy\("),
    "ncclCommAbort": ("src/init.cc", r"^ncclResult_t ncclCommAbort\("),
    "ncclCommSplit": ("src/init.cc", r"^ncclResult_t ncclCommSplit\("),
    # ---- collectives API --------------------------------------------------
    "ncclAllGather": ("src/collectives.cc", r"^ncclResult_t ncclAllGather\("),
    "ncclAllReduceConfigImpl": ("src/collectives.cc", r"^static inline ncclResult_t ncclAllReduceConfigImpl\("),
    "ncclAllReduce": ("src/collectives.cc", r"^ncclResult_t ncclAllReduce\("),
    "ncclReduceScatter": ("src/collectives.cc", r"^ncclResult_t ncclReduceScatter\("),
    "ncclFuncToString": ("src/collectives.cc", r"^const char\* ncclFuncToString\("),
    # ---- enqueue / planner ------------------------------------------------
    "ncclTestBudget": ("src/enqueue/enqueue.cc", r"^bool ncclTestBudget\("),
    "ncclInitKernelsForDevice": ("src/enqueue/enqueue.cc", r"^ncclResult_t ncclInitKernelsForDevice\("),
    "ncclAddProxyOpIfNeeded": ("src/enqueue/enqueue.cc", r"^ncclResult_t ncclAddProxyOpIfNeeded\("),
    "ncclAddWorkBatchToPlan": ("src/enqueue/enqueue.cc", r"^void ncclAddWorkBatchToPlan\("),
    "finishPlan": ("src/enqueue/enqueue.cc", r"^static void finishPlan\("),
    "ncclTasksRegAndEnqueue": ("src/enqueue/enqueue.cc", r"^ncclResult_t ncclTasksRegAndEnqueue\("),
    "ncclPrepareTasks": ("src/enqueue/enqueue.cc", r"^ncclResult_t ncclPrepareTasks\("),
    "scheduleCollTasksToPlan": ("src/enqueue/enqueue.cc", r"^static ncclResult_t scheduleCollTasksToPlan\("),
    "addP2pToPlan": ("src/enqueue/enqueue.cc", r"^static ncclResult_t addP2pToPlan\("),
    "uploadWork": ("src/enqueue/enqueue.cc", r"^static ncclResult_t uploadWork\("),
    "uploadProxyOps": ("src/enqueue/enqueue.cc", r"^static ncclResult_t uploadProxyOps\("),
    "hostStreamPlanTask": ("src/enqueue/enqueue.cc", r"^static ncclResult_t hostStreamPlanTask\("),
    "ncclLaunchPrepare": ("src/enqueue/enqueue.cc", r"^ncclResult_t ncclLaunchPrepare\("),
    "ncclLaunchKernelBefore": ("src/enqueue/enqueue.cc", r"^ncclResult_t ncclLaunchKernelBefore_NoUncapturedCuda\("),
    "ncclLaunchKernel": ("src/enqueue/enqueue.cc", r"^ncclResult_t ncclLaunchKernel\("),
    "ncclLaunchKernelAfter": ("src/enqueue/enqueue.cc", r"^ncclResult_t ncclLaunchKernelAfter_NoCuda\("),
    "ncclLaunchFinish": ("src/enqueue/enqueue.cc", r"^ncclResult_t ncclLaunchFinish\("),
    "ncclGetAlgoInfo": ("src/enqueue/enqueue.cc", r"^ncclResult_t ncclGetAlgoInfo\("),
    "calcCollChunking": ("src/enqueue/enqueue.cc", r"^static ncclResult_t calcCollChunking\("),
    "collTaskAppend": ("src/enqueue/enqueue.cc", r"^static ncclResult_t collTaskAppend\("),
    "taskAppend": ("src/enqueue/enqueue.cc", r"^static ncclResult_t taskAppend\("),
    "ncclEnqueueCheck": ("src/enqueue/enqueue.cc", r"^ncclResult_t ncclEnqueueCheck\("),
    # ---- group ------------------------------------------------------------
    "ncclGroupStart": ("src/group.cc", r"^ncclResult_t ncclGroupStart\("),
    "ncclGroupEnd": ("src/group.cc", r"^ncclResult_t ncclGroupEnd\("),
    "ncclGroupSimulateEnd": ("src/group.cc", r"^ncclResult_t ncclGroupSimulateEnd\("),
    "doLaunches": ("src/group.cc", r"^ncclResult_t doLaunches\("),
    "groupLaunchLegacy": ("src/group.cc", r"^static ncclResult_t groupLaunchLegacy\("),
    "groupLaunchEnqueueRearch": ("src/group.cc", r"^static ncclResult_t groupLaunchEnqueueRearch\("),
    "groupLaunch": ("src/group.cc", r"^static ncclResult_t groupLaunch\("),
    "ncclGroupEndInternal": ("src/group.cc", r"^ncclResult_t ncclGroupEndInternal\("),
    # ---- proxy ------------------------------------------------------------
    "ncclProxyOpToArgs": ("src/proxy.cc", r"^static ncclResult_t ncclProxyOpToArgs\("),
    "ncclProxyPost": ("src/proxy.cc", r"^ncclResult_t ncclProxyPost\("),
    "ncclProxySaveOp": ("src/proxy.cc", r"^ncclResult_t ncclProxySaveOp\("),
    "progressOps": ("src/proxy.cc", r"^static ncclResult_t progressOps\("),
    "ncclProxyGetPostedOps": ("src/proxy.cc", r"^static ncclResult_t ncclProxyGetPostedOps\("),
    "ncclProxyProgress": ("src/proxy.cc", r"^void\* ncclProxyProgress\("),
    "ncclProxyStart": ("src/proxy.cc", r"^ncclResult_t ncclProxyStart\("),
    "ncclProxyProgressCreate": ("src/proxy.cc", r"^static ncclResult_t ncclProxyProgressCreate\("),
    "ncclProxyConnect": ("src/proxy.cc", r"^ncclResult_t ncclProxyConnect\("),
    "ncclProxyCallBlocking": ("src/proxy.cc", r"^ncclResult_t ncclProxyCallBlocking\("),
    "proxyServiceInitOp": ("src/proxy.cc", r"^static ncclResult_t proxyServiceInitOp\("),
    "ncclProxyService": ("src/proxy.cc", r"^void\* ncclProxyService\("),
    "ncclProxyServiceUDS": ("src/proxy.cc", r"^void\* ncclProxyServiceUDS\("),
    "ncclProxyInit": ("src/proxy.cc", r"^ncclResult_t ncclProxyInit\("),
    "ncclProxyCreate": ("src/proxy.cc", r"^ncclResult_t ncclProxyCreate\("),
    "ncclProxyStop": ("src/proxy.cc", r"^ncclResult_t ncclProxyStop\("),
    "ncclProxyDestroy": ("src/proxy.cc", r"^ncclResult_t ncclProxyDestroy\("),
    # ---- bootstrap --------------------------------------------------------
    "bootstrapNetInit": ("src/bootstrap.cc", r"^ncclResult_t bootstrapNetInit\("),
    "bootstrapRoot": ("src/bootstrap.cc", r"^static void\* bootstrapRoot\("),
    "bootstrapCreateRoot": ("src/bootstrap.cc", r"^ncclResult_t bootstrapCreateRoot\("),
    "bootstrapGetUniqueId": ("src/bootstrap.cc", r"^ncclResult_t bootstrapGetUniqueId\("),
    "ringAllInfo": ("src/bootstrap.cc", r"^static ncclResult_t ringAllInfo\("),
    "bootstrapInit": ("src/bootstrap.cc", r"^ncclResult_t bootstrapInit\("),
    "bootstrapSplit": ("src/bootstrap.cc", r"^ncclResult_t bootstrapSplit\("),
    "bootstrapSend": ("src/bootstrap.cc", r"^ncclResult_t bootstrapSend\("),
    "bootstrapAllGather": ("src/bootstrap.cc", r"^ncclResult_t bootstrapAllGather\("),
    "bootstrapBarrier": ("src/bootstrap.cc", r"^ncclResult_t bootstrapBarrier\("),
    "bootstrapIntraNodeAllGather": ("src/bootstrap.cc", r"^ncclResult_t bootstrapIntraNodeAllGather\("),
    # ---- transport --------------------------------------------------------
    "selectTransport": ("src/transport.cc", r"^static ncclResult_t selectTransport\("),
    "ncclTransportP2pConnect": ("src/transport.cc", r"^ncclResult_t ncclTransportP2pConnect\("),
    "ncclTransportP2pSetup": ("src/transport.cc", r"^ncclResult_t ncclTransportP2pSetup\("),
    "ncclTransportRingConnect": ("src/transport/generic.cc", r"^ncclResult_t ncclTransportRingConnect\("),
    "ncclTransportTreeConnect": ("src/transport/generic.cc", r"^ncclResult_t ncclTransportTreeConnect\("),
    "ncclTransportPatConnect": ("src/transport/generic.cc", r"^ncclResult_t ncclTransportPatConnect\("),
    "p2pSendProxyConnect": ("src/transport/p2p.cc", r"^static ncclResult_t p2pSendProxyConnect\("),
    "p2pSendProxyProgress": ("src/transport/p2p.cc", r"^static ncclResult_t p2pSendProxyProgress\("),
    "p2pMap": ("src/transport/p2p.cc", r"^static ncclResult_t p2pMap\("),
    "shmSendProxySetup": ("src/transport/shm.cc", r"^static ncclResult_t shmSendProxySetup\("),
    "netMapShm": ("src/transport/net.cc", r"^static ncclResult_t netMapShm\("),
    "sendProxyConnect": ("src/transport/net.cc", r"^static ncclResult_t sendProxyConnect\("),
    "sendProxyProgress": ("src/transport/net.cc", r"^static ncclResult_t sendProxyProgress\("),
    "recvProxyProgress": ("src/transport/net.cc", r"^static ncclResult_t recvProxyProgress\("),
    "ncclNetDeregBuffer": ("src/transport/net.cc", r"^ncclResult_t ncclNetDeregBuffer\("),
    "ncclCollNetSetup": ("src/transport/coll_net.cc", r"^ncclResult_t ncclCollNetSetup\("),
    "ncclCollNetChainBufferSetup": ("src/transport/coll_net.cc", r"^ncclResult_t ncclCollNetChainBufferSetup\("),
    "ncclNvlsInit": ("src/transport/nvls.cc", r"^ncclResult_t ncclNvlsInit\("),
    "ncclNvlsTreeConnect": ("src/transport/nvls.cc", r"^ncclResult_t ncclNvlsTreeConnect\("),
    "ncclNvlsBufferSetup": ("src/transport/nvls.cc", r"^ncclResult_t ncclNvlsBufferSetup\("),
    "ncclNvlsSetup": ("src/transport/nvls.cc", r"^ncclResult_t ncclNvlsSetup\("),
    "ncclNvlsLocalRegisterBuffer": ("src/transport/nvls.cc", r"^ncclResult_t ncclNvlsLocalRegisterBuffer\("),
    "ncclNvlsGraphRegisterBuffer": ("src/transport/nvls.cc", r"^ncclResult_t ncclNvlsGraphRegisterBuffer\("),
    # ---- topology / tuning ------------------------------------------------
    "ncclTopoGetSystem": ("src/graph/topo.cc", r"^ncclResult_t ncclTopoGetSystem\("),
    "ncclTopoComputePaths": ("src/graph/paths.cc", r"^ncclResult_t ncclTopoComputePaths\("),
    "ncclTopoTrimSystem": ("src/graph/paths.cc", r"^ncclResult_t ncclTopoTrimSystem\("),
    "ncclTopoSearchInit": ("src/graph/search.cc", r"^ncclResult_t ncclTopoSearchInit\("),
    "ncclTopoCompute": ("src/graph/search.cc", r"^ncclResult_t ncclTopoCompute\("),
    "ncclTuningComputeAllTunings": ("src/tuning/tuning.cc", r"^ncclResult_t ncclTuningComputeAllTunings\("),
    "ncclTuningSelectBestTuning": ("src/tuning/tuning.cc", r"^static ncclResult_t ncclTuningSelectBestTuning\("),
    "ncclTuningCompute": ("src/tuning/tuning.cc", r"^ncclResult_t ncclTuningCompute\("),
    # ---- device -----------------------------------------------------------
    "runRing": ("src/device/all_reduce.h", r"^__device__ __forceinline__ void runRing\("),
    "runTreeUpDown": ("src/device/all_reduce.h", r"^__device__ __forceinline__ void runTreeUpDown\("),
    "RunWorkColl_AR_RING": ("src/device/all_reduce.h", r"^struct RunWorkColl<ncclFuncAllReduce, T, RedOp, NCCL_ALGO_RING, NCCL_PROTO_SIMPLE>"),
    "ncclKernelMain": ("src/device/common.h", r"^__device__ __forceinline__ void ncclKernelMain\("),
    "loadWorkBatchToShmem": ("src/device/common.h", r"^__device__ __forceinline__ void loadWorkBatchToShmem\("),
    "DEFINE_ncclDevKernel": ("src/device/common.h", r"^#define DEFINE_ncclDevKernel\("),
    "waitPeer": ("src/device/prims_simple.h", r"__device__ __forceinline__ void waitPeer\("),
    "PrimitivesCtor": ("src/device/prims_simple.h", r"^  __device__ Primitives\("),
    "directSend": ("src/device/prims_simple.h", r"__device__ __forceinline__ void directSend\("),
    "directRecv": ("src/device/prims_simple.h", r"__device__ __forceinline__ void directRecv\("),
    "directRecvCopyDirectSend": ("src/device/prims_simple.h", r"__device__ __forceinline__ void directRecvCopyDirectSend\("),
    "directRecvReduceDirectSend": ("src/device/prims_simple.h", r"__device__ __forceinline__ void directRecvReduceDirectSend\("),
    "directRecvReduceCopyDirectSend": ("src/device/prims_simple.h", r"__device__ __forceinline__ void directRecvReduceCopyDirectSend\("),
    "devFuncTable": ("src/device/generate.py", r"out\(\"__device__ ncclDevFuncPtr_t const ncclDevFuncTable\[\]"),
    "devKernelList": ("src/device/generate.py", r"ncclDevKernelList\[\] = \{"),
    # ---- high performance paths ------------------------------------------
    "ncclSymkInitOnce": ("src/sym_kernels.cc", r"^ncclResult_t ncclSymkInitOnce\("),
    "ncclSymkAvailable": ("src/sym_kernels.cc", r"^bool ncclSymkAvailable\("),
    "ncclSymkMakeDevWork": ("src/sym_kernels.cc", r"^ncclResult_t ncclSymkMakeDevWork\("),
    "ncclSymkMask": ("src/sym_kernels.cc", r"^ncclSymkKernelMask ncclSymkMask\("),
    "ncclCeInit": ("src/ce_coll.cc", r"^ncclResult_t ncclCeInit\("),
    "ncclCeAvailable": ("src/ce_coll.cc", r"^bool ncclCeAvailable\("),
    "ncclCeLaunchBatchOps": ("src/ce_coll.cc", r"^ncclResult_t ncclCeLaunchBatchOps\("),
    "ncclCeAllGather": ("src/ce_coll.cc", r"^ncclResult_t ncclCeAllGather\("),
    "ncclGinInit": ("src/plugin/gin.cc", r"^ncclResult_t ncclGinInit\("),
    "ncclRmaInit": ("src/plugin/rma.cc", r"^ncclResult_t ncclRmaInit\("),
    # ---- params / debug / plugins ----------------------------------------
    "setEnvFile": ("src/misc/param.cc", r"^void setEnvFile\("),
    "initEnvFunc": ("src/misc/param.cc", r"^static void initEnvFunc\("),
    "ncclLoadParam": ("src/misc/param.cc", r"^int64_t ncclLoadParam\("),
    "ncclGetEnv": ("src/misc/param.cc", r"^const char\* ncclGetEnv\("),
    "ncclEnvPluginLoad": ("src/plugin/env.cc", r"^static ncclResult_t ncclEnvPluginLoad\("),
    "ncclEnvPluginGetEnv": ("src/plugin/env.cc", r"^const char\* ncclEnvPluginGetEnv\("),
    "ncclParamDebugLevel": ("src/debug.cc", r"^DEFINE_NCCL_PARAM\(ncclParamDebugLevel,"),
    "ncclParamDebugSubsys": ("src/debug.cc", r"^DEFINE_NCCL_PARAM\(ncclParamDebugSubsys,"),
    "ncclTunerPluginLoad": ("src/plugin/tuner.cc", r"^ncclResult_t ncclTunerPluginLoad\("),
    "ncclProfilerPluginInit": ("src/plugin/profiler.cc", r"^ncclResult_t ncclProfilerPluginInit\("),
    "ncclNetPluginInit": ("src/plugin/net.cc", r"^static ncclResult_t ncclNetPluginInit\("),
    "ncclSocketInit": ("src/misc/socket.cc", r"^ncclResult_t ncclSocketInit\("),
    "ncclOsSetEnv": ("src/os/linux.cc", r"^void ncclOsSetEnv\("),
    "ncclTopoGetCpuAffinity": ("src/graph/topo.cc", r"^ncclResult_t ncclTopoGetCpuAffinity\("),
    "ncclParamRegistry": ("src/include/param/param_registry.h", r"^class ncclParamRegistry"),
    "ncclParamBind": ("src/param/c_api.cc", r"^ncclResult_t ncclParamBind\("),
    "ncclParamDumpAll": ("src/param/c_api.cc", r"^void ncclParamDumpAll\("),
    # ---- constants --------------------------------------------------------
    "c_NCCL_STEPS": ("src/include/device.h", r"^#define NCCL_STEPS "),
    "c_MAXCHANNELS": ("src/include/device.h", r"^#define MAXCHANNELS "),
    "c_NCCL_SIMPLE_MAX_NTHREADS": ("src/include/device.h", r"^#define NCCL_SIMPLE_MAX_NTHREADS "),
    "c_NCCL_MAX_NTHREADS": ("src/include/device.h", r"^#define NCCL_MAX_NTHREADS "),
    "c_NCCL_MAX_TREE_ARITY": ("src/include/device.h", r"^#define NCCL_MAX_TREE_ARITY "),
    "c_NTRANSPORTS": ("src/include/transport.h", r"^#define NTRANSPORTS "),
    "c_DEFAULT_BUFFSIZE": ("src/init.cc", r"^#define DEFAULT_BUFFSIZE "),
    "c_DEFAULT_LL_BUFFSIZE": ("src/init.cc", r"^#define DEFAULT_LL_BUFFSIZE "),
    "c_DEFAULT_P2P_NET_CHUNKSIZE": ("src/init.cc", r"^#define DEFAULT_P2P_NET_CHUNKSIZE "),
    "c_CONNECT_SIZE": ("src/include/transport.h", r"^#define CONNECT_SIZE "),
    "struct_ncclInfo": ("src/include/info.h", r"^struct ncclInfo \{"),
    "struct_ncclComm": ("src/include/comm.h", r"^struct ncclComm \{"),
    "struct_ncclKernelPlan": ("src/include/comm.h", r"^struct ncclKernelPlan \{"),
    "struct_ncclProxyOp": ("src/include/proxy.h", r"^struct ncclProxyOp \{"),
    "struct_ncclTaskColl": ("src/include/comm.h", r"^struct ncclTaskColl \{"),
    "ncclTransportCheckP2pType": ("src/transport.cc", r"^ncclResult_t ncclTransportCheckP2pType\("),
    "recvProxyConnect": ("src/transport/net.cc", r"^static ncclResult_t recvProxyConnect\("),
    "ncclCommInitRankConfig": ("src/init.cc", r"^ncclResult_t ncclCommInitRankConfig\("),
    "ncclDevFuncTable": ("src/device/common.h", r"ncclDevFuncTable\[ncclShmem\.funcId\]"),
    "struct_ncclChannel": ("src/include/comm.h", r"^struct ncclChannel \{"),
    "struct_ncclSharedResources": ("src/include/comm.h", r"^struct ncclSharedResources \{"),
    "struct_ncclDevWorkColl": ("src/include/device.h", r"^struct alignas\(16\) ncclDevWorkColl \{"),
    "llFifoLine": ("src/include/nccl_device/impl/ll__types.h", r"^union ncclLLFifoLine \{"),
    "ll128Types": ("src/include/nccl_device/impl/ll128__types.h", r"^#define NCCL_LL128_LINEELEMS "),
    "c_NCCL_LL_LINES_PER_THREAD": ("src/include/nccl_device/impl/ll__types.h", r"^#define NCCL_LL_LINES_PER_THREAD "),
    "enum_ncclProxyMsgType": ("src/include/proxy.h", r"^enum ncclProxyMsgType \{"),
    "struct_ncclDevKernelArgs": ("src/include/device.h", r"^struct alignas\(16\) ncclDevKernelArgs \{"),
}

_cache = {}


def resolve(name):
    """返回 (relpath, line) —— 行号 1-based；找不到锚点抛 KeyError。"""
    if name in _cache:
        return _cache[name]
    if name not in ANCHORS:
        raise KeyError("unknown anchor: %s" % name)
    rel, rx = ANCHORS[name]
    path = os.path.join(REPO, rel)
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        for i, line in enumerate(f, 1):
            if re.search(rx, line):
                _cache[name] = (rel, i)
                return _cache[name]
    raise KeyError("anchor %s not found in %s (regex=%s)" % (name, rel, rx))


def loc(name):
    """返回 'src/init.cc:1219' 形式的字符串。"""
    rel, line = resolve(name)
    return "%s:%d" % (rel, line)


def short(name):
    """返回 'init.cc:1219'。"""
    rel, line = resolve(name)
    return "%s:%d" % (os.path.basename(rel), line)


_placeholder = re.compile(r"\{@([A-Za-z0-9_]+)\}")


def render(text):
    """把正文里的 {@anchor} 替换成 <code>basename:line</code>。返回 (text, used_set)。"""
    used = set()

    def sub(m):
        name = m.group(1)
        used.add(name)
        return "<code>%s</code>" % short(name)

    return _placeholder.sub(sub, text), used


if __name__ == "__main__":
    ok = 0
    for name in ANCHORS:
        try:
            print("%-32s %s" % (name, loc(name)))
            ok += 1
        except KeyError as e:
            print("!! %s" % e)
    print("resolved %d / %d anchors" % (ok, len(ANCHORS)))
    sys.exit(0 if ok == len(ANCHORS) else 1)
