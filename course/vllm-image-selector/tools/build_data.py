#!/usr/bin/env python3
"""Build the vLLM image-selector course from pinned source trees and snapshots.

No image, version, source line, parameter default or hardware/variant row is copied
from the narrative into the browser data. Extraction failures are fatal.
"""
from __future__ import annotations

import ast
import hashlib
import html
import json
import re
import subprocess
import sys
import tomllib
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

COURSE = Path(__file__).resolve().parents[1]
HEXO = COURSE.parents[2]
GIT = Path("/Users/cooldercoolder/git")
REPOS = {
    "vllm": (GIT / "vllm", "f07ca06331e194be6b7ef56504f38a0f258535ee", "https://github.com/vllm-project/vllm"),
    "vllm-ascend": (GIT / "vllm-ascend", "97f505691351ef9a207189d1f1b5b48581bfac6c", "https://github.com/vllm-project/vllm-ascend"),
    "FlagTree": (GIT / "FlagTree", "ca9d74b289cad4037dfd8d3833079f96356bb1dc", "https://github.com/flagos-ai/FlagTree"),
    "vllm-plugin-FL": (GIT / "vllm-plugin-FL", "7f0e595a1918f72e1692ce3c4c66e93786bf5c68", "https://github.com/flagos-ai/vllm-plugin-FL"),
}
SNAPSHOTS = {
    "iluvatar-deepseek-v4-w4a8-x86.html": "https://ixkb.iluvatar.com.cn:9443/webdoc/view/Pub8a16948a9fab3db401a1429a0bf45a47.html",
    "iluvatar-qwen38-bf16-arm.html": "https://ixkb.iluvatar.com.cn:9443/webdoc/view/Pub8a16948a9fab3db401a138ffabcb500c.html",
    "iluvatar-qwen38-w4a8-arm.html": "https://ixkb.iluvatar.com.cn:9443/webdoc/view/Pub8a16948a9fab3db401a17c4499a12448.html",
    "daocloud-mirror.html": "https://docs.daocloud.io/en/community/mirror",
}
HARDWARE = {
    "h100": "NVIDIA H100", "h200": "NVIDIA H200", "b200": "NVIDIA B200",
    "b300": "NVIDIA B300", "gb200": "NVIDIA GB200", "gb300": "NVIDIA GB300",
    "rtx_5090": "NVIDIA RTX 5090", "rtx_5090_2x": "NVIDIA RTX 5090 × 2",
    "rtx_pro_6000": "NVIDIA RTX PRO 6000", "dgx_spark_gb10": "NVIDIA DGX Spark / GB10",
    "ascend-a2": "昇腾 Atlas 800I A2", "ascend-a3": "昇腾 Atlas 800I A3",
    "ascend-950dt": "昇腾 950DT", "ascend-950pr": "昇腾 950PR",
    "ascend-310p": "昇腾 Atlas 300I Duo", "mr100": "天数智芯 MR100",
    "bi150": "天数智芯 BI150", "bi150s": "天数智芯 BI150S",
}
VENDORS = {"nvidia": "NVIDIA", "ascend": "昇腾 Ascend", "iluvatar": "天数智芯 Iluvatar"}
NVIDIA_HARDWARE = {key for key in HARDWARE if not key.startswith("ascend-") and key not in {"mr100", "bi150", "bi150s"}}
FAMILIES = {
    "h100": "hopper", "h200": "hopper", "b200": "blackwell", "b300": "blackwell",
    "gb200": "blackwell", "gb300": "blackwell", "rtx_5090": "blackwell",
    "rtx_5090_2x": "blackwell", "rtx_pro_6000": "blackwell", "dgx_spark_gb10": "blackwell",
}
MODEL_LABELS = {
    "deepseek-v4.1-flash": "DeepSeek-V4.1-Flash",
    "deepseek-v4-flash": "DeepSeek-V4-Flash（不是 V4.1）",
    "qwen4-35b-a3b": "Qwen4-35B-A3B",
    "qwen3.8-27b": "Qwen3.8-27B",
}


def require(condition: bool, message: str) -> None:
    if not condition:
        raise RuntimeError(message)


def git_commit(path: Path) -> str:
    return subprocess.check_output(["git", "-C", str(path), "rev-parse", "HEAD"], text=True).strip()


def load_yaml(path: Path) -> dict[str, Any]:
    parser = HEXO / "node_modules/js-yaml"
    require(parser.exists(), f"js-yaml not found: {parser}")
    script = "const fs=require('fs'),yaml=require(process.argv[1]);process.stdout.write(JSON.stringify(yaml.load(fs.readFileSync(process.argv[2],'utf8'))));"
    result = subprocess.run(["node", "-e", script, str(parser), str(path)], check=True, capture_output=True, text=True)
    return json.loads(result.stdout)


