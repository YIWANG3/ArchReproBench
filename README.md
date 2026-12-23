# ArchReproBench

**How accurately can an AI agent reconstruct a real building in 3D from three photographs?** Each agent tackles the same view twice, once from an empty scene and once with an editable massing model. The deliverable is a self-contained Blender scene that can be rendered from nearby viewpoints.

[设计文档 / Design](DESIGN.md) · [30 座建筑 / Cases](CASES.md) · [运行手册 / Runbook](RUNBOOK.md) · [图片来源 / Credits](CREDITS.md)

| Main reference · Salk Institute | Editable starter | Independent clay render |
|:---:|:---:|:---:|
| ![Salk Institute courtyard](inputs/03/target.jpg) | ![Massing model](previews/03.jpg) | ![Diagnostic re-render](demo/probe-03/clay.png) |

The [photograph by Travis Zhang (Qi Zhang)](https://commons.wikimedia.org/wiki/File:Salk_Institute_courtyard_looking_west_to_the_Pacific.jpg) is provided under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). The other images show a pipeline fixture. No contender has been scored.

## What is available

| | Public pilot · `public10` | Full protocol · `full30` |
|---|---:|---:|
| Complete cases | 10 | 30 |
| Input photos used | 30 | 90 |
| Paired task archives generated | 20 | 60 |
| Planned runs across three agents | 60 | 180 |

The repository includes all **30 starter meshes**, task briefs, inspection points and reference records. **38 different photographs** are bundled with attribution. Eight of those belong to incomplete cases. The other 52 photographs are source records only. The full protocol requires local copies matching the hashes in [catalog.json](catalog.json). See [release.csv](release.csv) for the frozen archive hashes.

**Implemented in 0.1** · Paired inputs, independent Cycles re-rendering, anonymous seven-image packets, six-dimension evidence scoring and paired score differences. The scorer accepts externally obtained multimodal judge responses.

**Proposed in 0.2** · Separate Elo leaderboards for each track, three independent pairwise judges, position checks and building-level uncertainty intervals. [Read the proposal](DESIGN.md). There are no published rankings.

## Quick start

After cloning, run in the repository root with Python 3.10 or later. No package installation, account or API key is required for these checks.

~~~sh
python3 pack.py
python3 score.py report
python3 gallery.py
python3 test_bench.py
~~~

Open `index.html` locally. A fresh clone builds the 10-case public pilot. Blender 5.2.2 is needed only for editing and re-rendering scenes. The [sample review](demo/probe-03/JUDGE.md) and [example response](demo/example.json) demonstrate the format. Check the example without recording a result with `python3 score.py check demo/example.json`.

## 中文概览

每座建筑用同一张主机位实拍和两张辅助实拍，分为从零建模和提供白模两条赛道。两份题包仅相差一份 `starter.blend`。参测代理只接触分配到的题包，裁判只看实拍、组织方复渲和对应的检查要求。

[设计文档](DESIGN.md) 说明了几何校验、光影评价、匿名对决和白模增益。首批公开完整题目为 03、04、07、18、23、26、27、28、29、30。其余 20 题的任务书、白模与检查点均可在[建筑目录](CASES.md)查看。

## Attribution and scope

Each photograph retains its own terms in [CREDITS.md](CREDITS.md). The reference images in the demo repeat case 03. Starter meshes approximate visible masses and are not surveyed or official building models. The project takes methodological inspiration from [AA-3D](https://artificialanalysis.ai/methodology/aa-3d) and is independently developed.
