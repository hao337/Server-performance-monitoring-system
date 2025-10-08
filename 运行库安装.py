import os
import sys
import platform
import subprocess
import time

# 目标依赖库列表
DEPS = "flask flask-cors psutil"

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
    """检测pip是否可用，若不可用则尝试修复"""
    print("\n=== 正在检测pip工具 ===")
    os_type = get_os()
    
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
        
        # 尝试修复pip
        print("⚠️ pip工具不可用，尝试自动修复...")
        fix_result = subprocess.run(
            [python_cmd, "-m", "ensurepip", "--upgrade"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        
        if fix_result.returncode == 0:
            print("✅ pip修复成功")
            return True
            
    except Exception as e:
        print(f"检测过程出错: {str(e)}")
    
    # 修复失败，提示手动修复
    print("❌ pip修复失败")
    print("手动修复命令：")
    print(f"  {python_cmd} -m ensurepip --upgrade")
    return False

def install_dependencies(python_cmd):
    """安装目标依赖库"""
    print("\n=== 开始安装依赖库 ===")
    print(f"目标依赖：{DEPS}")
    print("提示：安装过程可能需要1-3分钟（取决于网络速度），请耐心等待...\n")
    
    try:
        # 构建安装命令
        install_cmd = [
            python_cmd, "-m", "pip", "install",
            "--user", "-U",
            *DEPS.split()
        ]
        
        # 执行安装命令（显示输出）
        result = subprocess.run(
            install_cmd,
            text=True
        )
        
        if result.returncode == 0:
            print("\n✅ 所有依赖库安装成功！")
            return True
    
    except Exception as e:
        print(f"安装过程出错: {str(e)}")
    
    # 安装失败，提供国内源的手动命令
    print("\n❌ 依赖库安装失败")
    print("可能原因：")
    print("  1. 网络问题（建议检查网络或使用国内源）")
    print("  2. 权限不足（建议使用管理员/root权限重新运行）")
    
    # 生成使用清华源的命令
    print("使用国内源的手动安装命令：")
    print(f"  {python_cmd} -m pip install --user -U {DEPS} -i https://pypi.tuna.tsinghua.edu.cn/simple")
    return False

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
    print("    Python后端依赖自动安装工具")
    print("    目标依赖：flask、flask-cors、psutil")
    print("=========================================")
    
    # 显示操作系统信息
    print(f"\n检测到操作系统：{platform.system()}")
    
    # 步骤1：检测Python环境
    python_cmd, ok = check_python()
    if not ok:
        print("\n❌ 环境检测失败，程序退出")
        pause()
        sys.exit(1)
    
    # 步骤2：检测并修复pip
    if not check_pip(python_cmd):
        print("\n❌ pip检测失败，程序退出")
        pause()
        sys.exit(1)
    
    # 步骤3：安装依赖库
    if not install_dependencies(python_cmd):
        print("\n❌ 依赖安装未完成，程序退出")
        pause()
        sys.exit(1)
    
    # 所有步骤完成
    print("\n=========================================")
    print("🎉 所有操作完成！可正常运行Python后端程序")
    print("=========================================")
    pause()

if __name__ == "__main__":
    main()
