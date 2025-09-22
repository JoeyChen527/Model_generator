import numpy as np
import config_cylinder as config

# --- 贝塞尔曲线核心逻辑 ---

def _cubic_bezier_func(t, p0, p1, p2, p3):
    """根据给定的t值(0-1)和四个控制点，计算三次贝塞尔曲线上的点。"""
    p0, p1, p2, p3 = np.array(p0), np.array(p1), np.array(p2), np.array(p3)
    if isinstance(t, np.ndarray):
        t = t[:, np.newaxis]
    u = 1 - t
    points = u**3 * p0 + 3 * u**2 * t * p1 + 3 * u * t**2 * p2 + t**3 * p3
    return points

def _generate_points_for_multi_bezier(segments, points_per_segment=200):
    """为一系列顺序连接的三次贝塞尔曲线生成点。"""
    all_points = []
    for i, segment_points in enumerate(segments):
        p0, p1, p2, p3 = segment_points
        t_values = np.linspace(0, 1, points_per_segment)
        
        if i > 0: # 跳过重复的连接点
            t_values = t_values[1:]

        segment_coords = _cubic_bezier_func(t_values, p0, p1, p2, p3)
        all_points.append(segment_coords)
        
    return np.concatenate(all_points)

def _generate_closed_bezier_curve_2d(points, points_per_segment=200):
    """
    从控制点列表生成闭合的三次贝塞尔曲线。
    点P0, P1, ..., Pn-1的数量必须是3的倍数。
    曲线段为 (P0,P1,P2,P3), (P3,P4,P5,P6), ..., (Pn-3,Pn-2,Pn-1,P0)。
    """
    num_points = len(points)
    if num_points < 3 or num_points % 3 != 0:
        raise ValueError(
            f"对于闭合贝塞尔曲线，控制点数量必须是3的倍数，但得到 {num_points}。"
        )

    num_segments = num_points // 3
    segments = []
    for i in range(num_segments):
        p0 = points[3 * i]
        p1 = points[3 * i + 1]
        p2 = points[3 * i + 2]
        p3 = points[(3 * (i + 1)) % num_points]
        segments.append((p0, p1, p2, p3))
    
    return _generate_points_for_multi_bezier(segments, points_per_segment)

# --- 2D形状处理核心逻辑 ---

def _find_y_intersections(x_target, boundary_points):
    """
    为给定的x坐标，通过遍历所有边界线段并进行线性插值，找到所有相交点的y坐标。
    这个方法比基于离散点的查找更精确。
    """
    y_intersections = []
    
    # 将闭合曲线的第一个点附加到末尾，以方便地遍历所有线段
    closed_boundary_points = np.vstack([boundary_points, boundary_points[0]])
    
    x_coords = closed_boundary_points[:, 0]
    y_coords = closed_boundary_points[:, 1]
    
    # 使用矢量化操作查找所有与垂直扫描线相交的线段
    # 条件：线段的两个端点的x坐标一个小于等于x_target，一个大于x_target（或反之）
    indices = np.where(
        ((x_coords[:-1] <= x_target) & (x_coords[1:] > x_target)) |
        ((x_coords[:-1] > x_target) & (x_coords[1:] <= x_target))
    )[0]
    
    # 对所有找到的线段进行线性插值
    for i in indices:
        x1, y1 = x_coords[i], y_coords[i]
        x2, y2 = x_coords[i+1], y_coords[i+1]
        
        # 避免除以零（理论上不太可能，因为上面的where条件已经排除了垂直线）
        if abs(x2 - x1) > 1e-9:
            y_val = y1 + (y2 - y1) * (x_target - x1) / (x2 - x1)
            y_intersections.append(y_val)
            
    return sorted(list(set(y_intersections)))

def _point_in_polygon_2d(point, boundary_points):
    """
    使用扫描线插值算法判断点是否在2D多边形内部。
    """
    x, y = point
    
    # 1. 快速边界框检查，排除明显在外部的点
    x_min, y_min = np.min(boundary_points, axis=0)
    x_max, y_max = np.max(boundary_points, axis=0)
    if not (x_min <= x <= x_max and y_min <= y <= y_max):
        return False
        
    # 2. 查找在x点处的所有y方向的边界
    y_intersections = _find_y_intersections(x, boundary_points)
    
    # 3. 检查点y是否位于某对(y_min, y_max)内部
    #    通过计算点y上方的交点数量来判断，奇数则在内部
    crossings = 0
    for y_intersect in y_intersections:
        if y < y_intersect:
            crossings += 1
            
    return crossings % 2 == 1

# --- 几何数据缓存与柱子管理逻辑 ---

# 缓存已生成的几何数据，以柱子索引为键
_GEOMETRY_CACHE = {}

