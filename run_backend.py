import os
import sys
from pathlib import Path

def run_backend():
    # 添加项目根目录到Python路径
    project_root = Path(__file__).parent
    sys.path.insert(0, str(project_root))
    
    # 添加backend目录到Python路径
    backend_dir = Path(__file__).parent / "backend"
    sys.path.insert(0, str(backend_dir))

    # 设置当前工作目录
    os.chdir(project_root)

    # 从正确的模块路径导入
    import backend.app.main
    import uvicorn
    
    # 启动服务器
    uvicorn.run(
        backend.app.main.app,
        host="0.0.0.0",
        port=8000,
        reload=False  # 在生产环境中关闭热重载
    )

if __name__ == "__main__":
    run_backend()
