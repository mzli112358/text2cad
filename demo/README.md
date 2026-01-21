# Text-to-CAD Assembly Demo

一个独立的演示系统，用于对比本地微调模型（DeepSeek-6.7B）和API模型（Qwen3-30B）在CAD装配体生成任务上的表现。

## 功能特性

- 🎨 **左右分栏布局**：左侧30%用于输入和样例，右侧70%显示两个3D模型对比
- 🔄 **双模型对比**：同时调用本地模型和API模型生成装配体
- 📦 **3D可视化**：使用Three.js实时渲染glTF格式的装配体模型
- 📝 **提示词样例**：从测试数据集中自动加载20个提示词样例，点击即可使用
- ⚡ **实时生成**：输入提示词后，两个模型并行生成，结果实时显示

## 系统要求

- Python 3.8+
- CUDA支持的GPU（用于本地模型推理）
- 已安装项目依赖（见主项目README）

## 安装步骤

1. **确保模型文件就绪**：
   - 基础模型：`models/deepseek-coder-6.7b-instruct/`
   - LoRA适配器：`checkpoints/phase2/v3/final_adapter/`

2. **配置API（可选）**：
   - 如果需要使用API模型对比，请复制 `api_config.yaml.example` 到项目根目录
   - 重命名为 `api_config.yaml` 并填入你的API密钥
   - 如果未配置，API模型将显示"不可用"

3. **安装Flask（如果未安装）**：
   ```bash
   pip install flask flask-cors
   ```

## 运行演示

```bash
cd demo
python app.py
```

然后在浏览器中打开：http://127.0.0.1:5000

## 使用说明

1. **输入提示词**：
   - 在左侧输入框中输入自然语言描述，例如：
     - `"Generate assembly: 20mm shaft (100mm long) with hub coaxially mounted"`
     - `"设计轴-轮毂装配：轴直径30mm长94mm，轮毂coaxially mounted"`

2. **使用样例**：
   - 点击左侧下方的任意提示词样例，会自动填入输入框并触发生成

3. **查看结果**：
   - 右侧会同时显示两个3D模型：
     - 左侧：本地模型（DeepSeek-6.7B）生成的结果
     - 右侧：API模型（Qwen3-30B）生成的结果
   - 可以用鼠标拖拽旋转视角，滚轮缩放

4. **状态指示**：
   - 顶部状态栏显示两个模型的生成状态：
     - 🟠 橙色（闪烁）：生成中
     - 🟢 绿色：成功
     - 🔴 红色：失败

## 文件结构

```
demo/
├── app.py              # Flask后端服务器
├── templates/
│   └── index.html      # 前端HTML页面
├── static/
│   └── gltf/           # 生成的glTF文件存储目录
└── README.md           # 本文件
```

## 技术栈

- **后端**：Flask + Python
- **前端**：HTML + CSS + JavaScript + Three.js
- **模型**：
  - 本地：DeepSeek Coder 6.7B + LoRA微调
  - API：Qwen3-30B（通过OpenRouter API）
- **3D格式**：glTF（通过CadQuery生成）

## 故障排除

### 本地模型加载失败
- 检查模型路径是否正确：`models/deepseek-coder-6.7b-instruct/`
- 检查LoRA适配器路径：`checkpoints/phase2/v3/final_adapter/`
- 确保有足够的GPU显存（至少16GB推荐）

### API模型不可用
- 检查 `api_config.yaml` 是否存在且配置正确
- 检查API密钥是否有效
- 查看控制台错误信息

### glTF加载失败
- 检查生成的JSON是否有效
- 查看控制台日志了解详细错误
- 确保CadQuery和依赖库已正确安装

## 注意事项

- 首次运行会加载本地模型，可能需要1-2分钟
- 模型加载后会常驻内存，关闭服务器才会释放
- 生成的glTF文件会保存在 `static/gltf/` 目录，可以手动清理

## 开发说明

如果需要修改前端样式或功能：
- 编辑 `templates/index.html`
- 修改CSS样式在 `<style>` 标签中
- 修改JavaScript逻辑在 `<script>` 标签中

如果需要修改后端逻辑：
- 编辑 `app.py`
- 主要函数：
  - `generate_with_local_model()`: 本地模型生成
  - `generate_with_api_model()`: API模型生成
  - `json_to_gltf()`: JSON转glTF

## 许可证

与主项目保持一致。