def _generate_geometry_for_period(period_index, points_per_segment=200):
    """
    为指定的周期索引生成一个独特的几何形状。
    通过对基础控制点应用确定性的随机扰动来实现形状变化。
    """
    # 1. 从config获取基础坐标点，并引入基于周期索引的变化
    # 每个周期索引使用不同的随机种子

    if period_index >= 0:
        seed = int(2 * period_index)
    else:
        seed = int(2 * abs(period_index) - 1)
    
    rng = np.random.default_rng(seed=seed)
    base_points = np.array(config.scaled_control_points)

    # 引入形状变化
    if period_index == 0:
        # 周期0作为基准模型，不引入随机扰动
        variation_magnitude = 0.0
    else:
        # 其他周期则根据配置引入随机扰动
        variation_magnitude = getattr(config, 'variation_magnitude', 0.0)
    
    variation = rng.normal(loc=0.0, scale=variation_magnitude, size=base_points.shape)

    # 仅对非端点的控制点应用扰动，以理论上更好地保持周期之间的连接性
    # (p0, p1, p2, p3), (p3, p4, p5, p6), ... p1,p2,p4,p5等是内部点
    non_endpoint_indices = [i for i in range(len(base_points)) if i % 3 != 0]
    mask = np.zeros_like(base_points)
    if non_endpoint_indices:
        mask[non_endpoint_indices, :] = 1
    variation *= mask

    relative_points_np = base_points + variation
    relative_points = relative_points_np.tolist()

    # 2. 生成插值后的形状边界
    interpolated_boundary = _generate_closed_bezier_curve_2d(relative_points)
    
    # 计算形状的边界框
    x_min, x_max = np.min(interpolated_boundary[:, 0]), np.max(interpolated_boundary[:, 0])
    y_min, y_max = np.min(interpolated_boundary[:, 1]), np.max(interpolated_boundary[:, 1])
    shape_bbox = (x_min, x_max, y_min, y_max)
    
    # 返回所有生成的几何数据
    return {
        "control_points": relative_points,
        "boundary_points": interpolated_boundary,
        "bbox": shape_bbox,
    }

def _get_geometry_data(period_index):
    """
    管理缓存，按需为柱子生成几何数据。
    如果请求的柱子数据已存在，则直接返回；否则，先生成再返回。
    """
    global _GEOMETRY_CACHE
    if period_index not in _GEOMETRY_CACHE:
        _GEOMETRY_CACHE[period_index] = _generate_geometry_for_period(period_index)
    return _GEOMETRY_CACHE[period_index]

# --- 柱子定位与网格管理 ---

def get_cylinder_centers():
    """获取六方排列的柱子中心坐标。
    Returns:
        tuple: (positions_list, num_rows)
    """
    positions = []
    dx = config.hex_dx
    dy = config.hex_dy
    nx = int(config.X_box / dx) + 1  # x方向点数
    ny = int(config.Y_box / dy) + 1  # y方向行数
    x0 = -config.X_box / 2
    y0 = -config.Y_box / 2
    
    for j in range(ny):
        y = y0 + j * dy
        for i in range(nx):
            x = x0 + i * dx
            if j % 2 == 1:  # 奇数行偏移
                x += dx / 2
            if (x <= config.X_box / 2) and (y <= config.Y_box / 2):
                positions.append((x, y))
    
    return positions, ny

# --- 公共API函数 ---

def get_shape_x_bounds(period_index, center_x, center_y):
    """
    获取指定柱子形状的 x 坐标边界（世界坐标系）。
    """
    geometry_data = _get_geometry_data(period_index)
    boundary_points = geometry_data["boundary_points"]
    
    # 边界点是局部坐标 (以0,0为中心)
    local_x_min = np.min(boundary_points[:, 0])
    local_x_max = np.max(boundary_points[:, 0])
    
    # 转换到世界坐标
    world_x_min = local_x_min + center_x
    world_x_max = local_x_max + center_x
    
    return (world_x_min, world_x_max)

