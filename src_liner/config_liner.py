import numpy as np
import os

# 单位距离（基准长度）
r0 = 1.0

# 周期
L0 = 10.06
Ls = 3 * L0

# 高度参数
h = 0.2 * L0    # 基底高度

# 珠子属性参数
M = 1.0
D = 0.58 * r0
bond_length = 0.75 * r0
particle_density = 6.0

# 膜厚
h_BCP = 1.25 * L0

# 盒子大小
X_box = 6 * L0
Y_box = 6 * L0
Z_box = 5 * L0

# 图案断裂区域（沿Y轴）
enable_pattern_break = True   # 设置为 True 以启用断裂
y_break_start = -2 * L0       # 断裂区域的起始y坐标
y_break_end = 2 * L0          # 断裂区域的结束y坐标

# 指定需要断开的周期的索引列表。
# - 设置为 'all' 来断开所有周期的线条。
# - 设置为 [0, -1, 2] 这样的列表来断开特定周期的线条。
# - 设置为空列表 [] 来不断开任何线条。
break_period_indices = [0, -1]
# break_period_indices = [0, -1]

# 盒子边界
x_min, x_max = -X_box / 2, X_box / 2
y_min, y_max = -Y_box / 2, Y_box / 2
z_min = -Z_box / 2

# 基底区域边界（非图案化区域）
x_min_substrate, x_max_substrate = x_min, x_max
y_min_substrate, y_max_substrate = y_min, y_max
z_min_substrate, z_max_substrate = z_min, z_min + h

# BCP中 A 和 B 珠个数
NA = 10
NB = 10
N = NA + NB

# 模板中组分 C 体积分数
f_r1 = 0.32  # 非图案化区域

# 扰动参数
variation_magnitude = 0

# ======================================================================
#  从归一化坐标生成贝塞尔控制点
# ======================================================================

# --- 步骤1：从文件加载原始归一化点 ---
# 这部分从txt读取原始坐标
_normalized_points_raw = []
try:
    # 构造相对于项目根目录的绝对路径
    script_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    file_path = os.path.join(script_dir, 'data', 'model_liner.txt')
    
    with open(file_path, 'r') as f:
        for line in f:
            line = line.strip()
            # 跳过空行或注释行
            if not line or line.startswith('#'):
                continue
            
            parts = line.split()
            # 期望格式: P_id x_val z_val
            if len(parts) >= 3 and parts[0].startswith('P'):
                x_norm = float(parts[1])
                z_norm = float(parts[2])
                _normalized_points_raw.append((x_norm, z_norm))
                
except FileNotFoundError:
    raise RuntimeError("配置错误：未找到'model_liner.txt'文件。此文件是生成几何形状所必需的。")
except (ValueError, IndexError):
    raise RuntimeError("配置错误：'model_liner.txt'格式无效。请确保文件格式为 'P_id x_val z_val'。")

# --- 步骤2：定义目标物理尺寸 ---
# 这是缩放后特征的目标物理宽度
target_bottom_cd = 0.55 * L0

# --- 步骤3：归一化、缩放和居中点（在相对坐标系中） ---
_raw_points_np = np.array(_normalized_points_raw)

# X轴居中（基于第一个和最后一个点）
_x_center = (_raw_points_np[0, 0] + _raw_points_np[-1, 0]) / 2
_raw_points_np[:, 0] -= _x_center

# Z轴偏移（基于最低锚点）
_num_points = len(_raw_points_np)
_anchor_indices = [i for i in range(_num_points) if i % 3 == 0]
if not _anchor_indices:
    raise RuntimeError("配置错误：在控制点中未找到锚点（P0, P3, ...）。")
_z_min_ref = np.min(_raw_points_np[_anchor_indices, 1])
_raw_points_np[:, 1] -= _z_min_ref

# 统一缩放
_feature_width = np.max(_raw_points_np[:, 0]) - np.min(_raw_points_np[:, 0])
if _feature_width == 0:
    raise RuntimeError("配置错误：所有控制点具有相同的X坐标，无法缩放。")
_scale_factor = target_bottom_cd / _feature_width
_scaled_points_np = _raw_points_np * _scale_factor

# --- 步骤4：为几何模块暴露最终处理的数据 ---
# 这些是最终的、缩放后的点，但仍处于相对坐标系中
# 其中最低锚点在z=0，x中心在x=0
# 几何模块将负责最终定位和高度校正
scaled_control_points = [tuple(p) for p in _scaled_points_np]

# 动态确定段数
if len(scaled_control_points) < 4 or (len(scaled_control_points) - 1) % 3 != 0:
    raise RuntimeError(f"控制点数量（{len(scaled_control_points)}）无效。对于n>=1，必须是3n+1。")
num_bezier_segments = (len(scaled_control_points) - 1) // 3
