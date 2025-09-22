import numpy as np
import os

# 单位距离（基准长度）
r0 = 1.0

# 周期
L0 = 9.8
Ls = 2 * L0

# 高度参数
H = 0.3 * L0       # 圆柱高度
dh = 0 * L0    # 圆柱高度与基底高度差
h = H - dh       # 基底高度

# 锥度系数，决定柱子从底部到顶部的收缩程度
# taper_factor = 0.0 -> 直柱
# taper_factor = 0.4 -> 顶部线性尺寸(如半径)是底部的 (1-0.4)*100% = 60%
taper_factor = 0.0

# 珠子属性参数
M = 1.0
D = 0.58 * r0
bond_length = 0.75 * r0
particle_density = 6.0

# 膜厚
h_BCP = 1.25 * L0

# 盒子大小
X_box = 4 * L0
Y_box = 4 * np.sqrt(3) * L0
Z_box = 5 * L0

# 盒子边界
x_min, x_max = -X_box / 2, X_box / 2
y_min, y_max = -Y_box / 2, Y_box / 2
z_min, z_max = -Z_box / 2, Z_box / 2

# 基底区域边界（非图案化区域）
x_min_substrate, x_max_substrate = x_min, x_max
y_min_substrate, y_max_substrate = y_min, y_max
z_min_substrate, z_max_substrate = z_min, z_min + h

# BCP中 A 和 B 珠个数
NA = 5
NB = 15
N = NA + NB

# 模板中组分 C 体积分数
f_r1 = 0.5  # 非图案化区域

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
    file_path = os.path.join(script_dir, 'data', 'model_cylinder.txt')
    
    with open(file_path, 'r') as f:
        for line in f:
            line = line.strip()
            # 跳过空行或注释行
            if not line or line.startswith('#'):
                continue

            parts = line.split()
        # 解析点坐标：期望格式为 "P_id x_val y_val"
            if len(parts) >= 3 and parts[0].startswith('P'):
                x_norm = float(parts[1])
                z_norm = float(parts[2])
                _normalized_points_raw.append((x_norm, z_norm))
                
except FileNotFoundError:
    raise RuntimeError("配置错误：未找到'model_cylinder.txt'文件。此文件是生成几何形状所必需的。")
except (ValueError, IndexError):
    raise RuntimeError("配置错误：'model_cylinder.txt'格式无效。请确保文件格式为 'P_id x_val y_val'。")

# --- 步骤2：定义目标物理尺寸 ---
# 这是缩放后特征的目标物理宽度（对应于原来的bottom_cd）
target_shape_size = 0.8 * L0

# --- 步骤3：归一化、缩放和居中点（在相对坐标系中） ---
_raw_points_np = np.array(_normalized_points_raw)

# XY轴居中处理
_x_center_raw = np.mean(_raw_points_np[:, 0])
_y_center_raw = np.mean(_raw_points_np[:, 1])
_raw_points_np[:, 0] -= _x_center_raw
_raw_points_np[:, 1] -= _y_center_raw

# 统一缩放
_x_range = np.max(_raw_points_np[:, 0]) - np.min(_raw_points_np[:, 0])
_y_range = np.max(_raw_points_np[:, 1]) - np.min(_raw_points_np[:, 1])
_feature_range = max(_x_range, _y_range)
if _feature_range == 0:
    raise RuntimeError("配置错误：所有控制点具有相同的XY坐标，无法缩放。")
_scale_factor = target_shape_size / _feature_range
_scaled_points_np = _raw_points_np * _scale_factor

# --- 步骤4：为几何模块暴露最终处理的数据 ---
# 这些是最终的、缩放后的点，处于以(0,0)为中心的相对坐标系中
scaled_control_points = [tuple(p) for p in _scaled_points_np]

# 动态确定段数 - 对于闭合曲线，需要确保点数是3的倍数
if len(scaled_control_points) < 4 or len(scaled_control_points) % 3 != 0:
    raise RuntimeError(f"控制点数量（{len(scaled_control_points)}）无效。对于闭合贝塞尔曲线，必须是3的倍数。")
hex_dx = Ls
hex_dy = np.sqrt(3) * Ls / 2
