# -*- coding: utf-8 -*-
"""
Pytest 配置

运行方式:
    pytest tests/ -v                    # 运行全部测试
    pytest tests/test_safety.py -v       # 运行安全模块测试
    pytest tests/test_adapter_base.py -v # 运行适配器测试
    pytest --cov=agent_core tests/ -v    # 带覆盖率
"""

import sys
from pathlib import Path

# 将项目根目录添加到 Python 路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

import pytest


@pytest.fixture(scope="session")
def project_root_path():
    return project_root


@pytest.fixture(scope="session")
def config_dir(project_root_path):
    return project_root_path / "agent-core" / "config"
