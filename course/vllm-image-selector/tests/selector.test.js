"use strict";

const test = require("node:test");
const assert = require("node:assert/strict");
const path = require("node:path");

const root = path.resolve(__dirname, "..");
global.window = {};
require(path.join(root, "assets/data.js"));
const selector = require(path.join(root, "assets/selector.js"));
const data = global.window.COURSE_DATA;

function candidateWhere(predicate) {
  const found = data.candidates.find(predicate);
  assert.ok(found, "test candidate must exist");
  return found;
}

function inputFor(candidate) {
  return {
    vendor: candidate.vendor,
    hardware: candidate.hardware,
    modelFamily: candidate.modelFamily,
    checkpoint: candidate.checkpoint,
    quantization: candidate.quantization,
    cpu: candidate.cpu === "*" ? "x86_64" : candidate.cpu,
    os: candidate.os === "*" ? "ubuntu" : candidate.os,
    stack: candidate.stack === "*" ? "documented-compatible-stack" : candidate.stack,
    stackConfirmed: true
  };
}

function iluvatarQwen(precision) {
  return candidateWhere((item) => item.vendor === "iluvatar" && item.modelFamily === "qwen3.8-27b" && item.hardware === "bi150" && item.quantization === precision);
}

test("missing any required dimension blocks image recommendation", () => {
  const result = selector.evaluateSelection({ vendor: "nvidia", hardware: "h100" }, data.candidates);
  assert.equal(result.status, "incomplete");
  assert.equal(result.matches.length, 0);
  assert.ok(result.missing.includes("checkpoint"));
  assert.ok(result.missing.includes("stack"));
});

test("Iluvatar BF16 and W4A8 remain different exact images", () => {
  const bf16 = iluvatarQwen("bf16");
  const w4a8 = iluvatarQwen("w4a8");
  assert.notEqual(bf16.image, w4a8.image);
  assert.equal(selector.evaluateSelection(inputFor(bf16), data.candidates).status, "exact");
  assert.equal(selector.evaluateSelection(inputFor(w4a8), data.candidates).status, "exact");
  assert.equal(selector.evaluateSelection(inputFor(bf16), data.candidates).matches[0].candidate.image, bf16.image);
  assert.equal(selector.evaluateSelection(inputFor(w4a8), data.candidates).matches[0].candidate.image, w4a8.image);
});

test("changing only quantization invalidates the BF16 checkpoint match", () => {
  const input = inputFor(iluvatarQwen("bf16"));
  input.quantization = "w4a8";
  const result = selector.evaluateSelection(input, data.candidates);
  assert.equal(result.status, "no-match");
  assert.equal(result.matches.length, 0);
  assert.ok(result.nearby.length > 0);
  assert.ok(result.nearby[0].mismatches.some((item) => item.field === "checkpoint" || item.field === "quantization"));
});

test("Iluvatar DeepSeek V4 evidence is never promoted to V4.1", () => {
  const v4 = candidateWhere((item) => item.vendor === "iluvatar" && item.modelFamily === "deepseek-v4-flash");
  const input = inputFor(v4);
  input.modelFamily = "deepseek-v4.1-flash";
  const result = selector.evaluateSelection(input, data.candidates);
  assert.equal(result.status, "no-match");
  assert.equal(result.matches.length, 0);
  assert.ok(!result.nearby.some((item) => item.mismatches.length === 0));
});

test("DGX Spark Qwen4 uses its nightly override, not the generic qwen4 tag", () => {
  const candidate = candidateWhere((item) => item.vendor === "nvidia" && item.modelFamily === "qwen4-35b-a3b" && item.hardware === "dgx_spark_gb10");
  assert.equal(candidate.image, "vllm/vllm-openai:nightly");
  const result = selector.evaluateSelection(inputFor(candidate), data.candidates);
  assert.equal(result.status, "conditional");
  assert.equal(result.matches[0].candidate.image, candidate.image);
});

