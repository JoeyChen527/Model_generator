import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'static')))
import mol_generator as molgen
import config_cylinder as config

def initialize_generator():
    """初始化分子生成器。
    Returns:
        molgen.Generators: 配置好的生成器对象
    """
    return molgen.Generators(config.X_box, config.Y_box, config.Z_box)