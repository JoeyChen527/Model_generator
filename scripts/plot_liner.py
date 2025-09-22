import sys
import os
import numpy as np
import matplotlib.pyplot as plt

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'src_liner')))
import config_liner as config

def cubic_bezier_func(t, p0, p1, p2, p3):
    """
    根据给定的t值(0-1)和四个控制点，计算三次贝塞尔曲线上的点。
    t: 可以是单个值或numpy数组
    p0, p1, p2, p3: 控制点, e.g., (x, z)
    """
    p0 = np.array(p0)
    p1 = np.array(p1)
    p2 = np.array(p2)
    p3 = np.array(p3)

    # 为了能处理numpy数组，需要重塑t
    if isinstance(t, np.ndarray):
        t = t[:, np.newaxis]
    
    u = 1 - t
    
    # 贝塞尔曲线公式
    points = u**3 * p0 + 3 * u**2 * t * p1 + 3 * u * t**2 * p2 + t**3 * p3
    
    if len(points.shape) > 1:
        return points[:, 0], points[:, 1]  # 返回 x, z 数组
    else:
        return points[0], points[1] # 返回单个 x, z

def generate_points_for_multi_bezier(segments, points_per_segment=200):
    """
    为一系列顺序连接的三次贝塞尔曲线生成点。
    segments: 一个列表，每个元素是一条曲线的4个控制点(p0, p1, p2, p3)。
              其中，前一条曲线的p3应与后一条曲线的p0相同。
    points_per_segment: 每条贝塞尔曲线段要生成的点数。
    """
    all_x_values = np.array([])
    all_z_values = np.array([])

    for i, segment_points in enumerate(segments):
        p0, p1, p2, p3 = segment_points
        # np.linspace的第三个参数是点的数量
        t_values = np.linspace(0, 1, points_per_segment)
        
        # 对于第二段及之后的曲线，我们跳过第一个点(t=0)，因为它与前一段的终点重复
        if i > 0:
            t_values = t_values[1:]

        x_segment, z_segment = cubic_bezier_func(t_values, p0, p1, p2, p3)
        
        all_x_values = np.concatenate([all_x_values, x_segment])
        all_z_values = np.concatenate([all_z_values, z_segment])
        
    return all_x_values, all_z_values

