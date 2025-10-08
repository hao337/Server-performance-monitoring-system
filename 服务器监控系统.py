import platform
import socket
import time
import psutil
import sys
import os
import ctypes
from flask import Flask, jsonify, request
from flask_cors import CORS

# 确保中文显示正常
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')
sys.path.append("C:\\Program Files\\Python\\Lib\\site-packages")

app = Flask(__name__)
CORS(app)

# 配置（全局变量，主块可直接访问/修改）
PORT = 10086
USE_HTTPS = False  # 是否使用HTTPS
SSL_CERT_PATH = "cert.pem"  # SSL证书路径
SSL_KEY_PATH = "key.pem"    # SSL密钥路径
REFRESH_INTERVAL = 5  # 监控间隔(秒)
CPU_SAMPLE_COUNT = 5  # CPU采样次数
CPU_SAMPLE_INTERVAL = 0.2  # 采样间隔(秒)
NETWORK_SAMPLE_INTERVAL = 1  # 网络采样间隔(秒)
EXTERNAL_ACCESS_URL = None  # 外部访问地址，内网穿透时配置（例如："https://yourdomain.com:port" 或 "http://123.123.123.123:port"）

# 存储上次网络统计数据用于计算速度
last_network_stats = None
last_network_time = 0

def is_admin():
    """检查当前是否具有管理员/root权限"""
    try:
        if platform.system() == "Windows":
            return ctypes.windll.shell32.IsUserAnAdmin()
        else:
            # Unix-like系统，UID为0表示root
            return os.geteuid() == 0
    except Exception:
        return False

def print_system_info():
    """打印系统信息，帮助诊断问题"""
    print("\n=== 系统信息 ===")
    print(f"操作系统: {platform.system()} {platform.release()} {platform.machine()}")
    print(f"Python版本: {sys.version.split()[0]}")
    print(f"管理员权限: {'是' if is_admin() else '否'}")
    print(f"当前工作目录: {os.getcwd()}")
    print(f"使用协议: {'HTTPS' if USE_HTTPS else 'HTTP'}")
    print("================\n")

def check_dependencies():
    """检查必要的依赖是否已安装"""
    required = ['flask', 'flask_cors', 'psutil']
    missing = []
    
    for pkg in required:
        try:
            __import__(pkg)
        except ImportError:
            missing.append(pkg)
    
    if missing:
        print(f"错误：缺少必要的依赖库: {', '.join(missing)}")
        print("请运行以下命令安装：")
        print(f"pip install {' '.join(missing)}")
        return False
    return True

def find_available_port(start_port):
    """寻找可用端口"""
    port = start_port
    while port < start_port + 100:  # 检查接下来100个端口
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            if s.connect_ex(('localhost', port)) != 0:
                return port
        port += 1
    return None

def get_local_ip_addresses():
    """获取所有本地IP地址"""
    ip_addresses = []
    try:
        # 获取所有网络接口的IP地址
        for interface, addrs in psutil.net_if_addrs().items():
            for addr in addrs:
                if addr.family == socket.AF_INET and not addr.address.startswith('127.'):
                    ip_addresses.append(addr.address)
        # 去重并保持顺序
        ip_addresses = list(dict.fromkeys(ip_addresses))
    except Exception as e:
        print(f"获取本地IP地址失败: {e}")
    return ip_addresses

def get_protocol():
    """获取当前使用的协议（http或https）"""
    return "https" if USE_HTTPS else "http"

def print_network_debug_info():
    """打印网络调试信息，帮助排查连接问题"""
    print("\n=== 网络调试信息 ===")
    print(f"主机名: {socket.gethostname()}")
    print("IP地址列表:")
    local_ips = get_local_ip_addresses()
    if local_ips:
        for ip in local_ips:
            print(f"  - {ip}")
    else:
        print("  未找到有效IP地址")
    print(f"监听端口: {PORT}")
    print(f"使用协议: {get_protocol()}")
    print("===================\n")

