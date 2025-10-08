import os
import sys
import platform
import subprocess

# 目标卸载的依赖库列表（与安装工具对应）
DEPS = ["flask", "flask-cors", "psutil"]

def get_os():
    """获取当前操作系统类型"""
    return platform.system().lower()

def set_console_utf8():
    """设置控制台编码为UTF-8，解决中文显示问题"""
    os_type = get_os()
    if os_type == "windows":
        # Windows系统设置编码
        try:
            # 更改控制台输出编码
            subprocess.run(
                ["cmd", "/c", "chcp", "65001"],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                shell=True
            )
            # 设置标准输出编码
            sys.stdout.reconfigure(encoding='utf-8')
            sys.stderr.reconfigure(encoding='utf-8')
        except Exception:
            pass  # 忽略设置失败的情况

def check_python():
    """检测Python环境是否可用"""
    print("=== 正在检测Python环境 ===")
    os_type = get_os()
    
    # 检测顺序：根据操作系统优先检测常用命令
    check_list = ["python3", "python"]
    if os_type == "windows":
        check_list = ["python", "py", "python3"]
    
    for cmd in check_list:
        try:
            # 执行版本检测命令
            result = subprocess.run(
                [cmd, "--version"],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
            # Python的版本信息通常输出到stderr
            if result.returncode == 0 or "Python" in result.stderr:
                print(f"✅ 找到Python命令：{cmd}")
                return cmd, True
        except (FileNotFoundError, PermissionError):
            continue
    
    # 未找到Python
    print("❌ 未检测到Python环境")
    print("提示：请先安装Python，并确保已添加到系统PATH")
    
    # 针对不同系统显示安装建议
    if os_type == "linux":
        print("Ubuntu/Debian安装命令: sudo apt install python3 python3-pip")
        print("Fedora/RHEL安装命令: sudo dnf install python3 python3-pip")
    elif os_type == "darwin":  # macOS
        print("推荐使用Homebrew安装: brew install python3")
        print("或从官网下载: https://www.python.org/downloads/macos/")
    else:  # Windows或其他系统
        print("推荐下载地址：https://www.python.org/downloads/")
    
    return "", False

def check_pip(python_cmd):
    """检测pip是否可用"""
    print("\n=== 正在检测pip工具 ===")
    
    try:
        # 检测pip是否可用
        result = subprocess.run(
            [python_cmd, "-m", "pip", "--version"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        
        if result.returncode == 0:
            print("✅ pip工具可用")
            return True
        else:
            print("❌ pip工具不可用")
            print("提示：请先修复pip环境再尝试卸载")
            print(f"  修复命令: {python_cmd} -m ensurepip --upgrade")
            return False
            
    except Exception as e:
        print(f"检测过程出错: {str(e)}")
        return False

def check_installed_packages(python_cmd):
    """检查哪些目标依赖库已安装（使用pip list）"""
    print("\n=== 检测已安装的依赖库 ===")
    installed = []
    not_installed = []
    
    try:
        # 获取已安装包列表
        result = subprocess.run(
            [python_cmd, "-m", "pip", "list", "--format=freeze"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        
        if result.returncode != 0:
            print("获取已安装包列表失败，将尝试直接卸载")
            return DEPS, []
        
        installed_packages = result.stdout.lower()
        
        for pkg in DEPS:
            # 检查包是否已安装（处理大小写和版本号）
            if pkg.lower() in installed_packages:
                installed.append(pkg)
                print(f"✅ {pkg} 已安装")
            else:
                not_installed.append(pkg)
                print(f"❌ {pkg} 未安装")
    
    except Exception as e:
        print(f"检查过程出错: {str(e)}")
        # 出错时尝试卸载所有目标包
        return DEPS, []
    
    return installed, not_installed

def uninstall_dependencies(python_cmd, packages):
    """卸载指定的依赖库"""
    if not packages:
        print("\n没有需要卸载的依赖库")
        return True
        
    print("\n=== 开始卸载依赖库 ===")
    print(f"目标卸载：{', '.join(packages)}")
    print("提示：卸载过程可能需要片刻，请耐心等待...\n")
    
    try:
        # 构建卸载命令
        uninstall_cmd = [
            python_cmd, "-m", "pip", "uninstall",
            "-y",  # 自动确认卸载
            *packages
        ]
        
        # 执行卸载命令（显示输出）
        result = subprocess.run(
            uninstall_cmd,
            text=True
        )
        
        if result.returncode == 0:
            print("\n✅ 所有指定的依赖库卸载成功！")
            return True
        else:
            print(f"\n❌ 卸载过程返回错误代码: {result.returncode}")
            return False
    
    except Exception as e:
        print(f"卸载过程出错: {str(e)}")
        return False

def verify_uninstallation(python_cmd):
    """验证卸载是否成功"""
    print("\n=== 验证卸载结果 ===")
    remaining = []
    
    try:
        # 获取已安装包列表
        result = subprocess.run(
            [python_cmd, "-m", "pip", "list", "--format=freeze"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        
        installed_packages = result.stdout.lower()
        
        for pkg in DEPS:
            if pkg.lower() in installed_packages:
                remaining.append(pkg)
                print(f"⚠️ {pkg} 仍未卸载")
            else:
                print(f"✅ {pkg} 已成功卸载")
    
    except Exception as e:
        print(f"验证过程出错: {str(e)}")
        return False
    
    return len(remaining) == 0

def pause():
    """暂停程序，等待用户按键"""
    print("\n按任意键继续...", end="", flush=True)
    try:
        # 跨平台的按键检测
        if sys.platform.startswith('win'):
            import msvcrt
            msvcrt.getch()
        else:
            import tty, termios
            fd = sys.stdin.fileno()
            old_settings = termios.tcgetattr(fd)
            try:
                tty.setraw(sys.stdin.fileno())
                sys.stdin.read(1)
            finally:
                termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)
        print()
    except Exception:
        # 若上述方法失败，使用输入等待
        input()

def main():
    # 设置控制台编码
    set_console_utf8()
    
    # 打印欢迎信息
    print("=========================================")
    print("    Python后端依赖自动卸载工具")
    print("    目标卸载：flask、flask-cors、psutil")
    print("=========================================")
    
    # 显示操作系统信息
    print(f"\n检测到操作系统：{platform.system()}")
    
    # 步骤1：检测Python环境
    python_cmd, ok = check_python()
    if not ok:
        print("\n❌ 环境检测失败，程序退出")
        pause()
        sys.exit(1)
    
    # 步骤2：检测pip
    if not check_pip(python_cmd):
        print("\n❌ pip检测失败，程序退出")
        pause()
        sys.exit(1)
    
    # 步骤3：检查已安装的包
    installed, _ = check_installed_packages(python_cmd)
    if not installed:
        print("\n所有目标依赖库均未安装，无需卸载")
        pause()
        sys.exit(0)
    
    # 步骤4：卸载依赖库
    if not uninstall_dependencies(python_cmd, installed):
        print("\n❌ 依赖库卸载未完成")
        pause()
        sys.exit(1)
    
    # 步骤5：验证卸载结果
    if not verify_uninstallation(python_cmd):
        print("\n⚠️ 部分依赖库未能成功卸载")
        print("建议手动卸载剩余的依赖库：")
        print(f"  {python_cmd} -m pip uninstall -y {' '.join(DEPS)}")
    else:
        print("\n=========================================")
        print("🎉 所有操作完成！指定的依赖库已成功卸载")
        print("=========================================")
    
    pause()

if __name__ == "__main__":
    main()
