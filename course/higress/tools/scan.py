#!/usr/bin/env python3
"""从固定 Higress / Console commit 静态提取符号、结构体、参数和协议路径。
不执行插件代码，不手抄行号或默认值；输出 data/facts.json。"""
import ast
import json
import os
import re
import subprocess
from pathlib import Path

REPO = Path(os.path.expanduser("~/git/higress"))
CONSOLE_REPO = Path(os.path.expanduser("~/git/higress-console"))
OUT = Path(__file__).resolve().parents[1] / "data" / "facts.json"
FILES = [
    "cmd/higress/main.go", "pkg/cmd/server.go", "pkg/bootstrap/server.go",
    "pkg/ingress/config/ingress_config.go",
    "plugins/wasm-go/extensions/model-router/main.go",
    "plugins/wasm-go/extensions/model-mapper/main.go",
    "plugins/wasm-go/extensions/ai-proxy/main.go",
    "plugins/wasm-go/extensions/ai-proxy/config/config.go",
    "plugins/wasm-go/extensions/ai-proxy/provider/provider.go",
    "plugins/wasm-go/extensions/ai-proxy/provider/failover.go",
    "plugins/wasm-go/extensions/ai-proxy/provider/retry.go",
    "plugins/wasm-go/extensions/ai-token-ratelimit/main.go",
    "plugins/wasm-go/extensions/ai-cache/main.go",
    "plugins/wasm-go/extensions/ai-cache/core.go",
]

