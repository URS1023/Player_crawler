#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
潜力华裔足球小将挖掘工具 - 运行脚本
"""

import os
import sys

def check_dependencies():
    """检查依赖是否已安装"""
    required_packages = ['flask', 'requests', 'pandas', 'lxml']
    missing_packages = []
    
    for package in required_packages:
        try:
            __import__(package)
        except ImportError:
            missing_packages.append(package)
    
    if missing_packages:
        print("=" * 60)
        print("⚠️  缺少以下依赖包：")
        for pkg in missing_packages:
            print(f"   - {pkg}")
        print("\n请运行以下命令安装依赖：")
        print("   pip install -r requirements.txt")
        print("\n或使用国内镜像：")
        print("   pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple")
        print("=" * 60)
        return False
    
    return True


def check_directories():
    """检查并创建必要的目录"""
    directories = ['templates', 'static', 'history']
    
    for directory in directories:
        if not os.path.exists(directory):
            os.makedirs(directory)
            print(f"✅ 创建目录: {directory}")


def main():
    """主函数"""
    print("=" * 60)
    print("⚽ 潜力华裔足球小将挖掘工具")
    print("=" * 60)
    
    # 检查依赖
    if not check_dependencies():
        sys.exit(1)
    
    # 检查目录
    check_directories()
    
    print("\n✅ 依赖检查完成，正在启动应用...")
    print("=" * 60)
    print("访问地址: http://127.0.0.1:5000")
    print("按 Ctrl+C 停止服务")
    print("=" * 60)
    print()
    
    # 导入并运行Flask应用
    try:
        from app import app
        app.run(debug=True, host='0.0.0.0', port=5000)
    except KeyboardInterrupt:
        print("\n\n程序已停止")
    except Exception as e:
        print(f"\n❌ 启动失败: {e}")
        sys.exit(1)


if __name__ == '__main__':
    main()