def print_access_info():
    """打印访问信息，优化内网穿透场景"""
    print("\n=== 访问信息 ===")
    local_ips = get_local_ip_addresses()
    protocol = get_protocol()
    
    # 本地访问地址
    print("本地访问地址:")
    print(f"  - {protocol}://localhost:{PORT}")
    if local_ips:
        print("  - 局域网访问地址:")
        for ip in local_ips:
            print(f"    * {protocol}://{ip}:{PORT}")
    
    # 外部访问地址（如果配置）
    if EXTERNAL_ACCESS_URL:
        print("\n外部访问地址 (内网穿透):")
        print(f"  - {EXTERNAL_ACCESS_URL}")
        print(f"  - 监控数据接口: {EXTERNAL_ACCESS_URL}/api/light-monitor")
    else:
        print("\n提示: 若需外部访问，请配置EXTERNAL_ACCESS_URL变量或使用内网穿透工具")
        print("      常见内网穿透工具: ngrok, frp, natapp等")
    print("================\n")

def get_cpu_info():
    """获取CPU详细信息，增强错误处理"""
    try:
        cpu_info = {
            "型号": platform.processor(),
            "核心数": psutil.cpu_count(logical=False) or 0,
            "线程数": psutil.cpu_count(logical=True) or 0
        }
        
        # 获取CPU频率，增加兼容性处理
        try:
            freq = psutil.cpu_freq()
            if freq:
                cpu_info["当前频率(GHz)"] = round(freq.current / 1000, 2)
                cpu_info["最大频率(GHz)"] = round(freq.max / 1000, 2)
                cpu_info["最小频率(GHz)"] = round(freq.min / 1000, 2)
            else:
                cpu_info["当前频率(GHz)"] = "不支持"
                cpu_info["最大频率(GHz)"] = "不支持"
                cpu_info["最小频率(GHz)"] = "不支持"
        except Exception as e:
            print(f"获取CPU频率失败: {e}")
            cpu_info["当前频率(GHz)"] = "不支持"
            cpu_info["最大频率(GHz)"] = "不支持"
            cpu_info["最小频率(GHz)"] = "不支持"
        
        # 多次采样以提高准确性
        total_percentages = []
        core_percentages = []
        
        # 首次采样（预热）
        psutil.cpu_percent(interval=CPU_SAMPLE_INTERVAL, percpu=True)
        
        # 进行多次采样
        for _ in range(CPU_SAMPLE_COUNT):
            try:
                total_percent = psutil.cpu_percent(interval=CPU_SAMPLE_INTERVAL)
                core_percent = psutil.cpu_percent(interval=0, percpu=True)
                
                total_percentages.append(total_percent)
                core_percentages.append(core_percent)
            except Exception as e:
                print(f"CPU采样失败: {e}")
                continue
        
        if total_percentages:
            avg_total = round(sum(total_percentages) / len(total_percentages), 1)
            cpu_info["总体使用率(%)"] = avg_total
        else:
            cpu_info["总体使用率(%)"] = "获取失败"
        
        # 计算各核心平均使用率
        if core_percentages and len(core_percentages) > 0:
            num_cores = len(core_percentages[0])
            avg_cores = []
            
            for i in range(num_cores):
                core_values = [core_percentages[j][i] for j in range(len(core_percentages))]
                avg_core = round(sum(core_values) / len(core_values), 1)
                avg_cores.append(avg_core)
            
            cpu_info["核心使用率(%)"] = {i: avg_cores[i] for i in range(num_cores)}
        else:
            cpu_info["核心使用率(%)"] = "获取失败"
        
        # 获取CPU时间分布
        try:
            cpu_times = psutil.cpu_times()
            total_time = sum(cpu_times)
            
            if total_time > 0:
                cpu_info["用户使用率(%)"] = round((cpu_times.user / total_time) * 100, 1)
                cpu_info["系统使用率(%)"] = round((cpu_times.system / total_time) * 100, 1)
                cpu_info["空闲率(%)"] = round((cpu_times.idle / total_time) * 100, 1)
        except Exception as e:
            print(f"获取CPU时间分布失败: {e}")
        
        return cpu_info
        
    except Exception as e:
        return {"错误": str(e)}

