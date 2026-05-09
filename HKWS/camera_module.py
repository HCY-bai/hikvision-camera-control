import cv2
import numpy as np
import os
import sys
import time
from ctypes import *

print("🔥 当前加载的 camera_module 路径：", __file__)

dll_path = r"C:\Program Files (x86)\Common Files\MVS\Runtime\Win64_x64"

if os.path.exists(dll_path):
    os.environ['PATH'] = dll_path + os.pathsep + os.environ.get('PATH', '')

SDK_PATH = os.path.join(os.path.dirname(__file__), "hik_sdk")

if SDK_PATH not in sys.path:
    sys.path.append(SDK_PATH)

try:
    from MvCameraControl_class import *
    SDK_LOADED = True
    print("✅ 海康SDK加载成功")
except Exception as e:
    SDK_LOADED = False
    print("❌ 海康SDK加载失败:", e)


class MixCamera:
    def __init__(self):
        self.cam = MvCamera()
        self.is_opened = False
        self.is_recording = False
        self.writer = None
        self.save_path = ""
        os.makedirs("./video_save", exist_ok=True)

        self.model_name = "海康工业相机"
        self.camera_ip = "192.168.10.55"
        self.max_width = 1216
        self.max_height = 1024

    def open_camera(self):
        if not SDK_LOADED:
            print("❌ SDK未加载")
            return False

        try:
            print("🔍 开始扫描相机...")
            device_list = MV_CC_DEVICE_INFO_LIST()
            tlayerType = MV_GIGE_DEVICE
            ret = MvCamera.MV_CC_EnumDevices(tlayerType, device_list)
            print(f"🔍 扫描结果 ret={ret}, 设备数量={device_list.nDeviceNum}")

            if ret != 0 or device_list.nDeviceNum == 0:
                print("❌ 未找到相机")
                return False

            device_info = cast(device_list.pDeviceInfo[0], POINTER(MV_CC_DEVICE_INFO)).contents

            try:
                self.model_name = device_info.chModelName.decode("utf-8", "ignore")
            except:
                self.model_name = "海康工业相机"

            ret = self.cam.MV_CC_CreateHandle(device_info)
            if ret != 0:
                print("❌ 创建句柄失败")
                return False

            ret = self.cam.MV_CC_OpenDevice(MV_ACCESS_Exclusive, 0)
            if ret != 0:
                print("❌ 打开设备失败（被MVS占用）")
                return False

            self.cam.MV_CC_SetEnumValue("TriggerMode", 0)
            self.cam.MV_CC_SetEnumValue("ExposureAuto", 0)
            self.cam.MV_CC_SetEnumValue("GainAuto", 0)

            # 真实分辨率
            self.cam.MV_CC_SetIntValue("Width", 1216)
            self.cam.MV_CC_SetIntValue("Height", 1024)
            self.max_width = 1216
            self.max_height = 1024

            self.set_fps(60)
            self.set_exposure(8000)
            self.set_gain(0)

            self.cam.MV_CC_SetIntValue("GevSCPSPacketSize", 9000)

            print(f"✅ 相机打开成功：{self.model_name}")
            print(f"✅ 分辨率：1216x1024")

            ret = self.cam.MV_CC_StartGrabbing()
            if ret != 0:
                print("❌ 开始取流失败")
                return False

            self.is_opened = True
            return True

        except Exception as e:
            print("❌ 相机异常:", e)
            return False

    def set_exposure(self, us):
        if self.is_opened:
            self.cam.MV_CC_SetFloatValue("ExposureTime", float(us))

    def get_exposure(self):
        if not self.is_opened:
            return 8000
        try:
            stFloat = MVCC_FLOATVALUE()
            self.cam.MV_CC_GetFloatValue("ExposureTime", stFloat)
            return stFloat.fCurValue
        except:
            return 8000

    def set_gain(self, db):
        if self.is_opened:
            self.cam.MV_CC_SetFloatValue("Gain", float(db))

    def get_gain(self):
        if not self.is_opened:
            return 0
        try:
            stFloat = MVCC_FLOATVALUE()
            self.cam.MV_CC_GetFloatValue("Gain", stFloat)
            return stFloat.fCurValue
        except:
            return 0

    def set_fps(self, fps):
        if self.is_opened:
            self.cam.MV_CC_SetFloatValue("AcquisitionFrameRate", float(fps))

    def get_fps(self):
        if not self.is_opened:
            return 60
        try:
            stFloat = MVCC_FLOATVALUE()
            self.cam.MV_CC_GetFloatValue("AcquisitionFrameRate", stFloat)
            return stFloat.fCurValue
        except:
            return 60

    def get_frame(self):
        if not self.is_opened:
            return None

        try:
            st_frame = MV_FRAME_OUT()
            ret = self.cam.MV_CC_GetImageBuffer(st_frame, 1000)
            if ret != 0:
                return None

            width = st_frame.stFrameInfo.nWidth
            height = st_frame.stFrameInfo.nHeight
            pixel_type = st_frame.stFrameInfo.enPixelType

            if pixel_type == 0x0108000A:
                raw = np.ctypeslib.as_array(st_frame.pBufAddr, shape=(height, width)).copy()
                img = cv2.cvtColor(raw, cv2.COLOR_BAYER_RG2BGR)
            elif pixel_type == 0x01080001:
                img = np.ctypeslib.as_array(st_frame.pBufAddr, shape=(height, width)).copy()
                img = cv2.cvtColor(img, cv2.COLOR_GRAY2BGR)
            elif pixel_type == 0x02180014:
                img = np.ctypeslib.as_array(st_frame.pBufAddr, shape=(height, width, 3)).copy()
            else:
                self.cam.MV_CC_FreeImageBuffer(st_frame)
                return None

            self.cam.MV_CC_FreeImageBuffer(st_frame)
            return img

        except:
            return None

    def close_camera(self):
        if self.is_opened:
            self.cam.MV_CC_StopGrabbing()
            self.cam.MV_CC_CloseDevice()
            self.cam.MV_CC_DestroyHandle()
            self.is_opened = False
            print("✅ 相机已关闭")

    # ==============================
    # 录像保存真实帧率
    # ==============================
    def start_record(self, frame):
        if self.is_recording:
            return
        t = time.strftime("%Y%m%d_%H%M%S")
        self.save_path = f"./video_save/{t}.avi"
        h, w = frame.shape[:2]

        # 关键：使用相机当前帧率保存
        fps = self.get_fps()
        if fps <= 0:
            fps = 60

        fourcc = cv2.VideoWriter_fourcc(*'MJPG')
        self.writer = cv2.VideoWriter(self.save_path, fourcc, fps, (w, h))
        self.is_recording = True
        print(f"🎥 开始录像：{self.save_path}  [{w}x{h} @ {fps}fps]")

    def write_frame(self, frame):
        if self.is_recording and self.writer is not None:
            self.writer.write(frame)

    def stop_record(self):
        if self.is_recording and self.writer:
            self.writer.release()
            self.is_recording = False
            print("💾 录像已保存")