# (课程参数名, 文件, 单行正则)；default 的捕获组由源码提取。
SPECS = [
    ("model-router.modelKey", FILES[4], r'config\.modelKey = ("model")'),
    ("model-router.defaultHeader", FILES[4], r'DefaultModelHeader\s+=\s+("[^"]+")'),
    ("model-router.autoModel", FILES[4], r'AutoModelPrefix\s+=\s+("[^"]+")'),
    ("model-router.maxBodyBytes", FILES[4], r'DefaultMaxBodyBytes\s+=\s+([^/]+?)\s*//'),
    ("model-router.rebuildMaxMemBytes", FILES[4], r'WithRebuildMaxMemBytes\[ModelRouterConfig\]\(([^)]+)\)'),
    ("model-mapper.modelToHeader", FILES[5], r'config\.modelToHeader = ("[^"]+")'),
    ("model-mapper.modelKey", FILES[5], r'config\.modelKey = ("[^"]+")'),
    ("ai-proxy.maxBodyBytes", FILES[6], r'defaultMaxBodyBytes\s+uint32\s*=\s*([^\n]+)'),
    ("ai-proxy.errorBufferBytes", FILES[6], r'errorResponseBodyBufferLimit\s+uint32\s*=\s*([^\n]+)'),
    ("ai-proxy.errorLogBytes", FILES[6], r'maxLoggedErrorResponseBodyBytes\s*=\s*([^\n]+)'),
    ("ai-proxy.rebuildMaxMemBytes", FILES[6], r'WithRebuildMaxMemBytes\[config.PluginConfig\]\(([^)]+)\)'),
    ("ai-proxy.streamUsage", FILES[6], r'sjson\.SetBytes\(body, "stream_options.include_usage", (true)\)'),
    ("provider.protocol", FILES[8], r'protocolOpenAI\s*=\s*("openai")'),
    ("provider.timeout", FILES[8], r'defaultTimeout\s*=\s*([^/]+?)\s*//'),
    ("failover.failureThreshold", FILES[9], r'f\.failureThreshold = (3)$'),
    ("failover.successThreshold", FILES[9], r'f\.successThreshold = (1)$'),
    ("failover.healthCheckInterval", FILES[9], r'f\.healthCheckInterval = (5000)$'),
    ("failover.healthCheckTimeout", FILES[9], r'f\.healthCheckTimeout = (5000)$'),
    ("failover.onStatus", FILES[9], r'f\.failoverOnStatus = (\[\]string\{[^}]+\})'),
    ("failover.casMaxRetries", FILES[9], r'casMaxRetries\s*=\s*(\d+)'),
    ("retry.maxRetries", FILES[10], r'r\.maxRetries = (1)$'),
    ("retry.timeout", FILES[10], r'defaultRetryFailureTimeout\s*=\s*([^\n]+)'),
    ("retry.onStatus", FILES[10], r'r\.retryOnStatus = (\[\]string\{[^}]+\})'),
    ("ratelimit.responseBufferBytes", FILES[11], r'defaultMaxResponseBodyBytes\s+uint32\s*=\s*([^\n]+)'),
    ("ratelimit.redisPrefix", FILES[11], r'RedisKeyPrefix\s+string\s*=\s*("[^"]+")'),
    ("cache.maxBodyBytes", FILES[12], r'DEFAULT_MAX_BODY_BYTES\s+uint32\s*=\s*([^\n]+)'),
    ("serve.httpAddress", FILES[1], r'HttpAddress:\s*("[^"]+")'),
    ("serve.certHttpAddress", FILES[1], r'CertHttpAddress:\s*("[^"]+")'),
    ("serve.grpcAddress", FILES[1], r'GrpcAddress:\s*("[^"]+")'),
    ("serve.debug", FILES[1], r'Debug:\s*(true|false)'),
    ("serve.kubernetesApiQPS", FILES[1], r'"kubernetesApiQPS",\s*([0-9.]+)'),
    ("serve.kubernetesApiBurst", FILES[1], r'"kubernetesApiBurst",\s*(\d+)'),
    ("serve.gatewayHttpPort", FILES[1], r'"gatewayHttpPort",\s*(\d+)'),
    ("serve.gatewayHttpsPort", FILES[1], r'"gatewayHttpsPort",\s*(\d+)'),
    ("serve.enableAutomaticHttps", FILES[1], r'"enableAutomaticHttps",\s*(true|false)'),
    ("wasm.goVersion", "plugins/wasm-go/Makefile", r'GO_VERSION \?= ([^\n]+)'),
    ("wasm.tinygoVersion", "plugins/wasm-go/Makefile", r'TINYGO_VERSION \?= ([^\n]+)'),
    ("wasm.target", "plugins/wasm-go/Makefile", r'(GOOS=wasip1 GOARCH=wasm)'),
]
CONSOLE_FILES = [
    "backend/sdk/src/main/java/com/alibaba/higress/sdk/service/ai/AiRouteServiceImpl.java",
    "backend/sdk/src/main/java/com/alibaba/higress/sdk/service/ai/LlmProviderServiceImpl.java",
    "backend/sdk/src/main/java/com/alibaba/higress/sdk/model/ai/AiRoute.java",
    "backend/sdk/src/main/java/com/alibaba/higress/sdk/model/ai/AiRouteFallbackConfig.java",
]
CONSOLE_SPECS = [
    ("console.proxyNextUpstream", CONSOLE_FILES[0], r'(new ProxyNextUpstreamConfig\([^;]+\))'),
    ("console.fallback.defaultStrategy", CONSOLE_FILES[0], r'fallbackConfig\.setFallbackStrategy\(AiRouteFallbackStrategy\.(RANDOM)\)'),
    ("console.singleUpstreamWeight", CONSOLE_FILES[0], r'upstream\.setWeight\((100)\)'),
    ("console.fallback.randomWeight", CONSOLE_FILES[0], r'fallbackUpStreams\.forEach\(upstream -> upstream\.setWeight\((1)\)\)'),
    ("console.fallback.header", "backend/sdk/src/main/java/com/alibaba/higress/sdk/constant/HigressConstants.java", r'FALLBACK_FROM_HEADER\s*=\s*("[^"]+")'),
    ("console.fallback.maxInternalRedirects", "backend/sdk/src/main/resources/templates/envoyfilter-route-fallback.yaml", r'max_internal_redirects:\s*(\d+)'),
    ("console.fallback.maxRequestBytes", "backend/sdk/src/main/resources/templates/envoyfilter-route-fallback.yaml", r'max_request_bytes:\s*(\d+)'),
    ("console.fallback.defaultResponseCodes", "backend/sdk/src/main/resources/templates/envoyfilter-route-fallback.yaml", r'#set\( \$responseCodes = (\["4xx", "5xx"\])'),
    ("console.fallback.useOriginalRequestUri", "backend/sdk/src/main/resources/templates/envoyfilter-route-fallback.yaml", r'use_original_request_uri:\s*(true|false)'),
    ("console.fallback.useOriginalRequestBody", "backend/sdk/src/main/resources/templates/envoyfilter-route-fallback.yaml", r'use_original_request_body:\s*(true|false)'),
    ("console.fallback.keepOriginalResponseCode", "backend/sdk/src/main/resources/templates/envoyfilter-route-fallback.yaml", r'keep_original_response_code:\s*(true|false)'),
    ("console.fallback.onlyRedirectUpstreamCode", "backend/sdk/src/main/resources/templates/envoyfilter-route-fallback.yaml", r'only_redirect_upstream_code:\s*(true|false)'),
]

