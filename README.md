# Gunpla Diorama 3D-Print Agent Skill (`gunpla-diorama-print`)

[English Version](./README_EN.md)

一套专为 **AI Coding Agent（Antigravity / Claude Code / Cursor）** 打造的**参赛级高达模型（Gunpla）实体 3D 打印场景建模工作流 Skill**。

它以 **“叙事瞬间（Frozen Narrative Moment）”** 为第一驱动力，吸收了 **GBWC / ORAZAKU** 评审体系及四位殿堂级情景与机设大师（山田卓司、荒川直人、角木肇、NAOKI）的构图美学，并将 **Forma + `forma-print` + 无头 Blender + `trimesh`/`manifold3d` + F3D + UVtools** 融为一条“从立项到可切片交付”的自动化流水线。

---

## 效果预览（内置原创模板实测渲染）

<table>
  <tr>
    <td align="center" width="50%">
      <img src="./assets/hangar_quad_preview.png" alt="Forma 4-View Hangar Preview" /><br/>
      <sub><b>Forma 零 GPU 四视图预览</b>（含 <code>_proxy</code> 高达占位与 UC 分色）</sub>
    </td>
    <td align="center" width="50%">
      <img src="./assets/hangar_f3d_ssao.png" alt="F3D SSAO Hangar Preview" /><br/>
      <sub><b>F3D 无头 SSAO 阴影审查图</b>（直观检查叠层落差与体量）</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="./assets/catapult_quad_preview.png" alt="Catapult Deck Module" /><br/>
      <sub><b>战舰弹射甲板模块</b>（半降挡板“出击读秒”叙事瞬间）</sub>
    </td>
    <td align="center" width="50%">
      <img src="./assets/hangar_fdm_heatmap.png" alt="forma-print DFM Heatmap" /><br/>
      <sub><b><code>forma-print</code> 打印 DFM 诊断热力图</b>（壁厚 / 悬垂 / 贴床校验）</sub>
    </td>
  </tr>
</table>

---

## 五位一体融合架构

```text
需求输入（叙事瞬间 + 比例 + 场景 L×W×H mm + 机型档位）
        │
        ▼
  [ Gate 1：叙事分镜 + FDM/SLA 分件表 + 插销公差参数确认 ]
        │
        ├──▶ ① Forma（纯 Rust 硬表面主引擎）
        │      • 毫秒级参数化生成 RG/UC 装甲墙板、叠层贴片、45° 桁架、大件插销
        │      • 底座背面默认预留 3.5 mm 隐形 LED 走线槽与背部暗出线口
        │
        ├──▶ ② 无头 Blender + trimesh / manifold3d（高写实地形与战损）
        │      • 锁死 Z=0 底面与外框止口，仅对可见面/断面做程序化噪声置换
        │      • Voxel Remesh（0.14–0.18 mm）消薄刺 → 2.2 mm SLA 抽壳 + 底面 Φ3.5 mm 排液孔
        │      • trimesh + manifold3d 去浮空碎渣、流形切底、预估 PLA/树脂克重
        │
        ▼
  ③ F3D + Forma Render ──▶ [ Gate 2：_proxy 高达占位 + UC 分色构图审查 ]
        │
        ▼
  ④ forma-print（双轨 DFM 体检）──▶ [ Gate 3：红黄绿热力图与切块确认 ]
        │
        ▼
  统一交付包（export/fdm/ & export/sla/ 双格式 .3mf + 分件 .stl + BOM.md）
        │
        ▼（切片后可选）
  ⑤ UVtools CLI ──▶ 光固化切片孤岛（Islands）与真空吸盘（Suction Cups）终审
```

---

## 核心设计理念与工程规范

1. **叙事瞬间优先 × 参赛级 6 大法则**
   - 内置 4 种经典高达叙事母题：`launch_countdown`（弹射读秒）、`emergency_repair`（紧急抢修）、`breach_defense`（据点破防）、`ruins_standoff`（废墟对峙）。
   - 三分非对称偏移 + 矢量视线引导 + 60–70% 干净斜角装甲留白 × 30–40% 局部高密度机械聚焦 + 强制植入 ≥2 类人类尺度锚点（1.1 m 栏杆、检修梯等）。
   - **可实现性红线**：用 `1.0–2.0 mm` 独立分件叠层装甲贴片替代易糊微刻线；留出带边框的平整水贴/遮盖喷涂区，不打 `< 4 mm` 易糊浮雕小字。
2. **FDM + SLA 混打双轨 & 多比例锁死物理下限**
   - **`[FDM]`**：大块底座、防爆墙、主骨架、弹射甲板；支持 `compact_180` / `standard_220` / `large_256` 等通用预设。
   - **`[SLA]`**：栏杆、爬梯、机械臂、管线、高写实岩石/弹坑/露筋断面。
   - **接驳规范**：大件主结构用独立连接插销（Gate 1 可调公差，内置 5 分钟公差标定卡）；小细节件采用纯平直底面直接 CA 胶粘。
3. **冷热分离的个人素材库（`_library/`）**
   - 支持通过 `scan-cold` / `ingest` 从本地只读冷素材仓库按 `STL > GLB > OBJ > BLEND > FBX` 去重清洗入库，全部以自包含 `.stl` + F3D 缩略图 + `catalog.json` 沉淀在热工作区，不依赖原冷仓库路径。

