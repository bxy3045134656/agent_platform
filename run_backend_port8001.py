import os
import sys
from pathlib import Path

# 获取项目根目录
project_root = Path(__file__).parent
backend_dir = project_root / "backend"

# 将backend目录添加到Python路径
sys.path.insert(0, str(backend_dir))

# 切换到backend目录
os.chdir(backend_dir)

def run_backend():
    # 现在可以直接导入app模块
    import app.main
    import uvicorn
    
    # 启动服务器，使用8001端口避免冲突
    uvicorn.run(
        app.main.app,
        host="0.0.0.0",
        port=8001,  # 使用8001端口
        reload=False
    )

if __name__ == "__main__":
    run_backend()