import sys
import os
import numpy as np

import config_liner as config
import geometry_liner as geometry

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'static')))
import mol_generator as molgen

def create_substrate_with_bezier_shape(gen):
    """根据优先级生成具有贝塞尔曲线形貌的基底。
    - 使用奇偶规则来确定哪些区域是图案化的（在曲线内部）。
    - 填充从 z_min_substrate 到基底顶部 z_substrate_top 的所有空间。
    
    Args:
        gen (molgen.Generators): 分子生成器
    Returns:
        tuple: (线条体积, 基底体积, 图案粒子数, 基底粒子数)
    """
    pattern_volume = 0.0      # 棱柱体积
    substrate_volume = 0.0    # 基底体积
    pattern_particles = 0     # 棱柱粒子数
    substrate_particles = 0   # 基底粒子数 (C和D)

    # --- 粒子累加器 ---
    pattern_particle_accumulator = 0.0
    substrate_particle_accumulator = 0.0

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

    # 定义基底区域在垂直方向的总边界
    z_bottom_total = config.z_min_substrate
    z_top_total = config.z_min_substrate + config.h

    # 沿x轴方向进行切片并生成分子
    dx =  0.1 * config.D
    x_coords = np.arange(config.x_min_substrate, config.x_max_substrate, dx)

    for x in x_coords:
        # --- 新增：计算当前x坐标所属的周期索引 ---
        current_period_index = np.round(x / config.Ls) if config.Ls > 0 else 0

        # 获取当前x坐标的所有z轴边界点
        z_boundaries = geometry.get_periodic_z_boundary(x)
        
        # 将总的垂直区域和所有曲线边界点合并，并排序
        all_z_points = sorted(list(set([z_bottom_total, z_top_total] + z_boundaries)))

        # 遍历由边界点分割出的每个垂直小区间
        for i in range(len(all_z_points) - 1):
            z_interval_bottom = all_z_points[i]
            z_interval_top = all_z_points[i+1]

            if abs(z_interval_top - z_interval_bottom) < 1e-9:
                continue

            # 1. 区域分类
            z_mid = (z_interval_bottom + z_interval_top) / 2
            effective_boundaries = z_boundaries
            if len(z_boundaries) % 2 == 1:
                effective_boundaries = z_boundaries + [z_bottom_total]
            
            crossings = sum(1 for zb in effective_boundaries if zb < z_mid)
            is_inside = (crossings % 2 == 1)

            # 2. 根据区域类型应用不同的Z轴边界
            if is_inside:
                # 图案化区域：使用原始边界
                z_start = z_interval_bottom
                z_end = z_interval_top
            else:
                # 非图案化区域：裁剪到基底的硬性Z轴范围内
                z_start = max(z_interval_bottom, z_bottom_total)
                z_end = min(z_interval_top, z_top_total)

            # 如果最终区间无效，则跳过
            if z_end <= z_start:
                continue
            
            # --- 修复精度问题 ---
            # 显式地限制切片的上边界，以防 np.arange 的浮点误差导致其超出全局盒子。
            x_end = min(x + dx, config.x_max_substrate)
            
            # 使用修正后的实际切片宽度来精确计算二维面积。
            slice_area = (x_end - x) * (z_end - z_start)

            if is_inside:
                # 检查是否启用了图案断裂功能，并检查当前周期是否在需要断开的列表中
                break_enabled_globally = getattr(config, 'enable_pattern_break', False) and \
                                         config.y_break_start < config.y_break_end
                
                break_is_active = False
                if break_enabled_globally:
                    periods_to_break = getattr(config, 'break_period_indices', [])
                    
                    if periods_to_break == 'all':
                        break_is_active = True
                    elif isinstance(periods_to_break, list) and current_period_index in periods_to_break:
                        break_is_active = True

                if break_is_active:
                    # --- 填充断裂区域前的部分 (图案 'E') ---
                    y_s1, y_e1 = config.y_min_substrate, config.y_break_start
                    if y_e1 > y_s1:
                        volume = slice_area * (y_e1 - y_s1)
                        pattern_volume += volume
                        exact_num_particles = volume * config.particle_density
                        pattern_particle_accumulator += exact_num_particles
                        num_particles_to_add = int(pattern_particle_accumulator)
                        if num_particles_to_add > 0:
                            pattern_particle_accumulator -= num_particles_to_add
                            mol_pattern.setBox(x, x_end, y_s1, y_e1, z_start, z_end)
                            gen.addMolecule(mol_pattern, num_particles_to_add)
                            pattern_particles += num_particles_to_add
                    
                    # --- 填充断裂区域 (基底 'C'/'D') ---
                    y_s2, y_e2 = config.y_break_start, config.y_break_end
                    if y_e2 > y_s2:
                        # 对于断裂区域，其Z轴高度应被限制在与其他非图案化区域相同的范围内
                        z_start_break = max(z_start, z_bottom_total)
                        z_end_break = min(z_end, z_top_total)

                        # 确保裁剪后的区间是有效的
                        if z_end_break > z_start_break:
                            break_slice_area = (x_end - x) * (z_end_break - z_start_break)
                            volume = break_slice_area * (y_e2 - y_s2)
                            substrate_volume += volume
                            exact_num_particles = volume * config.particle_density
                            substrate_particle_accumulator += exact_num_particles
                            num_particles_to_add = int(substrate_particle_accumulator)
                            if num_particles_to_add > 0:
                                substrate_particle_accumulator -= num_particles_to_add
                                num_C = np.random.binomial(num_particles_to_add, config.f_r1)
                                num_D = num_particles_to_add - num_C
                                if num_C > 0:
                                    mol_C.setBox(x, x_end, y_s2, y_e2, z_start_break, z_end_break)
                                    gen.addMolecule(mol_C, num_C)
                                if num_D > 0:
                                    mol_D.setBox(x, x_end, y_s2, y_e2, z_start_break, z_end_break)
                                    gen.addMolecule(mol_D, num_D)
                                substrate_particles += num_particles_to_add

                    # --- 填充断裂区域后的部分 (图案 'E') ---
                    y_s3, y_e3 = config.y_break_end, config.y_max_substrate
                    if y_e3 > y_s3:
                        volume = slice_area * (y_e3 - y_s3)
                        pattern_volume += volume
                        exact_num_particles = volume * config.particle_density
                        pattern_particle_accumulator += exact_num_particles
                        num_particles_to_add = int(pattern_particle_accumulator)
                        if num_particles_to_add > 0:
                            pattern_particle_accumulator -= num_particles_to_add
                            mol_pattern.setBox(x, x_end, y_s3, y_e3, z_start, z_end)
                            gen.addMolecule(mol_pattern, num_particles_to_add)
                            pattern_particles += num_particles_to_add
                
                else: # 如果未启用断裂，则执行原始逻辑
                    volume = slice_area * (config.y_max_substrate - config.y_min_substrate)
                    pattern_volume += volume
                    exact_num_particles = volume * config.particle_density
                    pattern_particle_accumulator += exact_num_particles
                    num_particles_to_add = int(pattern_particle_accumulator)
                    if num_particles_to_add > 0:
                        pattern_particle_accumulator -= num_particles_to_add
                        mol_pattern.setBox(x, x_end, config.y_min_substrate, config.y_max_substrate, z_start, z_end)
                        gen.addMolecule(mol_pattern, num_particles_to_add)
                        pattern_particles += num_particles_to_add
            else:
                # 非图案化区域: 保持原始逻辑，填充整个Y轴
                volume = slice_area * (config.y_max_substrate - config.y_min_substrate)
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
                        mol_C.setBox(x, x_end, config.y_min_substrate, config.y_max_substrate, z_start, z_end)
                        gen.addMolecule(mol_C, num_C)
                    
                    if num_D > 0:
                        mol_D.setBox(x, x_end, config.y_min_substrate, config.y_max_substrate, z_start, z_end)
                        gen.addMolecule(mol_D, num_D)

                    substrate_particles += num_particles_to_add

    return pattern_volume, substrate_volume, pattern_particles, substrate_particles