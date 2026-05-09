import ctypes
import os
import sys

# 让 Python 能找到 SDK Python 封装（MvCameraControl_class.py 等）
mvimport_dir = os.path.join(os.path.dirname(__file__), "SDK", "MvImport")
if mvimport_dir not in sys.path:
    sys.path.insert(0, mvimport_dir)

# 让 Windows 能在运行时找到对应 DLL（MvCameraControl.dll 等）
try:
    os.add_dll_directory(mvimport_dir)
    print("Added DLL directory via os.add_dll_directory.")
except AttributeError:
    os.environ["PATH"] = mvimport_dir + os.pathsep + os.environ.get("PATH", "")
    print("Added DLL directory via PATH.")

# MVS Runtime 目录（很多依赖 DLL 在这里）
runtime_dirs = [
    r"C:\Program Files (x86)\Common Files\MVS\Runtime\Win64_x64",
    r"C:\Program Files (x86)\Common Files\MVS\Runtime\Win32_i86",
]
for d in runtime_dirs:
    if os.path.isdir(d):
        try:
            os.add_dll_directory(d)
            print("Added runtime DLL directory:", d)
        except AttributeError:
            os.environ["PATH"] = d + os.pathsep + os.environ.get("PATH", "")
            print("Added runtime DLL directory via PATH:", d)
    else:
        print("Runtime dir not found:", d)

# MvCameraControl_class.py 在导入阶段会用 WinDLL("MvCameraControl.dll") 加载 DLL。
# 为确保稳定：先预加载绝对路径 DLL，并在导入期间临时切到 MvImport 目录。
_prev_cwd = os.getcwd()
try:
    dll_path = os.path.join(mvimport_dir, "MvCameraControl.dll")
    ctypes.WinDLL(dll_path)
    print("DLL preload OK:", dll_path)

    os.chdir(mvimport_dir)
    from MvCameraControl_class import *  # noqa: F401,F403

    print("SDK import OK")
except Exception as e:
    print("SDK import FAILED:", repr(e))
    raise
finally:
    try:
        os.chdir(_prev_cwd)
    except Exception:
        pass