def get_memory_info():
    """获取内存使用率信息"""
    try:
        virtual = psutil.virtual_memory()
        return {
            "总体使用率(%)": virtual.percent,
            "已用(GB)": round(virtual.used / (1024 **3), 2),
            "总量(GB)": round(virtual.total / (1024** 3), 2),
            "可用(GB)": round(virtual.available / (1024 **3), 2)
        }
    except Exception as e:
        return {"错误": str(e)}

def get_network_info():
    """获取网络状态信息，增强兼容性"""
    # 函数内修改全局变量，需要global声明
    global last_network_stats, last_network_time
    try:
        network_info = {}
        
        # 获取网络接口列表及信息
        interfaces = []
        try:
            net_if_addrs = psutil.net_if_addrs()
            net_if_stats = psutil.net_if_stats()
            
            for iface_name, addrs in net_if_addrs.items():
                iface_stats = net_if_stats.get(iface_name, None)
                interface = {
                    "name": iface_name,
                    "status": "up" if (iface_stats and iface_stats.isup) else "down",
                    "speed": f"{iface_stats.speed} Mbps" if (iface_stats and iface_stats.speed > 0) else "未知",
                    "ip": None,
                    "mac": None
                }
                
                for addr in addrs:
                    if addr.family == socket.AF_INET:
                        interface["ip"] = addr.address
                    elif addr.family == psutil.AF_LINK:
                        interface["mac"] = addr.address
                
                interfaces.append(interface)
            
            network_info["网络接口"] = interfaces
        except Exception as e:
            print(f"获取网络接口信息失败: {e}")
            network_info["网络接口"] = []
        
        # 确定主要网络状态
        up_interfaces = [iface for iface in interfaces if iface["status"] == "up"]
        network_info["状态"] = "已连接" if up_interfaces else "未连接"
        
        # 获取网络IO统计
        try:
            net_io = psutil.net_io_counters()
            
            # 计算总上传/下载流量(MB)
            network_info["总上传(MB)"] = round(net_io.bytes_sent / (1024 ** 2), 2)
            network_info["总下载(MB)"] = round(net_io.bytes_recv / (1024 ** 2), 2)
            
            # 计算上传/下载速度(KB/s)
            current_time = time.time()
            if last_network_stats and (current_time - last_network_time) > 0:
                time_diff = current_time - last_network_time
                
                # 计算上传速度
                sent_diff = net_io.bytes_sent - last_network_stats.bytes_sent
                upload_speed = round(sent_diff / (1024 * time_diff), 1)
                
                # 计算下载速度
                recv_diff = net_io.bytes_recv - last_network_stats.bytes_recv
                download_speed = round(recv_diff / (1024 * time_diff), 1)
                
                network_info["上传速度(KB/s)"] = upload_speed
                network_info["下载速度(KB/s)"] = download_speed
            else:
                # 首次采样，无法计算速度
                network_info["上传速度(KB/s)"] = 0
                network_info["下载速度(KB/s)"] = 0
            
            # 保存当前统计数据和时间用于下次计算
            last_network_stats = net_io
            last_network_time = current_time
        except Exception as e:
            print(f"获取网络IO统计失败: {e}")
            network_info["错误"] = "无法获取网络流量信息"
        
        return network_info
    except Exception as e:
        return {"错误": str(e)}