def get_y_intersections_for_x(x, period_index, center_x, center_y, z):
    """
    对于给定的世界坐标x，找到其与指定柱子在特定z高度下边界相交的所有y坐标。
    形状会根据z值进行缩放和旋转。
    超出仿真盒子边界的交点会被截断到边界上。
    """
    geometry_data = _get_geometry_data(period_index)
    boundary_points = geometry_data["boundary_points"]
    
    # 1. 根据z坐标计算变换参数
    # 将z坐标归一化到[0, 1]范围，0代表基底底部，1代表顶部
    if config.H > 1e-9:
        normalized_height = max(0, min(1, (z - config.z_min_substrate) / config.H))
    else:
        normalized_height = 0
    
    # 示例变换：从底部(100%)线性缩小到顶部(60%)
    scale_factor = 1.0 - config.taper_factor * normalized_height
    
    # 示例变换：从底部(0度)线性旋转到顶部(0度)
    angle_rad = 0 * np.pi / 180 * normalized_height

    # 2. 对局部坐标系下的边界点应用变换
    # 首先应用缩放
    transformed_points = boundary_points * scale_factor
    
    # 然后应用旋转
    if abs(angle_rad) > 1e-9:
        cos_a = np.cos(angle_rad)
        sin_a = np.sin(angle_rad)
        # 定义旋转矩阵并应用
        rotation_matrix = np.array([[cos_a, -sin_a], [sin_a, cos_a]])
        transformed_points = np.dot(transformed_points, rotation_matrix.T)

    # 3. 将世界坐标x转换为形状的局部坐标
    local_x = x - center_x
    
    # 4. 在变换后的局部坐标系中查找交点
    local_y_intersections = _find_y_intersections(local_x, transformed_points)
    
    # 将找到的局部y坐标转换回世界坐标
    world_y_intersections = [y + center_y for y in local_y_intersections]
    
    # 将交点限制在仿真盒子的y边界内，并添加边界点
    clipped_intersections = []
    
    # 添加所有在边界内的原始交点
    for y in world_y_intersections:
        if config.y_min_substrate <= y <= config.y_max_substrate:
            clipped_intersections.append(y)
    
    # 如果形状跨越了边界，需要添加边界点作为新的交点
    if world_y_intersections:
        y_min_shape = min(world_y_intersections)
        y_max_shape = max(world_y_intersections)
        
        # 如果形状跨越了下边界
        if y_min_shape < config.y_min_substrate < y_max_shape:
            clipped_intersections.append(config.y_min_substrate)
        
        # 如果形状跨越了上边界
        if y_min_shape < config.y_max_substrate < y_max_shape:
            clipped_intersections.append(config.y_max_substrate)
    
    return sorted(list(set(clipped_intersections)))

# --- 体积计算函数 ---

def calculate_cylinder_volume_in_range(z_start, z_end):
    """
    通过积分计算所有柱子在指定z高度范围内的精确体积。
    该方法考虑了柱子随高度变化的缩放。
    
    Args:
        z_start (float): 积分起始高度
        z_end (float): 积分结束高度

    Returns:
        float: 柱子在该区间的总体积
    """
    cylinder_centers, _ = get_cylinder_centers()
    if not cylinder_centers:
        return 0.0

    # 1. 计算单个柱子的基础横截面积 (z=z_min_substrate)
    geometry_data = _get_geometry_data(0)
    boundary_points = geometry_data["boundary_points"]
    
    def polygon_area(vertices):
        x = vertices[:, 0]
        y = vertices[:, 1]
        return 0.5 * abs(sum(x[i] * y[i+1] - x[i+1] * y[i] for i in range(-1, len(x)-1)))

    base_area = polygon_area(boundary_points)
    
    # 2. 对面积缩放函数进行积分
    k = config.taper_factor # 从配置中读取锥度系数
    # 缩放因子函数: scale(z) = 1.0 - k * (z - z_min) / H
    # 面积函数: area(z) = base_area * scale(z)^2
    z_min = config.z_min_substrate
    H = config.H
    
    if H <= 1e-9:
        # 如果柱子高度为零或负，体积为零
        return 0.0

    # 积分原函数: F(z) = ∫ area(z) dz
    # 换元: u = (z - z_min) / H  => dz = H du
    # ∫ base_area * (1 - k*u)^2 * H du = base_area * H * [-(1 - k*u)^3 / (3*k)]
    
    def get_integral_value(z):
        """根据体积积分的原函数计算在特定z值的积分结果"""
        # 将z限制在柱子的高度范围内 [z_min, z_min + H]
        z_clamped = max(z_min, min(z_min + H, z))
        u = (z_clamped - z_min) / H
        
        if abs(k) < 1e-9: # k=0, 表示为直柱
            integral_val = u
        else: # k!=0, 表示为锥台
            integral_val = -(1 - k * u)**3 / (3 * k)
        
        return base_area * H * integral_val

    volume = get_integral_value(z_end) - get_integral_value(z_start)
    
    return volume * len(cylinder_centers)


def calculate_cylinder_volume():
    """
    计算所有柱子的总体积。
    现在调用新的积分函数以获得更精确的结果。
    """
    return calculate_cylinder_volume_in_range(
        config.z_min_substrate, config.z_min_substrate + config.H
    )

def get_final_geometry_data(period_index=0):
    """
    为绘图脚本等外部工具提供指定柱子的最终几何数据。
    默认返回第一个柱子 (index=0) 的数据。
    """
    geometry_data = _get_geometry_data(period_index)
    cylinder_centers, _ = get_cylinder_centers()
    
    if 0 <= period_index < len(cylinder_centers):
        center_x, center_y = cylinder_centers[period_index]
        boundary_points = geometry_data["boundary_points"]
        translated_boundary = boundary_points + np.array([center_x, center_y])
        
        return {
            "control_points": geometry_data["control_points"],
            "boundary_points": translated_boundary,
            "center": (center_x, center_y),
            "bbox": geometry_data["bbox"]
        }
    else:
        return {
            "control_points": [],
            "boundary_points": np.array([]),
            "center": (0, 0),
            "bbox": (0, 0, 0, 0)
        } 