test("single RTX 5090 NVFP4 keeps the enforce-eager requirement", () => {
  const candidate = candidateWhere((item) => item.vendor === "nvidia" && item.hardware === "rtx_5090" && item.modelFamily === "qwen3.8-27b" && item.quantization === "nvfp4" && item.checkpoint.startsWith("Inferact/"));
  assert.ok(candidate.launch.args.includes("--enforce-eager"));
  assert.ok(selector.launchCommand(candidate).includes("--enforce-eager"));
});

test("wildcard evidence produces conditional rather than fully exact output", () => {
  const candidate = candidateWhere((item) => item.vendor === "nvidia" && item.modelFamily === "qwen4-35b-a3b" && item.hardware === "h100");
  const input = inputFor(candidate);
  assert.equal(selector.evaluateSelection(input, data.candidates).status, "conditional");
  input.stackConfirmed = false;
  const blocked = selector.evaluateSelection(input, data.candidates);
  assert.equal(blocked.status, "no-match");
  assert.equal(blocked.matches.length, 0);
});

test("no-match never falls back to latest or a general image", () => {
  const input = inputFor(iluvatarQwen("bf16"));
  input.hardware = "mr100";
  input.modelFamily = "qwen4-35b-a3b";
  const result = selector.evaluateSelection(input, data.candidates);
  assert.equal(result.status, "no-match");
  assert.equal(result.matches.length, 0);
  assert.ok(!JSON.stringify(result).includes("vllm-openai:latest"));
});

test("all Ascend image macros are expanded", () => {
  const ascend = data.candidates.filter((item) => item.vendor === "ascend");
  assert.ok(ascend.length > 0);
  for (const candidate of ascend) {
    assert.ok(!candidate.image.includes("{{"), candidate.id);
    assert.ok(!candidate.image.includes("}}"), candidate.id);
  }
});

test("DaoCloud and NJU rewrites preserve complete tags and digest", () => {
  const ascend = candidateWhere((item) => item.vendor === "ascend" && item.hardware === "ascend-a3");
  const dao = selector.acquisitionFor(ascend.image, "daocloud");
  assert.ok(dao.image.startsWith("m.daocloud.io/quay.io/ascend/vllm-ascend:"));
  assert.ok(dao.image.endsWith("-a3") || dao.image.includes("-a3b-a3"));
  const nju = selector.acquisitionFor(ascend.image, "nju-quay");
  assert.ok(nju.image.startsWith("quay.nju.edu.cn/ascend/vllm-ascend:"));

  const pinned = candidateWhere((item) => item.digestPinned);
  const rewritten = selector.acquisitionFor(pinned.image, "daocloud").image;
  assert.ok(rewritten.endsWith("@" + pinned.image.split("@")[1]));
});

test("Docker Hub mirror is labelled as an unverified synchronization path", () => {
  const result = selector.acquisitionFor("vllm/vllm-openai:qwen4", "daocloud");
  assert.equal(result.image, "m.daocloud.io/docker.io/vllm/vllm-openai:qwen4");
  assert.match(result.warning, /未在源码中确认/);
});

test("K8s output keeps AIOS resource unknowns explicit and allows replacement", () => {
  const candidate = iluvatarQwen("w4a8");
  const input = inputFor(candidate);
  const generated = selector.buildKubernetesYaml(input, candidate, {});
  assert.ok(generated.yaml.includes("REPLACE_WITH_AIOS_DEVICE_RESOURCE"));
  assert.ok(generated.yaml.includes("kubernetes.io/arch: \"arm64\""));
  assert.ok(generated.yaml.includes(candidate.image));
  const custom = selector.buildKubernetesYaml(input, candidate, { resourceName: "iluvatar.com/gpu", acquisition: "original" });
  assert.ok(custom.yaml.includes("\"iluvatar.com/gpu\": 1"));
  assert.ok(!custom.yaml.includes("nvidia.com/gpu"));
});

test("every candidate has source references and no fabricated runtime validation", () => {
  assert.equal(data.buildReport.status, "passed");
  assert.ok(data.buildReport.notRuntimeValidated.length >= 4);
  for (const candidate of data.candidates) {
    assert.ok(candidate.citations.length > 0, candidate.id);
    for (const citation of candidate.citations) {
      assert.match(citation.ref, /:\d+$/);
      assert.ok(citation.excerpt.length > 0);
    }
  }
});
