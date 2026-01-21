# 文档导航（docs/）

这个目录主要放**研究调研、阶段日志、方案记录**。为了避免 V1/V2 混在一起导致“找入口困难”，建议按下面顺序阅读。

## 推荐阅读顺序

- **Phase 2（装配体 V2 实现）主文档**：仓库根目录的 `README_PHASE2.md`
- **Phase 1（单零件生成）阶段记录**：
  - `2-阶段一：基于 LLM 的参数化零件代码生成 (The Baseline)/工作概览.md`
  - `2-阶段一：基于 LLM 的参数化零件代码生成 (The Baseline)/1月11日开发记录.md`
  - `2-阶段一：基于 LLM 的参数化零件代码生成 (The Baseline)/1月12日开发记录.md`
- **装配体方向调研**：
  - `1-生成装配体调研/做生成装配体需要做的事.md`
  - `1-生成装配体调研/也许可行的科研方向.md`
- **Diffusion 相关（早期否决路线的记录）**：
  - `0-Diffusion Model学习/`

## 关于“V1 / V2 混杂”的说明

`docs/2-阶段一.../1月11日开发记录.md` 里包含了你在 1 月 11 日阶段对装配体的早期设想与原型（V1）的记录，而 1 月 19 日的 V2 实现已经落到仓库根目录的：

- `assembly_schema.py`
- `assembly_solver_v2.py`
- `generate_assembly_data_v2.py`
- `data_generation/*_dataset_assembly_v2.jsonl`
- `tests/`
- `README_PHASE2.md`（中文）

因此：
- **想跑通当前系统**：请以根目录 `README.md` / `README_PHASE2.md` 为准。
- **想回溯演进过程**：再看 `docs/` 里的日志与调研材料。

