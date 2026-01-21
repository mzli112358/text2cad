# artifacts/（输出产物目录）

建议将运行脚本产生的导出文件统一放在这里，例如：

- `assembly_demo.step` / `assembly_demo.gltf`：V1 原型装配输出
- `test_assembly_v2.step` / `test_assembly_v2.gltf`：V2 求解器自检输出
- `verify_test.step`：Phase 1 数据验证输出
- `hello_world.step`：CadQuery hello world 输出

这样可以避免仓库根目录堆积大量二进制文件，影响浏览与版本管理。