def main():
    # --- 直接使用config中已经处理好的控制点数据 ---
    print("使用config.py中已处理的控制点数据...")
    
    # 直接从config获取已经缩放和归一化的控制点
    # 这些点已经是相对坐标系统，最低锚点在z=0，x轴中心在x=0
    scaled_points = np.array(config.scaled_control_points)
    
    print(f"从config获取到 {len(scaled_points)} 个控制点")
    print(f"控制点X范围: [{np.min(scaled_points[:, 0]):.2f}, {np.max(scaled_points[:, 0]):.2f}]")
    print(f"控制点Z范围: [{np.min(scaled_points[:, 1]):.2f}, {np.max(scaled_points[:, 1]):.2f}]")

    # 步骤 1: 将缩放后的图案定位到模拟盒子中
    # 我们将其底部置于 z_min_substrate，X轴中心置于 x=0
    final_points = scaled_points.copy()
    final_points[:, 1] += config.z_min_substrate
    
    # 这是"初始"控制点，其最低锚点位于z_min_substrate
    initial_control_points = [tuple(p) for p in final_points]

    # 步骤 2: 从初始控制点生成完整曲线，以找到其真正的最低点
    num_segments = config.num_bezier_segments
    print(f"生成 {num_segments} 个贝塞尔曲线段")

    bezier_segments_initial = []
    for i in range(num_segments):
        p0_idx, p1_idx, p2_idx, p3_idx = 3 * i, 3 * i + 1, 3 * i + 2, 3 * i + 3
        segment = (
            initial_control_points[p0_idx],
            initial_control_points[p1_idx],
            initial_control_points[p2_idx],
            initial_control_points[p3_idx]
        )
        bezier_segments_initial.append(segment)
    
    x_values_initial, z_values_initial = generate_points_for_multi_bezier(bezier_segments_initial)

    # 步骤 3: 计算偏移量，确保曲线的绝对最低点是z_min_substrate
    true_min_z = np.min(z_values_initial)
    z_offset = config.z_min_substrate - true_min_z
    if abs(z_offset) > 1e-6: # 仅在需要时打印信息
        print(f"检测到曲线最低点为 {true_min_z:.2f}，将整体向上平移 {z_offset:.2f} 以对齐基底。")

    # 步骤 4: 应用最终偏移，得到最终的控制点和曲线
    control_points = [(p[0], p[1] + z_offset) for p in initial_control_points]
    x_values = x_values_initial
    z_values = z_values_initial + z_offset
    
    z_substrate_top = config.z_min_substrate + config.h
    
    peak_z = np.max(z_values)
    peak_x = x_values[np.argmax(z_values)]

    print(f"最终曲线峰值: x={peak_x:.2f}, z={peak_z:.2f}")
    print(f"基底顶部: z={z_substrate_top:.2f}")

    # --- 绘图逻辑 ---
    plt.figure(figsize=(8, 6))

    # 1. 优先填充整个基底为非图案化区域的颜色
    plt.fill_between([config.x_min_substrate, config.x_max_substrate],
                     z_substrate_top, config.z_min_substrate,
                     color='lightcoral', alpha=0.5, label='Non-patterned Area')

    # 2. 计算周期性复制的X轴偏移量
    period = 2 * config.L0
    offsets = [0]
    # 向右复制
    offset = period
    while (np.min(x_values) + offset) < config.x_max_substrate:
        offsets.append(offset)
        offset += period
    # 向左复制
    offset = -period
    while (np.max(x_values) + offset) > config.x_min_substrate:
        offsets.append(offset)
        offset -= period
    
    print(f"图案将在以下x轴偏移处进行周期性复制: {sorted(offsets)}")

    # 3. 循环绘制所有复制的图案
    for dx in sorted(offsets):
        is_central_pattern = (dx == 0)
        
        # 计算当前复制品的坐标
        shifted_x = x_values + dx
        shifted_points = [(p[0] + dx, p[1]) for p in control_points]
        
        # 绘制图案化区域 (蓝色，覆盖在背景上)
        plt.fill_between(shifted_x, z_values, config.z_min_substrate,
                         where=(z_values >= config.z_min_substrate),
                         color='lightblue', alpha=1.0, 
                         label='Pattern Area' if is_central_pattern else "",
                         interpolate=True)

        # 绘制每个复制品的轮廓线和控制点
        plt.plot(shifted_x, z_values, 'b-', linewidth=2, 
                 label='Boundary (Bézier)' if is_central_pattern else "")
        
        shifted_ctrl_x = [p[0] for p in shifted_points]
        shifted_ctrl_z = [p[1] for p in shifted_points]
        plt.plot(shifted_ctrl_x, shifted_ctrl_z, 'o--', color='grey', linewidth=1, markersize=5, 
                 label='Control Polygon' if is_central_pattern else "")


    # 绘制参考线
    plt.axhline(y=z_substrate_top, color='r', linestyle='-.', linewidth=1.5, label=f'Substrate Top (z={z_substrate_top:.2f})')

    # --- 格式化和最终输出 ---
    plt.grid(True)
    plt.xlabel('X Coordinate', fontsize=12)
    plt.ylabel('Z Coordinate', fontsize=12)
    plt.title('Periodic Pattern Visualization', fontsize=14)
    plt.legend()
    plt.axis('equal')
    plt.ylim(bottom=config.z_min_substrate)
    plt.xlim(config.x_min_substrate, config.x_max_substrate)

    # 绘制x_min和x_max的竖线
    plt.axvline(x=config.x_min_substrate, color='black', linestyle='-.', linewidth=1.5, label='x_min')
    plt.axvline(x=config.x_max_substrate, color='black', linestyle='-.', linewidth=1.5, label='x_max')

    plt.axhline(y=config.z_min_substrate, color='black', linestyle='-.', linewidth=1.5, label='z_substrate_min')

    # 在左上角只显示中心图案的控制点信息
    ax = plt.gca()
    params_text = "Base Control Points:\n"
    for i, p in enumerate(control_points): # 使用原始未偏移的控制点
        params_text += f"P{i}: ({p[0]:.2f}, {p[1]:.2f})\n"

    ax.text(0.02, 0.98, params_text.strip(), transform=ax.transAxes,
            fontsize=8, verticalalignment='top', ha='left',
            bbox=dict(boxstyle='round,pad=0.5', facecolor='white', alpha=0.8))
    
    # 保存和显示
    output_path = os.path.abspath(
    os.path.join(os.path.dirname(__file__), '..', 'images', 'shape_liner.png')
)
    plt.savefig(output_path, dpi=300)
    print(f"\n组合图像已保存:")
    print(f"  - 路径: {output_path}")
    plt.show()

if __name__ == "__main__":
    main() 