class TextBlocks(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []
        self.skip = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in {"script", "style", "svg"}:
            self.skip += 1
        if not self.skip and tag in {"p", "li", "h1", "h2", "h3", "h4", "pre", "code", "tr", "td", "br", "div", "section"}:
            self.parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        if tag in {"script", "style", "svg"}:
            self.skip = max(0, self.skip - 1)
        if not self.skip and tag in {"p", "li", "h1", "h2", "h3", "h4", "pre", "code", "tr", "td", "div", "section"}:
            self.parts.append("\n")

    def handle_data(self, data: str) -> None:
        if not self.skip:
            self.parts.append(data)


def normalize_snapshots() -> dict[str, Any]:
    output = COURSE / "sources/normalized"
    output.mkdir(parents=True, exist_ok=True)
    manifest: dict[str, Any] = {}
    for name, url in SNAPSHOTS.items():
        source = COURSE / "sources" / name
        require(source.exists(), f"missing snapshot: {source}")
        raw = source.read_bytes()
        parser = TextBlocks()
        parser.feed(raw.decode("utf-8", errors="replace"))
        lines = [" ".join(html.unescape(line).split()) for line in "".join(parser.parts).splitlines() if line.strip()]
        digest = hashlib.sha256(raw).hexdigest()
        normalized = [f"SOURCE_URL: {url}", f"RAW_HTML_SHA256: {digest}", "NORMALIZED_FROM_RAW_HTML: whitespace collapsed; scripts/styles excluded", ""] + lines
        target = output / f"{source.stem}.txt"
        target.write_text("\n".join(normalized) + "\n", encoding="utf-8")
        manifest[source.stem] = {"raw": source.name, "normalized": str(target.relative_to(COURSE)), "url": url, "sha256": digest, "lines": len(normalized)}
    return manifest


class Catalog:
    def __init__(self, snapshot_manifest: dict[str, Any]) -> None:
        self.snapshot_manifest = snapshot_manifest
        self.citations: dict[str, dict[str, Any]] = {}

    def path(self, repo: str, relative: str) -> Path:
        return COURSE / relative if repo == "course" else REPOS[repo][0] / relative

    def cite(self, repo: str, relative: str, needle: str, occurrence: int = 1, credibility: str | None = None, after: int = 0) -> dict[str, Any]:
        path = self.path(repo, relative)
        require(path.exists(), f"citation file missing: {path}")
        lines = path.read_text(encoding="utf-8", errors="strict").splitlines()
        hits = [index for index, line in enumerate(lines, 1) if needle in line and index > after]
        require(len(hits) >= occurrence, f"citation not found: {repo}/{relative}: {needle!r} occurrence {occurrence}")
        line_number = hits[occurrence - 1]
        key = f"{repo}:{relative}:{line_number}"
        if key in self.citations:
            return self.citations[key]
        if credibility is None:
            credibility = "官方文档明确声明" if relative.endswith((".md", ".txt", ".html")) else "源码明确实现"
        if repo == "course":
            stem = Path(relative).stem
            snap = self.snapshot_manifest.get(stem, {})
            url = snap.get("url", "")
            display_path = f"course/vllm-image-selector/{relative}"
        else:
            commit = REPOS[repo][1]
            url = f"{REPOS[repo][2]}/blob/{commit}/{relative}#L{line_number}"
            display_path = f"{repo}/{relative}"
        item = {
            "id": key,
            "ref": f"{display_path}:{line_number}",
            "path": relative,
            "line": line_number,
            "url": url,
            "excerpt": lines[line_number - 1].strip()[:500],
            "credibility": credibility,
        }
        self.citations[key] = item
        return item

    def cite_after(self, repo: str, relative: str, anchor: str, needle: str, credibility: str | None = None) -> dict[str, Any]:
        lines = self.path(repo, relative).read_text(encoding="utf-8").splitlines()
        anchors = [index for index, line in enumerate(lines, 1) if anchor in line]
        require(anchors, f"anchor not found: {repo}/{relative}: {anchor}")
        return self.cite(repo, relative, needle, after=anchors[0], credibility=credibility)


class Builder:
    def __init__(self, catalog: Catalog) -> None:
        self.c = catalog
        self.candidates: list[dict[str, Any]] = []
        self.parameters: list[dict[str, Any]] = []
        self.notes: list[dict[str, Any]] = []
        self.acquisition: list[dict[str, Any]] = []
        self.ascend_macros: dict[str, str] = {}

    def add(self, candidate: dict[str, Any]) -> None:
        candidate["hardwareLabel"] = HARDWARE[candidate["hardware"]]
        candidate["vendorLabel"] = VENDORS[candidate["vendor"]]
        candidate["modelLabel"] = MODEL_LABELS[candidate["modelFamily"]]
        candidate.setdefault("evidenceGaps", [])
        candidate.setdefault("launch", {"args": [], "env": {}})
        candidate.setdefault("digestPinned", "@sha256:" in candidate["image"])
        candidate.setdefault("experimental", False)
        candidate.setdefault("requiresStackConfirmation", False)
        require("{{" not in candidate["image"], f"unexpanded macro in {candidate['id']}")
        require(candidate["citations"], f"missing citations in {candidate['id']}")
        ids = {item["id"] for item in self.candidates}
        require(candidate["id"] not in ids, f"duplicate candidate {candidate['id']}")
        self.candidates.append(candidate)

    def build_nvidia(self) -> None:
        self._deepseek_recipe()
        self._qwen4_recipe()
        self._qwen38_recipe()

    def _recipe_paths(self, relative: str) -> tuple[dict[str, Any], list[str]]:
        path = self.c.path("vllm", relative)
        return load_yaml(path), path.read_text(encoding="utf-8").splitlines()

    def _launch_from_recipe(self, recipe: dict[str, Any], variant: dict[str, Any], hardware: str, base_args: list[str] | None = None) -> dict[str, Any]:
        args = list(base_args if base_args is not None else recipe["model"].get("base_args", []))
        env = dict(recipe["model"].get("base_env", {}))
        for overrides in [recipe.get("hardware_overrides", {}), variant.get("hardware_overrides", {})]:
            family = FAMILIES.get(hardware)
            for key in [family, hardware]:
                if key and key in overrides:
                    args.extend(overrides[key].get("extra_args", []))
                    env.update(overrides[key].get("extra_env", {}))
        strategy_name = recipe.get("default_strategy", "single_node_tp")
        strategy = recipe.get("strategy_overrides", {}).get(strategy_name, {})
        tp_data = strategy.get("tp", {})
        tp = tp_data.get(hardware, tp_data.get("default", 1)) if isinstance(tp_data, dict) else 1
        if hardware == "rtx_5090_2x":
            tp = 2
        for overrides in [strategy.get("hardware_overrides", {})]:
            if hardware in overrides:
                args.extend(overrides[hardware].get("extra_args", []))
                env.update(overrides[hardware].get("extra_env", {}))
        if tp:
            args.extend(["--tensor-parallel-size", str(tp)])
        return {"args": args, "env": env, "tp": tp, "strategy": strategy_name}

    def _deepseek_recipe(self) -> None:
        rel = "recipes/models/deepseek-ai/DeepSeek-V4.1-Flash.yaml"
        recipe, _ = self._recipe_paths(rel)
        for preset_name, preset in recipe.get("presets", {}).items():
            hardware = preset.get("hardware")
            image_value = preset.get("image", "")
            image = image_value.get("vllm", "") if isinstance(image_value, dict) else image_value
            require(isinstance(image, str) and image, f"preset image missing: {preset_name}")
            if hardware not in NVIDIA_HARDWARE or "vllm-openai-rocm" in image:
                continue
            for variant_name in preset.get("variants", []):
                variant = recipe["variants"][variant_name]
                checkpoint = variant.get("model_id", recipe["model"]["model_id"])
                anchor = f"  {preset_name}:"
                citations = [
                    self.c.cite_after("vllm", rel, anchor, f"hardware: {hardware}"),
                    self.c.cite_after("vllm", rel, anchor, "variants:"),
                    self.c.cite("vllm", rel, image),
                    self.c.cite("vllm", rel, f'model_id: "{checkpoint}"' if "model_id" in variant else 'model_id: "deepseek-ai/DeepSeek-V4.1-Flash"'),
                ]
                launch = self._launch_from_recipe(recipe, variant, hardware)
                args = list(recipe["model"].get("base_args", [])) + list(preset.get("args", []))
                if preset.get("tp"):
                    args.extend(["--tensor-parallel-size", str(preset["tp"])])
                launch.update({"args": args, "env": dict(recipe["model"].get("base_env", {})) | dict(preset.get("env", {})), "tp": preset.get("tp"), "strategy": preset.get("strategy")})
                cpu = "x86_64" if "x86_64" in image else ("arm" if "aarch64" in image else "*")
                gaps = []
                if cpu == "*": gaps.append("该 preset 镜像标签未写明 CPU 架构，必须检查 manifest。")
                gaps.extend(["preset 未给出本课程所需的宿主机 OS 证明。", "驱动与镜像兼容性需按 preset 来源和实际镜像重新核验。"])
                self.add({
                    "id": f"nvidia-deepseek-v41-{preset_name}-{variant_name}", "vendor": "nvidia", "hardware": hardware,
                    "modelFamily": "deepseek-v4.1-flash", "checkpoint": checkpoint, "quantization": variant["precision"],
                    "cpu": cpu, "os": "*", "stack": "*", "requiresStackConfirmation": True, "image": image,
                    "matchKind": "conditional", "evidenceLevel": "官方配方 preset（含 InferenceX 来源）", "verification": "preset 文档记录，不等于本地复验",
                    "evidenceGaps": gaps, "minVllmVersion": recipe["model"]["min_vllm_version"], "vramMinimumGb": variant.get("vram_minimum_gb"),
                    "weightSource": checkpoint, "experimental": "nightly" in image, "launch": launch,
                    "notes": f"预设 {preset_name}：{preset.get('description', '')}", "citations": citations,
                })

    def _qwen4_recipe(self) -> None:
        rel = "recipes/models/Qwen/Qwen4-35B-A3B.yaml"
        recipe, _ = self._recipe_paths(rel)
        variant_name = "default"  # BF16 has no explicit supported_hardware list; do not cross-product it.
        variant = recipe["variants"][variant_name]
        checkpoint = variant["model_id"]
        for hardware in variant["supported_hardware"]:
            if hardware not in NVIDIA_HARDWARE:
                continue
            override = variant.get("hardware_overrides", {}).get(hardware, {})
            image = override.get("docker_image", recipe["model"]["docker_image"]["nvidia"])
            status = recipe["meta"]["hardware"].get(hardware, "variant-supported")
            citations = [
                self.c.cite("vllm", rel, f'model_id: "{checkpoint}"'),
                self.c.cite_after("vllm", rel, f'model_id: "{checkpoint}"', "supported_hardware:"),
                self.c.cite("vllm", rel, image),
            ]
            if hardware in recipe["meta"]["hardware"]:
                citations.append(self.c.cite("vllm", rel, f"    {hardware}: {status}"))
            gaps = ["配方未固定该镜像的 CPU manifest 与宿主机 OS。", "除配方特别说明外，具体驱动兼容性仍需核对。"]
            if hardware == "dgx_spark_gb10":
                citations.append(self.c.cite("vllm", rel, "R595+ driver", credibility="官方文档明确声明"))
                gaps.append("视觉编码器路径要求 R595+；文本模式是另一种配置选择，不能混为同一验证范围。")
            self.add({
                "id": f"nvidia-qwen4-{hardware}-{variant_name}", "vendor": "nvidia", "hardware": hardware,
                "modelFamily": "qwen4-35b-a3b", "checkpoint": checkpoint, "quantization": variant["precision"],
                "cpu": "*", "os": "*", "stack": "*", "requiresStackConfirmation": True, "image": image,
                "matchKind": "conditional", "evidenceLevel": f"官方模型配方：{status}", "verification": "硬件状态与变体支持分开保留，不做笛卡尔积",
                "evidenceGaps": gaps, "minVllmVersion": recipe["model"]["min_vllm_version"], "vramMinimumGb": variant.get("vram_minimum_gb"),
                "weightSource": checkpoint, "experimental": bool(recipe["model"].get("nightly_required")) or "nightly" in image,
                "launch": self._launch_from_recipe(recipe, variant, hardware),
                "notes": variant.get("description", "") + ("；GB10 覆盖为 nightly，不能沿用 qwen4 专用标签。" if hardware == "dgx_spark_gb10" else ""),
                "citations": citations,
            })
        self.notes.append({
            "title": "Qwen4 BF16 为什么不自动铺满所有 NVIDIA 卡",
            "text": "固定配方的 BF16 变体没有 supported_hardware 列表，且指南单独限定部分硬件使用 FP8。本课程不根据 meta.hardware 推断 BF16 全硬件组合。",
            "citations": [self.c.cite("vllm", rel, "  bf16:"), self.c.cite("vllm", rel, "H100 and DGX Spark (GB10) fit")],
        })

    def _qwen38_recipe(self) -> None:
        rel = "recipes/models/Qwen/Qwen3.8-27B.yaml"
        recipe, _ = self._recipe_paths(rel)
        for variant_name, variant in recipe["variants"].items():
            supported = variant.get("supported_hardware")
            if not supported:
                continue  # default BF16 is handled only where a verification comment is explicit.
            checkpoint = variant.get("model_id", recipe["model"]["model_id"])
            for hardware in supported:
                if hardware not in NVIDIA_HARDWARE:
                    continue
                override = variant.get("hardware_overrides", {}).get(hardware, {})
                image = override.get("docker_image", recipe["model"]["docker_image"])
                status = recipe["meta"]["hardware"].get(hardware, "variant-supported")
                citations = [
                    self.c.cite("vllm", rel, f'model_id: "{checkpoint}"'),
                    self.c.cite_after("vllm", rel, f'model_id: "{checkpoint}"', "supported_hardware:"),
                    self.c.cite("vllm", rel, image),
                ]
                if hardware in recipe["meta"]["hardware"]:
                    citations.append(self.c.cite("vllm", rel, f"    {hardware}: {status}"))
                notes = variant.get("description", "")
                if hardware == "rtx_5090" and variant_name == "nvfp4":
                    citations.append(self.c.cite("vllm", rel, '"--enforce-eager"', credibility="官方配方明确配置"))
                    notes += "；单卡 NVFP4 必须保留 --enforce-eager，配方记录了 graph capture OOM。"
                self.add({
                    "id": f"nvidia-qwen38-{hardware}-{variant_name}", "vendor": "nvidia", "hardware": hardware,
                    "modelFamily": "qwen3.8-27b", "checkpoint": checkpoint, "quantization": variant["precision"],
                    "cpu": "*", "os": "*", "stack": "*", "requiresStackConfirmation": True, "image": image,
                    "matchKind": "conditional", "evidenceLevel": f"官方模型配方：{status}", "verification": "变体 supported_hardware 与硬件 verified 状态分别展示",
                    "evidenceGaps": ["配方未固定 CPU manifest、宿主机 OS 和通用驱动版本。", "老版本 vLLM 不因 min_vllm_version 自动成为已验证选择。"],
                    "minVllmVersion": recipe["model"]["min_vllm_version"], "vramMinimumGb": variant.get("vram_minimum_gb"),
                    "weightSource": checkpoint, "experimental": "nightly" in image, "launch": self._launch_from_recipe(recipe, variant, hardware),
                    "notes": notes, "dependencies": recipe.get("dependencies", []), "citations": citations,
                })
        # The recipe comment explicitly records BF16 and FP8 verification on GB300.
        variant = recipe["variants"]["default"]
        checkpoint = recipe["model"]["model_id"]
        self.add({
            "id": "nvidia-qwen38-gb300-default", "vendor": "nvidia", "hardware": "gb300", "modelFamily": "qwen3.8-27b",
            "checkpoint": checkpoint, "quantization": variant["precision"], "cpu": "*", "os": "*", "stack": "*",
            "requiresStackConfirmation": True, "image": recipe["model"]["docker_image"], "matchKind": "conditional",
            "evidenceLevel": "官方配方注释明确记录端到端验证", "verification": "仅 GB300 的 BF16 明确记录；未扩散到其他硬件",
            "evidenceGaps": ["CPU manifest、宿主机 OS 与驱动兼容仍需核验。"], "minVllmVersion": recipe["model"]["min_vllm_version"],
            "vramMinimumGb": variant["vram_minimum_gb"], "weightSource": checkpoint, "experimental": False,
            "launch": self._launch_from_recipe(recipe, variant, "gb300"), "notes": variant["description"],
            "citations": [self.c.cite("vllm", rel, "BF16 and FP8", credibility="注释说明"), self.c.cite("vllm", rel, 'docker_image: "vllm/vllm-openai:qwen38"')],
        })

    def build_macros(self) -> None:
        rel = "mkdocs.yml"
        lines = self.c.path("vllm-ascend", rel).read_text(encoding="utf-8").splitlines()
        keys = ["vllm_version", "vllm_ascend_version", "stable_vllm_ascend_version", "release_image_python_version", "release_hdk_version_a2_a3_300i_200i", "release_hdk_version_a5", "release_cann_version", "release_pytorch_version", "release_torch_npu_version"]
        for key in keys:
            pattern = re.compile(rf"^\s*{re.escape(key)}:\s*[\"']?([^\"'\s]+)")
            matches = [(i, pattern.match(line)) for i, line in enumerate(lines, 1)]
            found = [(i, match.group(1)) for i, match in matches if match]
            require(found, f"macro missing: {key}")
            self.ascend_macros[key] = found[0][1]

    def expand(self, value: str) -> str:
        return re.sub(r"\{\{\s*(\w+)\s*\}\}", lambda match: self.ascend_macros.get(match.group(1), match.group(0)), value)

    def _ascend_images(self, rel: str) -> dict[str, str]:
        result: dict[str, str] = {}
        current = None
        mapping = {"A2 series": "ascend-a2", "Atlas 800I A2": "ascend-a2", "A3 series": "ascend-a3", "Atlas 800I A3": "ascend-a3", "950DT products": "ascend-950dt", "950PR&950DT Products": "ascend-950dt", "Atlas 300I Duo": "ascend-310p"}
        for line in self.c.path("vllm-ascend", rel).read_text(encoding="utf-8").splitlines():
            heading = re.match(r'\s*===\s+"([^"]+)"', line)
            if heading:
                current = mapping.get(heading.group(1))
            image = re.search(r"export IMAGE=(.+?)\s*$", line)
            if image and current:
                result[current] = self.expand(image.group(1))
        return result

    def _weight_rows(self, rel: str) -> list[dict[str, Any]]:
        rows = []
        for number, line in enumerate(self.c.path("vllm-ascend", rel).read_text(encoding="utf-8").splitlines(), 1):
            if not line.startswith("| `"):
                continue
            cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
            if len(cells) < 3:
                continue
            weight_match = re.search(r"`([^`]+)`", cells[0])
            if not weight_match:
                continue
            weight = weight_match.group(1)
            link = re.search(r"modelscope\.cn/models/([^/)]+/[^/)]+)", line)
            checkpoint = link.group(1) if link else weight
            hardware_text = cells[1]
            hardware = []
            for needle, code in [("950DT", "ascend-950dt"), ("950PR", "ascend-950pr"), ("A3", "ascend-a3"), ("A2", "ascend-a2"), ("300I Duo", "ascend-310p")]:
                if needle in hardware_text:
                    hardware.append(code)
            if hardware:
                rows.append({"weight": weight, "checkpoint": checkpoint, "hardware": hardware, "line": number, "raw": line})
        return rows

    def _quant(self, text: str) -> str:
        value = text.lower()
        if "bf16" in value: return "bf16"
        for token in ["w8a8c8-mxfp8", "w4a8-mxfp", "w8a8-mxfp8", "w4a8", "w8a8", "nvfp4", "mxfp4", "int4", "fp8"]:
            if token in value: return token
        if "mxfp" in value: return "mxfp"
        raise RuntimeError(f"cannot infer quantization from {text}")

    def build_ascend(self) -> None:
        self._ascend_qwen4()
        self._ascend_qwen38()
        self._ascend_deepseek()

    def _ascend_qwen4(self) -> None:
        rel = "docs/source/tutorials/models/Qwen4-35B-A3B.md"
        stack_by_hw: dict[str, dict[str, str]] = {}
        for line in self.c.path("vllm-ascend", rel).read_text(encoding="utf-8").splitlines():
            if not line.startswith("| A") and not line.startswith("| 950"):
                continue
            cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
            if len(cells) < 7 or "`quay.io" not in line:
                continue
            hardware = {"A2 series": "ascend-a2", "A3 series": "ascend-a3", "950DT products": "ascend-950dt"}.get(cells[0])
            if hardware:
                stack_by_hw[hardware] = {"image": cells[1].strip("`"), "hdk": cells[2], "cann": cells[3], "torchNpu": cells[4], "vllm": cells[5]}
        for row in self._weight_rows(rel):
            for hardware in row["hardware"]:
                stack = stack_by_hw[hardware]
                citations = [self.c.cite("vllm-ascend", rel, row["weight"]), self.c.cite("vllm-ascend", rel, stack["image"]), self.c.cite("vllm-ascend", rel, "initial 0-day experimental adaptation")]
                self.add({
                    "id": f"ascend-qwen4-{hardware}-{row['weight'].lower()}", "vendor": "ascend", "hardware": hardware,
                    "modelFamily": "qwen4-35b-a3b", "checkpoint": row["checkpoint"], "quantization": self._quant(row["weight"]),
                    "cpu": "*", "os": "*", "stack": stack["hdk"], "image": stack["image"], "matchKind": "conditional",
                    "evidenceLevel": "官方 0-day 实验教程", "verification": "初始实验适配，不是生产支持承诺", "experimental": True,
                    "evidenceGaps": ["专用 0-day 教程未固定 CPU manifest 与宿主机 OS。", "必须保持教程表中的 HDK、CANN、TorchNPU、vLLM 组合。"],
                    "stackDetail": stack, "weightSource": row["checkpoint"], "launch": {"args": ["--quantization", "ascend", "--trust-remote-code"], "env": {"VLLM_USE_MODELSCOPE": "True"}},
                    "notes": "使用专用 Qwen4 0-day 镜像；不能用较老商业 release tag 替代。", "citations": citations,
                })

    def _ascend_qwen38(self) -> None:
        rel = "docs/source/tutorials/models/Qwen3.8-27B.md"
        images = self._ascend_images(rel)
        require({"ascend-a2", "ascend-a3", "ascend-950dt", "ascend-310p"}.issubset(images), "Qwen3.8 Ascend images incomplete")
        for row in self._weight_rows(rel):
            for hardware in row["hardware"]:
                image_key = "ascend-950dt" if hardware == "ascend-950pr" else hardware
                image = images[image_key]
                hdk = self.ascend_macros["release_hdk_version_a5" if hardware in {"ascend-950dt", "ascend-950pr"} else "release_hdk_version_a2_a3_300i_200i"]
                citations = [self.c.cite("vllm-ascend", rel, row["weight"]), self.c.cite("vllm-ascend", rel, image.split(":")[0] + ":{{ vllm_ascend_version }}"), self.c.cite("vllm-ascend", "mkdocs.yml", "vllm_ascend_version:")]
                self.add({
                    "id": f"ascend-qwen38-{hardware}-{row['weight'].lower()}", "vendor": "ascend", "hardware": hardware,
                    "modelFamily": "qwen3.8-27b", "checkpoint": row["checkpoint"], "quantization": self._quant(row["weight"] + row["raw"]),
                    "cpu": "*", "os": "ubuntu", "stack": hdk, "image": image, "matchKind": "conditional",
                    "evidenceLevel": "官方模型教程 + 固定 MkDocs 宏展开", "verification": "页面声明基于 0.23.0；当前固定宏展开结果不等于重新完成 0.34.0rc1 端到端复验",
                    "evidenceGaps": ["CPU manifest 未在该模型教程中固定。", "镜像来自当前固定 main 文档宏；页面模型验证版本与宏版本必须分开理解。"],
                    "stackDetail": {"cann": self.ascend_macros["release_cann_version"], "torchNpu": self.ascend_macros["release_torch_npu_version"], "vllmAscendMacro": self.ascend_macros["vllm_ascend_version"]},
                    "minVllmVersion": "0.23.0（教程声明的 vLLM-Ascend 验证基线）", "weightSource": row["checkpoint"],
                    "launch": {"args": ["--quantization", "ascend"] if self._quant(row["weight"] + row["raw"]) != "bf16" else [], "env": {"VLLM_USE_MODELSCOPE": "True"}},
                    "notes": "严格使用权重表中的硬件映射；A2 教程块的 -a2 后缀按原文保留，不用通用命名规则擅自改写。", "citations": citations,
                })

    def _ascend_deepseek(self) -> None:
        rel = "docs/source/tutorials/models/DeepSeek-V4.1-Flash.md"
        images = self._ascend_images(rel)
        for row in self._weight_rows(rel):
            for hardware in row["hardware"]:
                image = images[hardware]
                hdk = self.ascend_macros["release_hdk_version_a5" if hardware == "ascend-950dt" else "release_hdk_version_a2_a3_300i_200i"]
                quant = self._quant(row["weight"] + row["raw"])
                self.add({
                    "id": f"ascend-deepseek-v41-{hardware}-{quant}-{row['line']}", "vendor": "ascend", "hardware": hardware,
                    "modelFamily": "deepseek-v4.1-flash", "checkpoint": row["checkpoint"], "quantization": quant,
                    "cpu": "*", "os": "ubuntu", "stack": hdk, "image": image, "matchKind": "conditional",
                    "evidenceLevel": "官方模型教程 + 固定 MkDocs 宏展开", "verification": "教程列出精确权重、硬件和部署拓扑；不是本地复验",
                    "evidenceGaps": ["CPU manifest 未在模型教程中固定。", "生产部署方式仍需遵循教程对 MindIE Motor / PD 示例边界的说明。"],
                    "stackDetail": {"cann": self.ascend_macros["release_cann_version"], "torchNpu": self.ascend_macros["release_torch_npu_version"], "vllmAscendMacro": self.ascend_macros["vllm_ascend_version"]},
                    "minVllmVersion": "vLLM Ascend v0.30.0rc1 and later", "weightSource": row["checkpoint"],
                    "launch": {"args": ["--quantization", "ascend"] if quant != "mxfp" else ["--quantization", "deepseek_v4_fp8"], "env": {}},
                    "notes": row["raw"].split("|")[-2].strip(), "citations": [self.c.cite("vllm-ascend", rel, row["weight"]), self.c.cite("vllm-ascend", rel, "{{ vllm_ascend_version }}"), self.c.cite("vllm-ascend", rel, "v0.30.0rc1 and later")],
                })

    def build_iluvatar(self) -> None:
        for stem in ["iluvatar-deepseek-v4-w4a8-x86", "iluvatar-qwen38-bf16-arm", "iluvatar-qwen38-w4a8-arm"]:
            rel = f"sources/normalized/{stem}.txt"
            lines = self.c.path("course", rel).read_text(encoding="utf-8").splitlines()
            def value(prefix: str) -> str:
                line = next(line for line in lines if line.startswith(prefix))
                return line.split("：", 1)[1].strip()
            sdk = value("SDK版本：")
            hardware = re.split("[、,]", value("GPU型号："))
            cpu_raw = value("CPU架构：")
            cpu = "arm" if cpu_raw.lower() in {"arm", "aarch64"} else cpu_raw.lower()
            image = next(re.search(r"docker pull\s+(\S+)", line).group(1) for line in lines if "docker pull " in line)
            title = lines[4]
            if "DeepSeek-V4-Flash" in title:
                model = "deepseek-v4-flash"
                checkpoint = "DeepSeek-V4-Flash-W4A8"
                weight_cite = self.c.cite("course", rel, "DeepSeek-V4-Flash-W4A8")
            else:
                model = "qwen3.8-27b"
                download = next(line for line in lines if "modelscope download --model " in line)
                checkpoint = re.search(r"--model\s+(\S+)", download).group(1)
                weight_cite = self.c.cite("course", rel, download)
            quant = self._quant(checkpoint if "bf16" not in stem else checkpoint + " bf16")
            os_version = re.search(r"ubuntu(\d+\.\d+)", image)
            require(os_version, f"OS missing from Iluvatar image {image}")
            for hw in hardware:
                code = hw.strip().lower().replace("-", "")
                require(code in HARDWARE, f"unknown Iluvatar hardware {hw}")
                self.add({
                    "id": f"iluvatar-{stem}-{code}", "vendor": "iluvatar", "hardware": code, "modelFamily": model,
                    "checkpoint": checkpoint, "quantization": quant, "cpu": cpu, "os": "ubuntu", "stack": sdk,
                    "image": image, "matchKind": "exact", "evidenceLevel": "厂商官方模型部署知识库", "verification": "页面明确给出模型、硬件、SDK、CPU、镜像；本地未复验",
                    "evidenceGaps": [], "osDetail": f"Ubuntu {os_version.group(1)}（从镜像标签解析）", "stackDetail": {"CoreX/SDK": sdk},
                    "weightSource": checkpoint, "launch": {"args": [], "env": {}},
                    "notes": "同为 Qwen3.8-27B、ARM、SDK 5.0.0 时，BF16 与 W4A8 的镜像不同，必须匹配精确权重。" if model == "qwen3.8-27b" else "此页是 DeepSeek-V4-Flash-W4A8，不得映射为 DeepSeek-V4.1-Flash。",
                    "citations": [self.c.cite("course", rel, "SDK版本："), self.c.cite("course", rel, "GPU型号："), self.c.cite("course", rel, "CPU架构："), self.c.cite("course", rel, "docker pull "), weight_cite],
                })

    def build_acquisition(self) -> None:
        rel = "docs/source/getting_started/quick_start/ascend_image/image_download_mirror.inc.md"
        self.acquisition.append({
            "id": "ascend-mirror", "registry": "quay.io", "title": "昇腾 Quay 国内加速路径",
            "rules": ["m.daocloud.io/quay.io/<完整仓库与tag>", "quay.nju.edu.cn/<完整仓库与tag>"],
            "warning": "只替换 registry 前缀；完整保留 -a3、-a5、-310p、-openeuler 和 digest。同步状态未确认。",
            "citations": [self.c.cite("vllm-ascend", rel, "m.daocloud.io/quay.io"), self.c.cite("vllm-ascend", rel, "quay.nju.edu.cn"), self.c.cite("vllm-ascend", rel, "Replace only the registry prefix")],
        })
        rel = "sources/normalized/daocloud-mirror.txt"
        self.acquisition.append({
            "id": "daocloud-prefix", "registry": "docker.io / quay.io 等", "title": "DaoCloud 通用加前缀规则",
            "rules": ["m.daocloud.io/<原始registry>/<完整仓库与tag>"],
            "warning": "官方页面说明通用前缀规则并提供支持列表；这不证明任意 vLLM tag 已收录或已同步。",
            "citations": [self.c.cite("course", rel, "Add a prefix"), self.c.cite("course", rel, "m.daocloud.io/k8s.gcr.io"), self.c.cite("course", rel, "Supported image list")],
        })

    def parameter(self, name: str, default: Any, category: str, impact: str, description: str, citations: list[dict[str, Any]], kind: str = "运行时默认值", values: Any = None) -> None:
        self.parameters.append({"name": name, "default": default, "category": category, "impact": impact, "description": description, "kind": kind, "values": values, "citations": citations})

    def build_parameters(self) -> None:
        rel = "vllm/envs.py"
        source = self.c.path("vllm", rel).read_text(encoding="utf-8")
        tree = ast.parse(source)
        wanted = {"VLLM_ENGINE_READY_TIMEOUT_S", "VLLM_TARGET_DEVICE", "VLLM_PLUGINS"}
        found = {}
        for node in ast.walk(tree):
            if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name) and node.target.id in wanted and node.value is not None:
                found[node.target.id] = (ast.literal_eval(node.value), node.lineno, ast.get_source_segment(source, node).splitlines()[0])
        require(wanted == set(found), f"AST defaults incomplete: {wanted - set(found)}")
        self.parameter("VLLM_ENGINE_READY_TIMEOUT_S", found["VLLM_ENGINE_READY_TIMEOUT_S"][0], "启动与超时", "常调", "引擎进程初始化等待上限；大模型权重加载和 graph 准备时经常需要按教程调大。", [self.c.cite("vllm", rel, found["VLLM_ENGINE_READY_TIMEOUT_S"][2])])
        self.parameter("VLLM_TARGET_DEVICE", found["VLLM_TARGET_DEVICE"][0], "平台与插件", "易误解", "目标设备默认值是 cuda；它不是跨厂商镜像自动适配开关。", [self.c.cite("vllm", rel, found["VLLM_TARGET_DEVICE"][2])])
        self.parameter("VLLM_PLUGINS", found["VLLM_PLUGINS"][0], "平台与插件", "易误解", "None 表示不按名称过滤已发现插件；设置后是逗号分隔 allowlist。", [self.c.cite("vllm", rel, found["VLLM_PLUGINS"][2]), self.c.cite("vllm", rel, 'os.environ["VLLM_PLUGINS"].split(",")')])
        for repo, rel, keys, category in [
            ("vllm", "docker/Dockerfile", ["CUDA_VERSION", "PYTHON_VERSION", "UBUNTU_VERSION", "NCCL_VERSION"], "上游构建默认"),
            ("vllm-plugin-FL", "docker/iluvatar/Dockerfile", ["ILUVATAR_BASE_IMAGE", "VLLM_VERSION", "TORCH_VERSION", "DRIVER_VERSION"], "FlagOS 天数构建默认"),
            ("vllm-plugin-FL", "docker/cuda/Dockerfile", ["CUDA_VERSION", "PYTHON_VERSION", "UBUNTU_VERSION", "VLLM_VERSION"], "FlagOS CUDA 构建默认"),
        ]:
            for key in keys:
                pattern = re.compile(rf"^ARG\s+{key}=([^\s]+)")
                matches = [(i, pattern.match(line)) for i, line in enumerate(self.c.path(repo, rel).read_text(encoding="utf-8").splitlines(), 1) if pattern.match(line)]
                require(matches, f"ARG missing {repo}/{rel}:{key}")
                line, match = matches[0]
                self.parameter(f"{repo}/{key}" if repo != "vllm" else key, match.group(1), category, "影响大", "固定源码基线的构建参数默认值；不能冒充所有已发布 tag 的实际内容。", [self.c.cite(repo, rel, f"ARG {key}=")], "Dockerfile ARG 构建默认")
        pyrel = "pyproject.toml"
        pyproject = tomllib.loads(self.c.path("vllm-plugin-FL", pyrel).read_text(encoding="utf-8"))
        requires = pyproject["project"]["requires-python"]
        self.parameter("FlagOS requires-python", requires, "FlagOS 依赖边界", "影响大", "插件 Python 版本约束，与具体基础镜像共同核对。", [self.c.cite("vllm-plugin-FL", pyrel, f'requires-python = "{requires}"')], "包元数据约束")
        for key, value in self.ascend_macros.items():
            self.parameter(f"Ascend/{key}", value, "Ascend 文档宏", "易误解", "由固定 mkdocs.yml 展开的文档变量，不是可原样复制的镜像字符串。", [self.c.cite("vllm-ascend", "mkdocs.yml", f"{key}:")], "固定文档宏")
        rel = "docs/source/tutorials/models/Qwen3.8-27B.md"
        self.parameter("--gpu-memory-utilization", 0.9, "显存与 KV Cache", "影响大", "官方教程说明的默认值；控制 vLLM 的 HBM 使用预算，不是所有 graph capture 分配的万能 OOM 修复。", [self.c.cite("vllm-ascend", rel, "The default value is `0.9`")])
        self.parameter("--enable-prefix-caching", "默认启用", "加速与缓存", "常调", "教程说明默认启用；禁用使用 --no-enable-prefix-caching。PD 两端配置必须一致。", [self.c.cite("vllm-ascend", rel, "enables prefix caching, which is the default behavior")])
        self.parameter("--mm-encoder-tp-mode", "weights", "多模态", "常调", "默认切分 encoder 权重；data 则切分批量输入且每个 rank 持有完整 encoder 权重。", [self.c.cite("vllm-ascend", rel, "The default mode `weights`")])
        self.parameter("--mm-processor-cache-type", "lru", "多模态", "易误解", "默认 lru 为镜像 LRU；shm 是共享内存 FIFO 缓存。", [self.c.cite("vllm-ascend", rel, "the default `lru`")])
        self.parameter("--mm-processor-cache-gb", "未在源码中确认", "多模态与内存", "易误解", "0 表示禁用；缓存会在 API server 与 engine core 进程中复制，0 是示例值而非这里声称的默认值。", [self.c.cite("vllm-ascend", rel, "A value of `0` disables")], "文档语义；默认值未确认")
        self.parameter("VLLM_USE_V2_MODEL_RUNNER", "未在源码中确认", "Ascend 执行引擎", "影响大", "DeepSeek A3 教程示例显式设为 1；示例值不能当作全局默认值。", [self.c.cite("vllm-ascend", "docs/source/tutorials/models/DeepSeek-V4.1-Flash.md", "export VLLM_USE_V2_MODEL_RUNNER=1")], "官方教程示例值")
        self.parameter("--enforce-eager", "未在源码中确认", "Graph 与显存", "易误解", "Qwen3.8 单 RTX 5090 NVFP4 配方必须显式启用；这是特定组合要求，不应全局推广。", [self.c.cite("vllm", "recipes/models/Qwen/Qwen3.8-27B.yaml", "The verified 1x RTX 5090")], "特定配方要求")
        self.parameter("--max-model-len", "按模型与配方", "资源控制", "影响大", "限制单请求输入加输出长度；会影响 KV/激活预算，具体值必须看精确变体和硬件配方。", [self.c.cite("vllm-ascend", rel, "--max-model-len` represents")], "配置语义")

    def build_modules(self) -> None:
        def item(text: str, *citations: dict[str, Any]) -> dict[str, Any]:
            return {"text": text, "citations": list(citations)}
        plugins = self.c.cite("vllm", "vllm/plugins/__init__.py", "def load_plugins_by_group")
        entry = self.c.cite("vllm", "vllm/plugins/__init__.py", "discovered_plugins = entry_points")
        platform = self.c.cite("vllm", "vllm/platforms/__init__.py", "def resolve_current_platform_cls_qualname")
        conflict = self.c.cite("vllm", "vllm/platforms/__init__.py", "if len(activated_oot_plugins) >= 2")
        ascend_entry = self.c.cite("vllm-ascend", "setup.py", '"vllm.platform_plugins"')
        fl_entry = self.c.cite("vllm-plugin-FL", "pyproject.toml", '[project.entry-points."vllm.platform_plugins"]')
        prebuilt = self.c.cite("vllm-ascend", "docs/source/getting_started/installation/prebuilt_image.inc.md", "The host needs a working Ascend driver")
        qwen4image = self.c.cite("vllm", "recipes/models/Qwen/Qwen4-35B-A3B.yaml", 'nvidia: "vllm/vllm-openai:qwen4"')
        gb10image = self.c.cite("vllm", "recipes/models/Qwen/Qwen4-35B-A3B.yaml", 'docker_image: "vllm/vllm-openai:nightly"')
        macros = self.c.cite("vllm-ascend", "mkdocs.yml", "vllm_ascend_version:")
        qwen38weights = self.c.cite("vllm-ascend", "docs/source/tutorials/models/Qwen3.8-27B.md", "The following model weights are available")
        resource = self.c.cite("vllm-ascend", "docs/source/tutorials/models/Qwen3.8-27B.md", "--max-num-seqs` indicates")
        graph = self.c.cite("vllm", "recipes/models/Qwen/Qwen3.8-27B.yaml", "Without `--enforce-eager`")
        verify = self.c.cite("vllm-ascend", "docs/source/tutorials/models/Qwen4-35B-A3B.md", 'python -c "import cann_ops_transformer')
        local_selector = self.c.cite("course", "assets/selector.js", "function evaluateSelection", credibility="源码明确实现")
        yaml_generator = self.c.cite("course", "assets/selector.js", "function buildKubernetesYaml", credibility="源码明确实现")
        self.modules = [
            {"id": "architecture", "title": "01 整体架构与进程/线程模型", "priority": "先分清宿主机和容器", "analogy": "把镜像想成一间装修好的厨房：锅碗和食材在用户态，但楼栋的水电燃气——驱动、固件和设备节点——不能靠厨房自己提供。", "purpose": [item("镜像负责 CANN/CUDA/CoreX 用户态、Python、PyTorch、vLLM 与插件；宿主机仍负责驱动、固件和设备暴露。", prebuilt)], "files": [item("vLLM 插件加载入口 load_plugins_by_group；Ascend 与 FlagOS 分别通过 entry point 注册。", plugins, ascend_entry, fl_entry)], "params": [item("VLLM_PLUGINS 默认 None；平台插件组是 vllm.platform_plugins，通用插件组是 vllm.general_plugins。", self.c.cite("vllm", "vllm/plugins/__init__.py", 'PLATFORM_PLUGINS_GROUP ='), self.c.cite("vllm", "vllm/plugins/__init__.py", 'DEFAULT_PLUGINS_GROUP ='))], "flow": [item("K8s/device-plugin 暴露设备 → 容器启动 → Python 扫描 entry points → 平台探测 → 激活一个平台 → 加载模型。多个 out-of-tree 平台同时激活会报错。", entry, conflict)], "why": [item("把上游引擎与硬件适配解耦，镜像不必修改 vLLM 主仓库才能注册平台；但通用插件会在多个进程加载，因此注册必须可重复执行。", self.c.cite("vllm", "vllm/plugins/__init__.py", "Default plugins group will be loaded in all processes", credibility="注释说明"))], "pitfalls": [item("误区：镜像包含 CANN 就等于包含宿主机驱动。文档明确把二者分开。", prebuilt)]},
            {"id": "flow", "title": "02 主流程：七维选型与证据拦截", "priority": "最重要，禁止跳步", "analogy": "像配钥匙：‘一把 Qwen 钥匙’不够，必须同时匹配锁芯型号、钥匙齿形和门年代；差一个槽位都不应该交给客户。", "purpose": [item("依次输入厂商、精确硬件、模型系列、精确 checkpoint、量化、CPU、OS、软件栈。缺任何必填项都返回 incomplete，不给推荐镜像。", local_selector)], "files": [item("assets/selector.js 的 evaluateSelection、compareCandidate 负责匹配；tools/build_data.py 从证据生成候选项。", local_selector, self.c.cite("course", "tools/build_data.py", "def build_nvidia"))], "params": [item("模型家族不能替代 checkpoint；例如 Iluvatar DeepSeek-V4-Flash-W4A8 与 V4.1 是不同 modelFamily，决策核心不会自动归并。", self.c.cite("course", "sources/normalized/iluvatar-deepseek-v4-w4a8-x86.txt", "DeepSeek-V4-Flash-w4a8模型部署"))], "flow": [item("输入 → 必填拦截 → 逐字段比较 → 精确/条件候选 → 无匹配时按不匹配字段展示相近证据 → 用户确认边界后才生成拉取命令和 YAML。", local_selector)], "why": [item("避免把‘模型类存在’误读为‘任意硬件和量化组合已验证’，也避免在信息不足时让客户下载几十 GB 镜像试错。", self.c.cite("vllm", "recipes/models/Qwen/Qwen3.8-27B.yaml", "older releases are unverified", credibility="注释说明"))], "pitfalls": [item("误区：无精确匹配时回退 latest。本课程明确禁止这种回退；相近证据只用于解释差异。", local_selector)]},
            {"id": "data", "title": "03 配置与数据存储层", "priority": "事实可追溯", "analogy": "每个候选像一张带档案编号的登机牌，而不是一张写着‘大概能走’的便签。", "purpose": [item("facts.json 保存候选项、证据、参数、来源 commit 和快照 SHA-256；网页只读生成数据，不维护另一份手抄表。", self.c.cite("course", "tools/build_data.py", "def main"))], "files": [item("YAML recipe 的 model、variants、hardware_overrides、presets；Ascend mkdocs.yml 宏；HTML 规范化快照。", qwen38weights, macros)], "params": [item("tag 是可变名称，digest 是内容标识，manifest 用来核验平台；本课程保留已有 digest，但未在线验证 manifest。", self.c.cite("vllm", "recipes/models/deepseek-ai/DeepSeek-V4.1-Flash.yaml", "image: \"vllm/vllm-openai:cu134-nightly"))], "flow": [item("固定 commit/快照 → 解析 → 校验引用 → facts.json → assets/data.js → 选择器。更新证据后必须重跑构建和测试。", self.c.cite("course", "tools/build_data.py", "def require"))], "why": [item("结构性事实由脚本生成，能防止行号漂移、宏漏展开和硬件×变体交叉扩散。", macros)], "pitfalls": [item("误区：{{ vllm_ascend_version }} 是镜像文本。它是 MkDocs 宏，必须按固定配置展开，且展开结果不自动等于模型教程重新验证版本。", macros)]},
            {"id": "protocol", "title": "04 对外协议栈：OCI 与 OpenAI API", "priority": "拉取协议和推理协议分开", "analogy": "OCI 是取货单，OpenAI API 是餐厅点菜单；仓库地址选对了，不代表菜已经会做，服务起来了也不代表镜像来源可复现。", "purpose": [item("registry/tag/digest 解决镜像获取；/v1/models 与 chat/completions 解决服务验收，两者是不同协议层。", self.c.cite("vllm-ascend", "docs/source/tutorials/models/Qwen4-35B-A3B.md", "curl --fail \"http://127.0.0.1:18440/v1/models\""))], "files": [item("Ascend mirror 文档给 Quay 前缀替换；DaoCloud 文档给通用加前缀规则。", self.acquisition[0]["citations"][0], self.acquisition[1]["citations"][0])], "params": [item("完整 tag 后缀与 digest 必须保留；国内前缀只是获取路径，不是独立构建。", self.c.cite("vllm-ascend", "docs/source/getting_started/quick_start/ascend_image/image_download_mirror.inc.md", "Replace only the registry prefix"))], "flow": [item("客户端 docker/crictl → registry → 镜像 manifest/layers → 容器 vLLM → HTTP /v1/models → 推理请求。", self.acquisition[0]["citations"][0])], "why": [item("分离供应链与运行验收，才能定位是拉不到、平台不对、依赖不兼容，还是模型服务未就绪。", prebuilt)], "pitfalls": [item("误区：加速地址返回成功就证明与上游 digest 一致。同步和内容一致性仍需显式核验。", self.acquisition[1]["citations"][2])]},
            {"id": "engine", "title": "05 底层执行引擎：平台分派", "priority": "同名 vLLM，不同平台", "analogy": "vLLM 像总控台，CUDA、Ascend、FlagOS 是不同车型的驾驶适配器；插座能插上，不代表所有驾驶功能都验证过。", "purpose": [item("resolve_current_platform_cls_qualname 同时检查内置与 out-of-tree 平台，再返回平台类限定名。", platform)], "files": [item("内置 cuda/rocm/xpu/cpu 表；Ascend setup.py 与 FlagOS pyproject.toml 的 entry point。", self.c.cite("vllm", "vllm/platforms/__init__.py", "builtin_platform_plugins ="), ascend_entry, fl_entry)], "params": [item("VLLM_TARGET_DEVICE=cpu 是显式 CPU 分支；默认 cuda。VLLM_PLUGINS 可以限制发现的插件名称。", self.c.cite("vllm", "vllm/platforms/__init__.py", 'envs.VLLM_TARGET_DEVICE == "cpu"'))], "flow": [item("load_plugins_by_group → 每个平台探测函数 → activated_plugins → 内置/外部冲突检查 → resolve_obj_by_qualname 实例化。", platform, self.c.cite("vllm", "vllm/platforms/__init__.py", "_current_platform = resolve_obj_by_qualname"))], "why": [item("延后平台初始化让插件先完成注册；同时激活多个外部平台属于配置冲突而不是自动叠加能力。", conflict)], "pitfalls": [item("误区：安装了插件就等于模型、算子、graph capture 全部支持。插件发现只证明分派机制存在。", plugins)]},
            {"id": "acceleration", "title": "06 高性能路径与加速技术", "priority": "优化必须绑定组合", "analogy": "运动模式不是任何车都能随便开：特定轮胎、路面和载重下，开启方式不同，有时还必须关掉自动模式才能启动。", "purpose": [item("课程只展示证据中的量化、prefix caching、MTP/DSpark、ACL/CUDA Graph 路径，不把‘性能高’当结论。", graph)], "files": [item("Qwen recipe 的 hardware_overrides 与 Ascend 教程的 --compilation-config、--additional-config。", self.c.cite("vllm", "recipes/models/Qwen/Qwen3.8-27B.yaml", "hardware_overrides:"), self.c.cite("vllm-ascend", "docs/source/tutorials/models/Qwen3.8-27B.md", '"cudagraph_mode"'))], "params": [item("RTX 5090 单卡 NVFP4 要 --enforce-eager；文档记录 graph capture 在权重和 KV 预算之外分配并 OOM，因此调 gpu-memory-utilization 不是修复。", graph)], "flow": [item("精确 checkpoint → 量化内核/图模式 → 显存画像 → KV 预算 → capture size → 启动与指标验收。", resource)], "why": [item("图重放减少 dispatch 开销，量化降低权重/缓存占用；但适用边界由硬件、变体和启动内存共同决定。", self.c.cite("vllm-ascend", "docs/source/tutorials/models/Qwen3.8-27B.md", "reduce the cost of operator dispatch"))], "pitfalls": [item("误区：把 --enforce-eager 当成通用性能开关。这里它反而是特定单卡组合的启动必要条件。", graph)]},
            {"id": "resources", "title": "07 资源控制：显存、并发与 K8s 边界", "priority": "先能启动，再谈吞吐", "analogy": "镜像选对只是拿到车钥匙；座位数、行李舱和车库尺寸仍决定能载多少乘客。", "purpose": [item("vram_minimum_gb 是配方中的权重驻留预算，不等于整机总内存；max-num-seqs 与 max-num-batched-tokens 分别限制序列数和每步 token 数。", self.c.cite("vllm", "recipes/models/Qwen/Qwen3.8-27B.yaml", "vram_minimum_gb is ceil"), resource)], "files": [item("recipe variants 的 vram_minimum_gb；AIOS/K8s YAML 的 requests/limits 由生成器保留可配置资源名。", yaml_generator)], "params": [item("gpu-memory-utilization 教程默认 0.9；max-num-seqs 超过并发会造成等待，max-num-batched-tokens 增大也会增加 HBM 压力。", self.c.cite("vllm-ascend", "docs/source/tutorials/models/Qwen3.8-27B.md", "The default value is `0.9`"), self.c.cite("vllm-ascend", "docs/source/tutorials/models/Qwen3.8-27B.md", "Generally, if `--max-num-batched-tokens`"))], "flow": [item("权重预算 + 峰值激活 + KV + graph + 通信/主机 offload → 决定并行拓扑和并发 → 再映射为 K8s 资源。", resource)], "why": [item("把资源模型拆开，避免看到机器还有显存就盲目提高并发，也避免用固定 nvidia.com/gpu 猜其他厂商资源名。", yaml_generator)], "pitfalls": [item("AIOS 的 device-plugin 资源名、节点标签、内部 Harbor 规则未在源码中确认；模板必须显式替换，不能伪造。", yaml_generator)]},
            {"id": "operations", "title": "08 命令行与运维入口", "priority": "先验环境再拉镜像", "analogy": "不是先买齐所有工具再回家，而是先看门牌、核对清单，再取一个包裹并验收。", "purpose": [item("宿主机检查驱动/固件，镜像侧检查架构与 digest，容器内检查 vLLM 和插件导入，最后检查 HTTP 服务。", prebuilt, verify)], "files": [item("docker pull、npu-smi info、python import、vllm --version、curl /v1/models 是不同阶段入口。", self.c.cite("vllm-ascend", "docs/source/tutorials/models/DeepSeek-V4.1-Flash.md", "run `npu-smi info`"), verify)], "params": [item("VLLM_ENGINE_READY_TIMEOUT_S 默认 600 秒；大模型教程示例可显式延长，但不能把示例值写成全局默认。", self.c.cite("vllm", "vllm/envs.py", "VLLM_ENGINE_READY_TIMEOUT_S: int = 600"))], "flow": [item("npu-smi/驱动检查 → manifest/digest → 拉取单候选 → import/version → readiness → 单条推理 → 指标与日志。", verify)], "why": [item("把失败定位到宿主机、镜像、插件、模型或服务层，减少盲目换镜像。", prebuilt)], "pitfalls": [item("误区：容器里 root 就一定能 sysctl。教程说明非特权容器的 /proc/sys 可能只读，需要宿主机配置或特权边界。", self.c.cite("vllm-ascend", "docs/source/tutorials/models/Qwen3.8-27B.md", "inside a container, being `root`"))]},
            {"id": "testing", "title": "09 构建、测试与调试手段", "priority": "可重复比截图更重要", "analogy": "像药房复核：处方生成、药名核对、禁忌检查和最终交付分别留记录，不靠讲师记忆。", "purpose": [item("build_data.py 固定 commit、提取事实、验证所有路径/行号；Node 测试验证选择器的拦截和反例。", self.c.cite("course", "tools/build_data.py", "def validate"))], "files": [item("tests/selector.test.js 覆盖 BF16/W4A8 镜像差异、V4/V4.1 隔离、宏展开、digest 保留和 YAML 未知资源名。", local_selector, yaml_generator)], "params": [item("Dockerfile ARG 是构建默认，不是已发布镜像内容证明；vLLM 与 FlagOS CUDA 默认版本也必须分别提取。", self.c.cite("vllm", "docker/Dockerfile", "ARG CUDA_VERSION="), self.c.cite("vllm-plugin-FL", "docker/cuda/Dockerfile", "ARG CUDA_VERSION="))], "flow": [item("Python 构建 → JSON 校验 → Node 单元测试 → Hexo 构建 → 本地页面交互 → 发布后主页/分类/链接/交互验收。", self.c.cite("course", "tools/build_data.py", "report ="))], "why": [item("回归测试把‘不做什么’固定下来：不跨模型、不跨量化、不伪造验证、不悄悄回退 latest。", local_selector)], "pitfalls": [item("未在真实三家硬件上复验、未在线拉取所有镜像、未验证签名/SBOM；课程只能声明文档证据和脚本验证范围。", self.c.cite("course", "tools/build_data.py", "notRuntimeValidated"))]},
        ]

    def build_glossary(self) -> None:
        terms = [
            ("OCI", "Open Container Initiative", "容器镜像与仓库的一组开放规范；tag、digest、manifest 不要混为一谈。"),
            ("Tag", "镜像标签", "可变的仓库版本名称，如 qwen4；不是内容唯一性的充分证明。"),
            ("Digest", "内容摘要", "通常形如 @sha256:...；镜像加速改写时必须原样保留。"),
            ("Manifest", "镜像清单", "描述镜像配置与层；多架构场景还要检查 index 中实际平台。"),
            ("Checkpoint", "模型检查点", "精确权重目录或模型仓库，不能只写 Qwen4 / DeepSeek。"),
            ("Quantization", "量化", "权重/激活/KV 的数值表示；BF16、FP8、W4A8、NVFP4 不可随意互换。"),
            ("CANN", "Compute Architecture for Neural Networks", "昇腾用户态计算架构与工具包边界，和宿主机 HDK/驱动分开。"),
            ("HDK", "Hardware Development Kit", "本课程按 Ascend 文档表记录其版本，不能用 CANN 版本替代。"),
            ("CoreX", "Iluvatar CoreX software stack", "天数智芯软件栈；官方模型页以 SDK/CoreX 版本约束镜像。"),
            ("Entry point", "Python 入口点", "包元数据声明的插件发现入口，不是 HTTP endpoint。"),
            ("OOT platform", "Out-of-tree platform", "上游树外平台插件；同时激活多个会触发冲突。"),
            ("TP", "Tensor Parallelism", "张量并行，把模型层内计算切到多个设备。"),
            ("DP", "Data Parallelism", "数据并行，不同 rank 处理不同请求/批次。"),
            ("EP", "Expert Parallelism", "专家并行，MoE 专家分布到不同设备。"),
            ("KV Cache", "Key-Value Cache", "注意力键值缓存；容量受模型、上下文、量化和并发共同影响。"),
            ("CUDA Graph", "CUDA 图", "捕获并重放可捕获执行路径；特定显存/硬件组合可能要求 eager。"),
            ("ACL Graph", "Ascend CL Graph", "昇腾图执行路径；配置和 capture size 不能照搬 CUDA。"),
            ("MTP", "Multi-Token Prediction", "模型自带多 token 草稿头，用于投机解码的一种路径。"),
            ("DSpark", "DeepSeek speculative drafting", "DeepSeek 配方中的草稿/验证机制，具体配置随 preset 变化。"),
            ("Prefix caching", "前缀缓存", "复用共享前缀计算结果；PD 部署中两端配置要一致。"),
            ("Engram offload", "Engram 主机卸载", "把特定表放到主机内存，需同时预算主机 RAM 与共享内存。"),
            ("Model Runner V2", "模型执行器 V2", "Ascend 某些模型教程显式选择的执行路径；示例值不是全局默认。"),
            ("Evidence gap", "证据缺口", "文档未固定的 CPU、OS、驱动等边界，条件候选必须展示。"),
            ("AIOS resource name", "AIOS 设备资源名", "device-plugin 暴露给 K8s 的资源键，本课程未知且必须由用户填写。"),
        ]
        self.glossary = [{"zh": zh, "en": en, "definition": definition} for zh, en, definition in terms]

    def build_self_check(self) -> None:
        self.self_check = [
            {"claim": "插件通过 importlib.metadata.entry_points 发现，平台冲突有显式检查。", "status": "源码支撑", "citations": [self.c.cite("vllm", "vllm/plugins/__init__.py", "discovered_plugins = entry_points"), self.c.cite("vllm", "vllm/platforms/__init__.py", "Only one platform plugin can be activated")]},
            {"claim": "镜像中的用户态环境与宿主机驱动/固件是不同边界。", "status": "官方文档支撑", "citations": [self.c.cite("vllm-ascend", "docs/source/getting_started/installation/prebuilt_image.inc.md", "The host needs a working Ascend driver")]},
            {"claim": "Ascend 文档宏按固定 mkdocs.yml 展开，不保留 {{ }} 复制。", "status": "源码支撑 + 构建校验", "citations": [self.c.cite("vllm-ascend", "mkdocs.yml", "vllm_ascend_version:")]},
            {"claim": "Qwen3.8 天数智芯 BF16 与 W4A8 在同为 ARM、SDK 5.0.0 时镜像不同。", "status": "官方文档支撑", "citations": [self.c.cite("course", "sources/normalized/iluvatar-qwen38-bf16-arm.txt", "docker pull "), self.c.cite("course", "sources/normalized/iluvatar-qwen38-w4a8-arm.txt", "docker pull ")]},
            {"claim": "Iluvatar DeepSeek 页面不是 V4.1，选择器禁止映射。", "status": "官方文档支撑 + 推断性防护规则", "citations": [self.c.cite("course", "sources/normalized/iluvatar-deepseek-v4-w4a8-x86.txt", "DeepSeek-V4-Flash-w4a8模型部署")]},
            {"claim": "国内加速前缀能证明目标 tag 已同步且 digest 一致。", "status": "未确认，禁止作为结论", "citations": [self.acquisition[1]["citations"][2]]},
            {"claim": "所有候选均已在本地拉取并完成三家硬件端到端运行。", "status": "未确认；本课程不做此声明", "citations": []},
            {"claim": "AIOS device-plugin 资源名、节点标签与内部 Harbor 规则。", "status": "未在源码中确认；YAML 保留替换项", "citations": [self.c.cite("course", "assets/selector.js", "REPLACE_WITH_AIOS_DEVICE_RESOURCE")]},
        ]


