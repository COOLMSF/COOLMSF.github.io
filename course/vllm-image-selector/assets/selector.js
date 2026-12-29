(function (root, factory) {
  const api = factory();
  if (typeof module === "object" && module.exports) module.exports = api;
  if (root) root.VllmImageSelector = api;
})(typeof globalThis !== "undefined" ? globalThis : this, function () {
  "use strict";

  const REQUIRED_FIELDS = [
    "vendor",
    "hardware",
    "modelFamily",
    "checkpoint",
    "quantization",
    "cpu",
    "os",
    "stack"
  ];

  const FIELD_LABELS = {
    vendor: "芯片厂商",
    hardware: "精确硬件型号",
    modelFamily: "模型精确系列",
    checkpoint: "精确 checkpoint",
    quantization: "量化格式",
    cpu: "CPU 架构",
    os: "操作系统",
    stack: "驱动 / HDK / SDK 版本",
    stackConfirmation: "软件栈兼容性确认"
  };

  function list(value) {
    return Array.isArray(value) ? value : [value];
  }

  function normalized(value) {
    return String(value == null ? "" : value).trim().toLowerCase();
  }

  function fieldMatches(input, candidate, field) {
    const expected = list(candidate[field] == null ? "*" : candidate[field]);
    if (expected.includes("*")) return true;
    const actual = normalized(input[field]);
    return expected.map(normalized).includes(actual);
  }

  function mismatch(input, candidate, field) {
    return {
      field,
      label: FIELD_LABELS[field] || field,
      actual: input[field] || "未填写",
      expected: list(candidate[field] == null ? "*" : candidate[field]).join(" / ")
    };
  }

  function compareCandidate(input, candidate) {
    const mismatches = REQUIRED_FIELDS.filter((field) => !fieldMatches(input, candidate, field))
      .map((field) => mismatch(input, candidate, field));
    const needsStackConfirmation = Boolean(candidate.requiresStackConfirmation) && !input.stackConfirmed;
    if (needsStackConfirmation) {
      mismatches.push({
        field: "stackConfirmation",
        label: FIELD_LABELS.stackConfirmation,
        actual: "未确认",
        expected: "已按目标镜像与硬件兼容矩阵核对"
      });
    }
    const evidenceGaps = list(candidate.evidenceGaps);
    return {
      candidate,
      mismatches,
      evidenceGaps,
      conditional: mismatches.length === 0 && (candidate.matchKind === "conditional" || evidenceGaps.length > 0),
      score: mismatches.reduce((score, item) => {
        const weights = { vendor: 20, hardware: 9, modelFamily: 9, checkpoint: 7, quantization: 6, stack: 5, cpu: 4, os: 3 };
        return score + (weights[item.field] || 2);
      }, 0)
    };
  }

  function evaluateSelection(input, candidates) {
    const value = Object.assign({ stackConfirmed: false }, input || {});
    const missing = REQUIRED_FIELDS.filter((field) => !String(value[field] == null ? "" : value[field]).trim());
    if (missing.length) {
      return {
        status: "incomplete",
        missing,
        missingLabels: missing.map((field) => FIELD_LABELS[field]),
        matches: [],
        nearby: [],
        message: "信息不足，阻止输出推荐镜像。请先补齐所有必填维度。"
      };
    }

    const compared = (candidates || []).map((candidate) => compareCandidate(value, candidate));
    const exact = compared.filter((item) => item.mismatches.length === 0);
    if (exact.length) {
      const conditional = exact.some((item) => item.conditional);
      exact.sort((a, b) => Number(a.conditional) - Number(b.conditional) || a.candidate.id.localeCompare(b.candidate.id));
      return {
        status: conditional ? "conditional" : (exact.length > 1 ? "multiple" : "exact"),
        missing: [],
        matches: exact,
        nearby: [],
        message: conditional
          ? "找到文档候选，但仍有明确标注的证据边界；完成核验前不要视为生产认证。"
          : "所有已建模维度均精确匹配。仍需核验 digest、manifest、可拉取性并完成运行验收。"
      };
    }

    const nearby = compared
      .filter((item) => item.candidate.vendor === value.vendor || item.candidate.modelFamily === value.modelFamily)
      .sort((a, b) => a.score - b.score || a.mismatches.length - b.mismatches.length || a.candidate.id.localeCompare(b.candidate.id))
      .slice(0, 6);
    return {
      status: "no-match",
      missing: [],
      matches: [],
      nearby,
      message: "没有精确匹配。以下仅展示相近证据和不匹配字段，不强行推荐通用或最新镜像。"
    };
  }

  function imageParts(image) {
    const at = image.indexOf("@");
    const withoutDigest = at >= 0 ? image.slice(0, at) : image;
    const digest = at >= 0 ? image.slice(at + 1) : "";
    const slash = withoutDigest.indexOf("/");
    const first = slash >= 0 ? withoutDigest.slice(0, slash) : "";
    const hasRegistry = first.includes(".") || first.includes(":") || first === "localhost";
    const registry = hasRegistry ? first : "docker.io";
    const remainder = hasRegistry ? withoutDigest.slice(slash + 1) : withoutDigest;
    return { registry, remainder, digest };
  }

  function acquisitionFor(image, mode) {
    const parts = imageParts(image);
    const suffix = parts.digest ? "@" + parts.digest : "";
    if (!mode || mode === "original") {
      return {
        image,
        status: "原始地址",
        warning: "尚未验证当前网络可拉取性。",
        citationId: null
      };
    }
    if (mode === "daocloud") {
      if (parts.registry !== "quay.io" && parts.registry !== "docker.io") {
        return { image, status: "不适用", warning: "该镜像不是 Docker Hub 或 Quay 地址，保留原始地址。", citationId: null };
      }
      return {
        image: "m.daocloud.io/" + parts.registry + "/" + parts.remainder + suffix,
        status: "加速规则候选",
        warning: "仅按文档前缀规则生成；目标 tag/digest 是否已同步、内容是否一致，均未在源码中确认。",
        citationId: parts.registry === "quay.io" ? "ascend-mirror" : "daocloud-prefix"
      };
    }
    if (mode === "nju-quay") {
      if (parts.registry !== "quay.io") {
        return { image, status: "不适用", warning: "南京大学该规则仅用于本课程证据中的 Quay 地址。", citationId: null };
      }
      return {
        image: "quay.nju.edu.cn/" + parts.remainder + suffix,
        status: "加速规则候选",
        warning: "保留完整 tag/digest；目标版本同步状态与内容一致性仍需实际核验。",
        citationId: "ascend-mirror"
      };
    }
    throw new Error("未知获取路径: " + mode);
  }

  function shellQuote(value) {
    const text = String(value);
    return /^[A-Za-z0-9_@%+=:,./{}-]+$/.test(text) ? text : "'" + text.replace(/'/g, "'\"'\"'") + "'";
  }

  function launchCommand(candidate, modelPath) {
    const launch = candidate.launch || {};
    const model = modelPath || launch.model || candidate.checkpoint;
    const args = ["vllm serve", shellQuote(model)].concat(launch.args || []);
    return args.join(" ");
  }

  function yamlScalar(value) {
    return JSON.stringify(String(value));
  }

  function buildKubernetesYaml(input, candidate, options) {
    if (!candidate) throw new Error("没有可用于生成 YAML 的文档候选");
    const opts = Object.assign({
      name: "vllm-" + candidate.vendor + "-demo",
      namespace: "default",
      resourceName: "REPLACE_WITH_AIOS_DEVICE_RESOURCE",
      modelPath: "/models/" + candidate.checkpoint.split("/").pop(),
      hostModelPath: "/data/models/" + candidate.checkpoint.split("/").pop(),
      acquisition: "original",
      replicas: 1
    }, options || {});
    const acquisition = acquisitionFor(candidate.image, opts.acquisition);
    const launch = candidate.launch || {};
    const command = launchCommand(candidate, opts.modelPath);
    const arch = input.cpu === "arm" ? "arm64" : "amd64";
    const env = Object.assign({}, launch.env || {});
    const lines = [
      "# 参考模板，不是开箱即用的生产清单。",
      "# 必须替换 AIOS device-plugin 资源名、模型路径、节点标签和镜像认证。",
      "apiVersion: apps/v1",
      "kind: Deployment",
      "metadata:",
      "  name: " + yamlScalar(opts.name),
      "  namespace: " + yamlScalar(opts.namespace),
      "spec:",
      "  replicas: " + Number(opts.replicas),
      "  selector:",
      "    matchLabels:",
      "      app: " + yamlScalar(opts.name),
      "  template:",
      "    metadata:",
      "      labels:",
      "        app: " + yamlScalar(opts.name),
      "    spec:",
      "      nodeSelector:",
      "        kubernetes.io/arch: " + yamlScalar(arch),
      "      containers:",
      "        - name: vllm",
      "          image: " + yamlScalar(acquisition.image),
      "          imagePullPolicy: IfNotPresent",
      "          command: [\"/bin/sh\", \"-c\"]",
      "          args:",
      "            - " + yamlScalar(command),
      "          ports:",
      "            - name: http",
      "              containerPort: 8000",
      "          resources:",
      "            requests:",
      "              " + yamlScalar(opts.resourceName) + ": 1",
      "            limits:",
      "              " + yamlScalar(opts.resourceName) + ": 1",
      "          readinessProbe:",
      "            httpGet:",
      "              path: /v1/models",
      "              port: 8000",
      "            initialDelaySeconds: 60",
      "            periodSeconds: 15",
      "            failureThreshold: 240",
      "          volumeMounts:",
      "            - name: model",
      "              mountPath: " + yamlScalar(opts.modelPath),
      "              readOnly: true"
    ];
    Object.keys(env).sort().forEach((key, index) => {
      if (index === 0) lines.push("          env:");
      lines.push("            - name: " + yamlScalar(key));
      lines.push("              value: " + yamlScalar(env[key]));
    });
    lines.push(
      "      volumes:",
      "        - name: model",
      "          hostPath:",
      "            path: " + yamlScalar(opts.hostModelPath),
      "            type: Directory"
    );
    return { yaml: lines.join("\n") + "\n", acquisition, command };
  }

  return {
    REQUIRED_FIELDS,
    FIELD_LABELS,
    compareCandidate,
    evaluateSelection,
    acquisitionFor,
    imageParts,
    launchCommand,
    buildKubernetesYaml
  };
});
