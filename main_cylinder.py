import sys
import os

# 将src目录添加到Python路径中，以便能够找到自定义模块
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), 'src_cylinder')))

import molecule_utils
import substrate_cylinder as substrate
import diblock_cylinder as diblock
import geometry_cylinder as geometry

def main():
    """主函数，协调生成基底、柱子和BCP，并输出结果。"""
    print("开始生成圆柱模板结构...")

    # 确保输出目录存在
    output_dir = 'output'
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)

    gen = molecule_utils.initialize_generator()  # 初始化分子生成器
    # 生成带有贝塞尔曲线形貌的模板
    cylinder_volume, substrate_volume, cylinder_particles, substrate_particles = substrate.create_substrate_with_bezier_shape(gen)
    cylinder_volume_true = geometry.calculate_cylinder_volume()
    
    # 生成嵌段共聚物
    bcp_volume, bcp_particles = diblock.create_diblock_copolymer(gen)

    gen.outPutXML(os.path.join(output_dir, "cylinder_pattern_model"))  # 输出XML文件

    # 打印体积和粒子信息
    print(f"基底体积: {substrate_volume:.2f}, 粒子数: {substrate_particles}, 密度: {substrate_particles / substrate_volume:.2f}")
    print(f"柱子体积: {cylinder_volume:.2f}, 真实引导模仿体积：{cylinder_volume_true:.2f}, 粒子数: {cylinder_particles}, 密度: {cylinder_particles / cylinder_volume:.2f}")
    print(f"BCP体积: {bcp_volume:.2f}, 粒子数: {bcp_particles}, 密度: {bcp_particles / bcp_volume:.2f}")
    print(f"总粒子数（不含BCP）: {substrate_particles + cylinder_particles}")
    print(f"总粒子数（含BCP）: {substrate_particles + cylinder_particles + bcp_particles}")

if __name__ == "__main__":
    main() 