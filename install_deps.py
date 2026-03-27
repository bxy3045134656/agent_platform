import subprocess
import sys
import os
import platform

def install_package_with_fallback(package_name, version=None):
    """尝试多种方式安装单个包"""
    
    # 构建包名（包含版本号）
    if version:
        full_package = f"{package_name}=={version}"
    else:
        full_package = package_name
    
    print(f"📦 尝试安装 {full_package}")
    
    # 方法1: 使用清华镜像和预编译包
    cmd1 = [
        sys.executable, "-m", "pip", "install", full_package,
        "--index-url", "https://pypi.tuna.tsinghua.edu.cn/simple/",
        "--trusted-host", "pypi.tuna.tsinghua.edu.cn",
        "--only-binary", "all",
        "--quiet"
    ]
    
    try:
        result = subprocess.run(cmd1, capture_output=True, text=True, timeout=300)
        if result.returncode == 0:
            print(f"✅ {package_name} 安装成功 (方法1)")
            return True
    except subprocess.TimeoutExpired:
        print(f"⏰ {package_name} 安装超时")
    
    # 方法2: 使用阿里云镜像和预编译包
    cmd2 = [
        sys.executable, "-m", "pip", "install", full_package,
        "--index-url", "https://mirrors.aliyun.com/pypi/simple/",
        "--trusted-host", "mirrors.aliyun.com",
        "--only-binary", "all",
        "--quiet"
    ]
    
    try:
        result = subprocess.run(cmd2, capture_output=True, text=True, timeout=300)
        if result.returncode == 0:
            print(f"✅ {package_name} 安装成功 (方法2)")
            return True
    except subprocess.TimeoutExpired:
        print(f"⏰ {package_name} 安装超时")
    
    # 方法3: 尝试特定的wheel包
    if package_name in ['greenlet', 'gevent', 'cryptography', 'lxml', 'numpy', 'scipy', 'sqlalchemy', 'psycopg2', 'mysqlclient']:
        # 对于这些包，我们尝试寻找预编译的wheel
        cmd3 = [
            sys.executable, "-m", "pip", "install", full_package,
            "--find-links", "https://www.lfd.uci.edu/~gohlke/pythonlibs/",
            "--only-binary", "all",
            "--quiet"
        ]
        
        try:
            result = subprocess.run(cmd3, capture_output=True, text=True, timeout=300)
            if result.returncode == 0:
                print(f"✅ {package_name} 安装成功 (方法3 - 预编译wheel)")
                return True
        except subprocess.TimeoutExpired:
            print(f"⏰ {package_name} 安装超时")
    
    # 方法3.5: 针对sqlalchemy的特殊处理
    if package_name == 'sqlalchemy':
        # 尝试安装较早版本，可能有更好的预编译支持
        for version_suffix in ['', '==2.0.30', '==2.0.25', '==2.0.20']:
            try:
                alt_package = f"sqlalchemy{version_suffix}" if version_suffix else package_name
                cmd35 = [
                    sys.executable, "-m", "pip", "install", alt_package,
                    "--index-url", "https://pypi.tuna.tsinghua.edu.cn/simple/",
                    "--trusted-host", "pypi.tuna.tsinghua.edu.cn",
                    "--only-binary", "all",
                    "--quiet"
                ]
                
                result = subprocess.run(cmd35, capture_output=True, text=True, timeout=300)
                if result.returncode == 0:
                    print(f"✅ {package_name} 安装成功 (方法3.5 - 替代版本)")
                    return True
            except subprocess.TimeoutExpired:
                print(f"⏰ {package_name} 替代版本安装超时")
        
        # 再次尝试从wheel网站
        try:
            cmd36 = [
                sys.executable, "-m", "pip", "install", "sqlalchemy",
                "--find-links", "https://www.lfd.uci.edu/~gohlke/pythonlibs/",
                "--prefer-binary",
                "--quiet"
            ]
            
            result = subprocess.run(cmd36, capture_output=True, text=True, timeout=300)
            if result.returncode == 0:
                print(f"✅ {package_name} 安装成功 (方法3.6 - wheel网站)")
                return True
        except subprocess.TimeoutExpired:
            print(f"⏰ {package_name} wheel网站安装超时")
        
        try:
            result = subprocess.run(cmd3, capture_output=True, text=True, timeout=300)
            if result.returncode == 0:
                print(f"✅ {package_name} 安装成功 (方法3 - 预编译wheel)")
                return True
        except subprocess.TimeoutExpired:
            print(f"⏰ {package_name} 安装超时")
    
    # 方法4: 最后尝试默认安装
    cmd4 = [
        sys.executable, "-m", "pip", "install", full_package,
        "--quiet"
    ]
    
    try:
        result = subprocess.run(cmd4, capture_output=True, text=True, timeout=300)
        if result.returncode == 0:
            print(f"✅ {package_name} 安装成功 (方法4 - 默认)")
            return True
    except subprocess.TimeoutExpired:
        print(f"⏰ {package_name} 安装超时")
    
    print(f"❌ {package_name} 安装失败")
    return False

def main():
    print("🔄 开始安装AgentHub依赖...")
    print(f"💻 Python版本: {sys.version}")
    print(f"🖥️  系统: {platform.system()} {platform.machine()}")
    print()
    
    # 读取requirements.txt
    requirements_path = os.path.join("backend", "requirements.txt")
    if not os.path.exists(requirements_path):
        print("❌ 未找到 backend/requirements.txt")
        return False
    
    with open(requirements_path, 'r', encoding='utf-8') as f:
        requirements = f.readlines()
    
    # 解析包名和版本
    packages = []
    for line in requirements:
        line = line.strip()
        if line and not line.startswith('#'):
            if '==' in line:
                name, version = line.split('==', 1)
                packages.append((name.strip(), version.strip()))
            else:
                packages.append((line.strip(), None))
    
    print(f"📋 检测到 {len(packages)} 个依赖包:")
    for name, version in packages:
        if version:
            print(f"  - {name}=={version}")
        else:
            print(f"  - {name}")
    print()
    
    # 升级pip
    print("⬆️  升级pip...")
    try:
        subprocess.run([sys.executable, "-m", "pip", "install", "--upgrade", "pip"], 
                      capture_output=True, check=True)
        print("✅ pip升级成功")
    except:
        print("⚠️  pip升级失败，继续安装...")
    print()
    
    # 逐个安装包
    failed_packages = []
    success_count = 0
    
    for package_name, version in packages:
        print(f"🔄 处理 {package_name}...")
        if install_package_with_fallback(package_name, version):
            success_count += 1
        else:
            failed_packages.append((package_name, version))
        print()
    
    # 总结
    print("=" * 50)
    print(f"📊 安装结果: {success_count}/{len(packages)} 个包安装成功")
    
    if failed_packages:
        print("\n❌ 安装失败的包:")
        for name, version in failed_packages:
            if version:
                print(f"  - {name}=={version}")
            else:
                print(f"  - {name}")
        
        print("\n💡 解决方案:")
        print("   1. 安装 Microsoft C++ Build Tools")
        print("   2. 访问: https://visualstudio.microsoft.com/visual-cpp-build-tools/")
        print("   3. 安装后重新运行此脚本")
        
        return False
    else:
        print("\n🎉 所有依赖包安装成功!")
        return True

if __name__ == "__main__":
    success = main()
    if not success:
        print("\n⚠️  部分包安装失败，请按提示操作后重试")
        input("按任意键退出...")
    else:
        print("\n🚀 依赖安装完成，可以启动服务了!")
        input("按任意键退出...")