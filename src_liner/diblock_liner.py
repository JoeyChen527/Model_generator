import sys
import os
import numpy as np
import config_liner as config
import geometry_liner as geometry

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'static')))
import mol_generator as molgen

def create_diblock_copolymer(gen):
    """生成双嵌段共聚物分子。
    Args:
        gen (molgen.Generators): 分子生成器
    Returns:
        tuple: (BCP体积, BCP粒子数)
    """
    mol_diblock = molgen.Molecule(config.N)  # 创建双嵌段共聚物分子
    mol_diblock.setParticleTypes("A," * config.NA + "B," * config.NB)  # 设置A和B类型粒子
    mol_diblock.setTopology(",".join(f"{i}-{i+1}" for i in range(config.N - 1)))  # 设置拓扑结构（线性连接）
    mol_diblock.setBondLength(config.bond_length)  # 设置键长
    mol_diblock.setMass(config.M)  # 设置质量
    mol_diblock.setDiameter(config.D)  # 设置直径

    # 1. 获取几何参数
    geometry_data = geometry.get_final_geometry_data()
    z_peak = geometry_data["peak_z"]

    # 2. 定义体积计算的边界
    x_min, x_max = config.x_min_substrate, config.x_max_substrate
    y_min, y_max = config.y_min_substrate, config.y_max_substrate
    y_width = y_max - y_min
    z_substrate_top = config.z_min_substrate + config.h  # 基底区域的顶部
    z_end = z_substrate_top + config.h_BCP               # BCP层的顶部

    # 3. 计算矩形体积 (z_peak之上)
    volume_rect = (x_max - x_min) * y_width * (z_end - z_peak)
    if volume_rect < 0:
        volume_rect = 0

    # 4. 通过数值积分计算缝隙体积 (从基底顶部到z_peak)
    # 4.1. 计算该区域的总空间体积
    volume_slab = (x_max - x_min) * y_width * (z_peak - z_substrate_top)
    if volume_slab < 0:
        volume_slab = 0

    # 4.2. 计算并减去被图案化区域占用的体积
    dx = 0.1 * config.D
    x_coords = np.arange(x_min, x_max, dx)
    volume_substrate_in_slab = 0.0
    
    z_bottom_total = config.z_min_substrate
    z_top_total = z_substrate_top

    for x in x_coords:
        # --- 新增：计算当前x坐标所属的周期索引 ---
        current_period_index = np.round(x / config.Ls) if config.Ls > 0 else 0

        z_boundaries = geometry.get_periodic_z_boundary(x)
        all_z_points = sorted(list(set([z_bottom_total, z_top_total] + z_boundaries)))
        for i in range(len(all_z_points) - 1):
            z_interval_bottom, z_interval_top = all_z_points[i], all_z_points[i+1]
            if abs(z_interval_top - z_interval_bottom) < 1e-9: continue
            
            z_mid = (z_interval_bottom + z_interval_top) / 2
            effective_boundaries = z_boundaries
            if len(z_boundaries) % 2 == 1:
                effective_boundaries = z_boundaries + [z_bottom_total]
            
            crossings = sum(1 for zb in effective_boundaries if zb < z_mid)
            is_inside = (crossings % 2 == 1)

            if is_inside:
                # 如果是图案化区域，计算其在[z_substrate_top, z_peak]区间的体积
                overlap_z_start = max(z_interval_bottom, z_substrate_top)
                overlap_z_end = min(z_interval_top, z_peak)
                if overlap_z_end > overlap_z_start:
                    # --- 考虑图案断裂区域对体积计算的影响 ---
                    # 仅当全局启用断裂且当前周期在指定列表中时，才调整Y轴宽度
                    effective_y_width = y_width
                    
                    break_enabled_globally = getattr(config, 'enable_pattern_break', False) and \
                                             config.y_break_start < config.y_break_end
                    
                    if break_enabled_globally:
                        periods_to_break = getattr(config, 'break_period_indices', [])
                        break_this_period = False
                        if periods_to_break == 'all':
                            break_this_period = True
                        elif isinstance(periods_to_break, list) and current_period_index in periods_to_break:
                            break_this_period = True

                        if break_this_period:
                            y_break_width = config.y_break_end - config.y_break_start
                            if y_break_width > 0:
                                effective_y_width -= y_break_width

                    volume_substrate_in_slab += dx * effective_y_width * (overlap_z_end - overlap_z_start)
    
    volume_gap = volume_slab - volume_substrate_in_slab
    if volume_gap < 0:
        volume_gap = 0
    
    # 5. 计算总体积和粒子数
    bcp_volume = volume_rect + volume_gap
    particle_density = 3.0
    num_particles_exact = bcp_volume * particle_density
    num_molecules = int(num_particles_exact / config.N)
    bcp_particles = num_molecules * config.N

    # 6. 设置分子的空间边界并添加到生成器
    # 边界框应包含所有BCP粒子
    z_start_box = z_peak
    mol_diblock.setBox(
        x_min, x_max,
        y_min, y_max,
        z_start_box, z_end
    )
    gen.addMolecule(mol_diblock, num_molecules)

    return bcp_volume, bcp_particles