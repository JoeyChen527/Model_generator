# mol_generator.py
import numpy as np
import random
import xml.dom.minidom as minidom
import xml.etree.ElementTree as ET

class Molecule:
    def __init__(self, n_particles, x_box=20.0, y_box=20.0, z_box=20.0):
        """初始化分子类
        
        Args:
            n_particles: 粒子数量
            x_box: 盒子X方向尺寸
            y_box: 盒子Y方向尺寸
            z_box: 盒子Z方向尺寸
        """
        self.n_particles = n_particles
        self.particle_types = []
        self.topology = []
        self.bond_length = 0.75
        self.mass = 1.0
        self.diameter = 0.58
        # 根据盒子尺寸计算范围
        self.box = [
            -x_box/2, x_box/2,  # X轴范围
            -y_box/2, y_box/2,  # Y轴范围
            -z_box/2, z_box/2   # Z轴范围
        ]
    
    def setParticleTypes(self, types_str):
        """设置粒子类型
        
        Args:
            types_str: 逗号分隔的类型字符串，如"A,A,B,B,C"
        """
        self.particle_types = [t for t in types_str.split(",") if t]
        
    def setTopology(self, topology_str):
        """设置分子拓扑结构
        
        Args:
            topology_str: 逗号分隔的连接字符串，如"0-1,1-2,2-3"
        """
        self.topology = []
        for bond in topology_str.split(","):
            if not bond:
                continue
            i, j = map(int, bond.split("-"))
            self.topology.append((i, j))
    
    def setBondLength(self, length):
        """设置键长
        
        Args:
            length: 键长
        """
        self.bond_length = length
    
    def setMass(self, mass):
        """设置粒子质量
        
        Args:
            mass: 质量值
        """
        self.mass = mass
    
    def setDiameter(self, diameter):
        """设置粒子直径
        
        Args:
            diameter: 直径值
        """
        self.diameter = diameter
    
    def setBox(self, x_min, x_max, y_min, y_max, z_min, z_max):
        """设置模拟盒子范围
        
        Args:
            x_min, x_max: X轴范围
            y_min, y_max: Y轴范围
            z_min, z_max: Z轴范围
        """
        self.box = [x_min, x_max, y_min, y_max, z_min, z_max]


