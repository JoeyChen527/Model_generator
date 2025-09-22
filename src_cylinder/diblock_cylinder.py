import sys
import os
import config_cylinder as config
import geometry_cylinder as geometry

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'static')))
import mol_generator as molgen

def create_diblock_copolymer(gen):
    """生成双嵌段共聚物分子，一次性智能填充基底上方的所有可用空间。
    
    Args:
        gen (molgen.Generators): 分子生成器
    Returns:
        tuple: (BCP总体积, BCP总粒子数)
    """
    mol_diblock = molgen.Molecule(config.N)
    mol_diblock.setParticleTypes("A," * config.NA + "B," * config.NB)
    mol_diblock.setTopology(",".join(f"{i}-{i+1}" for i in range(config.N - 1)))
    mol_diblock.setBondLength(config.bond_length)
    mol_diblock.setMass(config.M)
    mol_diblock.setDiameter(config.D)

    # 定义BCP填充的专属粒子密度
    particle_density_bcp = 3.0

    # --- 步骤 1: 定义BCP填充的总空间范围 ---
    z_start_bcp = config.z_max_substrate
    z_end_bcp = config.z_max_substrate + config.h_BCP

    if z_end_bcp <= z_start_bcp:
        return 0, 0

    # --- 步骤 2: 计算该空间内的可用体积 ---
    # 2.1 计算总包围盒体积
    total_box_volume = (config.x_max_substrate - config.x_min_substrate) * \
                       (config.y_max_substrate - config.y_min_substrate) * \
                       (z_end_bcp - z_start_bcp)

    # 2.2 计算柱子在该空间内占用的体积
    cylinder_volume_in_box = geometry.calculate_cylinder_volume_in_range(
        z_start_bcp, z_end_bcp
    )

    # 2.3 BCP可用体积 = 总体积 - 柱子体积
    total_bcp_volume = total_box_volume - cylinder_volume_in_box
    total_bcp_volume = max(0, total_bcp_volume)

    # --- 步骤 3: 生成并添加分子 ---
    num_molecules = int(total_bcp_volume * particle_density_bcp / config.N)
    total_bcp_particles = num_molecules * config.N

    if num_molecules > 0:
        # --- 步骤 4: 定义实际填充的盒子范围 ---
        # 粒子数量的计算基于基底上方的可用空间(z_start_bcp -> z_end_bcp)，
        # 但根据用户要求，实际填充的起始高度从圆柱顶部开始。
        z_start_fill = config.z_min_substrate + config.H
        z_end_fill = z_end_bcp # 填充的结束高度保持不变

        # 确保填充范围是有效的 (起始 < 结束)
        if z_start_fill < z_end_fill:
            mol_diblock.setBox(
                config.x_min_substrate, config.x_max_substrate,
                config.y_min_substrate, config.y_max_substrate,
                z_start_fill, z_end_fill
            )
            gen.addMolecule(mol_diblock, num_molecules)

    return total_bcp_volume, total_bcp_particles 