---

## 安装与配置指南

### 1. 安装 Skill 到你的 AI Agent

- **Antigravity**：将仓库里的 [`skills/gunpla-diorama-print/`](./skills/gunpla-diorama-print) 复制到全局技能目录 `~/.gemini/config/skills/gunpla-diorama-print/`。
- **Claude Code / Cursor / Codex**：复制到项目根目录 `.agents/skills/gunpla-diorama-print/` 或对应客户端的全局 Skills 目录。

### 2. 安装配套本地工具链

1. **核心建模与体检引擎（Rust）**：克隆并编译 [`wrong-nebula/forma`](https://github.com/wrong-nebula/forma) 的 `forma` 与 `forma-print`：
   ```bash
   git clone https://github.com/wrong-nebula/forma.git
   cd forma
   cargo install --path crates/forma-cli --locked
   cargo install --path crates/forma-print --locked
   ```
2. **Python 几何后处理环境（推荐 `uv` + Python 3.12）**：
   ```bash
   uv venv --python 3.12 ~/GunplaDiorama/.venv
   uv pip install --python ~/GunplaDiorama/.venv/Scripts/python.exe trimesh manifold3d numpy networkx
   # Linux/macOS 将 Scripts/python.exe 替换为 bin/python
   ```
3. **外挂工具（按需安装，缺失时工作流会自动优雅降级）**：
   - **Blender**（≥ 4.x/5.x，无头高写实地形与战损生成）
   - **F3D**（无头 SSAO 阴影审查图与缩略图渲染）
   - **UVtools**（光固化切片孤岛/吸盘检测）
   - **7-Zip**（仅需解压 `.rar` 格式冷素材包时安装）

### 3. 可选环境变量

- `GUNPLA_WORKSPACE`：自定义高达场景与热素材库目录（默认 `~/GunplaDiorama`）。
- `GUNPLA_COLD_ARCHIVE`：可选的本地只读冷素材库路径。

---

## 快速上手（CLI 示例）

```bash
# 1. 自动探测本机工具链并生成 config/tools.json
python skills/gunpla-diorama-print/scripts/diorama_cli.py detect

# 2. 生成 5 分钟插销公差标定卡（+0.15 / +0.20 / +0.25 / +0.30 mm）
python skills/gunpla-diorama-print/scripts/diorama_cli.py calib

# 3. 初始化一个 1/144 格纳库场景（Gate 1）
python skills/gunpla-diorama-print/scripts/diorama_cli.py init rx78_bay \
  --scale 1/144 --size 220x220x180 --theme hangar \
  --narrative "Out-of-battle emergency armor repair before midnight sortie."

# 4. 生成四视图预览、SVG 蓝图与 F3D SSAO 审查图（Gate 2）
python skills/gunpla-diorama-print/scripts/diorama_cli.py preview rx78_bay

# 5. （可选）生成高写实 SLA 抽壳地形/弹坑块
python skills/gunpla-diorama-print/scripts/diorama_cli.py terrain rx78_bay \
  --width 120 --depth 120 --height 24 --hollow

# 6. 跑 FDM/SLA 双轨 DFM 体检与热力图（Gate 3）
python skills/gunpla-diorama-print/scripts/diorama_cli.py dfm rx78_bay

# 7. 批量导出 FDM/SLA 双格式（.3mf + 独立 .stl）与 BOM.md
python skills/gunpla-diorama-print/scripts/diorama_cli.py export rx78_bay
```

---

## 目录结构

```text
gunpla-diorama-print-skill/
├── assets/                                  # 原创模板渲染图与 DFM 热力图示例
├── skills/gunpla-diorama-print/
│   ├── SKILL.md                             # Agent 技能主入口与 3-Gate 工作流
│   ├── references/                          # 审美法则、打印工程、地形、素材清洗 4 份手册
│   ├── library/                             # 原创内置参数化 .forma 模板与 Blender 地形脚本
│   └── scripts/                             # detect_tools / mesh_postprocess / diorama_cli
├── README.md
├── README_EN.md
└── LICENSE                                  # MIT License
```

---

## 致谢与许可

- 本 Skill 的核心硬表面建模与打印体检能力外部调用了优秀的开源项目：[`wrong-nebula/forma`](https://github.com/wrong-nebula/forma)、[`Blender`](https://www.blender.org/)、[`mikedh/trimesh`](https://github.com/mikedh/trimesh)、[`elalish/manifold`](https://github.com/elalish/manifold)、[`f3d-app/f3d`](https://github.com/f3d-app/f3d) 与 [`sn4k3/UVtools`](https://github.com/sn4k3/UVtools)。
- **上游协议**：[`wrong-nebula/forma`](https://github.com/wrong-nebula/forma)（含 `forma` 与 `forma-print`）采用 **GPLv3**；Blender、trimesh、manifold、F3D、UVtools 等其余第三方工具沿用各自原始开源协议。本仓库仅通过外部命令调用上游程序，未拷贝、链接或嵌入其源码。
- **本仓库协议**：仓库内的 Skill 文档、工程规范、原创参数化 `.forma` 模板及 Python 编排脚本采用 **[MIT License](./LICENSE)**；该 MIT 范围仅覆盖上述自带内容，不含任何第三方商业或受限模型资产，也不改变上游 GPLv3 组件的许可义务。
