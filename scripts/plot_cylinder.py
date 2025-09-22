import sys
import os
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon
import matplotlib.patches as patches

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'src_cylinder')))
import config_cylinder as config
import geometry_cylinder as geometry

def plot_cylinder_pattern(ax, coverage_info):
    """在给定的ax上绘制圆台图案的俯视图"""
    if not coverage_info:
        ax.set_title("No Cylinder Coverage Data Available")
        ax.text(0.5, 0.5, "Cannot generate plot: No coverage data found.",
                ha='center', va='center', transform=ax.transAxes)
        print("警告：没有找到柱子覆盖范围信息，无法生成整体图案。")
        return
        
    PATTERN_COLOR = 'lightblue'
    NON_PATTERN_COLOR = 'lightcoral'
    
    # === 俯视图 (XY平面) ===
    ax.set_title('Top View (XY Plane) - Cylinder Pattern', fontsize=12)
    
    # 绘制盒子边界，并将其作为“非图案区域”的背景
    box_rect = patches.Rectangle(
        (config.x_min, config.y_min),
        config.X_box, config.Y_box,
        linewidth=2, edgecolor='black', facecolor=NON_PATTERN_COLOR, alpha=0.5,
        label='Non-patterned Area'
    )
    ax.add_patch(box_rect)
    
    # 绘制每个柱子的形状（图案区域）
    for idx, (center_x, center_y, boundary_points) in enumerate(coverage_info):
        # 绘制柱子形状
        polygon = Polygon(boundary_points, 
                         facecolor=PATTERN_COLOR, 
                         edgecolor='darkblue', 
                         alpha=0.9,
                         linewidth=2,
                         label='Pattern Area' if idx == 0 else "")
        ax.add_patch(polygon)
        
        # 标记中心点
        ax.plot(center_x, center_y, 'ro', markersize=8, label='Centers' if idx == 0 else "")
        ax.text(center_x, center_y, f'{idx+1}', ha='center', va='center', 
                fontsize=6, fontweight='bold', color='black')
    
    # 计算并设置边界留白
    x_margin = config.X_box * 0.1
    y_margin = config.Y_box * 0.1
    ax.set_xlim(config.x_min - x_margin, config.x_max + x_margin)
    ax.set_ylim(config.y_min - y_margin, y_margin + config.y_max)

    ax.set_xlabel('X Coordinate', fontsize=10)
    ax.set_ylabel('Y Coordinate', fontsize=10)
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=8)
    ax.set_aspect('equal')
    
def plot_single_cylinder_detail(ax):
    """在给定的ax上绘制单个柱子的详细形状"""
    try:
        # 获取第0个柱子的几何数据，作为代表性形状
        geometry_data = geometry._get_geometry_data(0)
    except IndexError:
        ax.set_title("No Cylinder Geometry Data Available")
        ax.text(0.5, 0.5, "Cannot generate plot: No geometry data in model file.",
                ha='center', va='center', transform=ax.transAxes)
        print("警告：模型文件中没有找到柱子几何数据，无法生成详细视图。")
        return

    # 定义中心点为(0,0)
    center_x, center_y = 0.0, 0.0
    
    # 获取形状数据（所有坐标都是相对于中心的）
    boundary_points = geometry_data["boundary_points"]
    actual_control_points = np.array(geometry_data["control_points"])

    # 绘制实际使用的控制点 (闭合)
    plot_points = np.vstack([actual_control_points, actual_control_points[0]]) # 添加第一个点到末尾以闭合曲线
    ax.plot(plot_points[:, 0], plot_points[:, 1], 'ro--', 
           linewidth=1, markersize=6, label='Actual Control Points (from idx=0)', alpha=0.7)
    
    # 绘制插值后的边界
    polygon = Polygon(boundary_points, 
                     facecolor='lightblue', 
                     edgecolor='darkblue', 
                     alpha=0.5,
                     linewidth=2,
                     label='Interpolated Boundary')
    ax.add_patch(polygon)
    
    # 绘制边界点
    ax.plot(boundary_points[:, 0], boundary_points[:, 1], 'b-', 
           linewidth=2, label='Boundary Curve')
    
    # 标记中心点
    ax.plot(center_x, center_y, 'ko', markersize=10, label='Center')
    
    # 添加控制点标签
    for i, (x, y) in enumerate(actual_control_points):
        ax.text(x, y, f'P{i}', ha='center', va='bottom', 
               fontsize=6, fontweight='bold')
    
    ax.set_title('Detailed View - Representative Cylinder at (0,0)', fontsize=12)
    ax.set_xlabel('X Coordinate', fontsize=10)
    ax.set_ylabel('Y Coordinate', fontsize=10)
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=8)
    ax.set_aspect('equal')
    
    # 在左上角显示控制点坐标
    params_text = "Actual Control Points:\n"
    for i, p in enumerate(actual_control_points):
        params_text += f"P{i}: ({p[0]:.2f}, {p[1]:.2f})\n"

    ax.text(0.02, 0.98, params_text.strip(), transform=ax.transAxes,
            fontsize=6, verticalalignment='top', ha='left',
            bbox=dict(boxstyle='round,pad=0.5', facecolor='white', alpha=0.8))
    
def main():
    """主函数：加载数据并生成组合图"""
    # --- 直接使用config中已经处理好的控制点数据 ---
    print("使用config.py中已处理的控制点数据...")
    print(f"  - 盒子尺寸: {config.X_box:.1f} × {config.Y_box:.1f} × {config.Z_box:.1f}")
    print(f"  - 控制点数量: {len(config.scaled_control_points)}")
    
    # 获取柱子信息
    coverage_info = geometry.get_cylinder_coverage_info()
    print(f"  - 柱子数量: {len(coverage_info)}")
    
    # --- 绘图 ---
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 6))
    fig.suptitle('Cylinder Pattern Analysis', fontsize=12)

    # 左图: 单个图案细节
    ax1.set_title('Single Pattern Detail (Representative)')
    plot_single_cylinder_detail(ax1)

    # 右图: 整体图案覆盖
    ax2.set_title('Overall Pattern Coverage')
    plot_cylinder_pattern(ax2, coverage_info)
    
    # 调整布局并保存
    plt.tight_layout(rect=[0, 0.03, 1, 0.95])
    
    # 保存图像
    output_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'images'))
    os.makedirs(output_dir, exist_ok=True)
    
    output_path = os.path.join(output_dir, 'shape_cylinder.png')
    fig.savefig(output_path, dpi=300, bbox_inches='tight')
    
    print(f"\n组合图像已保存:")
    print(f"  - 路径: {output_path}")
    
    plt.show()

if __name__ == "__main__":
    main() 