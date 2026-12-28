#!/usr/bin/env python3
"""
AI 环游 (AI Voyage) · 通用离线 3D 互动数字群岛构建脚本 (build_atlas.py)
完全配置驱动：动态读取 config/voyage_config.json（岛屿名称与配色）、data/ledger.json、
profile/interest_graph.json 与 data/missions/latest_mission_plan.json，
结合本地离线 Three.js (atlas/vendor/three.min.js)，生成零 CDN 依赖的 atlas/index.html。
"""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent.parent
CONFIG_PATH = ROOT_DIR / "config" / "voyage_config.json"
LEDGER_PATH = ROOT_DIR / "data" / "ledger.json"
INTEREST_GRAPH_PATH = ROOT_DIR / "profile" / "interest_graph.json"
MISSION_PLAN_PATH = ROOT_DIR / "data" / "missions" / "latest_mission_plan.json"
EXPEDITIONS_DIR = ROOT_DIR / "expeditions"
OUTPUT_HTML = ROOT_DIR / "atlas" / "index.html"


def load_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def collect_expeditions() -> list[dict[str, Any]]:
    expeditions: list[dict[str, Any]] = []
    if not EXPEDITIONS_DIR.exists():
        return expeditions
    for meta_file in sorted(EXPEDITIONS_DIR.glob("*/meta.json"), reverse=True):
        meta = load_json(meta_file, {})
        if meta:
            meta["folder_rel"] = str(meta_file.parent.relative_to(ROOT_DIR)).replace("\\", "/")
            expeditions.append(meta)
    return expeditions


HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>AI 环游 · AI Voyage 3D 数字生态群岛</title>
<style>
  :root {
    --hud-bg: rgba(255, 253, 248, 0.88);
    --hud-border: rgba(15, 23, 42, 0.10);
    --hud-text: #162235;
    --hud-muted: #5a6a82;
    --hud-shadow: 0 12px 32px rgba(15, 32, 60, 0.14);
    --panel-bg: rgba(253, 251, 246, 0.96);
    --panel-card: #f4f1e8;
    --accent: #0f766e;
    --accent-2: #2563eb;
    --gold: #d97706;
    --pill-active-bg: #162235;
    --pill-active-fg: #fffdf8;
  }
  body.theme-sunset {
    --hud-bg: rgba(255, 247, 237, 0.88);
    --hud-border: rgba(124, 45, 18, 0.14);
    --hud-text: #2c1810;
    --hud-muted: #7c5646;
    --panel-bg: rgba(255, 248, 240, 0.96);
    --panel-card: #f7eadc;
    --pill-active-bg: #7c2d12;
    --pill-active-fg: #fff7ed;
  }
  body.theme-night {
    --hud-bg: rgba(11, 22, 40, 0.84);
    --hud-border: rgba(148, 163, 184, 0.22);
    --hud-text: #e8f0fe;
    --hud-muted: #93a7c4;
    --hud-shadow: 0 14px 36px rgba(0, 0, 0, 0.45);
    --panel-bg: rgba(12, 23, 42, 0.95);
    --panel-card: rgba(25, 42, 70, 0.72);
    --accent: #38bdf8;
    --accent-2: #60a5fa;
    --gold: #fbbf24;
    --pill-active-bg: #38bdf8;
    --pill-active-fg: #071324;
  }

  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body {
    width: 100%; height: 100%; overflow: hidden;
    font-family: "Segoe UI", "PingFang SC", "Microsoft YaHei", system-ui, sans-serif;
    color: var(--hud-text);
    background: #7cc8ed;
    user-select: none;
  }

  #scene-canvas { position: fixed; inset: 0; width: 100%; height: 100%; display: block; cursor: grab; }
  #scene-canvas.dragging { cursor: grabbing; }
  #scene-canvas.pointer { cursor: pointer; }

  #labels-layer { position: fixed; inset: 0; pointer-events: none; overflow: hidden; z-index: 10; }
  .district-label {
    position: absolute; transform: translate(-50%, -50%); pointer-events: auto; cursor: pointer;
    display: inline-flex; align-items: center; gap: 6px; padding: 5px 11px; border-radius: 999px;
    background: var(--hud-bg); border: 1px solid var(--hud-border);
    box-shadow: 0 6px 18px rgba(15, 23, 42, 0.14); backdrop-filter: blur(10px);
    font-size: 12px; font-weight: 700; color: var(--hud-text); white-space: nowrap;
    transition: transform 0.16s ease, opacity 0.2s ease;
  }
  .district-label:hover { transform: translate(-50%, -56%) scale(1.05); }
  .district-dot { width: 8px; height: 8px; border-radius: 50%; flex-shrink: 0; }
  .district-count {
    font-size: 10.5px; font-weight: 700; padding: 1px 6px; border-radius: 999px;
    background: rgba(15, 23, 42, 0.08); color: var(--hud-muted);
  }
  body.theme-night .district-count { background: rgba(255, 255, 255, 0.12); color: #cbd5e1; }

  .pin-label {
    position: absolute; transform: translate(-50%, -115%); pointer-events: auto; cursor: pointer;
    display: inline-flex; align-items: center; gap: 5px; padding: 4px 9px; border-radius: 8px;
    background: var(--hud-bg); border: 1.5px solid var(--hud-border);
    box-shadow: 0 8px 20px rgba(15, 23, 42, 0.18);
    font-size: 11.5px; font-weight: 600; color: var(--hud-text); white-space: nowrap;
    transition: transform 0.15s ease, opacity 0.2s ease;
  }
  .pin-label:hover, .pin-label.hovered { transform: translate(-50%, -128%) scale(1.06); border-color: var(--gold); z-index: 25; }
  .pin-star { color: var(--gold); font-weight: 800; font-size: 11px; }
  .pin-label.deep { border-color: var(--gold); background: linear-gradient(135deg, #fffbeb, #fef3c7); color: #78350f; }
  body.theme-night .pin-label.deep { background: linear-gradient(135deg, rgba(120,53,15,0.92), rgba(146,64,14,0.92)); color: #fef3c7; }

  .top-hud {
    position: fixed; top: 18px; left: 18px; right: 18px; z-index: 20;
    display: flex; align-items: center; justify-content: space-between;
    gap: 12px; flex-wrap: wrap; pointer-events: none;
  }
  .hud-cluster {
    pointer-events: auto; display: flex; align-items: center; gap: 6px; flex-wrap: wrap;
    background: var(--hud-bg); border: 1px solid var(--hud-border);
    box-shadow: var(--hud-shadow); backdrop-filter: blur(14px);
    padding: 6px 8px; border-radius: 16px;
  }
  .brand-chip { display: flex; align-items: center; gap: 9px; padding: 4px 10px 4px 6px; cursor: pointer; border-radius: 10px; }
  .brand-chip:hover { background: rgba(148, 163, 184, 0.12); }
  .brand-mark {
    width: 30px; height: 30px; border-radius: 9px;
    background: linear-gradient(135deg, #0284c7, #0f766e); color: #fff;
    display: grid; place-items: center; font-size: 15px; font-weight: 800;
  }
  .brand-title { font-size: 14px; font-weight: 800; line-height: 1.15; }
  .brand-sub { font-size: 10.5px; color: var(--hud-muted); font-weight: 600; }
  .divider { width: 1px; height: 22px; background: var(--hud-border); margin: 0 2px; }

  .nav-btn {
    border: none; background: transparent; color: var(--hud-muted);
    padding: 6px 11px; border-radius: 10px; font-size: 12px; font-weight: 600;
    cursor: pointer; display: inline-flex; align-items: center; gap: 5px; transition: all 0.15s ease;
  }
  .nav-btn:hover { background: rgba(148, 163, 184, 0.15); color: var(--hud-text); }
  .nav-btn.active { background: var(--pill-active-bg); color: var(--pill-active-fg); }
  .nav-btn.dispatch-cta { background: linear-gradient(135deg, #0284c7, #0f766e); color: #fff; font-weight: 700; }
  .nav-btn.dispatch-cta:hover { filter: brightness(1.08); color: #fff; }

  .bottom-dock {
    position: fixed; left: 18px; bottom: 18px; z-index: 20;
    display: flex; align-items: center; gap: 10px; flex-wrap: wrap; pointer-events: none;
  }
  .dock-pill {
    pointer-events: auto; display: inline-flex; align-items: center; gap: 10px;
    background: var(--hud-bg); border: 1px solid var(--hud-border);
    box-shadow: var(--hud-shadow); backdrop-filter: blur(14px);
    padding: 8px 14px; border-radius: 14px; font-size: 12px; font-weight: 600; color: var(--hud-text);
  }
  .dock-btn {
    pointer-events: auto; cursor: pointer; display: inline-flex; align-items: center; gap: 7px;
    background: var(--pill-active-bg); color: var(--pill-active-fg);
    border: none; padding: 9px 15px; border-radius: 14px; font-size: 12.5px; font-weight: 700;
    box-shadow: var(--hud-shadow); transition: transform 0.15s ease;
  }
  .dock-btn:hover { transform: translateY(-2px); }
  .hint-chip { font-size: 11.5px; color: var(--hud-muted); font-weight: 500; }
  body.theme-night .hint-chip { color: #b8cae3; }

  .drawer {
    position: fixed; top: 76px; right: 18px; bottom: 18px; width: 420px; max-width: calc(100vw - 36px);
    z-index: 30; background: var(--panel-bg); border: 1px solid var(--hud-border);
    border-radius: 20px; box-shadow: 0 24px 60px rgba(10, 22, 45, 0.28); backdrop-filter: blur(18px);
    display: flex; flex-direction: column; overflow: hidden;
    transform: translateX(calc(100% + 28px)); transition: transform 0.28s cubic-bezier(0.22, 1, 0.36, 1);
    user-select: text;
  }
  .drawer.open { transform: translateX(0); }
  .drawer-head { padding: 18px 20px 14px; border-bottom: 1px solid var(--hud-border); display: flex; justify-content: space-between; align-items: flex-start; gap: 10px; }
  .drawer-close { cursor: pointer; border: 1px solid var(--hud-border); background: transparent; color: var(--hud-muted); width: 30px; height: 30px; border-radius: 9px; font-size: 15px; flex-shrink: 0; }
  .drawer-badges { display: flex; gap: 6px; flex-wrap: wrap; margin-bottom: 7px; }
  .tag { font-size: 11px; font-weight: 700; padding: 2px 9px; border-radius: 999px; background: rgba(37, 99, 235, 0.12); color: var(--accent-2); }
  .tag-gold { background: rgba(217, 119, 6, 0.14); color: var(--gold); }
  .tag-green { background: rgba(16, 185, 129, 0.15); color: #059669; }
  body.theme-night .tag-green { color: #34d399; }
  .drawer-title { font-size: 18px; font-weight: 800; line-height: 1.3; }
  .drawer-sub { font-size: 12.5px; color: var(--hud-muted); margin-top: 4px; line-height: 1.5; }
  .drawer-tabs { display: flex; gap: 4px; padding: 8px 16px; border-bottom: 1px solid var(--hud-border); }
  .tab-btn { flex: 1; border: none; background: transparent; color: var(--hud-muted); padding: 7px 8px; border-radius: 9px; font-size: 12px; font-weight: 700; cursor: pointer; }
  .tab-btn.active { background: var(--panel-card); color: var(--hud-text); }

  .drawer-body {
    flex: 1; overflow-y: auto; padding: 16px 20px; display: flex; flex-direction: column; gap: 14px;
    font-size: 13px; line-height: 1.65; scrollbar-width: thin; scrollbar-color: rgba(100, 116, 139, 0.35) transparent;
  }
  .drawer-body::-webkit-scrollbar { width: 6px; }
  .drawer-body::-webkit-scrollbar-thumb { background: rgba(100, 116, 139, 0.32); border-radius: 999px; }
  .quote-block { background: var(--panel-card); border-left: 3px solid var(--gold); padding: 11px 13px; border-radius: 10px; font-size: 13px; font-weight: 500; }
  .info-card { background: var(--panel-card); border-radius: 12px; padding: 12px 14px; }
  .info-card h4 { font-size: 11.5px; text-transform: uppercase; letter-spacing: 0.6px; color: var(--accent); margin-bottom: 6px; }
  .meta-pills { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 8px; }
  .meta-pill { font-size: 11px; padding: 2px 8px; border-radius: 6px; background: rgba(148, 163, 184, 0.16); color: var(--hud-muted); font-weight: 600; }
  .risk-box { background: rgba(217, 119, 6, 0.10); border: 1px solid rgba(217, 119, 6, 0.25); border-radius: 10px; padding: 10px 12px; font-size: 12.5px; }
  .drawer-foot { padding: 12px 18px; border-top: 1px solid var(--hud-border); display: flex; gap: 8px; }
  .action-btn {
    flex: 1; cursor: pointer; border-radius: 11px; padding: 9px 12px; font-size: 12.5px; font-weight: 700;
    text-align: center; text-decoration: none; border: 1px solid var(--hud-border);
    background: var(--panel-card); color: var(--hud-text); transition: transform 0.12s ease;
  }
  .action-btn:hover { transform: translateY(-1px); }
  .action-primary { background: linear-gradient(135deg, #0284c7, #2563eb); color: #fff; border-color: transparent; }

  .dir-search { width: 100%; padding: 8px 12px; border-radius: 10px; border: 1px solid var(--hud-border); background: var(--panel-bg); color: var(--hud-text); font-size: 12.5px; outline: none; }
  .dir-item { background: var(--panel-card); border-radius: 12px; padding: 11px 13px; cursor: pointer; border: 1px solid transparent; }
  .dir-item:hover { border-color: var(--accent); }
  .dir-item-top { display: flex; justify-content: space-between; align-items: center; gap: 8px; }
  .dir-item-name { font-weight: 700; font-size: 13.5px; }
  .dir-item-sub { font-size: 12px; color: var(--hud-muted); margin-top: 3px; }

  .chip-grid { display: flex; flex-wrap: wrap; gap: 7px; margin-top: 6px; }
  .sel-chip { cursor: pointer; border: 1px solid var(--hud-border); background: var(--panel-bg); color: var(--hud-text); padding: 6px 11px; border-radius: 10px; font-size: 12px; font-weight: 600; }
  .sel-chip:hover { border-color: var(--accent); }
  .sel-chip.selected { background: var(--pill-active-bg); color: var(--pill-active-fg); border-color: transparent; }

  .idea-card { cursor: pointer; background: var(--panel-bg); border: 1.5px solid var(--hud-border); border-radius: 11px; padding: 9px 11px; }
  .idea-card:hover { border-color: var(--accent); }
  .idea-card.selected { border-color: var(--gold); background: rgba(217, 119, 6, 0.09); }
  .idea-title { font-size: 12.5px; font-weight: 700; line-height: 1.4; }
  .idea-why { font-size: 11.5px; color: var(--hud-muted); margin-top: 3px; }

  .budget-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 7px; margin-top: 6px; }
  .budget-opt { cursor: pointer; border: 1.5px solid var(--hud-border); background: var(--panel-bg); border-radius: 11px; padding: 8px; text-align: center; }
  .budget-opt:hover { border-color: var(--accent); }
  .budget-opt.selected { border-color: var(--accent-2); background: rgba(37, 99, 235, 0.10); }
  .budget-name { font-size: 12px; font-weight: 800; }
  .budget-tok { font-size: 11px; color: var(--gold); font-weight: 700; margin-top: 2px; }

  .bar-row { margin-top: 8px; }
  .bar-head { display: flex; justify-content: space-between; font-size: 12px; font-weight: 600; margin-bottom: 4px; }
  .bar-track { height: 7px; border-radius: 999px; background: rgba(148, 163, 184, 0.22); overflow: hidden; }
  .bar-fill { height: 100%; border-radius: 999px; background: linear-gradient(90deg, #0284c7, #10b981); }
  .bar-fill.blind { background: linear-gradient(90deg, #f59e0b, #ea580c); }

  .toast {
    position: fixed; left: 50%; bottom: 26px; transform: translateX(-50%);
    background: #162235; color: #fffdf8; padding: 10px 18px; border-radius: 12px;
    font-size: 12.5px; font-weight: 700; box-shadow: 0 12px 30px rgba(0,0,0,0.3);
    z-index: 60; opacity: 0; pointer-events: none; transition: opacity 0.2s ease;
  }
  .toast.show { opacity: 1; }
</style>
</head>
<body>

<canvas id="scene-canvas"></canvas>
<div id="labels-layer"></div>

<header class="top-hud">
  <div class="hud-cluster" id="nav-cluster">
    <div class="brand-chip" id="btn-hub" title="返回中央母港 · 查看环游护照">
      <div class="brand-mark">🧭</div>
      <div>
        <div class="brand-title">AI 环游</div>
        <div class="brand-sub">AI Voyage · 3D 生态群岛</div>
      </div>
    </div>
    <div class="divider"></div>
    <button class="nav-btn active" data-focus="world">全景</button>
    <button class="nav-btn" data-focus="hub" id="nav-hub-btn">领航母港</button>
  </div>

  <div class="hud-cluster">
    <button class="nav-btn active" data-theme="day" title="晴空微缩园区">☀️ 晴空</button>
    <button class="nav-btn" data-theme="sunset" title="黄金日落港湾">🌅 日落</button>
    <button class="nav-btn" data-theme="night" title="星夜航道">🌙 星夜</button>
    <div class="divider"></div>
    <button class="nav-btn" id="btn-tour" title="开启/暂停自动环岛巡航">⛵ 环游</button>
    <button class="nav-btn" id="btn-labels" title="显示/隐藏岛屿标签">🏷️ 标签</button>
    <div class="divider"></div>
    <button class="nav-btn dispatch-cta" id="btn-mission" title="配置探索版块、脑洞专题、Token 上限与画像雷达">🎯 派遣出征</button>
  </div>
</header>

<div class="bottom-dock">
  <button class="dock-btn" id="btn-directory">🗺️ 环游名录 (<span id="dock-count">0</span>)</button>
  <div class="dock-pill">
    <span id="dock-stats">航次 0 · 待翻牌 0 · 已深潜 0</span>
    <span class="divider" style="height:14px;"></span>
    <span class="hint-chip">左键旋转 · 滚轮缩放 · 右键平移 · 点击 3D 建筑登岛</span>
  </div>
</div>

<aside class="drawer" id="drawer">
  <div class="drawer-head">
    <div id="drawer-header-content"></div>
    <button class="drawer-close" id="drawer-close" title="关闭">✕</button>
  </div>
  <div class="drawer-tabs" id="drawer-tabs"></div>
  <div class="drawer-body" id="drawer-body"></div>
  <div class="drawer-foot" id="drawer-foot"></div>
</aside>

<div class="toast" id="toast">已复制</div>

<script src="vendor/three.min.js"></script>
<script>
const ATLAS_DATA = __ATLAS_DATA__;

function esc(str) {
  return String(str === null || str === undefined ? "" : str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function showToast(msg) {
  const el = document.getElementById("toast");
  el.textContent = msg;
  el.classList.add("show");
  clearTimeout(window.__t);
  window.__t = setTimeout(() => el.classList.remove("show"), 2300);
}

function copyText(text, label) {
  if (navigator.clipboard && navigator.clipboard.writeText) {
    navigator.clipboard.writeText(text).then(() => showToast(label || "已复制"));
  } else {
    const ta = document.createElement("textarea");
    ta.value = text;
    document.body.appendChild(ta);
    ta.select();
    document.execCommand("copy");
    ta.remove();
    showToast(label || "已复制");
  }
}

const configuredDomains = (ATLAS_DATA.domains && ATLAS_DATA.domains.length >= 4)
  ? ATLAS_DATA.domains.slice(0, 4)
  : [
      { id: "frontier", name: "前沿技术群岛", color: "#0ea5e9" },
      { id: "workshop", name: "效率工坊小镇", color: "#8b5cf6" },
      { id: "harbor", name: "数据与知识港", color: "#10b981" },
      { id: "citadel", name: "系统与架构云城", color: "#2563eb" }
    ];
const hubMeta = ATLAS_DATA.hub || { id: "hub", name: "领航灯塔母港", color: "#f59e0b" };
document.getElementById("nav-hub-btn").textContent = hubMeta.name;

// Populate domain quick-jump buttons dynamically from config
const navCluster = document.getElementById("nav-cluster");
configuredDomains.forEach(d => {
  const b = document.createElement("button");
  b.className = "nav-btn";
  b.dataset.focus = d.id;
  b.textContent = d.name;
  navCluster.appendChild(b);
});

const allItems = Object.values((ATLAS_DATA.ledger && ATLAS_DATA.ledger.items) || {})
  .sort((a, b) => (b.score || 0) - (a.score || 0));
const allVoyages = (ATLAS_DATA.ledger && ATLAS_DATA.ledger.voyages) || [];
const deepCount = allItems.filter(i => i.status === "deep_dived").length;
const candCount = allItems.filter(i => i.status === "candidate").length;

document.getElementById("dock-count").textContent = allItems.length;
document.getElementById("dock-stats").textContent = `航次 ${allVoyages.length} · 待翻牌 ${candCount} · 已深潜 ${deepCount}`;

// ========================
// Three.js Scene & Lighting
// ========================
const canvas = document.getElementById("scene-canvas");
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: "high-performance" });
renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
renderer.setSize(window.innerWidth, window.innerHeight);
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.outputEncoding = THREE.sRGBEncoding;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.0;

const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(39, window.innerWidth / window.innerHeight, 0.5, 460);

const hemiLight = new THREE.HemisphereLight(0xdff4ff, 0x2b5c78, 0.68);
scene.add(hemiLight);

const sunLight = new THREE.DirectionalLight(0xfff5e0, 1.48);
sunLight.position.set(38, 56, 30);
sunLight.castShadow = true;
sunLight.shadow.mapSize.set(2048, 2048);
sunLight.shadow.camera.near = 10;
sunLight.shadow.camera.far = 165;
const dSpan = 50;
sunLight.shadow.camera.left = -dSpan;
sunLight.shadow.camera.right = dSpan;
sunLight.shadow.camera.top = dSpan;
sunLight.shadow.camera.bottom = -dSpan;
sunLight.shadow.bias = -0.0005;
scene.add(sunLight);

const fillLight = new THREE.DirectionalLight(0x56b4e9, 0.25);
fillLight.position.set(-34, 20, -28);
scene.add(fillLight);

const emissiveWindows = [];
const lampPointLights = [];
const nightBeamMeshes = [];
const animatedProps = [];
const interactiveMeshes = [];

function mat(color, roughness = 0.72, metalness = 0.05, extra = {}) {
  return new THREE.MeshStandardMaterial({ color, roughness, metalness, flatShading: true, ...extra });
}
function addShadow(mesh, cast = true, receive = true) {
  mesh.castShadow = cast;
  mesh.receiveShadow = receive;
  return mesh;
}
function createTree(x, y, z, scale = 1, style = "pine", tint = 0x3d9970) {
  const g = new THREE.Group();
  const trunk = addShadow(new THREE.Mesh(new THREE.CylinderGeometry(0.14 * scale, 0.2 * scale, 0.9 * scale, 6), mat(0x8d5b3e, 0.9)));
  trunk.position.y = 0.45 * scale;
  g.add(trunk);
  if (style === "pine") {
    const c1 = addShadow(new THREE.Mesh(new THREE.ConeGeometry(0.95 * scale, 1.8 * scale, 7), mat(tint, 0.85)));
    c1.position.y = 1.4 * scale;
    const c2 = addShadow(new THREE.Mesh(new THREE.ConeGeometry(0.72 * scale, 1.5 * scale, 7), mat(tint + 0x0b160b, 0.85)));
    c2.position.y = 2.25 * scale;
    g.add(c1, c2);
  } else {
    const crown = addShadow(new THREE.Mesh(new THREE.DodecahedronGeometry(0.88 * scale, 0), mat(tint, 0.85)));
    crown.position.y = 1.45 * scale;
    crown.scale.set(1, 1.12, 1);
    g.add(crown);
  }
  g.position.set(x, y, z);
  return g;
}
function createStreetLamp(x, y, z, color = 0xffdd88) {
  const g = new THREE.Group();
  const pole = addShadow(new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.08, 1.55, 6), mat(0x334155, 0.5, 0.5)));
  pole.position.y = 0.78;
  const bulbMat = new THREE.MeshStandardMaterial({ color, emissive: color, emissiveIntensity: 0.35, roughness: 0.2 });
  emissiveWindows.push(bulbMat);
  const bulb = new THREE.Mesh(new THREE.OctahedronGeometry(0.2, 0), bulbMat);
  bulb.position.y = 1.62;
  g.add(pole, bulb);
  g.position.set(x, y, z);
  return g;
}
function createIslandBase(radius, topColor, cliffColor, sandColor = 0xe8d5b5) {
  const group = new THREE.Group();
  const sub = new THREE.Mesh(new THREE.CylinderGeometry(radius * 1.12, radius * 1.32, 1.6, 12), mat(0x2a8c9e, 0.9));
  sub.position.y = -0.85;
  group.add(sub);
  const foam = new THREE.Mesh(
    new THREE.RingGeometry(radius * 1.02, radius * 1.24, 24),
    new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.42, side: THREE.DoubleSide })
  );
  foam.rotation.x = -Math.PI / 2;
  foam.position.y = 0.06;
  group.add(foam);
  const beach = addShadow(new THREE.Mesh(new THREE.CylinderGeometry(radius * 1.0, radius * 1.08, 0.72, 11), mat(sandColor, 0.9)));
  beach.position.y = 0.35;
  const cliff = addShadow(new THREE.Mesh(new THREE.CylinderGeometry(radius * 0.9, radius * 0.99, 1.35, 10), mat(cliffColor, 0.88)));
  cliff.position.y = 1.3;
  const top = addShadow(new THREE.Mesh(new THREE.CylinderGeometry(radius * 0.88, radius * 0.91, 0.36, 10), mat(topColor, 0.82)));
  top.position.y = 2.08;
  group.add(beach, cliff, top);
  for (let i = 0; i < 6; i++) {
    const a = (i / 6) * Math.PI * 2 + 0.4;
    const rock = addShadow(new THREE.Mesh(new THREE.DodecahedronGeometry(0.45 + (i % 3) * 0.16, 0), mat(cliffColor, 0.92)));
    rock.position.set(Math.cos(a) * radius * 1.04, 0.25, Math.sin(a) * radius * 1.04);
    rock.scale.set(1.2, 0.65, 1.0);
    group.add(rock);
  }
  return group;
}

// Ocean, Stars & High-Altitude Clouds
const oceanGeo = new THREE.PlaneGeometry(280, 280, 56, 56);
oceanGeo.rotateX(-Math.PI / 2);
const oceanPos = oceanGeo.attributes.position;
const oceanBaseY = new Float32Array(oceanPos.count);
for (let i = 0; i < oceanPos.count; i++) {
  oceanBaseY[i] = (Math.sin(oceanPos.getX(i) * 0.12) + Math.cos(oceanPos.getZ(i) * 0.12)) * 0.18;
}
const oceanMat = new THREE.MeshStandardMaterial({ color: 0x1d93b5, roughness: 0.62, metalness: 0.04, flatShading: true });
const ocean = new THREE.Mesh(oceanGeo, oceanMat);
ocean.receiveShadow = true;
scene.add(ocean);

const starCount = 450;
const starPos = new Float32Array(starCount * 3);
for (let i = 0; i < starCount; i++) {
  const r = 110 + Math.random() * 70, theta = Math.random() * Math.PI * 2, phi = Math.random() * Math.PI * 0.42;
  starPos[i * 3] = r * Math.sin(phi) * Math.cos(theta);
  starPos[i * 3 + 1] = 28 + r * Math.cos(phi) * 0.55;
  starPos[i * 3 + 2] = r * Math.sin(phi) * Math.sin(theta);
}
const starGeo = new THREE.BufferGeometry();
starGeo.setAttribute("position", new THREE.BufferAttribute(starPos, 3));
const starMat = new THREE.PointsMaterial({ color: 0xe0f2fe, size: 0.85, transparent: true, opacity: 0 });
scene.add(new THREE.Points(starGeo, starMat));

const clouds = [];
const cloudMat = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.94, flatShading: true, transparent: true, opacity: 0.82 });
for (let i = 0; i < 8; i++) {
  const cg = new THREE.Group();
  for (let p = 0; p < 3 + (i % 2); p++) {
    const m = new THREE.Mesh(new THREE.DodecahedronGeometry(1.35 + (p % 2) * 0.55, 0), cloudMat);
    m.position.set((p - 1) * 1.4, (p % 2) * 0.3, (p % 2 ? 0.3 : -0.25));
    m.scale.set(1.25, 0.68, 1.0);
    cg.add(m);
  }
  const angle = -Math.PI * 0.85 + (i / 8) * Math.PI * 1.35;
  const dist = 48 + (i % 3) * 12;
  cg.position.set(Math.cos(angle) * dist, 26 + (i % 3) * 3.5, Math.sin(angle) * dist - 14);
  cg.userData = { speed: 0.38 + (i % 3) * 0.14 };
  scene.add(cg);
  clouds.push(cg);
}

// ========================
// Dynamic 5-District Map Layout
// ========================
const QUADRANT_LAYOUTS = [
  { pos: new THREE.Vector3(-20.5, 0, -14.0), camOffset: new THREE.Vector3(15, 16, 19), style: "observatory", slots: [[4.4, 3.2], [-4.4, 3.4], [4.6, -2.6], [-4.8, -1.8], [0.0, 5.6]] },
  { pos: new THREE.Vector3(20.5, 0, -14.0),  camOffset: new THREE.Vector3(-15, 16, 19), style: "maker",       slots: [[-3.6, 3.4], [1.6, 4.8], [-4.8, -0.4], [5.0, 1.4], [-0.4, -4.8]] },
  { pos: new THREE.Vector3(-20.5, 0, 14.5),  camOffset: new THREE.Vector3(16, 16, 19), style: "harbor",      slots: [[3.8, 1.8], [2.2, 4.4], [-2.2, 4.6], [4.6, -1.8], [-3.8, -4.4]] },
  { pos: new THREE.Vector3(20.5, 0, 14.5),   camOffset: new THREE.Vector3(-16, 16, 19), style: "citadel",     slots: [[-1.4, 4.6], [3.6, 3.4], [-4.8, -0.4], [4.6, -0.2], [-3.8, -4.6]] }
];

const DISTRICTS = {
  hub: { id: "hub", name: hubMeta.name, color: hubMeta.color || "#f59e0b", pos: new THREE.Vector3(0, 0, 0), radius: 8.2, camOffset: new THREE.Vector3(16, 15, 19) }
};
configuredDomains.forEach((d, i) => {
  const q = QUADRANT_LAYOUTS[i];
  DISTRICTS[d.id] = { id: d.id, name: d.name, color: d.color || "#0ea5e9", pos: q.pos.clone(), radius: 9.8, camOffset: q.camOffset.clone(), style: q.style, slots: q.slots };
});

// Central Lighthouse Hub
const hubGroup = createIslandBase(DISTRICTS.hub.radius, 0x62b063, 0xa88b6c, 0xebd3a7);
scene.add(hubGroup);
const plaza = addShadow(new THREE.Mesh(new THREE.CylinderGeometry(5.2, 5.4, 0.14, 16), mat(0xede6d6, 0.85)), false, true);
plaza.position.y = 2.28;
const compassRing = new THREE.Mesh(new THREE.RingGeometry(2.6, 3.05, 24), mat(0xd4a353, 0.4, 0.6));
compassRing.rotation.x = -Math.PI / 2; compassRing.position.y = 2.36;
hubGroup.add(plaza, compassRing);

const lhGroup = new THREE.Group();
lhGroup.position.set(0, 2.34, -0.5);
[0xf8fafc, 0xd9483b, 0xf8fafc, 0xd9483b, 0xf8fafc].forEach((col, idx) => {
  const seg = addShadow(new THREE.Mesh(new THREE.CylinderGeometry(1.31 - idx * 0.14, 1.45 - idx * 0.14, 1.25, 12), mat(col, 0.65)));
  seg.position.y = 0.62 + idx * 1.24;
  lhGroup.add(seg);
});
const gallery = addShadow(new THREE.Mesh(new THREE.CylinderGeometry(1.1, 0.95, 0.3, 12), mat(0x273449, 0.5, 0.4)));
gallery.position.y = 6.35;
const lanternMat = new THREE.MeshStandardMaterial({ color: 0xfff3b0, emissive: 0xffb703, emissiveIntensity: 1.2, roughness: 0.15 });
emissiveWindows.push(lanternMat);
const lantern = new THREE.Mesh(new THREE.CylinderGeometry(0.68, 0.68, 1.05, 10), lanternMat);
lantern.position.y = 7.0;
const lhRoof = addShadow(new THREE.Mesh(new THREE.ConeGeometry(0.95, 1.1, 10), mat(0x1e293b, 0.45, 0.35)));
lhRoof.position.y = 8.05;
lhGroup.add(gallery, lantern, lhRoof);

// Soft-feathered lighthouse beam
const beamCanvas = document.createElement("canvas");
beamCanvas.width = 64; beamCanvas.height = 128;
const bctx = beamCanvas.getContext("2d");
const bgrad = bctx.createLinearGradient(0, 0, 0, 128);
bgrad.addColorStop(0.0, "rgba(254, 240, 138, 0.85)");
bgrad.addColorStop(0.45, "rgba(254, 240, 138, 0.28)");
bgrad.addColorStop(1.0, "rgba(254, 240, 138, 0.0)");
bctx.fillStyle = bgrad; bctx.fillRect(0, 0, 64, 128);
const beamRig = new THREE.Group();
beamRig.position.y = 7.0;
const beamMat = new THREE.MeshBasicMaterial({ map: new THREE.CanvasTexture(beamCanvas), transparent: true, opacity: 0.0, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending });
nightBeamMeshes.push(beamMat);
[-1, 1].forEach(dir => {
  const cone = new THREE.Mesh(new THREE.ConeGeometry(2.8, 16, 14, 1, true), beamMat);
  cone.rotation.z = dir * (Math.PI / 2); cone.position.x = dir * 8.0;
  beamRig.add(cone);
});
lhGroup.add(beamRig);
animatedProps.push({ obj: beamRig, type: "spinY", speed: 0.72 });
const lhLight = new THREE.PointLight(0xffd166, 0.0, 26); lhLight.position.set(0, 7.2, 0);
lhGroup.add(lhLight); lampPointLights.push(lhLight);
hubGroup.add(lhGroup);

const hubHit = new THREE.Mesh(new THREE.CylinderGeometry(2.4, 2.4, 9, 10), new THREE.MeshBasicMaterial({ visible: false }));
hubHit.position.set(0, 5.2, -0.5); hubHit.userData = { clickType: "hub" };
hubGroup.add(hubHit); interactiveMeshes.push(hubHit);

const pavilion = new THREE.Group(); pavilion.position.set(3.2, 2.32, 2.3); pavilion.rotation.y = -0.55;
const pavWall = addShadow(new THREE.Mesh(new THREE.BoxGeometry(2.6, 1.5, 2.0), mat(0xf6f3ea, 0.8))); pavWall.position.y = 0.75;
const pavRoof = addShadow(new THREE.Mesh(new THREE.ConeGeometry(2.15, 1.1, 4), mat(0x0f766e, 0.65))); pavRoof.position.y = 2.05; pavRoof.rotation.y = Math.PI / 4;
const pavWinMat = new THREE.MeshStandardMaterial({ color: 0x93c5fd, emissive: 0xffd166, emissiveIntensity: 0.25, roughness: 0.2 }); emissiveWindows.push(pavWinMat);
const pavWin = new THREE.Mesh(new THREE.BoxGeometry(1.6, 0.65, 2.06), pavWinMat); pavWin.position.y = 0.8;
pavilion.add(pavWall, pavRoof, pavWin); hubGroup.add(pavilion);

const pier = addShadow(new THREE.Mesh(new THREE.BoxGeometry(1.5, 0.26, 4.4), mat(0x9a6b44, 0.88))); pier.position.set(0, 0.72, 9.6);
const boat = new THREE.Group();
boat.add(addShadow(new THREE.Mesh(new THREE.BoxGeometry(1.1, 0.42, 2.2), mat(0xe76f51, 0.7))));
const sail = addShadow(new THREE.Mesh(new THREE.ConeGeometry(0.85, 2.0, 3), mat(0xffffff, 0.85))); sail.position.set(0, 1.25, -0.1);
boat.add(sail); boat.position.set(2.3, 0.2, 10.6); boat.rotation.y = 0.4;
hubGroup.add(pier, boat, createTree(-4.8, 2.22, -2.8, 1.15, "pine", 0x2e8b57), createTree(-5.2, 2.22, 1.5, 0.95, "round", 0x4ca66b), createTree(4.6, 2.22, -3.1, 1.05, "pine", 0x3b9464), createStreetLamp(2.1, 2.26, 4.2));
animatedProps.push({ obj: boat, type: "bob", baseY: 0.2, amp: 0.14, speed: 2.1, phase: 0 });

// Build the 4 Handcrafted Theme Islands
function buildOuterIsland(dist) {
  let g;
  if (dist.style === "observatory") {
    g = createIslandBase(dist.radius, 0x5ab8a8, 0x677c94, 0xd4e2ec);
    const p = addShadow(new THREE.Mesh(new THREE.CylinderGeometry(6.8, 7.1, 0.16, 12), mat(0xeaf2f8, 0.78)), false, true); p.position.y = 2.28;
    const base = addShadow(new THREE.Mesh(new THREE.CylinderGeometry(2.5, 2.9, 1.7, 10), mat(0xf1f5f9, 0.65))); base.position.y = 3.15;
    const dome = addShadow(new THREE.Mesh(new THREE.SphereGeometry(2.2, 12, 8, 0, Math.PI * 2, 0, Math.PI * 0.56), mat(0x0ea5e9, 0.25, 0.25))); dome.position.y = 3.95;
    const ring = new THREE.Mesh(new THREE.TorusGeometry(3.2, 0.11, 8, 28), mat(0x38bdf8, 0.2, 0.6, { emissive: 0x0284c7, emissiveIntensity: 0.45 })); ring.position.y = 5.4; ring.rotation.x = 1.1;
    const core = new THREE.Mesh(new THREE.OctahedronGeometry(0.95, 0), new THREE.MeshStandardMaterial({ color: 0x7dd3fc, emissive: 0x0ea5e9, emissiveIntensity: 0.8, roughness: 0.15, flatShading: true })); core.position.y = 7.4;
    animatedProps.push({ obj: ring, type: "spinZ", speed: 0.9 }, { obj: core, type: "bobSpin", baseY: 7.4, amp: 0.35, speed: 2.0 });
    g.add(p, base, dome, ring, core, createTree(-6.5, 2.22, 1.8, 1.15, "pine", 0x2d8a7e), createTree(5.4, 2.22, -4.5, 1.05, "round", 0x48b5a3), createStreetLamp(3.8, 2.28, 4.2, 0x7dd3fc));
  } else if (dist.style === "maker") {
    g = createIslandBase(dist.radius, 0x73b864, 0x9c8271, 0xedd3b2);
    const p = addShadow(new THREE.Mesh(new THREE.CylinderGeometry(6.9, 7.2, 0.16, 12), mat(0xf3ece0, 0.84)), false, true); p.position.y = 2.28;
    const ct = addShadow(new THREE.Mesh(new THREE.BoxGeometry(2.5, 5.4, 2.5), mat(0xfef9ef, 0.78))); ct.position.set(0, 5.0, -1.0);
    const rf = addShadow(new THREE.Mesh(new THREE.ConeGeometry(2.15, 2.2, 4), mat(0x6d28d9, 0.55))); rf.position.set(0, 8.8, -1.0); rf.rotation.y = Math.PI / 4;
    const gear = new THREE.Group(); gear.position.set(0, 6.2, 0.35);
    gear.add(new THREE.Mesh(new THREE.TorusGeometry(1.15, 0.22, 8, 16), mat(0xf59e0b, 0.35, 0.7)));
    for (let t = 0; t < 8; t++) {
      const ang = (t / 8) * Math.PI * 2;
      const tooth = new THREE.Mesh(new THREE.BoxGeometry(0.32, 0.45, 0.28), mat(0xf59e0b, 0.35, 0.7));
      tooth.position.set(Math.cos(ang) * 1.42, Math.sin(ang) * 1.42, 0); tooth.rotation.z = ang; gear.add(tooth);
    }
    animatedProps.push({ obj: gear, type: "spinZ", speed: 0.7 });
    g.add(p, ct, rf, gear);
    [{ x: -4.2, z: -2.4, w: 2.3, h: 1.8, d: 2.0, roof: 0x7c3aed, rot: 0.3 }, { x: 4.4, z: -1.6, w: 2.2, h: 2.2, d: 2.2, roof: 0xe76f51, rot: -0.4 }].forEach(c => {
      const cg = new THREE.Group();
      const wall = addShadow(new THREE.Mesh(new THREE.BoxGeometry(c.w, c.h, c.d), mat(0xfff8eb, 0.82))); wall.position.y = c.h / 2;
      const cr = addShadow(new THREE.Mesh(new THREE.ConeGeometry(Math.max(c.w, c.d) * 0.82, 1.3, 4), mat(c.roof, 0.65))); cr.position.y = c.h + 0.65; cr.rotation.y = Math.PI / 4;
      const wm = new THREE.MeshStandardMaterial({ color: 0xfef3c7, emissive: 0xfbbf24, emissiveIntensity: 0.3, roughness: 0.2 }); emissiveWindows.push(wm);
      const win = new THREE.Mesh(new THREE.BoxGeometry(c.w * 0.6, 0.55, c.d + 0.06), wm); win.position.y = c.h * 0.52;
      cg.add(wall, cr, win); cg.position.set(c.x, 2.32, c.z); cg.rotation.y = c.rot; g.add(cg);
    });
    g.add(createTree(-6.2, 2.22, 2.4, 1.1, "round", 0x56ab61), createTree(6.2, 2.22, -4.2, 1.0, "pine", 0x3b8c52), createStreetLamp(-2.5, 2.28, 3.8, 0xfde68a));
  } else if (dist.style === "harbor") {
    g = createIslandBase(dist.radius, 0x4ca97e, 0x788d81, 0xe2cfa9);
    const pool = new THREE.Mesh(new THREE.CylinderGeometry(3.6, 3.3, 0.24, 14), new THREE.MeshStandardMaterial({ color: 0x14b8a6, emissive: 0x0d9488, emissiveIntensity: 0.25, roughness: 0.12 })); pool.position.set(-1.0, 2.24, 0.8);
    const pav = new THREE.Group(); pav.position.set(0.8, 2.28, -3.2);
    const fb = addShadow(new THREE.Mesh(new THREE.BoxGeometry(3.6, 2.0, 2.4), mat(0xf0fdf4, 0.72))); fb.position.y = 1.0;
    const fr = addShadow(new THREE.Mesh(new THREE.BoxGeometry(4.1, 0.35, 2.9), mat(0x047857, 0.5))); fr.position.y = 2.15;
    const fg = new THREE.MeshStandardMaterial({ color: 0x5eead4, emissive: 0x10b981, emissiveIntensity: 0.35, roughness: 0.15 }); emissiveWindows.push(fg);
    const fw = new THREE.Mesh(new THREE.BoxGeometry(2.8, 1.1, 2.48), fg); fw.position.y = 1.0;
    pav.add(fb, fr, fw);
    const craneMast = addShadow(new THREE.Mesh(new THREE.BoxGeometry(0.45, 4.4, 0.45), mat(0xf59e0b, 0.6))); craneMast.position.set(-4.8, 4.4, 3.6);
    const craneArm = addShadow(new THREE.Mesh(new THREE.BoxGeometry(3.8, 0.35, 0.38), mat(0xf59e0b, 0.6))); craneArm.position.set(-3.4, 6.4, 3.6);
    const barge = addShadow(new THREE.Mesh(new THREE.BoxGeometry(2.4, 0.45, 1.3), mat(0x0f766e, 0.7))); barge.position.set(-8.8, 0.22, 6.2); barge.rotation.y = 0.5;
    animatedProps.push({ obj: barge, type: "bob", baseY: 0.22, amp: 0.12, speed: 1.8, phase: 1.4 });
    g.add(pool, pav, craneMast, craneArm, barge, createTree(5.8, 2.22, -3.8, 1.1, "pine", 0x1e845c), createStreetLamp(3.8, 2.28, 3.8, 0x6ee7b7));
  } else {
    g = createIslandBase(dist.radius, 0x68b4df, 0x6a83a6, 0xd7e3f0);
    const p = addShadow(new THREE.Mesh(new THREE.CylinderGeometry(7.0, 7.3, 0.18, 12), mat(0xf1f5f9, 0.7)), false, true); p.position.y = 2.28;
    g.add(p);
    [{ x: 0.6, z: -1.4, w: 2.3, h: 6.4, d: 2.3, col: 0x2563eb }, { x: -2.4, z: -2.6, w: 1.9, h: 4.5, d: 1.9, col: 0x3b82f6 }, { x: 3.1, z: -3.2, w: 1.8, h: 3.8, d: 1.8, col: 0x60a5fa }].forEach(t => {
      const b = addShadow(new THREE.Mesh(new THREE.BoxGeometry(t.w, t.h, t.d), mat(0xf8fafc, 0.45, 0.15))); b.position.set(t.x, 2.32 + t.h / 2, t.z);
      const cap = addShadow(new THREE.Mesh(new THREE.BoxGeometry(t.w + 0.12, 0.32, t.d + 0.12), mat(t.col, 0.35, 0.3))); cap.position.set(t.x, 2.32 + t.h + 0.16, t.z);
      const wm = new THREE.MeshStandardMaterial({ color: t.col, emissive: 0x38bdf8, emissiveIntensity: 0.3, roughness: 0.2 }); emissiveWindows.push(wm);
      const st = new THREE.Mesh(new THREE.BoxGeometry(t.w + 0.06, t.h * 0.65, t.d * 0.55), wm); st.position.set(t.x, 2.32 + t.h * 0.52, t.z);
      g.add(b, cap, st);
    });
    const halo = new THREE.Group(); halo.position.set(0.6, 7.6, -1.4);
    for (let c = 0; c < 6; c++) {
      const ang = (c / 6) * Math.PI * 2;
      const puff = new THREE.Mesh(new THREE.DodecahedronGeometry(0.75, 0), cloudMat);
      puff.position.set(Math.cos(ang) * 3.1, (c % 2) * 0.35, Math.sin(ang) * 3.1); puff.scale.set(1.3, 0.65, 1.0); halo.add(puff);
    }
    const arch = new THREE.Mesh(new THREE.TorusGeometry(2.1, 0.22, 8, 18, Math.PI), new THREE.MeshStandardMaterial({ color: 0x38bdf8, emissive: 0x0284c7, emissiveIntensity: 0.45, roughness: 0.25 }));
    arch.position.set(-4.0, 2.34, 2.8); arch.rotation.y = Math.PI / 4;
    const mast = addShadow(new THREE.Mesh(new THREE.CylinderGeometry(0.1, 0.15, 3.6, 6), mat(0xffffff, 0.6))); mast.position.set(5.4, 4.1, 2.2);
    const blades = new THREE.Group(); blades.position.set(5.4, 5.8, 2.4);
    for (let k = 0; k < 3; k++) {
      const bl = new THREE.Mesh(new THREE.BoxGeometry(0.16, 1.35, 0.06), mat(0xe2e8f0, 0.5)); bl.position.y = 0.65;
      const pv = new THREE.Group(); pv.rotation.z = (k / 3) * Math.PI * 2; pv.add(bl); blades.add(pv);
    }
    animatedProps.push({ obj: halo, type: "spinY", speed: 0.32 }, { obj: blades, type: "spinZ", speed: 2.4 });
    g.add(halo, arch, mast, blades, createTree(-6.2, 2.22, -2.5, 1.0, "pine", 0x2b8a9c), createStreetLamp(-2.6, 2.28, 4.4, 0x93c5fd));
  }
  g.position.copy(dist.pos);
  scene.add(g);
}

configuredDomains.forEach((d, idx) => {
  const dist = DISTRICTS[d.id];
  buildOuterIsland(dist);
  // Arched bridge + animated light shuttle
  const from = DISTRICTS.hub.pos.clone(), to = dist.pos.clone();
  const dir = to.clone().sub(from).normalize();
  const start = from.clone().addScaledVector(dir, DISTRICTS.hub.radius * 0.85).setY(2.2);
  const end = to.clone().addScaledVector(dir, -dist.radius * 0.85).setY(2.2);
  const mid = start.clone().lerp(end, 0.5); mid.y = 4.6;
  const curve = new THREE.QuadraticBezierCurve3(start, mid, end);
  const deck = addShadow(new THREE.Mesh(new THREE.TubeGeometry(curve, 18, 0.52, 6, false), mat(0xe6dfd1, 0.8))); deck.scale.y = 0.42; deck.position.y = 1.45;
  const rail = new THREE.Mesh(new THREE.TubeGeometry(curve, 18, 0.1, 6, false), new THREE.MeshStandardMaterial({ color: dist.color, emissive: dist.color, emissiveIntensity: 0.45, roughness: 0.3 })); rail.position.y = 0.25;
  const shuttle = new THREE.Mesh(new THREE.SphereGeometry(0.32, 10, 10), new THREE.MeshStandardMaterial({ color: 0xffffff, emissive: dist.color, emissiveIntensity: 1.4, roughness: 0.1 }));
  scene.add(deck, rail, shuttle);
  animatedProps.push({ obj: shuttle, type: "bridgeShuttle", curve, speed: 0.22 + idx * 0.03, phase: idx * 0.25 });
});

// Dynamic 3D Treasure Landmarks
const treasureEntries = [];
const islandBuckets = {};
configuredDomains.forEach(d => { islandBuckets[d.id] = []; });
allItems.forEach(item => {
  const targetBucket = islandBuckets[item.domain_id] ? item.domain_id : configuredDomains[0].id;
  islandBuckets[targetBucket].push(item);
});

Object.entries(islandBuckets).forEach(([domainId, list]) => {
  const dist = DISTRICTS[domainId];
  const slots = dist.slots || [[3.8, 2.2]];
  list.forEach((item, idx) => {
    const [ox, oz] = idx < slots.length ? slots[idx] : [Math.cos((idx / Math.max(list.length, 6)) * Math.PI * 2) * 6.2, Math.sin((idx / Math.max(list.length, 6)) * Math.PI * 2) * 6.2];
    const isDeep = item.status === "deep_dived";
    const worldPos = new THREE.Vector3(dist.pos.x + ox, 2.34, dist.pos.z + oz);
    const group = new THREE.Group(); group.position.copy(worldPos);
    const accentHex = isDeep ? 0xf59e0b : new THREE.Color(dist.color).getHex();

    const base = addShadow(new THREE.Mesh(new THREE.CylinderGeometry(1.15, 1.32, 0.42, 8), mat(isDeep ? 0xf59e0b : 0xf8fafc, 0.5, isDeep ? 0.4 : 0.1))); base.position.y = 0.21;
    const body = addShadow(new THREE.Mesh(isDeep ? new THREE.CylinderGeometry(0.68, 0.88, 2.5, 8) : new THREE.BoxGeometry(1.32, 1.35, 1.32), mat(isDeep ? 0xfffbeb : 0xffffff, 0.55))); body.position.y = isDeep ? 1.65 : 1.05;
    const roof = addShadow(new THREE.Mesh(new THREE.ConeGeometry(isDeep ? 1.1 : 1.15, 1.05, isDeep ? 8 : 4), mat(accentHex, 0.42, 0.2))); roof.position.y = isDeep ? 3.4 : 2.25; if (!isDeep) roof.rotation.y = Math.PI / 4;
    const gem = new THREE.Mesh(new THREE.OctahedronGeometry(isDeep ? 0.52 : 0.44, 0), new THREE.MeshStandardMaterial({ color: isDeep ? 0xfde047 : accentHex, emissive: isDeep ? 0xf59e0b : accentHex, emissiveIntensity: isDeep ? 0.95 : 0.55, roughness: 0.15, flatShading: true }));
    gem.position.y = isDeep ? 4.65 : 3.55;
    animatedProps.push({ obj: gem, type: "bobSpin", baseY: gem.position.y, amp: 0.26, speed: 2.3, phase: idx * 1.1 });

    const ring = new THREE.Mesh(new THREE.RingGeometry(1.35, 1.62, 20), new THREE.MeshBasicMaterial({ color: isDeep ? 0xf59e0b : accentHex, transparent: true, opacity: 0.45, side: THREE.DoubleSide }));
    ring.rotation.x = -Math.PI / 2; ring.position.y = 0.06;
    animatedProps.push({ obj: ring, type: "pulse", phase: idx * 0.9 });
    group.add(base, body, roof, gem, ring);

    if (isDeep) {
      const pillar = new THREE.Mesh(new THREE.CylinderGeometry(0.42, 0.78, 9, 12, 1, true), new THREE.MeshBasicMaterial({ color: 0xfde047, transparent: true, opacity: 0.16, depthWrite: false, side: THREE.DoubleSide }));
      pillar.position.y = 5.0; group.add(pillar);
    }
    const hit = new THREE.Mesh(new THREE.CylinderGeometry(1.5, 1.5, 5.2, 8), new THREE.MeshBasicMaterial({ visible: false }));
    hit.position.y = 2.6; hit.userData = { clickType: "treasure", item };
    group.add(hit); interactiveMeshes.push(hit); scene.add(group);
    treasureEntries.push({ item, group, hit, worldPos, baseY: worldPos.y });
  });
});

// Navigator Zero Airship
const airship = new THREE.Group();
const shipHull = addShadow(new THREE.Mesh(new THREE.SphereGeometry(1.25, 14, 10), mat(0xfefcf6, 0.45, 0.1))); shipHull.scale.set(1.0, 0.85, 2.05);
const shipStripe = new THREE.Mesh(new THREE.TorusGeometry(1.12, 0.14, 8, 16), mat(0x0284c7, 0.4, 0.2)); shipStripe.scale.set(1.0, 0.88, 1.0);
const gondola = addShadow(new THREE.Mesh(new THREE.BoxGeometry(0.75, 0.55, 1.45), mat(0x9a5b32, 0.75))); gondola.position.y = -1.28;
const finTop = addShadow(new THREE.Mesh(new THREE.BoxGeometry(0.12, 0.95, 1.1), mat(0xf59e0b, 0.5))); finTop.position.set(0, 0.65, -2.0);
const finSide = addShadow(new THREE.Mesh(new THREE.BoxGeometry(1.6, 0.12, 0.9), mat(0xf59e0b, 0.5))); finSide.position.set(0, 0.0, -2.0);
const prop = new THREE.Mesh(new THREE.BoxGeometry(1.15, 0.14, 0.08), mat(0x334155, 0.4, 0.5)); prop.position.set(0, -1.28, -0.82);
animatedProps.push({ obj: prop, type: "spinZ", speed: 12.0 });
const navLamp = new THREE.Mesh(new THREE.SphereGeometry(0.18, 8, 8), new THREE.MeshStandardMaterial({ color: 0xfef08a, emissive: 0xf59e0b, emissiveIntensity: 1.4 })); navLamp.position.set(0, -1.28, 0.82);
airship.add(shipHull, shipStripe, gondola, finTop, finSide, prop, navLamp);
airship.position.set(0, 13, 12); scene.add(airship);

let airshipMode = "cruise";
const airshipTarget = new THREE.Vector3(0, 12.5, 0);
function sendAirshipTo(vec3) { airshipMode = "target"; airshipTarget.set(vec3.x, Math.max(vec3.y + 8.0, 11.5), vec3.z); }

// Smooth Camera Controller
const camState = {
  target: new THREE.Vector3(0, 1.5, 0.8), desiredTarget: new THREE.Vector3(0, 1.5, 0.8),
  radius: 76, desiredRadius: 76, theta: 0.44, desiredTheta: 0.44, phi: 0.96, desiredPhi: 0.96,
  autoTour: false, isDragging: false, dragButton: 0, lastX: 0, lastY: 0, downX: 0, downY: 0
};
function flyTo(targetVec, offsetVec) {
  camState.desiredTarget.copy(targetVec);
  const sph = new THREE.Spherical().setFromVector3(offsetVec);
  camState.desiredRadius = THREE.MathUtils.clamp(sph.radius, 18, 96);
  camState.desiredTheta = sph.theta;
  camState.desiredPhi = THREE.MathUtils.clamp(sph.phi, 0.35, 1.32);
}
function resetWorldView() {
  camState.desiredTarget.set(0, 1.5, 0.8); camState.desiredRadius = 76; camState.desiredTheta = 0.44; camState.desiredPhi = 0.96; airshipMode = "cruise";
}

canvas.addEventListener("contextmenu", e => e.preventDefault());
canvas.addEventListener("pointerdown", e => {
  camState.isDragging = true; camState.dragButton = e.button; camState.lastX = camState.downX = e.clientX; camState.lastY = camState.downY = e.clientY;
  canvas.classList.add("dragging");
});
window.addEventListener("pointermove", e => {
  if (camState.isDragging) {
    const dx = e.clientX - camState.lastX, dy = e.clientY - camState.lastY;
    camState.lastX = e.clientX; camState.lastY = e.clientY;
    if (camState.dragButton === 2 || e.shiftKey) {
      const panSpeed = camState.radius * 0.0014;
      const right = new THREE.Vector3().setFromMatrixColumn(camera.matrix, 0);
      const forward = new THREE.Vector3().crossVectors(camera.up, right).normalize();
      camState.desiredTarget.addScaledVector(right, -dx * panSpeed).addScaledVector(forward, dy * panSpeed);
      camState.desiredTarget.x = THREE.MathUtils.clamp(camState.desiredTarget.x, -42, 42);
      camState.desiredTarget.z = THREE.MathUtils.clamp(camState.desiredTarget.z, -36, 36);
    } else {
      camState.desiredTheta -= dx * 0.0065;
      camState.desiredPhi = THREE.MathUtils.clamp(camState.desiredPhi - dy * 0.0055, 0.32, 1.34);
    }
    return;
  }
  updateHover(e.clientX, e.clientY);
});
window.addEventListener("pointerup", e => {
  if (!camState.isDragging) return;
  camState.isDragging = false; canvas.classList.remove("dragging");
  if (Math.hypot(e.clientX - camState.downX, e.clientY - camState.downY) < 6 && e.button === 0) handleClick(e.clientX, e.clientY);
});
canvas.addEventListener("wheel", e => {
  e.preventDefault();
  camState.desiredRadius = THREE.MathUtils.clamp(camState.desiredRadius + e.deltaY * 0.045, 16, 98);
}, { passive: false });

// 3D Projected Labels & Raycasting
const labelsLayer = document.getElementById("labels-layer");
let showLabels = true;
const labelEntries = [];
Object.values(DISTRICTS).forEach(d => {
  const count = d.id === "hub" ? allItems.length : (islandBuckets[d.id] || []).length;
  const el = document.createElement("div");
  el.className = "district-label";
  el.innerHTML = `<span class="district-dot" style="background:${d.color}"></span><span>${esc(d.name)}</span><span class="district-count">${count}</span>`;
  el.addEventListener("click", () => focusDistrict(d.id));
  labelsLayer.appendChild(el);
  labelEntries.push({ el, pos: new THREE.Vector3(d.pos.x, d.id === "hub" ? 12.8 : 11.6, d.pos.z) });
});
treasureEntries.forEach(entry => {
  const shortName = entry.item.name.includes("/") ? entry.item.name.split("/")[1] : entry.item.name;
  const el = document.createElement("div");
  el.className = "pin-label" + (entry.item.status === "deep_dived" ? " deep" : "");
  el.innerHTML = `<span class="pin-star">★ ${esc(entry.item.score)}</span><span>${esc(shortName)}</span>`;
  el.addEventListener("click", () => selectTreasure(entry));
  labelsLayer.appendChild(el);
  entry.labelEl = el;
  labelEntries.push({ el, pos: new THREE.Vector3(entry.worldPos.x, entry.worldPos.y + 5.2, entry.worldPos.z) });
});

const raycaster = new THREE.Raycaster(), mouseNDC = new THREE.Vector2();
let hoveredEntry = null;
function updateHover(cx, cy) {
  mouseNDC.x = (cx / window.innerWidth) * 2 - 1; mouseNDC.y = -(cy / window.innerHeight) * 2 + 1;
  raycaster.setFromCamera(mouseNDC, camera);
  const hits = raycaster.intersectObjects(interactiveMeshes, false);
  if (hoveredEntry && hoveredEntry.labelEl) hoveredEntry.labelEl.classList.remove("hovered");
  hoveredEntry = null;
  if (hits.length > 0) {
    canvas.classList.add("pointer");
    const ud = hits[0].object.userData;
    if (ud.clickType === "treasure") {
      hoveredEntry = treasureEntries.find(t => t.item.id === ud.item.id) || null;
      if (hoveredEntry && hoveredEntry.labelEl) hoveredEntry.labelEl.classList.add("hovered");
    }
  } else canvas.classList.remove("pointer");
}
function handleClick(cx, cy) {
  mouseNDC.x = (cx / window.innerWidth) * 2 - 1; mouseNDC.y = -(cy / window.innerHeight) * 2 + 1;
  raycaster.setFromCamera(mouseNDC, camera);
  const hits = raycaster.intersectObjects(interactiveMeshes, false);
  if (!hits.length) return;
  const ud = hits[0].object.userData;
  if (ud.clickType === "hub") { focusDistrict("hub"); openDirectoryDrawer("passport"); }
  else if (ud.clickType === "treasure") {
    const found = treasureEntries.find(t => t.item.id === ud.item.id);
    if (found) selectTreasure(found);
  }
}
function focusDistrict(id) {
  document.querySelectorAll(".top-hud [data-focus]").forEach(b => b.classList.toggle("active", b.dataset.focus === id));
  if (id === "world") { resetWorldView(); return; }
  const d = DISTRICTS[id]; if (!d) return;
  flyTo(new THREE.Vector3(d.pos.x, 3.0, d.pos.z), d.camOffset);
  sendAirshipTo(d.pos);
}
function selectTreasure(entry) {
  flyTo(new THREE.Vector3(entry.worldPos.x, 3.6, entry.worldPos.z), new THREE.Vector3(11, 10, 13));
  sendAirshipTo(entry.worldPos);
  openTreasureDrawer(entry.item);
}

// ========================
// Drawers (Treasure, Directory, Mission Dispatch Console & Profile Radar)
// ========================
const drawer = document.getElementById("drawer");
const drawerHeader = document.getElementById("drawer-header-content");
const drawerTabs = document.getElementById("drawer-tabs");
const drawerBody = document.getElementById("drawer-body");
const drawerFoot = document.getElementById("drawer-foot");
document.getElementById("drawer-close").addEventListener("click", () => drawer.classList.remove("open"));

function openTreasureDrawer(item) {
  const isDeep = item.status === "deep_dived";
  drawerHeader.innerHTML = `
    <div class="drawer-badges">
      <span class="tag">${esc(item.domain_name)}</span>
      <span class="tag ${isDeep ? 'tag-green' : 'tag-gold'}">${isDeep ? '已深潜 ' + esc(item.episode || '') : '待翻牌候选'}</span>
      <span class="tag tag-gold">★ ${esc(item.score)} / 10</span>
    </div>
    <div class="drawer-title">${esc(item.name)}</div>
    <div class="drawer-sub">${esc(item.subtitle)}</div>
  `;
  const tabs = [{ id: "story", label: "🧭 环游情报" }, { id: "fit", label: "💼 实战蓝图" }];
  if (isDeep && item.expedition_path) tabs.push({ id: "files", label: "📦 5份成品" });

  let activeTab = "story";
  function renderTab() {
    drawerBody.scrollTop = 0;
    drawerTabs.innerHTML = tabs.map(t => `<button class="tab-btn ${t.id === activeTab ? 'active' : ''}" data-tab="${t.id}">${t.label}</button>`).join("");
    drawerTabs.querySelectorAll("button").forEach(btn => btn.addEventListener("click", () => { activeTab = btn.dataset.tab; renderTab(); }));
    const fit = item.fit || {};
    if (activeTab === "story") {
      drawerBody.innerHTML = `
        <div class="quote-block">${esc(item.story_hook)}</div>
        <div class="info-card">
          <h4>真实口碑与核实快照</h4>
          <p>${esc(item.praise_summary)}</p>
          <div class="meta-pills">
            <span class="meta-pill">${esc(item.category)}</span>
            <span class="meta-pill">${esc(item.stars_snapshot)}</span>
            <span class="meta-pill">协议：${esc(item.license)}</span>
            <span class="meta-pill">${esc(item.verification_level)}</span>
          </div>
        </div>
        ${item.risks ? `<div class="risk-box"><strong>⚠️ 领航员避坑提醒：</strong>${esc(item.risks)}</div>` : ''}
      `;
    } else if (activeTab === "fit") {
      drawerBody.innerHTML = `
        <div class="info-card"><h4>🏗️ 方案与架构融合</h4><p>${esc(fit.solution || '待深潜阶段补充')}</p></div>
        <div class="info-card"><h4>⚡ 5 分钟现场 Demo 高光</h4><p>${esc(fit.demo || '待深潜阶段补充')}</p></div>
        <div class="info-card"><h4>🎓 团队分享 / Workshop 切入</h4><p>${esc(fit.training || '待深潜阶段补充')}</p></div>
      `;
    } else {
      const p = "../" + item.expedition_path;
      drawerBody.innerHTML = `
        <div class="info-card">
          <h4>一源多出交付物（${esc(item.episode)}）</h4>
          <div style="display:grid; gap:8px; margin-top:8px;">
            <a class="action-btn" href="${esc(p)}/01_dossier.md">📄 01 核心事实档案</a>
            <a class="action-btn" href="${esc(p)}/02_story_article.md">📖 02 故事化游记长文</a>
            <a class="action-btn" href="${esc(p)}/03_social_and_video.md">🎬 03 社媒与短视频脚本</a>
            <a class="action-btn" href="${esc(p)}/04_solution_and_demo_card.md">💼 04 方案与 Demo 分享卡</a>
            <a class="action-btn" href="${esc(p)}/05_presentation_storyboard.md">📊 05 演示 PPT 故事板</a>
          </div>
        </div>
      `;
    }
  }
  renderTab();
  drawerFoot.innerHTML = `
    <button class="action-btn action-primary" id="btn-copy-flip">🎯 复制翻牌深潜口令</button>
    <a class="action-btn" href="${esc(item.url)}" target="_blank" rel="noopener">↗ 打开原仓</a>
  `;
  document.getElementById("btn-copy-flip").addEventListener("click", () => copyText(`深潜：${item.name}（id: ${item.id}）`, "已复制翻牌深潜口令！"));
  drawer.classList.add("open");
}

function openDirectoryDrawer(mode = "list") {
  drawerHeader.innerHTML = `
    <div class="drawer-badges"><span class="tag">Navigator Zero</span><span class="tag tag-gold">累计 ${allVoyages.length} 航次</span><span class="tag tag-green">已深潜 ${deepCount} 期</span></div>
    <div class="drawer-title">环游护照与宝藏名录</div>
    <div class="drawer-sub">点击任意宝藏，领航飞艇与镜头将立刻飞往对应数字岛屿。</div>
  `;
  drawerTabs.innerHTML = `
    <button class="tab-btn ${mode === 'list' ? 'active' : ''}" id="tab-dir-all">全部宝藏 (${allItems.length})</button>
    <button class="tab-btn ${mode === 'passport' ? 'active' : ''}" id="tab-dir-voyage">航次日志 (${allVoyages.length})</button>
  `;
  function renderList(filterText = "") {
    drawerBody.scrollTop = 0;
    const q = filterText.trim().toLowerCase();
    const list = allItems.filter(i => !q || JSON.stringify(i).toLowerCase().includes(q));
    drawerBody.innerHTML = `
      <input class="dir-search" id="dir-search-input" placeholder="搜索项目名、岛屿或关键词..." value="${esc(filterText)}" />
      ${list.map(i => `<div class="dir-item" data-id="${esc(i.id)}"><div class="dir-item-top"><span class="dir-item-name">${esc(i.name)}</span><span class="tag tag-gold">★ ${esc(i.score)}</span></div><div class="dir-item-sub">${esc(i.domain_name)} · ${esc(i.stars_snapshot)}</div></div>`).join("")}
    `;
    const inp = document.getElementById("dir-search-input");
    inp.addEventListener("input", e => renderList(e.target.value));
    if (filterText) { inp.focus(); inp.setSelectionRange(inp.value.length, inp.value.length); }
    drawerBody.querySelectorAll(".dir-item").forEach(el => el.addEventListener("click", () => {
      const entry = treasureEntries.find(t => t.item.id === el.dataset.id);
      if (entry) selectTreasure(entry);
    }));
  }
  function renderVoyages() {
    drawerBody.scrollTop = 0;
    drawerBody.innerHTML = allVoyages.map(v => `
      <div class="info-card">
        <h4>第 ${esc(v.voyage_no)} 航次 · ${esc(v.date)}</h4>
        <div style="font-weight:700; margin-bottom:4px;">${esc(v.title)}</div>
        <p style="font-size:12px; color:var(--hud-muted);">${esc(v.pain_point)}</p>
        ${v.brief_path ? `<div style="margin-top:8px;"><a class="action-btn" style="display:inline-block; padding:5px 10px;" href="../${esc(v.brief_path)}">📄 打开侦察简报</a></div>` : ''}
      </div>
    `).join("") || `<div class="info-card">暂无航次记录</div>`;
  }
  document.getElementById("tab-dir-all").addEventListener("click", () => openDirectoryDrawer("list"));
  document.getElementById("tab-dir-voyage").addEventListener("click", () => openDirectoryDrawer("passport"));
  if (mode === "passport") renderVoyages(); else renderList("");
  drawerFoot.innerHTML = `<button class="action-btn action-primary" id="btn-copy-scout">⛵ 复制默认出征口令</button>`;
  document.getElementById("btn-copy-scout").addEventListener("click", () => copyText("出发 AI 环游侦察（按默认 70/20/10 画像算法 + 40k 经济档）", "已复制侦察口令！"));
  drawer.classList.add("open");
}

// Mission Dispatch Console & Profile Radar
const missionUI = { selectedDomains: new Set(), selectedIdeaId: null, customTopic: "", budgetTier: "eco", ideaSeed: 0 };

function getDynamicIdeas() {
  const plan = ATLAS_DATA.mission_plan || {};
  const baseIdeas = plan.temporary_ideas || [];
  if (missionUI.ideaSeed === 0 && baseIdeas.length > 0) return baseIdeas;

  const graph = ATLAS_DATA.interest_graph || {};
  const hotObjs = graph.top_hot_concepts || [];
  const blindObjs = graph.blindspot_ranking || [];
  const hObj1 = hotObjs[missionUI.ideaSeed % Math.max(hotObjs.length, 1)] || { label: configuredDomains[0].name, domain: configuredDomains[0].id };
  const hObj2 = hotObjs[(missionUI.ideaSeed + 1) % Math.max(hotObjs.length, 1)] || { label: configuredDomains[1].name, domain: configuredDomains[1].id };
  const crossBlinds = blindObjs.filter(b => b.id !== hObj1.domain);
  const bObj = (crossBlinds.length ? crossBlinds : blindObjs)[missionUI.ideaSeed % Math.max(crossBlinds.length || blindObjs.length, 1)] || { name: configuredDomains[3].name, id: configuredDomains[3].id };

  return [
    { id: 101 + missionUI.ideaSeed * 3, title: `跨界融合：将「${hObj1.label}」接入「${bObj.name}」体系`, why_now: "动态交叉组合当前高频焦点与 30 天互补盲区，故事反差感强且防信息茧房。" },
    { id: 102 + missionUI.ideaSeed * 3, title: `5 分钟高燃 Demo 专题：聚焦「${hObj2.label}」的开源效率工具`, why_now: "精选可本地隔离实测（Level A）的项目，快速生成现场 Demo 与团队分享素材。" },
    { id: 103 + missionUI.ideaSeed * 3, title: `安全与自托管专场：探索「${bObj.name}」高口碑生产级架构`, why_now: "主动补盲基础设施、可观测性与权限治理方向。" }
  ];
}

function buildDispatchCommand() {
  const tiers = ((ATLAS_DATA.interest_graph || {}).token_budgets || {}).tiers || {};
  const b = tiers[missionUI.budgetTier] || { label: "经济夜巡档", max_tokens: 40000 };
  const chosenIdea = getDynamicIdeas().find(i => i.id === missionUI.selectedIdeaId);
  const parts = ["出发 AI 环游侦察"];
  if (missionUI.customTopic.trim()) parts.push(`，自定义方向：「${missionUI.customTopic.trim()}」`);
  else if (chosenIdea) parts.push(`，采用临时专题：「${chosenIdea.title}」`);
  else if (missionUI.selectedDomains.size > 0) {
    const names = Array.from(missionUI.selectedDomains).map(id => (DISTRICTS[id] ? DISTRICTS[id].name : id));
    parts.push(`，限定版块：${names.join("、")}`);
  } else parts.push("（按默认 70/20/10 个人画像算法自动规划）");
  parts.push(`，Token 预算上限：${b.label}（硬顶 ${Number(b.max_tokens || 40000).toLocaleString()} Tokens，80% 软熔断）`);
  return parts.join("");
}

function openMissionDrawer(initialTab = "dispatch") {
  const graph = ATLAS_DATA.interest_graph || {};
  const plan = ATLAS_DATA.mission_plan || {};
  const audit = graph.source_audit || {};
  const tiers = (graph.token_budgets || {}).tiers || {
    eco: { label: "经济夜巡", max_tokens: 40000, max_web_searches: 4, description: "0-Token 粗排 + 4 次精准核查（夜间默认）" },
    standard: { label: "标准侦察", max_tokens: 100000, max_web_searches: 8, description: "口碑交叉核查 + 精读前 3 个仓库" },
    flagship: { label: "旗舰预深潜", max_tokens: 200000, max_web_searches: 10, description: "侦察 + 自动对 #1 产出核心档案初稿" }
  };

  drawerHeader.innerHTML = `
    <div class="drawer-badges"><span class="tag">人歇 AI 游 · 任务控制台</span><span class="tag tag-green">70 / 20 / 10 算法</span></div>
    <div class="drawer-title">探索派遣舱与画像雷达</div>
    <div class="drawer-sub">可自选版块、临时生成专题或自由输入；不做任何选择即按默认画像 + 经济档自动出发。</div>
  `;

  let activeTab = initialTab;
  function renderMissionTab() {
    drawerBody.scrollTop = 0;
    drawerTabs.innerHTML = `
      <button class="tab-btn ${activeTab === 'dispatch' ? 'active' : ''}" id="m-tab-dispatch">🚀 派遣出征</button>
      <button class="tab-btn ${activeTab === 'radar' ? 'active' : ''}" id="m-tab-radar">🧠 画像雷达</button>
    `;
    document.getElementById("m-tab-dispatch").addEventListener("click", () => { activeTab = "dispatch"; renderMissionTab(); });
    document.getElementById("m-tab-radar").addEventListener("click", () => { activeTab = "radar"; renderMissionTab(); });

    if (activeTab === "dispatch") {
      const ideas = getDynamicIdeas();
      const bSel = tiers[missionUI.budgetTier] || tiers.eco;
      const softStop = Math.round((bSel.max_tokens || 40000) * 0.8);
      drawerBody.innerHTML = `
        <div class="info-card">
          <h4>1. 选择探索版块（可多选，全不选 = 默认 70/20/10）</h4>
          <div class="chip-grid" id="m-domain-chips">
            ${configuredDomains.map(d => `<button class="sel-chip ${missionUI.selectedDomains.has(d.id) ? 'selected' : ''}" data-dom="${esc(d.id)}">${esc(d.name)}</button>`).join("")}
          </div>
        </div>
        <div class="info-card">
          <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:6px;">
            <h4 style="margin:0;">2. 或点选临时生成的脑洞专题</h4>
            <button class="sel-chip" id="m-regen-ideas" style="padding:3px 9px; font-size:11px;">✨ 换一批灵感</button>
          </div>
          <div style="display:grid; gap:7px;">
            ${ideas.slice(0, 3).map(idea => `<div class="idea-card ${missionUI.selectedIdeaId === idea.id ? 'selected' : ''}" data-idea="${idea.id}"><div class="idea-title">${esc(idea.title)}</div><div class="idea-why">${esc(idea.why_now)}</div></div>`).join("")}
          </div>
        </div>
        <div class="info-card">
          <h4>3. 或自由输入自定义方向（留空走默认）</h4>
          <input class="dir-search" id="m-custom-input" placeholder="输入你想探索的任意领域、开源工具或业务痛点..." value="${esc(missionUI.customTopic)}" />
        </div>
        <div class="info-card">
          <h4>4. Token 使用上限护栏（80% 自动软熔断收敛）</h4>
          <div class="budget-grid">
            ${[{ k: "eco", icon: "🟢", name: "经济夜巡", tok: "40k" }, { k: "standard", icon: "🔵", name: "标准侦察", tok: "100k" }, { k: "flagship", icon: "🟣", name: "旗舰预深潜", tok: "200k" }].map(it => `
              <div class="budget-opt ${missionUI.budgetTier === it.k ? 'selected' : ''}" data-tier="${it.k}">
                <div class="budget-name">${it.icon} ${it.name}</div>
                <div class="budget-tok">≤ ${it.tok} Tokens</div>
              </div>
            `).join("")}
          </div>
          <div style="font-size:11.5px; color:var(--hud-muted); margin-top:8px;">
            硬上限 <strong>${Number(bSel.max_tokens || 40000).toLocaleString()}</strong> · 软熔断 <strong>${softStop.toLocaleString()}</strong> · 联网核查 ≤ ${bSel.max_web_searches || 4} 次<br/>
            ${esc(bSel.description || "")}
          </div>
        </div>
      `;
      drawerBody.querySelectorAll("#m-domain-chips button").forEach(btn => btn.addEventListener("click", () => {
        const id = btn.dataset.dom;
        if (missionUI.selectedDomains.has(id)) missionUI.selectedDomains.delete(id); else missionUI.selectedDomains.add(id);
        missionUI.selectedIdeaId = null; renderMissionTab();
      }));
      document.getElementById("m-regen-ideas").addEventListener("click", () => { missionUI.ideaSeed += 1; missionUI.selectedIdeaId = null; renderMissionTab(); });
      drawerBody.querySelectorAll(".idea-card").forEach(card => card.addEventListener("click", () => {
        const id = Number(card.dataset.idea); missionUI.selectedIdeaId = missionUI.selectedIdeaId === id ? null : id; missionUI.customTopic = ""; renderMissionTab();
      }));
      document.getElementById("m-custom-input").addEventListener("input", e => { missionUI.customTopic = e.target.value; if (missionUI.customTopic.trim()) missionUI.selectedIdeaId = null; });
      drawerBody.querySelectorAll(".budget-opt").forEach(el => el.addEventListener("click", () => { missionUI.budgetTier = el.dataset.tier; renderMissionTab(); }));
    } else {
      const domScores = Object.values(graph.domain_scores || {}).sort((a, b) => b.exploit_score - a.exploit_score);
      const hotList = (graph.top_hot_concepts || []).slice(0, 5);
      const convAudit = audit.conversation_sync || {};
      const folderAudit = audit.authorized_folders || {};
      const slots = plan.slots || [];
      drawerBody.innerHTML = `
        <div class="info-card">
          <h4>四源融合数据审计（隐私严格脱敏）</h4>
          <div class="meta-pills" style="margin-top:4px;">
            <span class="meta-pill">静态档案：${esc((audit.static_files_loaded || []).length)} 份</span>
            <span class="meta-pill">对话主题提炼：${esc(convAudit.conversations_analyzed || 0)} 条</span>
            <span class="meta-pill">授权目录：${esc(folderAudit.authorized_folders_configured || 0)} 个</span>
          </div>
        </div>
        <div class="info-card">
          <h4>四大岛屿权重（🎯 70% 精准狙击 vs 🧭 20% 盲区补齐）</h4>
          ${domScores.length ? domScores.map(d => `
            <div class="bar-row">
              <div class="bar-head"><span>${esc(d.name)}</span><span style="color:var(--hud-muted);">狙击 ${esc(d.exploit_score)} · 补盲 ${esc(d.blindspot_score)}</span></div>
              <div class="bar-track"><div class="bar-fill" style="width:${Math.min(100, d.exploit_score * 10)}%"></div></div>
              <div class="bar-track" style="height:4px; margin-top:3px;"><div class="bar-fill blind" style="width:${Math.min(100, d.blindspot_score * 10)}%"></div></div>
            </div>
          `).join("") : `<p style="font-size:12px; color:var(--hud-muted);">运行 <code>python scripts/profile_engine.py build</code> 即可生成你的专属画像雷达。</p>`}
        </div>
        ${hotList.length ? `<div class="info-card"><h4>脱敏焦点主题</h4><div class="meta-pills" style="margin-top:4px;">${hotList.map(c => `<span class="meta-pill">${esc(c.label)} (${esc(c.score)})</span>`).join("")}</div></div>` : ''}
        ${slots.length ? `<div class="info-card"><h4>默认 70/20/10 任务书预览</h4>${slots.map(s => `<p style="font-size:12px; margin-top:5px;"><strong>${esc(s.label)}：</strong>${esc(s.rationale)}</p>`).join("")}</div>` : ''}
      `;
    }
  }
  renderMissionTab();
  drawerFoot.innerHTML = `<button class="action-btn action-primary" id="btn-copy-mission">🚀 复制出征指令</button><button class="action-btn" id="btn-reset-mission" style="flex:0 0 auto; padding:9px 14px;">↺ 恢复默认</button>`;
  document.getElementById("btn-copy-mission").addEventListener("click", () => copyText(buildDispatchCommand(), "已复制出征指令！"));
  document.getElementById("btn-reset-mission").addEventListener("click", () => {
    missionUI.selectedDomains.clear(); missionUI.selectedIdeaId = null; missionUI.customTopic = ""; missionUI.budgetTier = "eco";
    renderMissionTab(); showToast("已恢复默认 70/20/10 + 经济夜巡 40k");
  });
  drawer.classList.add("open");
}

// Theme Switcher
const THEMES = {
  day: { sky: 0x7cc8ed, fog: 0x8fd2f2, fogNear: 120, fogFar: 270, ocean: 0x1d93b5, sunColor: 0xfff4db, sunInt: 1.5, sunPos: [38, 56, 30], hemiSky: 0xdff4ff, hemiGround: 0x2b5c78, hemiInt: 0.68, winEmissive: 0.18, beamOp: 0.0, lampInt: 0.0, starOp: 0.0, cloudCol: 0xffffff, cloudOp: 0.84 },
  sunset: { sky: 0xea986c, fog: 0xe6956c, fogNear: 112, fogFar: 255, ocean: 0x236a87, sunColor: 0xff9248, sunInt: 1.58, sunPos: [-48, 22, 34], hemiSky: 0xffcda3, hemiGround: 0x3b2f4d, hemiInt: 0.68, winEmissive: 0.95, beamOp: 0.24, lampInt: 1.1, starOp: 0.22, cloudCol: 0xffd7ba, cloudOp: 0.78 },
  night: { sky: 0x091326, fog: 0x0c1930, fogNear: 105, fogFar: 250, ocean: 0x0a2c4a, sunColor: 0x93c5fd, sunInt: 0.56, sunPos: [-28, 44, -26], hemiSky: 0x3b5998, hemiGround: 0x071020, hemiInt: 0.52, winEmissive: 1.75, beamOp: 0.52, lampInt: 2.2, starOp: 0.92, cloudCol: 0x3a5885, cloudOp: 0.35 }
};
function applyTheme(name) {
  const t = THEMES[name] || THEMES.day;
  document.body.classList.remove("theme-sunset", "theme-night");
  if (name === "sunset") document.body.classList.add("theme-sunset");
  if (name === "night") document.body.classList.add("theme-night");
  scene.background = new THREE.Color(t.sky);
  scene.fog = new THREE.Fog(t.fog, t.fogNear, t.fogFar);
  oceanMat.color.setHex(t.ocean); sunLight.color.setHex(t.sunColor); sunLight.intensity = t.sunInt; sunLight.position.set(...t.sunPos);
  hemiLight.color.setHex(t.hemiSky); hemiLight.groundColor.setHex(t.hemiGround); hemiLight.intensity = t.hemiInt;
  cloudMat.color.setHex(t.cloudCol); cloudMat.opacity = t.cloudOp; starMat.opacity = t.starOp;
  emissiveWindows.forEach(m => { m.emissiveIntensity = t.winEmissive; });
  nightBeamMeshes.forEach(m => { m.opacity = t.beamOp; });
  beamRig.visible = t.beamOp > 0.01;
  lampPointLights.forEach(l => { l.intensity = t.lampInt; });
  document.querySelectorAll(".top-hud [data-theme]").forEach(b => b.classList.toggle("active", b.dataset.theme === name));
}

document.querySelectorAll(".top-hud [data-focus]").forEach(btn => btn.addEventListener("click", () => focusDistrict(btn.dataset.focus)));
document.querySelectorAll(".top-hud [data-theme]").forEach(btn => btn.addEventListener("click", () => applyTheme(btn.dataset.theme)));
document.getElementById("btn-hub").addEventListener("click", () => { focusDistrict("hub"); openDirectoryDrawer("passport"); });
document.getElementById("btn-directory").addEventListener("click", () => openDirectoryDrawer("list"));
document.getElementById("btn-mission").addEventListener("click", () => openMissionDrawer("dispatch"));
document.getElementById("btn-tour").addEventListener("click", e => {
  camState.autoTour = !camState.autoTour; e.currentTarget.classList.toggle("active", camState.autoTour);
  if (camState.autoTour) { airshipMode = "cruise"; showToast("已开启自动环岛环游"); }
});
document.getElementById("btn-labels").addEventListener("click", e => {
  showLabels = !showLabels; labelsLayer.style.display = showLabels ? "block" : "none"; e.currentTarget.classList.toggle("active", !showLabels);
});
applyTheme("day");

// Animation Loop
const clock = new THREE.Clock(), projVec = new THREE.Vector3();
function animate() {
  requestAnimationFrame(animate);
  const dt = Math.min(clock.getDelta(), 0.05), t = clock.elapsedTime;
  for (let i = 0; i < oceanPos.count; i++) {
    const x = oceanPos.getX(i), z = oceanPos.getZ(i);
    oceanPos.setY(i, oceanBaseY[i] + Math.sin(x * 0.14 + t * 1.4) * 0.22 + Math.cos(z * 0.12 + t * 1.1) * 0.2);
  }
  oceanPos.needsUpdate = true;
  clouds.forEach(c => { c.position.x += c.userData.speed * dt; if (c.position.x > 72) c.position.x = -72; });
  animatedProps.forEach(p => {
    if (p.type === "spinY") p.obj.rotation.y += p.speed * dt;
    else if (p.type === "spinZ") p.obj.rotation.z += p.speed * dt;
    else if (p.type === "bob") p.obj.position.y = p.baseY + Math.sin(t * p.speed + (p.phase || 0)) * p.amp;
    else if (p.type === "bobSpin") { p.obj.position.y = p.baseY + Math.sin(t * p.speed + (p.phase || 0)) * p.amp; p.obj.rotation.y += 1.2 * dt; }
    else if (p.type === "pulse") { const s = 1 + Math.sin(t * 2.4 + (p.phase || 0)) * 0.12; p.obj.scale.set(s, s, 1); }
    else if (p.type === "bridgeShuttle") { const u = (t * p.speed + p.phase) % 2; const pt = p.curve.getPoint(u <= 1 ? u : 2 - u); p.obj.position.set(pt.x, pt.y + 0.55, pt.z); }
  });
  treasureEntries.forEach(entry => {
    const ty = entry === hoveredEntry ? entry.baseY + 0.55 : entry.baseY;
    entry.group.position.y += (ty - entry.group.position.y) * Math.min(1, dt * 10);
  });
  if (airshipMode === "cruise") airshipTarget.set(Math.sin(t * 0.24) * 26, 13.5 + Math.sin(t * 0.9) * 0.9, Math.sin(t * 0.48) * 18);
  else airshipTarget.y = 11.8 + Math.sin(t * 1.4) * 0.55;
  const prevPos = airship.position.clone();
  airship.position.lerp(airshipTarget, Math.min(1, dt * (airshipMode === "cruise" ? 1.8 : 2.6)));
  const moveDir = airship.position.clone().sub(prevPos);
  if (moveDir.lengthSq() > 0.00005) {
    let diff = Math.atan2(moveDir.x, moveDir.z) - airship.rotation.y;
    while (diff > Math.PI) diff -= Math.PI * 2; while (diff < -Math.PI) diff += Math.PI * 2;
    airship.rotation.y += diff * Math.min(1, dt * 4.5);
  }
  if (camState.autoTour && !camState.isDragging) camState.desiredTheta += 0.14 * dt;
  const damp = Math.min(1, dt * 6.5);
  camState.target.lerp(camState.desiredTarget, damp);
  camState.radius += (camState.desiredRadius - camState.radius) * damp;
  camState.theta += (camState.desiredTheta - camState.theta) * damp;
  camState.phi += (camState.desiredPhi - camState.phi) * damp;
  camera.position.copy(camState.target).add(new THREE.Vector3().setFromSphericalCoords(camState.radius, camState.phi, camState.theta));
  camera.lookAt(camState.target);

  if (showLabels) {
    const w = window.innerWidth, h = window.innerHeight, boxes = [];
    labelEntries.forEach(item => {
      projVec.copy(item.pos).project(camera);
      if (projVec.z > 1) { item.el.style.opacity = "0"; return; }
      boxes.push({ item, x: (projVec.x * 0.5 + 0.5) * w, y: (-projVec.y * 0.5 + 0.5) * h, w: item.el.offsetWidth || 130, h: item.el.offsetHeight || 28 });
    });
    for (let iter = 0; iter < 5; iter++) {
      for (let i = 0; i < boxes.length; i++) {
        for (let j = i + 1; j < boxes.length; j++) {
          const a = boxes[i], b = boxes[j];
          if (Math.abs(a.x - b.x) < (a.w + b.w) * 0.48 + 6) {
            const dy = a.y - b.y, minDy = (a.h + b.h) * 0.54 + 6;
            if (Math.abs(dy) < minDy) {
              const push = (minDy - Math.abs(dy)) * 0.52;
              if (dy >= 0) { a.y += push; b.y -= push; } else { a.y -= push; b.y += push; }
            }
          }
        }
      }
    }
    boxes.forEach(b => { b.item.el.style.left = b.x + "px"; b.item.el.style.top = Math.max(76, Math.min(h - 72, b.y)) + "px"; b.item.el.style.opacity = "1"; });
  }
  renderer.render(scene, camera);
}
window.addEventListener("resize", () => { camera.aspect = window.innerWidth / window.innerHeight; camera.updateProjectionMatrix(); renderer.setSize(window.innerWidth, window.innerHeight); });
animate();
</script>
</body>
</html>
"""


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    cfg = load_json(CONFIG_PATH, {})
    ledger = load_json(LEDGER_PATH, {"voyages": [], "items": {}})
    interest_graph = load_json(INTEREST_GRAPH_PATH, {})
    mission_plan = load_json(MISSION_PLAN_PATH, {})
    expeditions = collect_expeditions()

    atlas_data = {
        "built_at": datetime.now(timezone.utc).astimezone().strftime("%Y-%m-%d %H:%M:%S %Z"),
        "project_name": cfg.get("project_name", "AI 环游 (AI Voyage)"),
        "hub": cfg.get("hub", {"id": "hub", "name": "领航灯塔母港", "color": "#f59e0b"}),
        "domains": [
            {"id": d["id"], "name": d["name"], "color": d.get("color", "#0ea5e9")}
            for d in cfg.get("domains", [])
        ],
        "ledger": ledger,
        "interest_graph": interest_graph,
        "mission_plan": mission_plan,
        "expeditions": expeditions,
    }

    OUTPUT_HTML.parent.mkdir(parents=True, exist_ok=True)
    safe_json = json.dumps(atlas_data, ensure_ascii=False).replace("</", "<\\/")
    OUTPUT_HTML.write_text(HTML_TEMPLATE.replace("__ATLAS_DATA__", safe_json), encoding="utf-8")
    print(f"[OK] Built generic 3D Atlas: {OUTPUT_HTML}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