def validate(data: dict[str, Any]) -> dict[str, Any]:
    require(data["candidates"], "no candidates generated")
    require(data["parameters"], "no parameters generated")
    for candidate in data["candidates"]:
        require("{{" not in candidate["image"], f"macro remained: {candidate['id']}")
        require(candidate["vendor"] in VENDORS, f"unknown vendor: {candidate['id']}")
        require(candidate["hardware"] in HARDWARE, f"unknown hardware: {candidate['id']}")
        if candidate["vendor"] == "iluvatar" and candidate["modelFamily"] == "deepseek-v4-flash":
            require("V4.1" not in candidate["checkpoint"], "V4 mapped to V4.1")
    bf16 = [c for c in data["candidates"] if c["vendor"] == "iluvatar" and c["modelFamily"] == "qwen3.8-27b" and c["quantization"] == "bf16"]
    w4a8 = [c for c in data["candidates"] if c["vendor"] == "iluvatar" and c["modelFamily"] == "qwen3.8-27b" and c["quantization"] == "w4a8"]
    require(bf16 and w4a8 and {c["image"] for c in bf16} != {c["image"] for c in w4a8}, "Iluvatar precision regression guard failed")
    return {
        "status": "passed",
        "candidateCount": len(data["candidates"]),
        "citationCount": len(data["citations"]),
        "parameterCount": len(data["parameters"]),
        "moduleCount": len(data["modules"]),
        "notRuntimeValidated": ["镜像在线可拉取性", "manifest 平台实际内容", "签名与 SBOM", "三家真实硬件端到端运行", "AIOS 资源名和内部 Harbor 规则"],
        "guards": ["无未展开 Ascend 宏", "所有候选有引用", "Iluvatar V4 不映射 V4.1", "Iluvatar BF16/W4A8 镜像保持不同", "结构化引用均由源文件行号生成"],
    }