def get_port_monitoring_info():
    """获取端口和端口连接数监控信息，增强跨系统兼容性"""
    try:
        port_connections = {}
        port_status = {}
        total_connections = 0
        
        # 活跃连接状态列表，根据实际情况调整
        active_states = {'LISTEN', 'ESTABLISHED', 'SYN_SENT', 'SYN_RECV', 'FIN_WAIT1', 'FIN_WAIT2'}
        
        try:
            # 尝试获取TCP连接，增加错误处理
            connections = psutil.net_connections(kind='tcp')
            
            # 处理每个连接
            for conn in connections[:100]:  # 限制最多处理100个连接
                # 只统计有本地地址且处于活跃状态的连接
                if conn.laddr and conn.status in active_states:
                    port = conn.laddr[1]
                    status = conn.status
                    
                    # 更新端口连接数
                    if port in port_connections:
                        port_connections[port] += 1
                    else:
                        port_connections[port] = 1
                    
                    # 初始化该端口的状态字典
                    if port not in port_status:
                        port_status[port] = {}
                    
                    # 更新端口状态统计
                    if status in port_status[port]:
                        port_status[port][status] += 1
                    else:
                        port_status[port][status] = 1
                    
                    total_connections += 1
        
        except PermissionError:
            return {
                "错误": "没有足够权限获取端口信息",
                "提示": "请以管理员/root身份运行程序"
            }
        except Exception as e:
            return {
                "错误": f"获取端口信息失败: {str(e)}",
                "提示": f"在{platform.system()}上可能需要特定权限"
            }
        
        # 按连接数排序端口
        sorted_ports = sorted(port_connections.items(), key=lambda x: x[1], reverse=True)
        
        return {
            "总连接数": total_connections,
            "端口连接数": dict(sorted_ports),
            "端口状态统计": port_status,
            "监控时间": time.strftime('%Y-%m-%d %H:%M:%S'),
            "统计说明": "仅包含活跃状态的连接"
        }
    except Exception as e:
        return {
            "错误": str(e),
            "提示": "请检查是否有足够权限"
        }

@app.route('/')
def index():
    """根路径信息页面，显示所有可用接口"""
    if EXTERNAL_ACCESS_URL:
        base_url = EXTERNAL_ACCESS_URL
    else:
        protocol = get_protocol()
        base_url = f"{protocol}://{request.host}"
    
    return f"""
    <h1>系统监控服务运行中</h1>
    <p>可用接口：</p>
    <ul>
        <li><a href="{base_url}/api/health">健康检查</a></li>
        <li><a href="{base_url}/api/light-monitor">监控数据</a></li>
    </ul>
    <p>建议刷新间隔：{REFRESH_INTERVAL}秒</p>
    """

@app.route('/api/health')
def health_check():
    """健康检查接口"""
    protocol = get_protocol()
    return jsonify({
        "状态": "正常",
        "服务时间": time.strftime('%Y-%m-%d %H:%M:%S'),
        "监控间隔(秒)": REFRESH_INTERVAL,
        "操作系统": f"{platform.system()} {platform.release()}",
        "使用协议": protocol,
        "管理员权限": is_admin(),
        "本地访问地址": [f"{protocol}://{ip}:{PORT}" for ip in get_local_ip_addresses()] + [f"{protocol}://localhost:{PORT}"],
        "外部访问地址": EXTERNAL_ACCESS_URL if EXTERNAL_ACCESS_URL else "未配置"
    })

@app.route('/api/light-monitor')
def light_monitor():
    """包含端口监控的主接口"""
    try:
        protocol = get_protocol()
        return jsonify({
            "状态": "成功",
            "时间戳": time.strftime('%Y-%m-%d %H:%M:%S'),
            "CPU信息": get_cpu_info(),
            "内存信息": get_memory_info(),
            "网络信息": get_network_info(),
            "端口监控": get_port_monitoring_info(),
            "建议刷新间隔(秒)": REFRESH_INTERVAL,
            "服务地址": {
                "使用协议": protocol,
                "本地地址": [f"{protocol}://{ip}:{PORT}" for ip in get_local_ip_addresses()] + [f"{protocol}://localhost:{PORT}"],
                "外部访问地址": EXTERNAL_ACCESS_URL if EXTERNAL_ACCESS_URL else "未配置"
            }
        })
    except Exception as e:
        return jsonify({
            "状态": "失败",
            "错误信息": str(e),
            "建议": "查看服务端日志获取详细错误信息"
        }), 500

