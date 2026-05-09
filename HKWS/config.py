# 相机配置（和现场MVS完全一致）
CAMERA_BIND_IP = "192.168.10.55"
CAMERA_DEVICE_IP = "192.168.10.100"
USE_HIKVISION_SDK = True
CAMERA_FRAME_TIMEOUT_MS = 800

# PLC配置（和现场软件保持一致）
PLC_IP = "192.168.10.88"
PLC_PORT = 502
PLC_REG_SPEED = 1200    # 转速写入地址
PLC_REG_TIME = 1202     # 搅拌时间写入地址
PLC_COIL_START = 4      # 启停控制地址（1启动/0停止）

# WebSocket
WS_URL = "ws://127.0.0.1:8000/ws"

# 保存路径
SAVE_VIDEO_DIR = "./video_save"
SAVE_DATA_DIR = "./data_save"