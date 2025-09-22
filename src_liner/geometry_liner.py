import numpy as np
import config_liner as config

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

# --- 几何数据缓存与最终定位逻辑 ---

# 缓存已生成的几何数据，以周期索引为键
# 为每个周期的几何形状添加随机扰动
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
        # 周期为0时，作为基准模型，不引入随机扰动
        variation_magnitude = 0.0
    else:
        # 其他周期则根据配置引入随机扰动
        variation_magnitude = getattr(config, 'variation_magnitude', 0.0)  # 如果未设置，则无变化
    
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

    # 缓存当前这个独特图案的X轴范围
    base_curve_x_range = (np.min(relative_points_np[:, 0]), np.max(relative_points_np[:, 0]))

    # 2. 初步定位：将形状的最低锚点放置在基底表面
    positioned_points_initial = [(p[0], p[1] + config.z_min_substrate) for p in relative_points]

    # 3. 生成临时曲线，以执行"防下垂"校准
    num_segments = config.num_bezier_segments
    bezier_segments_initial = []
    for i in range(num_segments):
        p0_idx, p1_idx, p2_idx, p3_idx = 3 * i, 3 * i + 1, 3 * i + 2, 3 * i + 3
        segment = (
            positioned_points_initial[p0_idx],
            positioned_points_initial[p1_idx],
            positioned_points_initial[p2_idx],
            positioned_points_initial[p3_idx]
        )
        bezier_segments_initial.append(segment)

    curve_points_initial = _generate_points_for_multi_bezier(bezier_segments_initial, points_per_segment)
    
    # 4. 计算并应用最终的高度校正偏移
    true_min_z = np.min(curve_points_initial[:, 1])
    z_offset = config.z_min_substrate - true_min_z
    
    # 5. 生成并缓存所有最终的、权威的几何数据
    final_control_points = [(p[0], p[1] + z_offset) for p in positioned_points_initial]
    
    final_curve_points = curve_points_initial
    final_curve_points[:, 1] += z_offset
    lut = final_curve_points.T  # 形状变为 (2, N)，方便访问 x 和 z
    
    peak_z = np.max(final_curve_points[:, 1])
    
    # 返回所有生成的几何数据
    return {
        "final_control_points": final_control_points,
        "lut": lut,
        "peak_z": peak_z,
        "base_curve_x_range": base_curve_x_range,
    }

def _get_geometry_data(period_index):
    """
    管理缓存，按需为周期生成几何数据。
    如果请求的周期数据已存在，则直接返回；否则，先生成再返回。
    """
    global _GEOMETRY_CACHE
    if period_index not in _GEOMETRY_CACHE:
        _GEOMETRY_CACHE[period_index] = _generate_geometry_for_period(period_index)
    return _GEOMETRY_CACHE[period_index]

# --- 公共API函数 ---

def get_periodic_z_boundary(x):
    """
    计算具有周期性（且每个周期形状可能不同）的表面上任意x点的所有z边界。
    """
    period = config.Ls
    
    # 1. 确定 x 属于哪个周期 (哪个重复单元)
    period_index = np.round(x / period)
    
    # 2. 获取该周期的特定几何数据（如果不存在则生成）
    geometry_data = _get_geometry_data(period_index)
    lut = geometry_data["lut"]
    x_range = geometry_data["base_curve_x_range"]
    
    # 3. 将全局x坐标转换到该周期图案的局部坐标系中
    period_center_x = period_index * period
    x_local = x - period_center_x
    
    # 4. 在局部坐标系中进行查找和插值
    if x_range[0] <= x_local <= x_range[1]:
        x_coords = lut[0]
        z_coords = lut[1]
        
        # 查找x_local落在哪个或哪些线段上
        indices = np.where((x_coords[:-1] <= x_local) & (x_coords[1:] >= x_local) |
                           (x_coords[:-1] >= x_local) & (x_coords[1:] <= x_local))

        z_values_at_x = []
        if indices[0].size > 0:
            # 对于找到的每个线段，进行线性插值
            for i in indices[0]:
                x1, z1 = x_coords[i], z_coords[i]
                x2, z2 = x_coords[i+1], z_coords[i+1]
                if abs(x2 - x1) > 1e-9:  # 避免除以零
                    z_val = z1 + (z2 - z1) * (x_local - x1) / (x2 - x1)
                    z_values_at_x.append(z_val)
        
        # 使用set去重后排序，确保返回唯一的、有序的边界
        return sorted(list(set(z_values_at_x)))

    else:
        # 如果x在周期性图案之间的平坦区域，则没有边界
        return []

def get_final_geometry_data(period_index=0):
    """
    为绘图脚本等外部工具提供指定周期的最终几何数据。
    默认返回第一个周期 (index=0) 的数据。
    """
    geometry_data = _get_geometry_data(period_index)
    return {
        "control_points": geometry_data["final_control_points"],
        "curve_points": geometry_data["lut"].T,
        "peak_z": geometry_data["peak_z"]
    }

def get_period_indices_range(config_obj):
    """
    根据给定的配置，计算有效的周期索引范围。
    
    Args:
        config_obj: 包含模拟参数的配置模块。
        
    Returns:
        tuple: (min_index, max_index)，表示有效的周期索引范围。
    """
    if not hasattr(config_obj, 'Ls') or config_obj.Ls <= 0:
        return 0, 0

    x_min = config_obj.x_min_substrate
    x_max = config_obj.x_max_substrate
    
    min_index = int(np.floor(x_min / config_obj.Ls))
    max_index = int(np.ceil(x_max / config_obj.Ls))
    
    return min_index, max_index