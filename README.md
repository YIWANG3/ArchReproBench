# ArchReproBench

**How good are LLMs at 3D?** ArchReproBench tests this by having AI agents rebuild real buildings in Blender, each from three photographs. Each agent tackles the same view twice, once from an empty scene and once with an editable massing model. The deliverable is a self-contained Blender scene that can be rendered from nearby viewpoints.

**Results: [English](https://yiwang3.github.io/ArchReproBench/en.html) · [中文](https://yiwang3.github.io/ArchReproBench/)**

[设计文档 / Design](DESIGN.md) · [24 座建筑 / Cases](CASES.md) · [运行手册 / Runbook](RUNBOOK.md) · [图片来源 / Credits](CREDITS.md)

| Main reference · Salk Institute | Editable starter | Independent clay render |
|:---:|:---:|:---:|
| ![Salk Institute courtyard](inputs/03/target.jpg) | ![Massing model](previews/03.jpg) | ![Diagnostic re-render](demo/probe-03/clay.png) |

The [photograph by Travis Zhang (Qi Zhang)](https://commons.wikimedia.org/wiki/File:Salk_Institute_courtyard_looking_west_to_the_Pacific.jpg) is provided under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). The other two images show the starter mesh and a pipeline test, not a contender's work.

## Results · December 2026

Three agents rebuilt 27 views of 24 buildings in Blender, with 30 minutes per view and no internet access. Three AI judges compared the anonymous renders in pairs.

| Rank | Model | Vote share | 95% interval | Duels won | Best of the three |
|---:|---|---:|---:|---:|---:|
| 1 | GPT-6.3 Astra | 90.6% | 84.4 to 95.8 | 49 / 54 | 22 / 27 |
| 2 | Claude Opus 5.6 | 58.7% | 53.1 to 65.3 | 32 / 54 | 5 / 27 |
| 3 | Gemini Neon Extra | 0.7% | 0.0 to 2.1 | 0 / 54 | 0 / 27 |

**[Open the results page](https://yiwang3.github.io/ArchReproBench/en.html)** to zoom into every photograph and render side by side and read each judge's reasons. It also covers where the project started: recreating shots from Alex Roman's CG film [The Third & The Seventh](https://vimeo.com/7809605), what still falls short, and the ideas in the film that go beyond rendering.

Please read the ranking with these limits in mind:

- **The judges are the contestants.** The same three models cast the votes, without seeing who made what. Counting only the judge from the third vendor in each duel gives the same order.
- **One attempt per view, on one track.** 17 views started from an empty scene and 10 from a starter mesh. The paired two-track design described below has not been run in full.
- **Some judges were replaced along the way**, after interim results had been seen. The results page lists every change.

## What is available

| | Public pilot · `public22-v1` | Local full set · `full24-v1` |
|---|---:|---:|
| Complete cases | 22 | 24 |
| Input photos used | 66 | 72 |
| Paired task archives generated | 44 | 48 |
| Planned runs across three agents | 132 | 144 |

The repository includes all **24 starter meshes**, task briefs, inspection points and reference records. **66 distinct photographs** from Wikimedia Commons and Flickr are bundled with individual attribution. The six photographs for interiors 17 and 21 remain source records only. The full protocol requires local copies matching the hashes in [catalog.json](catalog.json). See [release.csv](release.csv) for the frozen archive hashes.

**Implemented in 0.1** · Paired inputs, independent Cycles re-rendering, anonymous seven-image packets, six-dimension evidence scoring and paired score differences. The scorer accepts externally obtained multimodal judge responses.

**Proposed in 0.2** · Separate Elo leaderboards for each track, three independent pairwise judges, position checks and building-level uncertainty intervals. [Read the proposal](DESIGN.md). The results above use pairwise judging and position checks, and report vote share instead of Elo.

## Quick start

After cloning, run in the repository root with Python 3.10 or later. No package installation, account or API key is required for these checks.

~~~sh
python3 pack.py --public-zip
python3 score.py report
python3 gallery.py
python3 test_bench.py
~~~

Open `index.html` locally. A fresh clone builds the 22-case public pilot. The optional `--public-zip` flag also writes `packs/ArchReproBench-public22-v1.zip` with 44 task archives, 22 organizer prompts, credits and SHA-256 checksums. Give each participant only their assigned task ZIP. Blender 5.2.2 is needed only for editing and re-rendering scenes. The [sample review](demo/probe-03/JUDGE.md) and [example response](demo/example.json) demonstrate the format. Check the example without recording a result with `python3 score.py check demo/example.json`.

## 中文概览

**大模型的 3D 能力到哪一步了？** ArchReproBench 给模型三张实拍照片，让它在 Blender 里重建真实建筑。

**评测结果**：GPT-6.3 Astra 得分率 90.6%，排第一。Claude Opus 5.6 为 58.7%，Gemini Neon Extra 为 0.7%。共 24 座建筑、27 个机位，每题限时 30 分钟，由三位 AI 评委匿名两两比较。评委就是参赛模型本身，每题只生成一次、只跑一条赛道，所以总排名比单题胜负更可信。[打开结果页](https://yiwang3.github.io/ArchReproBench/)可以逐题放大对比实拍和三家的渲染，也能看到评委的理由。页面还写了这个项目的起因：复刻 Alex Roman 的 CG 短片[《The Third & The Seventh》](https://vimeo.com/7809605)，哪些地方反复调也没做到，以及原片里渲染之外的想法。

每座建筑只复刻 `target.jpg` 的全幅构图和光影。`ref1.jpg` 和 `ref2.jpg` 用于核对被遮挡的结构、完成面和材料。任务书逐图标明观察位置。每题分为从零建模和提供白模两条赛道。两份题包仅相差一份 `starter.blend`。参测代理只接触分配到的题包，裁判只看实拍、组织方复渲和对应的检查要求。

[设计文档](DESIGN.md) 说明了几何校验、光影评价、匿名对决和白模增益。公开版共 22 题，含 11 个外景、3 个庭院、8 个室内。[建筑目录](CASES.md)可查看主图、两张辅助图、任务、白模和裁判检查点。运行上方命令可生成公开版整包。分发给参测者时只取相应单题 ZIP。

### 待核实再分发许可的两个室内机位

这两题的三张内景实拍均已在本地配对。公开仓库提供任务、白模和图源记录，暂不分发照片。

| 编号 | 场景 | 实拍须覆盖的构造 | 本轮核查结果 |
|---|---|---|---|
| [17](tasks/17.md) | 龙美术馆西岸馆 | 展厅伞拱汇入支承处及高窗投光 | [公开图库](https://commons.wikimedia.org/wiki/Category:Long_Museum)未凑齐展厅实拍 |
| [21](tasks/21.md) | 哈尔滨大剧院 | 前厅木墙、菱形天窗和地面倒影 | [公开图库](https://commons.wikimedia.org/wiki/Category:Harbin_Grand_Theatre)中的外景无法说明前厅内部构造 |

完整题集的 24 张主图中，19 张长边达到 2000 像素。其余为索尔克研究所 1600、龙美术馆西岸馆 1559，以及朗香教堂、萨伏伊别墅、卡塔尔国家博物馆各 1024 像素。判断细节时请以照片能辨认的范围为限。

### 题集版本

本轮从[上一版](https://github.com/YIWANG3/ArchReproBench/tree/56487731b119a92a66aa1ae7ada32fbf6eeaa6c2)保留 15 个建筑编号。新增题使用 31–39，目录按本轮选景顺序排列。主图、任务和裁判提示词已重新冻结。记录结果时请写明题集名和提交版本，旧版成绩单独保留。

## Attribution and scope

Each photograph in this repository retains its own terms in [CREDITS.md](CREDITS.md).

The published results used their own photo selection. The redistribution licence of 16 of its 27 main photographs, and of 11 supporting ones, has not been verified. Those photographs are shown for comparison only. All of them are on the [results page](https://yiwang3.github.io/ArchReproBench/), at most 1600 pixels wide and marked as unverified. The main ones may also appear in articles about the benchmark, credited where the photographer is known. The results page also shows a few frames from The Third & The Seventh, copyright Alex Roman, for commentary. If you hold the rights to one and want it credited differently or removed, please [open an issue](https://github.com/YIWANG3/ArchReproBench/issues).

The reference images in the demo repeat case 03. Starter meshes approximate visible masses and are not surveyed or official building models. The project takes methodological inspiration from [AA-3D](https://artificialanalysis.ai/methodology/aa-3d) and is independently developed.
