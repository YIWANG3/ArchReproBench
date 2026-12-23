# ArchReproBench

**How accurately can an AI agent reconstruct a real building in 3D from three photographs?** Each agent tackles the same view twice, once from an empty scene and once with an editable massing model. The deliverable is a self-contained Blender scene that can be rendered from nearby viewpoints.

[设计文档 / Design](DESIGN.md) · [24 座建筑 / Cases](CASES.md) · [运行手册 / Runbook](RUNBOOK.md) · [图片来源 / Credits](CREDITS.md)

| Main reference · Salk Institute | Editable starter | Independent clay render |
|:---:|:---:|:---:|
| ![Salk Institute courtyard](inputs/03/target.jpg) | ![Massing model](previews/03.jpg) | ![Diagnostic re-render](demo/probe-03/clay.png) |

The [photograph by Travis Zhang (Qi Zhang)](https://commons.wikimedia.org/wiki/File:Salk_Institute_courtyard_looking_west_to_the_Pacific.jpg) is provided under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). The other images show a pipeline fixture. No contender has been scored.

## What is available

| | Public pilot · `public22-v1` | Local full set · `full24-v1` |
|---|---:|---:|
| Complete cases | 22 | 24 |
| Input photos used | 66 | 72 |
| Paired task archives generated | 44 | 48 |
| Planned runs across three agents | 132 | 144 |

The repository includes all **24 starter meshes**, task briefs, inspection points and reference records. **66 distinct photographs** from Wikimedia Commons and Flickr are bundled with individual attribution. The six photographs for interiors 17 and 21 remain source records only. The full protocol requires local copies matching the hashes in [catalog.json](catalog.json). See [release.csv](release.csv) for the frozen archive hashes.

**Implemented in 0.1** · Paired inputs, independent Cycles re-rendering, anonymous seven-image packets, six-dimension evidence scoring and paired score differences. The scorer accepts externally obtained multimodal judge responses.

**Proposed in 0.2** · Separate Elo leaderboards for each track, three independent pairwise judges, position checks and building-level uncertainty intervals. [Read the proposal](DESIGN.md). There are no published rankings.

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

Each photograph retains its own terms in [CREDITS.md](CREDITS.md). The reference images in the demo repeat case 03. Starter meshes approximate visible masses and are not surveyed or official building models. The project takes methodological inspiration from [AA-3D](https://artificialanalysis.ai/methodology/aa-3d) and is independently developed.
