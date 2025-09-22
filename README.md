# 🔬 ModelGen-3D - 高级三维分子图案生成器

> 🧬 一个基于贝塞尔曲线的建模工具，用于为分子动力学模拟创建具有复杂微观结构的基底和嵌段共聚物（BCP）模型。

本项目内置了两套独立的建模引擎，以满足不同的研究需求：
- **Liner Engine**: 用于生成由贝塞尔曲线定义的周期性**线条图案**。
- **Cylinder Engine**: 用于生成由贝塞尔曲线定义的周期性**圆柱阵列**。

## ✨ 核心特性

### 通用特性
- **⚙️ 集中化配置**: 每个引擎的所有几何、分子和模拟参数均在各自的 `config_xxx.py` 文件中集中管理。
- **⚛️ 标准化输出**: 生成可直接用于耗散粒子动力学仿真软件的XML格式模型文件。

### 引擎 1: Liner Engine (线条图案)
- **✍️ 文本驱动**: 通过 `data/model_liner.txt` 文件定义贝塞尔控制点，生成单个线条引导模板的基本轮廓。
- **🔄 周期设置**: 以平移复制方式在XZ平面生成线条基座，在确保生成的线条图案在模拟盒子中无缝衔接。
- **💧 精确填充**: 采用奇偶规则与扫描线算法，精确填充由任意复杂曲线（包括悬垂结构）围成的区域。

### 引擎 2: Cylinder Engine (圆柱阵列)
- **✍️ 文本驱动**: 通过 `data/model_cylinder.txt` 文件定义贝塞尔控制点，生成单个圆柱引导模板的基本轮廓。
- **🔄 周期设置**: 以六方密排方式在XY平面生成圆柱基座，形成周期性阵列。
- **💧 统一填充**: 采用统一空间填充（体素化）算法处理边界，确保基底和圆柱之间无重叠。

## 📁 项目结构

```
Model_generator/
│
├── 🚀 main_liner.py                 # 🚀 线条生成主程序入口
├── 🚀 main_cylinder.py              # 🚀 圆柱生成主程序入口
│
├── src_liner/                        # 📦 (引擎1) 线条图案生成模块
│   ├── config_liner.py               # ⚙️ 线条图案的配置文件
│   ├── geometry_liner.py             # 📐 线条的几何计算模块
│   ├── substrate_liner.py            # 🏛️ 线条基底的生成模块
│   └── ...
│
├── src_cylinder/                     # 📦 (引擎2) 圆柱阵列生成模块
│   ├── config_cylinder.py            # ⚙️ 圆柱阵列的配置文件
│   ├── geometry_cylinder.py          # 📐 圆柱的几何计算模块
│   ├── substrate_cylinder.py         # 🏛️ 圆柱基底的生成模块
│   └── ...
│
├── static/                           # 📦 静态通用模块
│   ├── mol_generator.py              # ⚛️ 分子生成器核心 (共用)
│   └── ...
│
├── scripts/                          # 📊 可视化与工具脚本
│   ├── plot_liner.py                 # 📈 (引擎1) 2D线条轮廓预览脚本
│   └── plot_cylinder.py              # 📈 (引擎2) 2D圆柱轮廓预览脚本
│
├── data/                             # 📥 输入贝塞尔曲线控制点数据
│   └── model_liner.txt               # ✍️ (引擎1) 线条轮廓
│   └── model_cylinder.txt            # ✍️ (引擎2) 圆柱轮廓
│
└── output/                           # 📤 输出目录
    ├── liner_pattern_model.xml       # 📄 (引擎1) 生成的线条模型
    └── cylinder_pattern_model.xml    # 📄 (引擎2) 生成的圆柱模型
```

## 🚀 快速开始

---

### 🔬 工作流程 1: 生成线条图案 (Liner Engine)

#### 1. 定义 (Define)
- 编辑 `data/model_liner.txt` 文件，提供贝塞尔曲线的控制点。
- 打开 `src_liner/config_liner.py`，根据需要修改模拟参数。

#### 2. 验证 (Verify)
- （可选但推荐）运行可视化脚本来预览线条模型的形状及布局：
  ```bash
  python scripts/plot_liner.py
  ```
- 这会帮助你检查控制点、缩放和周期性设置是否正确。

#### 3. 生成 (Generate)
- 运行主程序，使用线条引擎 `main_liner.py`：
  ```bash
  python main.py --mode liner
  ```
- 生成的 `liner_pattern_model.xml` 文件将位于 `output/` 目录下。

---

### 🏛️ 工作流程 2: 生成圆柱阵列 (Cylinder Engine)

#### 1. 定义 (Define)
- 编辑 `data/model_cylinder.txt` 文件，提供贝塞尔曲线的控制点。
- 打开 `src_cylinder/config_cylinder.py`，根据需要修改模拟参数，如：
  - `hex_dx`, `hex_dy`: 控制圆柱的间距, 可控制生成六方密排结构、四方密排结构……

#### 2. 验证 (Verify)
- （可选但推荐）运行可视化脚本来预览圆柱模板形状及布局：
  ```bash
  python scripts/plot_cylinder.py
  ```
- 这会帮助你检查控制点、缩放和周期性设置是否正确。

#### 3. 生成 (Generate)
- 运行主程序，使用线条引擎 `main_cylinder.py`：
  ```bash
  python main.py --mode cylinder
  ```
- 生成的 `cylinder_pattern_model.xml` 文件将位于 `output/` 目录下。