FUNC = re.compile(r'^func\s+(?:\([^)]*\)\s*)?([A-Za-z_]\w*)\s*\(')
STRUCT = re.compile(r'^type\s+([A-Za-z_]\w*)\s+struct\s*\{')


def pretty(expr):
    expr = expr.strip()
    try:
        if re.fullmatch(r'[0-9* +]+', expr):
            n = ast.literal_eval(expr.replace("*", "*")) if False else eval(compile(ast.parse(expr, mode="eval"), "<const>", "eval"), {"__builtins__": {}}, {})
            if n % (1024 * 1024) == 0:
                return f"{n // (1024 * 1024)} MiB ({n} bytes)"
            if n % 1024 == 0:
                return f"{n // 1024} KiB ({n} bytes)"
            return str(n)
    except Exception:
        pass
    if expr == "30 * 1000":
        return "30000 ms"
    return expr


def scan_file(path):
    full = REPO / path
    lines = full.read_text(encoding="utf-8").splitlines()
    symbols, structs, parameters = {}, [], []
    i = 0
    while i < len(lines):
        line = lines[i]
        m = FUNC.match(line)
        if m:
            symbols[f"{path}:{m.group(1)}"] = f"{path}:{i+1}"
        sm = STRUCT.match(line)
        if sm:
            name, start, fields = sm.group(1), i + 1, []
            depth, j = line.count("{") - line.count("}"), i + 1
            pending_doc = []
            while j < len(lines) and depth > 0:
                raw = lines[j]
                s = raw.strip()
                if s.startswith("//"):
                    pending_doc.append(s[2:].strip())
                elif s and depth == 1 and not s.startswith("}"):
                    fm = re.match(r'([A-Za-z_]\w*)\s+([^`]+?)(?:\s+`([^`]*)`)?$', s)
                    if fm:
                        tag = fm.group(3) or ""
                        jm = re.search(r'(?:json|yaml):"([^",]+)', tag)
                        fields.append({"name": fm.group(1), "json": jm.group(1) if jm else fm.group(1),
                                       "type": fm.group(2).strip(), "default": None,
                                       "doc": " ".join(pending_doc), "line": j + 1})
                    pending_doc = []
                depth += raw.count("{") - raw.count("}")
                j += 1
            structs.append({"key": f"{path}:{name}", "cls": name, "loc": f"{path}:{start}", "fields": fields})
            i = max(i, j - 1)
        i += 1
    return symbols, structs, parameters


