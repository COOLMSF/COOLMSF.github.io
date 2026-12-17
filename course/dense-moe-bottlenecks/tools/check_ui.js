#!/usr/bin/env node
/* 使用 Hexo 现有 jsdom 执行课程；不需要 GPU、网络或额外浏览器依赖。 */
"use strict";
const assert = require("node:assert/strict");
const path = require("node:path");
const {JSDOM, VirtualConsole} = require("jsdom");

const root = process.env.COURSE_ROOT ? path.resolve(process.env.COURSE_ROOT) : path.resolve(__dirname, "..");
const errors = [];
const virtualConsole = new VirtualConsole();
virtualConsole.on("jsdomError", error => errors.push(error.message));
virtualConsole.on("error", message => errors.push(String(message)));
const wait = ms => new Promise(resolve => setTimeout(resolve, ms));

(async () => {
  const dom = await JSDOM.fromFile(path.join(root, "index.html"), {
    resources: "usable",
    runScripts: "dangerously",
    pretendToBeVisual: true,
    virtualConsole,
    beforeParse(window) {
      window.matchMedia = query => ({
        matches: false, media: query, onchange: null,
        addListener() {}, removeListener() {}, addEventListener() {},
        removeEventListener() {}, dispatchEvent() {return true;},
      });
      window.scrollTo = () => {};
    },
  });
  const {window} = dom;
  const {document} = window;
  const $ = selector => {
    const element = document.querySelector(selector);
    assert.ok(element, `缺少元素: ${selector}`);
    return element;
  };
  const $$ = selector => Array.from(document.querySelectorAll(selector));
  const click = selector => {
    const element = $(selector);
    element.dispatchEvent(new window.MouseEvent("click", {bubbles: true, cancelable: true}));
  };
  const input = (selector, value, event = "input") => {
    const element = $(selector);
    element.value = String(value);
    element.dispatchEvent(new window.Event(event, {bubbles: true}));
  };
  const route = async id => {
    window.location.hash = id;
    await wait(45);
    assert.equal($(".page.active").id, id, `路由未激活: ${id}`);
  };

  await new Promise(resolve => {
    if (document.readyState === "complete") resolve();
    else window.addEventListener("load", () => setTimeout(resolve, 40), {once: true});
  });
  assert.deepEqual(errors, [], `页面加载错误: ${errors.join(" | ")}`);
  assert.equal($$("#nav a").length, 18);
  assert.equal($$(".page").length, 18);
  assert.equal($(".page.active").id, "p0");
  assert.ok($$("#archHost [data-target]").length >= 12);
  assert.ok($("#p0").textContent.includes("GPU 没到 100%"));

  // 可点击架构与 Dense/MoE 双路径。
  click('#p0 [data-model="dense"]');
  assert.equal($('#p0 [data-model="dense"]').getAttribute("aria-pressed"), "true");
  assert.ok($("#archHost .moe").classList.contains("dim"));
  click('#archHost [data-target="m2"]');
  await wait(45);
  assert.equal($(".page.active").id, "m2");
  const denseFullSteps = $$(".step-tab").length;
  assert.ok(denseFullSteps >= 10);
  assert.ok($("[data-player='prev']").disabled);
  click("[data-player='next']");
  assert.ok($(".step-kicker").textContent.startsWith("02 /"));
  click("[data-player='prev']");
  assert.ok($(".step-kicker").textContent.startsWith("01 /"));
  click("[data-flow='quick']");
  assert.ok($$(".step-tab").length < denseFullSteps);
  click("#journeyPlayer [data-model='moe']");
  assert.ok($$(".step-tab").length >= 10);
  click("[data-flow='full']");
  const beforePlay = $(".step-kicker").textContent;
  click("[data-player='play']");
  assert.ok($("[data-player='play']").textContent.includes("暂停"));
  await wait(2550);
  assert.notEqual($(".step-kicker").textContent, beforePlay);
  click("[data-player='play']");

  // 固定种子路由实验、异常输入与预设。
  await route("p10");
  assert.equal($("#routeError").textContent, "");
  assert.equal($$("#routeResults .result").length, 4);
  assert.ok($$("#routeResults .bar").length > 0);
  const seedBefore = $("#routeResults .formula").textContent;
  click("#routeReseed");
  assert.notEqual($("#routeResults .formula").textContent, seedBefore);
  click("[data-route-preset='skewed']");
  assert.ok($("#routeResults").textContent.includes("最忙 Rank"));
  input("#rtExperts", 2);
  input("#rtTopK", 8);
  assert.ok($("#routeError").textContent.includes("Top-K 不能大于专家数"));
  input("#rtTopK", 2);
  input("#rtExperts", 16);
  assert.equal($("#routeError").textContent, "");

  // FLOPs/Bytes 估算及边界。
  await route("p11");
  assert.equal($$("#flopsResults tbody tr").length, 3);
  assert.ok($("#flopsResults").textContent.includes("完美均衡模型"));
  input("#fpN", 32);
  input("#fpK", 64);
  assert.ok($("#flopsError").textContent.includes("Top-K 不能大于专家总数"));
  input("#fpK", 2);
  input("#fpN", 64);
  assert.equal($("#flopsError").textContent, "");

  // 显存/KV 估算与负预算提示。
  await route("p12");
  assert.equal($$("#memoryResults .result").length, 4);
  assert.ok($("#memoryResults").textContent.includes("理论平均请求容量"));
  input("#memParams", 10000);
  assert.ok($("#memoryError").textContent.includes("已超过请求预算"));
  input("#memParams", 30);
  assert.equal($("#memoryError").textContent, "");

  // 诊断树、结构体、参数手册、术语表与可信度筛选。
  await route("p13");
  assert.equal($$("[data-diag]").length, 6);
  click("[data-diag='ranks']");
  assert.ok($("#diagnosisResult h3").textContent.includes("部分 Rank 很热"));
  await route("p14");
  assert.equal($$("[data-structure]").length, 5);
  click("[data-structure='1']");
  assert.ok($("#structureDetail").textContent.includes("FusedMoEParallelConfig"));
  assert.equal($$("#structureDetail tbody tr").length, 10);
  await route("p15");
  assert.equal($$("#paramRows tr").length, 28);
  input("#paramSearch", "gpu_memory_utilization");
  assert.ok($$("#paramRows tr").length >= 1 && $$("#paramRows tr").length < 28);
  assert.equal($$("#paramRows .field-name").filter(x => x.textContent === "gpu_memory_utilization").length, 1);
  input("#paramSearch", "");
  input("#paramSelection", "影响大", "change");
  assert.ok($$("#paramRows tr").length > 0 && $$("#paramRows tr").length < 28);
  input("#paramSelection", "all", "change");
  input("#paramSort", "name", "change");
  assert.equal($$("#paramRows tr").length, 28);
  await route("p16");
  assert.equal($$("#termGrid .term").length, 45);
  input("#termSearch", "EPLB");
  assert.ok($$("#termGrid .term").length >= 1 && $$("#termGrid .term").length < 45);
  await route("p17");
  assert.equal($$("#checkList .check-item").length, 40);
  input("#checkFilter", "未确认", "change");
  assert.ok($$("#checkList .check-item").length > 0 && $$("#checkList .check-item").length < 40);

  // 深浅色切换可逆。
  const themeBefore = document.documentElement.dataset.theme;
  click("#themeBtn");
  assert.notEqual(document.documentElement.dataset.theme, themeBefore);
  click("#themeBtn");
  assert.equal(document.documentElement.dataset.theme, themeBefore);
  assert.deepEqual(errors, [], `交互执行错误: ${errors.join(" | ")}`);

  console.log(JSON.stringify({
    status: "PASS",
    pages: 18,
    routes: 18,
    architecture: "clickable",
    player: "Dense/MoE, full/quick, prev/next/autoplay",
    labs: ["routing", "flops", "memory", "diagnosis"],
    parameters: 28,
    structures: 5,
    glossary: 45,
    checks: 40,
    theme: "light/dark reversible",
    runtimeErrors: 0,
  }));
  dom.window.close();
})().catch(error => {
  console.error(error.stack || error);
  process.exitCode = 1;
});
