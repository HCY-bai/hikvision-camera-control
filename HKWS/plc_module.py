from pymodbus.client import ModbusTcpClient
import time
import config


class MixPLC:
    def __init__(self):
        self.client = None
        self.connected = False

    def connect(self, timeout=5, retries=3):
        for i in range(retries):
            try:
                self.client = ModbusTcpClient(
                    host=config.PLC_IP,
                    port=config.PLC_PORT,
                    timeout=timeout
                )
                self.connected = self.client.connect()
                if self.connected:
                    print("✅ PLC 连接成功")
                    return True
            except Exception as e:
                print(f"❌ 连接失败 {i + 1}/{retries}: {e}")
            time.sleep(1)
        return False

    def close(self):
        if self.client:
            self.client.close()
        self.connected = False

    # --------------------------
    # 调试读取工具
    # --------------------------
    def read_coil(self, addr, name):
        if not self.connected:
            return None
        try:
            res = self.client.read_coils(address=addr, count=1)
            if not res.isError():
                val = res.bits[0]
                print(f"📶 [{name}] 线圈{addr} 真实状态 = {val}")
                return val
        except:
            print(f"⚠️ 读取 [{name}] 失败")
        return None

    def read_reg(self, addr, name):
        if not self.connected:
            return None
        try:
            res = self.client.read_holding_registers(address=addr, count=1)
            if not res.isError():
                val = res.registers[0]
                print(f"📶 [{name}] 寄存器{addr} 真实值 = {val}")
                return val
        except:
            print(f"⚠️ 读取 [{name}] 失败")
        return None

    # --------------------------
    # 基础写入
    # --------------------------
    def write_speed(self, speed):
        if self.connected:
            print(f"➡️  写入转速: {speed} -> 寄存器1200")
            self.client.write_register(address=1200, value=speed)
            self.read_reg(1200, "转速")

    def write_time(self, time_val):
        if self.connected:
            print(f"➡️  写入时间: {time_val} -> 寄存器1202")
            self.client.write_register(address=1202, value=time_val)
            self.read_reg(1202, "时间")

    def set_auto_mode(self, enable: bool):
        if self.connected:
            print(f"➡️  设置自动模式: {enable} -> 线圈1")
            self.client.write_coil(address=1, value=enable)
            self.read_coil(1, "自动模式")

    def set_emergency_stop(self, enable: bool):
        if self.connected:
            print(f"➡️  设置急停: {enable} -> 线圈2")
            self.client.write_coil(address=2, value=enable)
            self.read_coil(2, "急停")

    def reset(self):
        if self.connected:
            print("➡️  发送复位脉冲 -> 线圈3")
            self.client.write_coil(address=3, value=True)
            time.sleep(0.2)
            self.client.write_coil(address=3, value=False)
            time.sleep(0.1)
            self.read_coil(3, "复位")

    # --------------------------
    # 解锁（保留）
    # --------------------------
    def unlock_plc(self):
        print("\n🔐 开始解锁PLC启动权限...")
        try:
            self.client.write_coil(address=10, value=True)
            self.client.write_register(address=999, value=6666)
            self.client.write_register(address=1999, value=8888)
            self.client.write_coil(address=15, value=True)
            print("🔐 解锁指令已发送")
            time.sleep(0.3)
        except:
            pass

    # --------------------------
    # 🔥 真正能启动的代码：保持 TRUE，不关闭！
    # --------------------------
    def toggle_start(self):
        if not self.connected:
            return False

        self.unlock_plc()
        time.sleep(0.2)

        print("➡️  启动线圈4 -> 保持 ON")
        self.client.write_coil(address=4, value=True)  # 🔥 只写 True，不关闭

        state = self.read_coil(4, "启动")
        return state

    def stop_mixer(self):
        if self.connected:
            print("➡️  停止线圈4 -> OFF")
            self.client.write_coil(address=4, value=False)
            time.sleep(0.1)
            self.read_coil(4, "启动")

    def stop(self):
        self.stop_mixer()

    def set_dump(self, enable: bool):
        if self.connected:
            print(f"➡️  倒料: {enable} -> 线圈5")
            self.client.write_coil(address=5, value=enable)
            self.read_coil(5, "倒料")

    # --------------------------
    # 自动流程
    # --------------------------
    def auto_start_process(self, speed, time_val):
        print("\n======================")
        print("🤖 开始自动流程")
        print("======================")

        self.write_speed(speed)
        time.sleep(0.2)
        self.write_time(time_val)
        time.sleep(0.2)

        print("\n--- 解除联锁 ---")
        self.set_emergency_stop(False)
        time.sleep(0.2)
        self.set_auto_mode(True)
        time.sleep(0.2)
        self.reset()
        time.sleep(0.2)

        print("\n--- 启动电机 ---")
        self.toggle_start()

        print("======================")
        print("✅ 自动流程全部执行完毕")
        print("======================\n")