def scan_console():
    """提取 Java 方法行号；只把两个 AI Route 模型类纳入字段浏览器。"""
    symbols, structs = {}, []
    model_paths = set(CONSOLE_FILES[2:])
    method_rx = re.compile(r'^\s*(?:public|private|protected)\s+(?:static\s+)?(?:[\w<>?, .\[\]]+)\s+(\w+)\s*\([^;]*$')
    field_rx = re.compile(r'^\s*private\s+([\w<>?, .\[\]]+)\s+(\w+)\s*;\s*$')
    for path in CONSOLE_FILES:
        lines = (CONSOLE_REPO / path).read_text(encoding="utf-8").splitlines()
        current_struct = None
        pending_doc = ""
        for i, line in enumerate(lines, 1):
            schema = re.search(r'@Schema\(description\s*=\s*"([^"]+)"', line)
            if schema:
                pending_doc = schema.group(1)
            if path in model_paths:
                cm = re.search(r'public class (\w+)', line)
                if cm:
                    current_struct = {"key": f"higress-console/{path}:{cm.group(1)}", "cls": cm.group(1),
                                      "loc": f"higress-console/{path}:{i}", "fields": []}
                    structs.append(current_struct)
            mm = method_rx.match(line)
            if mm:
                symbols[f"higress-console/{path}:{mm.group(1)}"] = f"higress-console/{path}:{i}"
            fm = field_rx.match(line)
            if fm and current_struct is not None:
                current_struct["fields"].append({"name": fm.group(2), "json": fm.group(2), "type": fm.group(1).strip(),
                                                 "default": None, "doc": pending_doc, "line": i})
                pending_doc = ""
    return symbols, structs


def scan_parameters(specs, root, prefix=""):
    parameters = []
    for name, path, pattern in specs:
        rx = re.compile(pattern)
        for no, line in enumerate((root / path).read_text(encoding="utf-8").splitlines(), 1):
            m = rx.search(line)
            if m:
                raw = m.group(1).strip()
                parameters.append({"name": name, "default": pretty(raw), "source": raw,
                                   "loc": f"{prefix}{path}:{no}"})
                break
        else:
            raise ValueError(f"parameter spec missing: {name} in {prefix}{path}")
    return parameters


def main():
    commit = subprocess.check_output(["git", "-C", str(REPO), "log", "-1", "--format=%H|%ci|%s"], text=True).strip()
    console_commit = subprocess.check_output(["git", "-C", str(CONSOLE_REPO), "log", "-1", "--format=%H|%ci|%s"], text=True).strip()
    symbols, structs = {}, []
    go_files = list(REPO.rglob("*.go"))
    for path in FILES:
        sy, st, _ = scan_file(path)
        symbols.update(sy)
        structs.extend(st)
    console_symbols, console_structs = scan_console()
    symbols.update(console_symbols)
    structs.extend(console_structs)
    parameters = scan_parameters(SPECS, REPO)
    parameters.extend(scan_parameters(CONSOLE_SPECS, CONSOLE_REPO, "higress-console/"))
    suffixes = []
    router_lines = (REPO / FILES[4]).read_text(encoding="utf-8").splitlines()
    in_defaults = False
    for no, line in enumerate(router_lines, 1):
        if "config.enableOnPathSuffix = []string{" in line:
            in_defaults = True
        elif in_defaults and line.strip() == "}":
            in_defaults = False
        elif in_defaults:
            m = re.search(r'"(/[^"]+)"', line)
            if m:
                suffixes.append({"method": "SUFFIX", "path": m.group(1), "loc": f"{FILES[4]}:{no}"})
    facts = {
        "meta": {"commit": commit, "consoleCommit": console_commit, "goFiles": len(go_files),
                 "goLines": sum(len(p.read_text(encoding="utf-8", errors="ignore").splitlines()) for p in go_files),
                 "repo": str(REPO), "consoleRepo": str(CONSOLE_REPO)},
        "symbols": symbols, "structs": structs, "parameters": parameters,
        "routes": suffixes,
        "buildTags": [{"path": str(p.relative_to(REPO)), "line": i, "text": line.strip()}
                      for p in go_files for i, line in enumerate(p.read_text(encoding="utf-8", errors="ignore").splitlines(), 1)
                      if line.startswith("//go:build")],
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(facts, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"facts: {len(symbols)} symbols, {len(structs)} structs, {len(parameters)} parameters, {len(suffixes)} suffixes, {len(facts['buildTags'])} build tags")


if __name__ == "__main__":
    main()
