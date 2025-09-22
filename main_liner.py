import sys
import os

# 将src目录添加到Python路径中，以便能够找到自定义模块
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), 'src_liner')))

import molecule_utils
import substrate_liner as substrate
import diblock_liner as diblock
import geometry_liner as geometry
import config_liner as config

def main():
    """主函数，协调生成基底、图案和BCP，并输出结果。"""
    print("开始生成线条模板结构...")

    # --- 新增：验证周期索引 ---
    min_idx, max_idx = geometry.get_period_indices_range(config)
    print(f"有效的周期索引范围: 从 {min_idx} 到 {max_idx}")

    break_indices = getattr(config, 'break_period_indices', [])
    if isinstance(break_indices, list):
        for idx in break_indices:
            if not (min_idx <= idx <= max_idx):
                print(f"错误: 配置文件中的 'break_period_indices' 包含无效的索引 [{idx}]。")
                print(f"根据当前的盒子尺寸和周期，有效索引必须在 {min_idx} 和 {max_idx} 之间。")
                sys.exit(1) # 退出程序
    # --- 验证结束 ---
    
    # 确保输出目录存在
    output_dir = 'output'
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)

    gen = molecule_utils.initialize_generator()  # 初始化分子生成器
    # 生成带有贝塞尔曲线形貌的模板
    pattern_volume, substrate_volume, pattern_particles, substrate_particles = substrate.create_substrate_with_bezier_shape(gen)
    
    # 生成嵌段共聚物
    bcp_volume, bcp_particles = diblock.create_diblock_copolymer(gen)

    gen.outPutXML(os.path.join(output_dir, "line_pattern_model"))  # 输出XML文件
    
    # 计算并打印动态高度H
    geometry_data = geometry.get_final_geometry_data()
    peak_z = geometry_data["peak_z"]
    dynamic_H = peak_z - config.z_min_substrate
    print(f"动态计算出的图案高度 H : {dynamic_H / config.L0:.2f}/L0")

    # 打印体积和粒子信息
    print(f"基底体积: {substrate_volume:.2f}, 粒子数: {substrate_particles}, 密度: {substrate_particles / substrate_volume:.2f}")
    print(f"线条体积: {pattern_volume:.2f}, 粒子数: {pattern_particles}, 密度: {pattern_particles / pattern_volume:.2f}")
    print(f"BCP体积: {bcp_volume:.2f}, 粒子数: {bcp_particles}, 密度: {bcp_particles / bcp_volume:.2f}")
    print(f"总粒子数（不含BCP）: {substrate_particles + pattern_particles}")
    print(f"总粒子数（含BCP）: {substrate_particles + pattern_particles + bcp_particles}")

if __name__ == "__main__":
    main()