def main() -> None:
    for name, (path, expected, _) in REPOS.items():
        require(path.exists(), f"repository missing: {path}")
        actual = git_commit(path)
        require(actual == expected, f"{name} commit mismatch: {actual} != {expected}")
    snapshots = normalize_snapshots()
    catalog = Catalog(snapshots)
    builder = Builder(catalog)
    builder.build_macros()
    builder.build_nvidia()
    builder.build_ascend()
    builder.build_iluvatar()
    builder.build_acquisition()
    builder.build_parameters()
    builder.build_modules()
    builder.build_glossary()
    builder.build_self_check()
    data = {
        "meta": {
            "title": "vLLM 多厂商镜像选择决策器",
            "schemaVersion": 1,
            "generatedAt": datetime.now(timezone.utc).isoformat(),
            "commits": {name: expected for name, (_, expected, _) in REPOS.items()},
            "snapshots": snapshots,
            "scope": "文档证据候选，不是本地拉取、生产认证或全组合支持矩阵",
        },
        "vendors": VENDORS,
        "hardwareLabels": HARDWARE,
        "modelLabels": MODEL_LABELS,
        "candidates": sorted(builder.candidates, key=lambda item: item["id"]),
        "parameters": sorted(builder.parameters, key=lambda item: item["name"].lower()),
        "modules": builder.modules,
        "acquisition": builder.acquisition,
        "notes": builder.notes,
        "glossary": builder.glossary,
        "selfCheck": builder.self_check,
        "citations": sorted(catalog.citations.values(), key=lambda item: item["id"]),
        "inputFields": [
            {"name": "vendor", "label": "芯片厂商", "required": True, "why": "决定运行时和插件生态"},
            {"name": "hardware", "label": "精确硬件型号", "required": True, "why": "同名架构的不同卡可能有不同镜像覆盖"},
            {"name": "modelFamily", "label": "模型精确系列", "required": True, "why": "V4 与 V4.1 等相邻版本不可混用"},
            {"name": "checkpoint", "label": "精确 checkpoint", "required": True, "why": "权重来源和量化配置决定加载路径"},
            {"name": "quantization", "label": "量化格式", "required": True, "why": "相同模型不同权重可能使用不同镜像"},
            {"name": "cpu", "label": "CPU 架构", "required": True, "why": "x86_64 与 ARM 镜像不可混拉"},
            {"name": "os", "label": "操作系统", "required": True, "why": "Ubuntu/openEuler 命名后缀和用户态不同"},
            {"name": "stack", "label": "驱动 / HDK / SDK", "required": True, "why": "容器用户态不能替代宿主机兼容栈"},
        ],
    }
    data["buildReport"] = validate(data)
    if not (COURSE / "data").exists():
        (COURSE / "data").mkdir()
    facts = COURSE / "data/facts.json"
    facts.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    js = "/* Generated by tools/build_data.py. Do not hand-edit structural facts. */\nwindow.COURSE_DATA = " + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n"
    (COURSE / "assets/data.js").write_text(js, encoding="utf-8")
    report = COURSE / "data/build-report.json"
    report.write_text(json.dumps(data["buildReport"], ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(data["buildReport"], ensure_ascii=False, indent=2))
    print(f"Wrote {facts}")
    print(f"Wrote {COURSE / 'assets/data.js'}")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"BUILD FAILED: {exc}", file=sys.stderr)
        raise
