# 运行手册 · 0.1

[项目首页](README.md)　[设计文档](DESIGN.md)　[输入清单](catalog.json)　[发布摘要](release.csv)

本版把建模、复渲、评委和计分分开。脚本不自动调用参测模型和裁判，不上传数据，不消耗 API 额度。0.2 的成对评委输出与单作品计分结构不同。

## 准备题包

在仓库根目录运行。Python 3.10+ 即可。为了固定题集，可先设置环境变量。全量本地环境可指定 `full24-v1`，缺少任何一张实拍时会拒绝启动全量版。不指定时，有齐 72 张使用 full24-v1，否则使用 public22-v1。

~~~sh
export ARCHREPRO_SUITE=public22-v1
python3 pack.py --public-zip
python3 score.py report
python3 gallery.py
python3 test_bench.py
python3 score.py check demo/example.json
~~~

- `--public-zip` 额外生成 `packs/ArchReproBench-public22-v1.zip`。整包仅供组织方使用，内含 44 份单题包、22 份裁判提示词、公开版校验清单和署名。即使在本地全量题集上执行，整包也只按公开题目清单选取文件。请勿直接分发本地 `packs/` 目录。
- `pack.py` 在 `packs/` 写入同号配对 ZIP 并逐份读回，核对照片、白模、裁判提示词和归档摘要。切换题集时按 `manifest.csv` 选包，忽略本地留存的其他 ZIP。
- `score.py report` 生成当前题集的随机分配表、未填配置、明细和 `summary-题集名.csv`。`gallery.py` 同时生成 `index.html` 和带题集名称的入口，如 `index-public22-v1.html`。点击主图可核对完整构图、辅助图用途和原图尺寸。切换题集后重新运行上面命令。两个题集的私有记录隔离。
- `test_bench.py` 用临时目录验证正常记录、确认失败、重复记录、待复核、证据要求、轨道均分与配对差值。`check` 只核对格式和试算分数。示例粗模的 28.75 分只演示算式。
- 公开组以 [cases.tsv](cases.tsv) 中 public22-v1 列为准。未随库提供的图片须依据 [CREDITS.md](CREDITS.md) 独立取得使用权限，放入 `inputs/编号/` 并严格匹配 [catalog.json](catalog.json) 的文件名和 SHA-256。作品来源页不一定提供相同分辨率。缺图时可继续跑公开组，不用相似图冒充原图。
- [white.py](white.py) 为白模制作源文件。首次运行使用现成的白模。重新保存可能改变 Blender 文件字节，重建输入只在独立副本中进行。更换输入或检查点须更新题集版本，修改评测规则或预算须更新协议，两种情况都须重新生成匿名映射。
- 复开验证可执行 `blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P tools/verify_starters.py`。可选的界面检查需要 Node.js、playwright-core 和本地 Chrome。设置 `CHROME_PATH` 后执行 `node check.cjs`。

## 冻结配置与独立交付

1. 在 `private/题集名/settings.json` 记录三套实际模型版本、推理档位和框架、裁判快照、温度等配置、硬件与工具。首次计分前冻结。每次 1800 秒，统一会话策略和网络限制。每行一场，顺序见 `private/题集名/trials.csv`。代码中 Claude、Codex、Gemini 为初始标签。
2. 对每一行开一个独立隔离环境，仅提供该题 ZIP。统一启动指令为「阅读 TASK.md。只复刻 target.jpg 的全幅，ref1.jpg 和 ref2.jpg 用于核对建筑。独立完成并提交 scene.blend」。不可访问另一赛道、仓库、旧工程、内部映射、实拍以外的素材或裁判文件。记录耗时、用量和技术异常。
3. 在无个人凭据、无网络、有 CPU、内存和超时限制的环境复核外来工程。关闭 Blender 自动脚本不能取代环境隔离。只读挂载必要的评测脚本、题目输入和提交。检查照片投影、画面署名、外部资源和镜头替换。预检不覆盖所有作弊方式。
4. 下面命令中的 CASE 和 ID 来自该行 case 与 blind_id，保留题号前导零。SCENE 为已检查的提交路径，BLENDER 为 Blender 5.2.2 可执行文件路径。默认使用 CPU。使用一个全新的匿名输出目录。

~~~sh
"$BLENDER" -b --factory-startup --disable-autoexec --python-exit-code 1 \
  -P review.py -- "$CASE" "$SCENE" "blind/$ID"
~~~

可在本机用随库提供的场景验证复渲。该命令仅作演示，使用尚未存在的输出路径。

~~~sh
blender -b --factory-startup --disable-autoexec --python-exit-code 1 \
  -P review.py -- 03 demo/probe.blend work/review-03
~~~

## 七图盲评

固定使用可读图的同一裁判配置，逐项新开会话。只给匿名目录内 JUDGE.md 和七张图片。图片顺序为 target、ref1、ref2、main、clay、left、right。隐藏参测者、赛道、文件路径和其他评分。保存原始 JSON，遇到 INCOMPLETE、缺证据或复核标记时先独立复核。

VOTE 指向原始 JSON。SECONDS_USED 记录建模实际用时，USAGE 记录 token 用量或无法获取的原因。对每条只选择一种结案方式。

~~~sh
python3 score.py check "$VOTE"
python3 score.py record "$ID" "$VOTE" "$SCENE" --elapsed "$SECONDS_USED" --usage "$USAGE"
~~~

存在 review 项并经复查认可原分时，追加 `--resolution "具体复核依据"`。无有效成果或确认违规时改用下列命令，记为零分。环境故障和评委格式错误不得计作建模失败。

~~~sh
python3 score.py invalid "$ID" --reason "$REASON" --elapsed "$SECONDS_USED" --usage "$USAGE"
~~~

用 `python3 score.py report` 和 `python3 gallery.py` 刷新汇总及网页。各题等权。每组全部结案才显示该组均值，每个配置两组全部结案才公布同楼平均增益。区分无效零分和未运行的空值。保留 `private/`、原始工程、匿名证据和完整记录供追溯。

## 文件发布

发布时仅取清单内可分发文件。不要提交本地运行目录、ZIP、账号信息、未授权实拍、原始日志或包含身份映射的文件。重新导出的 .blend 可能包含本机文件浏览器路径，提交前需检查。可在含 Git 和 zstd 的环境使用 `python3 tools/audit_release.py` 核对 Git 索引及文件字节。
