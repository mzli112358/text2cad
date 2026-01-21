# 评测进行中

**开始时间：** 2026年1月19日 16:40（估计）

---

## 🔄 当前状态

**状态：** 正在运行

**配置：**
- 测试样本：400 个
- 模型：checkpoints_assembly/final_adapter/
- 评测级别：4 级（Syntax, Execution, Constraint, Full）

**当前进度：**
```
已完成：2/400 样本 (0.5%)
速度：~12 秒/样本
预计总时间：~80 分钟
```

---

## 📊 评测流程

每个样本经过以下步骤：

1. **生成 JSON** - 使用训练好的模型生成装配体 JSON
2. **Level 1 检查** - 验证 JSON 语法
3. **Level 2 检查** - 验证零件代码可执行
4. **Level 3 检查** - 验证约束可求解
5. **Level 4 统计** - 全部通过则标记为完全正确

---

## ⏱️ 时间估算

### 当前速度
- 第 1 个样本：12.54 秒
- 第 2 个样本：11.74 秒
- 平均速度：~12 秒/样本

### 完成时间预估
```
总样本：400
每样本：12 秒
总时间：400 × 12 = 4800 秒 ≈ 80 分钟

预计完成时间：约 18:00
```

---

## 📈 预期结果

基于训练质量（Loss 0.02），预期通过率：

| Level | 指标 | 目标 | 预期 |
|-------|------|------|------|
| 1 | Syntax Validity | >90% | 90-95% |
| 2 | Execution Validity | >85% | 85-90% |
| 3 | Constraint Satisfaction | >85% | 80-90% |
| 4 | Full Correctness | >70% | 70-80% |

---

## 💾 输出文件

评测完成后将生成：

```
evaluation_results/
├── evaluation_YYYYMMDD_HHMMSS.json  - 详细结果
└── failures_YYYYMMDD_HHMMSS.json    - 失败分析
```

---

## 📝 监控方式

### 实时查看进度
```bash
type "C:\Users\bnbu2025\AppData\Local\Temp\claude\E--Text-to-CadQuery\tasks\b024319.output"
```

### 查看最新状态
```bash
# 查看最后几行
tail -50 "C:\Users\bnbu2025\AppData\Local\Temp\claude\E--Text-to-CadQuery\tasks\b024319.output"
```

---

## ⚠️ 注意事项

1. **不要关闭终端** - 评测在后台运行
2. **不要休眠电脑** - 可能中断评测
3. **GPU 使用率** - 应该保持在 50-80%
4. **磁盘空间** - 结果文件约 10-20 MB

---

## 🎯 下一步

评测完成后将：

1. **生成评测报告** - 详细的 JSON 结果
2. **分析失败案例** - 按级别分类
3. **统计通过率** - 四个级别的通过率
4. **创建总结文档** - Phase 2 完整总结

---

**状态：** 评测进行中... 请耐心等待约 80 分钟 ⏳

---

**最后更新：** 自动更新中...
