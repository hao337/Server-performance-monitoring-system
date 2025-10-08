import sys
import platform
import subprocess
import ctypes

def check_dependency(package_name, import_name=None):
    """检查单个依赖是否安装"""
    if import_name is None:
        import_name = package_name.replace("-", "_")
    
    try:
        __import__(import_name)
        return True
    except ImportError:
        return False

def get_pip_command():
    """获取系统中可用的pip命令"""
    pip_commands = ['pip', 'pip3', 'python -m pip', 'python3 -m pip']
    
    for cmd in pip_commands:
        try:
            result = subprocess.run(
                cmd.split() + ['--version'],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
            if result.returncode == 0:
                return cmd
        except Exception:
            continue
    return None

def is_admin():
    """检查是否具有管理员权限"""
    try:
        if platform.system() == "Windows":
            return ctypes.windll.shell32.IsUserAnAdmin()
        else:
            import os
            return os.geteuid() == 0
    except Exception:
        return False

def main():
    # 定义需要检查的依赖
    dependencies = {
        'flask': 'flask',
        'flask-cors': 'flask_cors',
        'psutil': 'psutil'
    }
    
    # 检查结果
    installed = []
    missing = []
    
    print("=== 系统监控服务依赖检查 ===")
    print(f"操作系统: {platform.system()} {platform.release()}")
    print(f"Python版本: {sys.version.split()[0]}")
    print(f"管理员权限: {'是' if is_admin() else '否'}\n")
    
    # 检查每个依赖
    for pkg, import_name in dependencies.items():
        if check_dependency(pkg, import_name):
            installed.append(pkg)
            print(f"✅ {pkg} - 已安装")
        else:
            missing.append(pkg)
            print(f"❌ {pkg} - 未安装")
    
    # 输出结果总结
    print("\n=== 检查结果 ===")
    print(f"已安装: {len(installed)}/{len(dependencies)}")
    print(f"缺失: {len(missing)}/{len(dependencies)}")
    
    # 提供安装建议
    if missing:
        pip_cmd = get_pip_command()
        if pip_cmd:
            install_cmd = f"{pip_cmd} install {' '.join(missing)}"
            print("\n建议安装命令:")
            print(f"  {install_cmd}")
            
            # 权限提示
            if not is_admin():
                if platform.system() == "Windows":
                    print("\n提示: 可能需要管理员权限，建议:")
                    print("  1. 右键命令提示符 -> 以管理员身份运行")
                    print(f"  2. 执行: {install_cmd}")
                else:
                    print("\n提示: 可能需要root权限，建议:")
                    print(f"  sudo {install_cmd}")
        else:
            print("\n错误: 未找到pip命令，请确保Python已正确安装")
    
    if not missing:
        print("\n🎉 所有必要依赖均已安装，可以正常运行系统监控服务")

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"检查过程出错: {str(e)}")
    # 保持窗口打开
    input("\n按任意键退出...")