class Generators:
    def __init__(self, box_x, box_y, box_z):
        """初始化生成器类
        
        Args:
            box_x, box_y, box_z: 盒子尺寸
        """
        self.box = [box_x, box_y, box_z]
        self.molecules = []
        self.counts = []
        self.positions = []
        self.all_types = []
        self.all_bonds = []
    
    def addMolecule(self, molecule, count):
        """添加分子到系统
        
        Args:
            molecule: Molecule实例
            count: 添加的分子数量
        """
        self.molecules.append(molecule)
        self.counts.append(count)
        
        # 为每个分子生成随机位置
        for _ in range(count):
            self._generateMoleculePosition(molecule)
    
    def _generateMoleculePosition(self, molecule):
        """为分子生成随机位置，确保所有粒子都在指定盒子范围内
        
        Args:
            molecule: Molecule实例
        """
        max_attempts = 100  # 最大尝试次数
        success = False
        positions = []
        
        for attempt in range(max_attempts):
            # 为第一个粒子生成随机位置
            x_range = molecule.box[1] - molecule.box[0]
            y_range = molecule.box[3] - molecule.box[2]
            z_range = molecule.box[5] - molecule.box[4]
            
            start_pos = [
                molecule.box[0] + random.random() * x_range,
                molecule.box[2] + random.random() * y_range,
                molecule.box[4] + random.random() * z_range
            ]
            
            positions = [start_pos]
            all_in_box = True  # 标记是否所有粒子都在盒子内
            
            # 根据拓扑和键长生成其他粒子位置
            for i in range(1, molecule.n_particles):
                # 找到与当前粒子连接的前一个粒子
                connected = False
                for bond in molecule.topology:
                    if bond[1] == i and bond[0] < i:
                        prev_idx = bond[0]
                        connected = True
                        break
                
                if not connected:
                    # 如果没有找到连接，使用随机位置
                    pos = [
                        molecule.box[0] + random.random() * x_range,
                        molecule.box[2] + random.random() * y_range,
                        molecule.box[4] + random.random() * z_range
                    ]
                else:
                    # 从前一个粒子位置生成，尝试多个方向直到找到一个在盒子内的位置
                    prev_pos = positions[prev_idx]
                    in_box = False
                    for _ in range(20):  # 尝试20个不同方向
                        # 随机单位向量
                        direction = np.random.randn(3)
                        direction = direction / np.linalg.norm(direction)
                        # 计算新位置
                        pos = [
                            prev_pos[0] + direction[0] * molecule.bond_length,
                            prev_pos[1] + direction[1] * molecule.bond_length,
                            prev_pos[2] + direction[2] * molecule.bond_length
                        ]
                        
                        # 检查是否在盒子内
                        if (molecule.box[0] <= pos[0] <= molecule.box[1] and
                            molecule.box[2] <= pos[1] <= molecule.box[3] and
                            molecule.box[4] <= pos[2] <= molecule.box[5]):
                            in_box = True
                            break
                    
                    # 如果尝试了多个方向还是找不到在盒子内的位置，标记失败
                    if not in_box:
                        all_in_box = False
                        break
                
                positions.append(pos)
            
            # 如果所有粒子都在盒子内，接受这个构型
            if all_in_box:
                success = True
                break
        
        if not success:
            # 如果多次尝试都失败，给出警告并返回，不添加不完整的分子
            print(f"警告：无法在{max_attempts}次尝试内生成所有粒子都在盒子内的分子构型，该分子将被跳过")
            return
        
        # 只有在成功生成完整分子时，才存储生成的位置和类型
        self.positions.extend(positions)
        self.all_types.extend(molecule.particle_types)
        
        # 生成键信息
        total_particles = len(self.positions)
        offset = total_particles - molecule.n_particles
        for i, j in molecule.topology:
            bond_type = f"{molecule.particle_types[i]}-{molecule.particle_types[j]}"
            self.all_bonds.append((bond_type, offset + i, offset + j))
    
    def outPutXML(self, filename):
        """输出系统到XML文件
        
        Args:
            filename: 输出文件名（不含扩展名）
        """
        total_atoms = len(self.positions)
        
        # 创建XML文档
        doc = minidom.getDOMImplementation().createDocument(None, "galamost_xml", None)
        root = doc.documentElement
        root.setAttribute("version", "1.3")
        
        # 创建配置元素
        config = doc.createElement("configuration")
        config.setAttribute("time_step", "0")
        config.setAttribute("dimensions", "3")
        config.setAttribute("natoms", str(total_atoms))
        root.appendChild(config)
        
        # 添加盒子信息
        box = doc.createElement("box")
        box.setAttribute("lx", str(self.box[0]))
        box.setAttribute("ly", str(self.box[1]))
        box.setAttribute("lz", str(self.box[2]))
        config.appendChild(box)
        
        # 添加位置信息 - 使用精确的格式控制
        position = doc.createElement("position")
        position.setAttribute("num", str(total_atoms))
        
        # 生成格式完全一致的position内容
        position_lines = []
        for pos in self.positions:
            # 根据第一个坐标是否有负号来决定开头的空格数
            line = "    " if pos[0] < 0 else "     "
            
            # 添加x坐标
            x_str = f"{pos[0]:.10f}"
            line += x_str
            
            # 添加y坐标 (根据是否有负号调整空格数)
            space_count = 4 if pos[1] < 0 else 5
            line += " " * space_count
            y_str = f"{pos[1]:.10f}"
            line += y_str
            
            # 添加z坐标 (根据是否有负号调整空格数)
            space_count = 4 if pos[2] < 0 else 5
            line += " " * space_count
            z_str = f"{pos[2]:.10f}"
            line += z_str
            
            position_lines.append(line)
        
        position_text = doc.createTextNode("\n" + "\n".join(position_lines) + "\n")
        position.appendChild(position_text)
        config.appendChild(position)
        
        # 添加图像信息
        image = doc.createElement("image")
        image.setAttribute("num", str(total_atoms))
        image_text = doc.createTextNode("\n" + "\n".join(["0 0 0" for _ in range(total_atoms)]) + "\n")
        image.appendChild(image_text)
        config.appendChild(image)
        
        # 添加质量信息
        mass = doc.createElement("mass")
        mass.setAttribute("num", str(total_atoms))
        masses = []
        for mol, count in zip(self.molecules, self.counts):
            masses.extend([mol.mass] * mol.n_particles * count)
        mass_text = doc.createTextNode("\n" + "\n".join([f"{m:.10f}" for m in masses]) + "\n")
        mass.appendChild(mass_text)
        config.appendChild(mass)
        
        # 添加类型信息
        type_elem = doc.createElement("type")
        type_elem.setAttribute("num", str(total_atoms))
        type_text = doc.createTextNode("\n" + "\n".join(self.all_types) + "\n")
        type_elem.appendChild(type_text)
        config.appendChild(type_elem)
        
        # 添加直径信息
        diameter = doc.createElement("diameter")
        diameter.setAttribute("num", str(total_atoms))
        diameters = []
        for mol, count in zip(self.molecules, self.counts):
            diameters.extend([mol.diameter] * mol.n_particles * count)
        diameter_text = doc.createTextNode("\n" + "\n".join([f"{d:.10f}" for d in diameters]) + "\n")
        diameter.appendChild(diameter_text)
        config.appendChild(diameter)
        
        # 添加键信息
        bond = doc.createElement("bond")
        bond.setAttribute("num", str(len(self.all_bonds)))
        bond_text = doc.createTextNode("\n" + "\n".join([f"{b_type} {i} {j}" for b_type, i, j in self.all_bonds]) + "\n")
        bond.appendChild(bond_text)
        config.appendChild(bond)
        
        # 写入XML文件
        with open(f"{filename}.xml", "w", encoding="utf-8") as f:
            # 手动添加XML声明
            f.write('<?xml version="1.0" encoding="UTF-8"?>\n')
            
            # 使用自定义格式输出XML内容，确保与原始格式完全一致
            xml_content = doc.toprettyxml(indent="")
            xml_lines = xml_content.split('\n')[1:]  # 跳过第一行
            f.write('\n'.join(xml_lines))
            
        # 输出系统信息
        self.printSystemInfo()
    
    def printSystemInfo(self):
        """输出系统关键信息，如粒子数量、分子信息等"""
        print("\n======系统信息统计======")
        print(f"盒子尺寸: [{self.box[0]:.6f}, {self.box[1]:.6f}, {self.box[2]:.6f}]")
        
        # 总粒子数
        total_particles = len(self.positions)
        print(f"总粒子数: {total_particles}")
        
        # 统计各类型粒子数量
        particle_counts = {}
        for t in self.all_types:
            if t not in particle_counts:
                particle_counts[t] = 0
            particle_counts[t] += 1
        
        print("\n粒子类型统计:")
        for t, count in particle_counts.items():
            print(f"  类型 {t}: {count} 个")
        
        # 统计各类型键数量
        bond_counts = {}
        for b_type, _, _ in self.all_bonds:
            if b_type not in bond_counts:
                bond_counts[b_type] = 0
            bond_counts[b_type] += 1
        
        print("=======================") 