def run_server():
    """运行服务器的封装函数，便于错误处理"""
    try:
        # 准备SSL上下文（如果使用HTTPS）
        ssl_context = None
        if USE_HTTPS:
            # 检查证书文件是否存在
            if not os.path.exists(SSL_CERT_PATH):
                print(f"错误：SSL证书文件 '{SSL_CERT_PATH}' 不存在")
                return False
            if not os.path.exists(SSL_KEY_PATH):
                print(f"错误：SSL密钥文件 '{SSL_KEY_PATH}' 不存在")
                return False
                
            ssl_context = (SSL_CERT_PATH, SSL_KEY_PATH)
        
        # 绑定到0.0.0.0以允许所有网络接口访问，便于内网穿透
        app.run(
            host='0.0.0.0',
            port=PORT,
            debug=False,
            use_reloader=False,
            threaded=True,
            ssl_context=ssl_context
        )
        return True
    except Exception as e:
        print(f"服务器运行错误: {e}")
        return False

if __name__ == "__main__":
    try:
        # 处理命令行参数（端口和HTTPS选项）
        for arg in sys.argv[1:]:
            if arg.startswith("--port="):
                try:
                    PORT = int(arg.split("=")[1])
                except ValueError:
                    print(f"警告：无效的端口号 {arg.split('=')[1]}，使用默认端口 {PORT}")
            elif arg == "--https":
                USE_HTTPS = True
            elif arg.startswith("--cert="):
                SSL_CERT_PATH = arg.split("=")[1]
            elif arg.startswith("--key="):
                SSL_KEY_PATH = arg.split("=")[1]
        
        # 启动前的环境检查
        print("=== 系统监控服务启动检查 ===")
        
        # 1. 打印系统信息
        print_system_info()
        
        # 2. 检查依赖
        if not check_dependencies():
            print("依赖检查失败，无法启动服务")
            sys.exit(1)
        
        # 3. 检查端口可用性
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            if s.connect_ex(('localhost', PORT)) == 0:
                print(f"端口 {PORT} 已被占用")
                new_port = find_available_port(PORT + 1)
                if new_port:
                    print(f"自动切换到可用端口: {new_port}")
                    PORT = new_port
                else:
                    print("未找到可用端口，请手动修改PORT变量")
                    sys.exit(1)
        
        # 4. 打印网络调试信息
        print_network_debug_info()
        
        # 5. 打印访问信息（优化内网穿透场景）
        print_access_info()
        
        # 6. 权限提示
        if not is_admin():
            print("警告：非管理员权限运行，部分功能可能受限")
            if platform.system() == "Windows":
                print("建议：右键选择'以管理员身份运行'以获得完整功能")
            else:
                print("建议：使用sudo命令运行以获得完整功能")
        
        # 7. HTTPS相关提示
        if USE_HTTPS:
            print("\nHTTPS配置信息:")
            print(f"  证书路径: {SSL_CERT_PATH}")
            print(f"  密钥路径: {SSL_KEY_PATH}")
            print("  提示: 如果需要生成自签名证书，可以使用以下命令:")
            print("        openssl req -x509 -newkey rsa:4096 -nodes -out cert.pem -keyout key.pem -days 365")
        
        # 8. 内网穿透提示
        print("\n内网穿透配置指南:")
        print(f"1. 确保服务已绑定到0.0.0.0（本程序默认配置）")
        print(f"2. 配置内网穿透工具将外部端口映射到本机的 {PORT} 端口")
        print(f"3. 在本程序中设置EXTERNAL_ACCESS_URL为穿透后的外部地址")
        print(f"4. 常见工具: ngrok (ngrok {get_protocol()} {PORT}), frp, natapp等")
        
        # 9. 启动服务
        print(f"\n服务启动成功，使用{get_protocol().upper()}协议，按Ctrl+C停止服务...")
        
        if not run_server():
            print("服务启动失败")
            sys.exit(1)
            
    except PermissionError:
        print(f"权限错误：没有权限使用端口 {PORT}")
        if platform.system() == "Windows":
            print("解决方案：")
            print("1. 以管理员身份运行程序")
            print("2. 尝试使用高于1024的端口号")
        else:
            print("解决方案：")
            print("1. 使用sudo命令运行程序")
            print("2. 尝试使用高于1024的端口号")
        sys.exit(1)
    except Exception as e:
        print(f"启动失败: {str(e)}")
        # 打印详细的错误堆栈信息
        import traceback
        print("错误详情:")
        traceback.print_exc()
        sys.exit(1)
