


"""
Copyright (c) 2025 yanguangshun. All rights reserved.

Azathoth包入口点，CLI功能已废弃.

作者: yanguangshun
最后修改时间: 2025-12-28
"""

import sys

def main():
    """主入口点，提供CLI废弃信息."""
    print("🚨 Azathoth欢迎您!")
    print("")
    print("📱 请使用Web界面访问服务")
    print("   poetry run poe serve_web")
    print("   poetry run poe serve_web_frontend")
    print("")
    print("🌐 然后访问: http://localhost:3000")
    
    sys.exit(1)

if __name__ == "__main__":
    main()
