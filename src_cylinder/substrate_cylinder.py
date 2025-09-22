import sys
import os
import numpy as np

import config_cylinder as config
import geometry_cylinder as geometry

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'static')))
import mol_generator as molgen

def create_substrate_with_bezier_shape(gen):
    """根据复杂2D形状生成基底和柱子结构。
    - 采用统一的垂直切片法扫描整个仿真盒子
    - 在每个切片内，判断子区间属于柱子还是基底，并直接填充相应材料
    
    Args:
        gen (molgen.Generators): 分子生成器
    Returns:
        tuple: (柱子体积, 基底体积, 柱子粒子数, 基底粒子数, 详细基底统计...)
    """
    # 获取所有柱子中心及其几何信息
    cylinder_centers, _ = geometry.get_cylinder_centers()
    cylinders_info = []
    for idx, (center_x, center_y) in enumerate(cylinder_centers):
        shape_x_min, shape_x_max = geometry.get_shape_x_bounds(idx, center_x, center_y)
        cylinders_info.append({
            "index": idx,
            "center_x": center_x,
            "center_y": center_y,
            "x_min": shape_x_min,
            "x_max": shape_x_max
        })
    
    pattern_volume = 0.0     # 柱子体积
    substrate_volume = 0.0    # 基底体积
    pattern_particles = 0    # 柱子粒子数
    substrate_particles = 0   # 基底粒子数 (C和D)

    # 为不同区域的分子预先设置属性
    mol_pattern = molgen.Molecule(1)
    mol_pattern.setParticleTypes("E") 
    mol_pattern.setMass(config.M)
    mol_pattern.setDiameter(config.D)

    mol_C = molgen.Molecule(1)
    mol_C.setParticleTypes("C")
    mol_C.setMass(config.M)
    mol_C.setDiameter(config.D)

    mol_D = molgen.Molecule(1) 
    mol_D.setParticleTypes("D")
    mol_D.setMass(config.M)
    mol_D.setDiameter(config.D)

    # 定义切片步长
    dt = 0.1 * config.D  # 垂直切片宽度
    dz = 0.1 * config.D  # 垂直分层高度
    
    # 计算Z方向层数
    total_layers = int(config.H / dz) + 1
    
    # ---粒子累加器 ---
    pattern_particle_accumulator = 0.0
    substrate_particle_accumulator = 0.0
    
    # --- 统一建模循环 ---
    z_current = config.z_min_substrate
    while z_current < config.z_min_substrate + config.H:
        # --- 修复Z轴精度问题 ---
        # 显式地限制切片的上边界，以防浮点误差导致其超出全局盒子。
        z_end = min(z_current + dz, config.z_min_substrate + config.H)
        layer_height = z_end - z_current
        
        if layer_height <= 1e-9:
            break
        
        # 遍历整个仿真盒子的x范围
        substrate_x_steps = max(1, int((config.x_max_substrate - config.x_min_substrate) / dt))
        for i in range(substrate_x_steps):
            x_slice_start = config.x_min_substrate + i * dt
            x_slice_end = min(x_slice_start + dt, config.x_max_substrate)
            x_slice_center = (x_slice_start + x_slice_end) / 2

            # 1. 找到该x切片上所有柱子占据的y区间
            pillar_y_points = []
            for cylinder in cylinders_info:
                # 快速边界框检查，提高效率
                if x_slice_center >= cylinder["x_min"] and x_slice_center <= cylinder["x_max"]:
                    intersections = geometry.get_y_intersections_for_x(
                        x_slice_center, cylinder["index"], cylinder["center_x"], cylinder["center_y"], z_current
                    )
                    pillar_y_points.extend(intersections)
            
            # 2. 将基底的上下边界和所有柱子交点合并、排序
            all_y_points = sorted(list(set(
                [config.y_min_substrate, config.y_max_substrate] + pillar_y_points
            )))
            
            # 3. 遍历所有y方向的小区间，判断归属并填充
            for j in range(len(all_y_points) - 1):
                y_start_raw = all_y_points[j]
                y_end_raw = all_y_points[j+1]

                # --- 修复Y轴精度问题 ---
                # 显式地将Y区间限制在基底的硬性边界内
                y_start = max(y_start_raw, config.y_min_substrate)
                y_end = min(y_end_raw, config.y_max_substrate)
                
                if y_end - y_start < 1e-6:
                    continue

                # 取区间中点进行归属判断
                y_mid = (y_start + y_end) / 2
                
                # 采用基于边界的奇偶规则判断，替代原有的区域采样几何判断，效率更高
                # 计算中点下方的边界数量，奇数个表示在柱子内部
                crossings = sum(1 for p in pillar_y_points if p < y_mid)
                is_inside_cylinder = (crossings % 2 == 1)
                
                # 初始化为无效区间
                final_y_start, final_y_end = 0, -1
                is_pattern = False

                if is_inside_cylinder:
                    # 此区间在柱子内部
                    # 检查当前z层是否在柱子的高度范围内
                    if z_current < (config.z_min_substrate + config.H):
                        final_y_start = y_start
                        final_y_end = y_end
                        is_pattern = True
                else:
                    # 此区间在柱子外部，是基底的一部分
                    # 检查当前z层是否在基底的高度范围内
                    if z_current < config.z_max_substrate:
                        final_y_start = y_start
                        final_y_end = y_end
                        is_pattern = False

                # 如果区间有效，则计算体积和分子数
                if final_y_end > final_y_start:
                    volume = (x_slice_end - x_slice_start) * (final_y_end - final_y_start) * layer_height
                    
                    if is_pattern:
                        # --- 处理柱子粒子 ---
                        pattern_volume += volume
                        exact_num_particles = volume * config.particle_density
                        pattern_particle_accumulator += exact_num_particles
                        num_particles_to_add = int(pattern_particle_accumulator)
                        
                        if num_particles_to_add > 0:
                            pattern_particle_accumulator -= num_particles_to_add
                            mol_pattern.setBox(x_slice_start, x_slice_end, final_y_start, final_y_end, z_current, z_end)
                            gen.addMolecule(mol_pattern, num_particles_to_add)
                            pattern_particles += num_particles_to_add
                    else:
                        # --- 处理基底粒子 (C 和 D) ---
                        substrate_volume += volume
                        exact_num_particles = volume * config.particle_density
                        substrate_particle_accumulator += exact_num_particles
                        num_particles_to_add = int(substrate_particle_accumulator)

                        if num_particles_to_add > 0:
                            substrate_particle_accumulator -= num_particles_to_add
                            
                            # 根据f_r1比例，随机决定C和D的数量
                            num_C = np.random.binomial(num_particles_to_add, config.f_r1)
                            num_D = num_particles_to_add - num_C
                            
                            if num_C > 0:
                                mol_C.setBox(x_slice_start, x_slice_end, final_y_start, final_y_end, z_current, z_end)
                                gen.addMolecule(mol_C, num_C)
                            
                            if num_D > 0:
                                mol_D.setBox(x_slice_start, x_slice_end, final_y_start, final_y_end, z_current, z_end)
                                gen.addMolecule(mol_D, num_D)

                            substrate_particles += num_particles_to_add
        
        z_current = z_end

    return pattern_volume, substrate_volume, pattern_particles, substrate_particles