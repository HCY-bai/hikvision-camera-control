import sys
import cv2
import time
from PyQt5.QtWidgets import *
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtWidgets import QApplication, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QLineEdit, QGroupBox, QFormLayout, QTextEdit, QScrollArea

from camera_module import MixCamera
from plc_module import MixPLC
from websocket_module import MixWebSocket
import config

# 全局日志文件路径
LOG_FILE = "./run_log.txt"

class MainWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("混凝土搅拌视觉控制系统（优化版）")
        self.resize(1000, 900)
        # 初始化颜色样式（工业风）
        self.style_init()

        self.camera = MixCamera()
        self.plc = MixPLC()
        self.ws = MixWebSocket()

        self.timer = QTimer()
        self.timer.timeout.connect(self.update_video_frame)
        # 新增：状态刷新定时器（1秒刷新一次）
        self.status_timer = QTimer()
        self.status_timer.timeout.connect(self.update_all_status)
        self.status_timer.start(1000)

        self.init_ui()
        self.update_all_status()
        # 初始化日志
        self.write_log("系统启动成功，初始化完成")

    def style_init(self):
        """初始化界面样式"""
        # 按钮样式（蓝色主色调，hover效果）
        self.btn_style = """
            QPushButton {
                background-color: #1E90FF;
                color: white;
                border: none;
                padding: 8px 16px;
                border-radius: 4px;
                font-size: 14px;
            }
            QPushButton:hover {
                background-color: #4169E1;
            }
            QPushButton:disabled {
                background-color: #C0C4CC;
                color: #FFFFFF;
            }
            QGroupBox {
                font-size: 16px;
                font-weight: bold;
                margin-top: 10px;
            }
            QLineEdit {
                padding: 6px;
                border: 1px solid #C0C4CC;
                border-radius: 4px;
            }
            QTextEdit {
                border: 1px solid #C0C4CC;
                border-radius: 4px;
                font-size: 12px;
            }
        """
        self.setStyleSheet(self.btn_style)

    def init_ui(self):
        main_layout = QVBoxLayout()
        main_layout.setSpacing(15)
        main_layout.setContentsMargins(20, 20, 20, 20)

        # -------------------------- 顶部配置区（相机+PLC，分栏布局）--------------------------
        top_layout = QHBoxLayout()
        top_layout.setSpacing(15)

        # 相机配置组
        camera_group = QGroupBox("相机配置")
        camera_layout = QVBoxLayout()
        camera_layout.setSpacing(10)
        self.cam_ip_edit = QLineEdit(config.CAMERA_DEVICE_IP)
        self.cam_ip_edit.setPlaceholderText("相机IP地址")
        camera_layout.addWidget(QLabel("相机IP:"))
        camera_layout.addWidget(self.cam_ip_edit)

        self.connect_cam_btn = QPushButton("连接视频")
        self.connect_cam_btn.clicked.connect(self.do_open_camera)
        self.disconnect_cam_btn = QPushButton("断开视频")
        self.disconnect_cam_btn.clicked.connect(self.do_close_camera)
        cam_btn_layout = QHBoxLayout()
        cam_btn_layout.addWidget(self.connect_cam_btn)
        cam_btn_layout.addWidget(self.disconnect_cam_btn)
        camera_layout.addLayout(cam_btn_layout)
        camera_group.setLayout(camera_layout)
        top_layout.addWidget(camera_group, stretch=1)

        # PLC配置组
        plc_group = QGroupBox("Modbus TCP配置")
        plc_layout = QVBoxLayout()
        plc_layout.setSpacing(10)
        self.plc_ip_edit = QLineEdit(config.PLC_IP)
        self.plc_ip_edit.setPlaceholderText("PLC IP地址")
        plc_layout.addWidget(QLabel("PLC IP:"))
        plc_layout.addWidget(self.plc_ip_edit)
        self.connect_plc_btn = QPushButton("连接Modbus")
        self.connect_plc_btn.clicked.connect(self.do_connect_plc)
        self.disconnect_plc_btn = QPushButton("断开Modbus")
        self.disconnect_plc_btn.clicked.connect(self.do_disconnect_plc)
        plc_btn_layout = QHBoxLayout()
        plc_btn_layout.addWidget(self.connect_plc_btn)
        plc_btn_layout.addWidget(self.disconnect_plc_btn)
        plc_layout.addLayout(plc_btn_layout)
        plc_group.setLayout(plc_layout)
        top_layout.addWidget(plc_group, stretch=1)

        main_layout.addLayout(top_layout)

        # -------------------------- 中间控制区（PLC控制+状态显示）--------------------------
        middle_layout = QHBoxLayout()
        middle_layout.setSpacing(15)

        # PLC读写与控制组
        control_group = QGroupBox("PLC读写与控制")
        control_layout = QFormLayout()
        control_layout.setSpacing(10)
        self.speed_edit = QLineEdit()
        self.speed_edit.setPlaceholderText("转速(地址1200)")
        self.time_edit = QLineEdit()
        self.time_edit.setPlaceholderText("搅拌时间(地址1202)")
        control_layout.addRow("转速写入:", self.speed_edit)
        control_layout.addRow("时间写入:", self.time_edit)

        btn_layout1 = QHBoxLayout()
        self.write_speed_btn = QPushButton("手动写入转速")
        self.write_speed_btn.clicked.connect(self.manual_write_speed)
        self.write_time_btn = QPushButton("手动写入时间")
        self.write_time_btn.clicked.connect(self.manual_write_time)
        btn_layout1.addWidget(self.write_speed_btn)
        btn_layout1.addWidget(self.write_time_btn)

        btn_layout2 = QHBoxLayout()
        self.auto_btn = QPushButton("自动模式(1)")
        self.auto_btn.clicked.connect(self.set_auto_mode)
        self.e_stop_btn = QPushButton("急停(2)")
        self.e_stop_btn.clicked.connect(self.set_emergency_stop)
        self.reset_btn = QPushButton("复位(3)")
        self.reset_btn.clicked.connect(self.set_reset)
        btn_layout2.addWidget(self.auto_btn)
        btn_layout2.addWidget(self.e_stop_btn)
        btn_layout2.addWidget(self.reset_btn)

        btn_layout3 = QHBoxLayout()
        self.start_btn = QPushButton("启动保持(4)")
        self.start_btn.clicked.connect(self.toggle_start_mixer)
        self.stop_btn = QPushButton("停止搅拌(4)")
        self.stop_btn.clicked.connect(self.safe_stop_mixer)
        self.dump_btn = QPushButton("倒料(5)")
        self.dump_btn.clicked.connect(self.set_dump)
        btn_layout3.addWidget(self.start_btn)
        btn_layout3.addWidget(self.stop_btn)
        btn_layout3.addWidget(self.dump_btn)

        btn_layout4 = QHBoxLayout()
        self.auto_start_process_btn = QPushButton("🔥 现场自动启动流程")
        self.auto_start_process_btn.clicked.connect(self.auto_start_process)
        btn_layout4.addWidget(self.auto_start_process_btn)

        control_layout.addRow(btn_layout1)
        control_layout.addRow(btn_layout2)
        control_layout.addRow(btn_layout3)
        control_layout.addRow(btn_layout4)
        control_group.setLayout(control_layout)
        middle_layout.addWidget(control_group, stretch=1)

        # 新增：PLC实时状态显示组
        status_group = QGroupBox("PLC实时状态（线圈/寄存器）")
        status_layout = QVBoxLayout()
        status_layout.setSpacing(8)
        # 线圈状态显示
        self.coil1_label = QLabel("自动模式(线圈1): 未读取")
        self.coil2_label = QLabel("急停(线圈2): 未读取")
        self.coil3_label = QLabel("复位(线圈3): 未读取")
        self.coil4_label = QLabel("启动状态(线圈4): 未读取")
        self.coil5_label = QLabel("倒料(线圈5): 未读取")
        # 寄存器状态显示
        self.reg1200_label = QLabel("转速(寄存器1200): 未读取")
        self.reg1202_label = QLabel("搅拌时间(寄存器1202): 未读取")
        # 添加到布局
        status_layout.addWidget(self.coil1_label)
        status_layout.addWidget(self.coil2_label)
        status_layout.addWidget(self.coil3_label)
        status_layout.addWidget(self.coil4_label)
        status_layout.addWidget(self.coil5_label)
        status_layout.addSpacing(10)
        status_layout.addWidget(self.reg1200_label)
        status_layout.addWidget(self.reg1202_label)
        # 状态颜色标识
        self.status_color_label = QLabel("状态标识：✅ 正常 | ❌ 异常 | ⏳ 未读取")
        self.status_color_label.setStyleSheet("color: #666666; font-size: 12px;")
        status_layout.addWidget(self.status_color_label)
        status_group.setLayout(status_layout)
        middle_layout.addWidget(status_group, stretch=1)

        main_layout.addLayout(middle_layout)

        # -------------------------- 视频区 --------------------------
        video_group = QGroupBox("实时视频")
        video_layout = QVBoxLayout()
        self.video_label = QLabel()
        self.video_label.setFixedSize(640, 480)
        self.video_label.setStyleSheet("background-color:#000; border-radius: 4px;")
        video_layout.addWidget(self.video_label)
        # 新增：视频状态提示
        self.video_status_label = QLabel("视频状态：未连接", alignment=Qt.AlignCenter)
        self.video_status_label.setStyleSheet("color: #FF4444; font-size: 14px;")
        video_layout.addWidget(self.video_status_label)
        video_group.setLayout(video_layout)
        main_layout.addWidget(video_group)

        # -------------------------- 采集控制区 --------------------------
        collect_layout = QHBoxLayout()
        collect_layout.setSpacing(10)
        self.start_collect_btn = QPushButton("开始采集/录像")
        self.start_collect_btn.clicked.connect(self.do_start_run)
        self.stop_collect_btn = QPushButton("停止采集/录像")
        self.stop_collect_btn.clicked.connect(self.do_stop_run)
        self.capture_btn = QPushButton("抓拍并保存图片")
        self.capture_btn.clicked.connect(self.capture_image)
        collect_layout.addWidget(self.start_collect_btn)
        collect_layout.addWidget(self.stop_collect_btn)
        collect_layout.addWidget(self.capture_btn)
        main_layout.addLayout(collect_layout)

        # -------------------------- 新增：运行日志+报警提示区 --------------------------
        log_alarm_layout = QHBoxLayout()
        log_alarm_layout.setSpacing(15)

        # 运行日志组
        log_group = QGroupBox("运行日志（实时记录）")
        log_layout = QVBoxLayout()
        # 日志文本框（可滚动、不可编辑）
        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setLineWrapMode(QTextEdit.NoWrap)
        # 滚动条
        scroll = QScrollArea()
        scroll.setWidget(self.log_text)
        scroll.setWidgetResizable(True)
        log_layout.addWidget(scroll)
        # 日志清空按钮
        self.clear_log_btn = QPushButton("清空日志")
        self.clear_log_btn.clicked.connect(self.clear_log)
        log_layout.addWidget(self.clear_log_btn, alignment=Qt.AlignRight)
        log_group.setLayout(log_layout)
        log_alarm_layout.addWidget(log_group, stretch=2)

        # 报警提示组
        alarm_group = QGroupBox("报警提示（异常实时提醒）")
        alarm_layout = QVBoxLayout()
        self.alarm_text = QTextEdit()
        self.alarm_text.setReadOnly(True)
        self.alarm_text.setStyleSheet("color: #FF4444; background-color: #FFF8F8;")
        alarm_layout.addWidget(self.alarm_text)
        # 报警清空按钮
        self.clear_alarm_btn = QPushButton("清空报警")
        self.clear_alarm_btn.clicked.connect(self.clear_alarm)
        alarm_layout.addWidget(self.clear_alarm_btn, alignment=Qt.AlignRight)
        alarm_group.setLayout(alarm_layout)
        log_alarm_layout.addWidget(alarm_group, stretch=1)

        main_layout.addLayout(log_alarm_layout)

        self.setLayout(main_layout)

    # -------------------------- 新增：日志写入与清空 --------------------------
    def write_log(self, content):
        """写入运行日志（控制台+文本框+日志文件）"""
        # 日志格式：时间 + 内容
        log_time = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())
        log_content = f"[{log_time}] {content}\n"
        # 控制台打印
        print(log_content.strip())
        # 文本框显示（自动滚动到底部）
        self.log_text.append(log_content)
        self.log_text.moveCursor(QTextCursor.End)
        # 写入日志文件
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(log_content)

    def clear_log(self):
        """清空运行日志"""
        self.log_text.clear()
        self.write_log("日志已清空")

    # -------------------------- 新增：报警提示 --------------------------
    def add_alarm(self, content):
        """添加报警提示（弹窗+文本框+日志）"""
        alarm_time = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())
        alarm_content = f"[{alarm_time}] 🔴 {content}\n"
        # 报警文本框显示
        self.alarm_text.append(alarm_content)
        self.alarm_text.moveCursor(QTextCursor.End)
        # 写入日志（标记为报警）
        self.write_log(f"【报警】{content}")
        # 弹窗提示（非阻塞，不影响操作）
        QMessageBox.warning(self, "报警提示", content, QMessageBox.Ok)

    def clear_alarm(self):
        """清空报警提示"""
        self.alarm_text.clear()
        self.write_log("报警记录已清空")

    # -------------------------- 新增：全状态刷新（1秒一次）--------------------------
    def update_all_status(self):
        """刷新所有状态（设备状态+PLC状态）"""
        # 1. 基础设备状态刷新
        self.update_device_status()
        # 2. PLC线圈/寄存器状态刷新（仅当PLC连接时）
        if self.plc.connected:
            self.update_plc_status()

    def update_device_status(self):
        """刷新相机、TCP、Modbus、采集状态"""
        # 视频状态
        video_status = "已连接" if self.camera.is_opened else "未连接"
        video_color = "#00C853" if self.camera.is_opened else "#FF4444"
        self.video_status_label.setText(f"视频状态：{video_status}")
        self.video_status_label.setStyleSheet(f"color: {video_color}; font-size: 14px;")
        # TCP状态
        tcp_status = "已连接" if self.ws.running else "未连接"
        # Modbus状态
        modbus_status = "已连接" if self.plc.connected else "未连接"
        # 采集状态
        collect_status = "采集中" if self.camera.is_recording else "空闲"
        # 写入日志（仅状态变化时）
        current_status = f"视频:{video_status} | TCP:{tcp_status} | Modbus:{modbus_status} | 采集:{collect_status}"
        if not hasattr(self, "last_status") or self.last_status != current_status:
            self.write_log(f"设备状态更新：{current_status}")
            self.last_status = current_status

    def update_plc_status(self):
        """刷新PLC线圈和寄存器实时状态"""
        # 读取线圈状态
        coil1 = self.plc.read_coil(1, "自动模式")
        coil2 = self.plc.read_coil(2, "急停")
        coil3 = self.plc.read_coil(3, "复位")
        coil4 = self.plc.read_coil(4, "启动")
        coil5 = self.plc.read_coil(5, "倒料")
        # 读取寄存器状态
        reg1200 = self.plc.read_reg(1200, "转速")
        reg1202 = self.plc.read_reg(1202, "时间")

        # 更新显示（带颜色标识）
        self.coil1_label.setText(f"自动模式(线圈1): {'✅ 开启' if coil1 else '❌ 关闭'}")
        self.coil2_label.setText(f"急停(线圈2): {'❌ 触发' if coil2 else '✅ 正常'}")
        self.coil3_label.setText(f"复位(线圈3): {'✅ 已复位' if not coil3 else '⏳ 复位中'}")
        self.coil4_label.setText(f"启动状态(线圈4): {'✅ 运行' if coil4 else '❌ 停止'}")
        self.coil5_label.setText(f"倒料(线圈5): {'✅ 开启' if coil5 else '❌ 关闭'}")
        self.reg1200_label.setText(f"转速(寄存器1200): {reg1200 if reg1200 is not None else '未读取'}")
        self.reg1202_label.setText(f"搅拌时间(寄存器1202): {reg1202 if reg1202 is not None else '未读取'}")

        # 新增：异常报警（急停触发、启动失败等）
        if coil2:
            self.add_alarm("急停已触发！请检查设备安全状态！")
        if coil4 and not self.camera.is_recording:
            self.write_log("警告：PLC已启动，但未开始采集/录像")

    # -------------------------- 原有功能优化（增加日志和报警）--------------------------
    def do_open_camera(self):
        if self.camera.open_camera():
            self.timer.start(30)
            QMessageBox.information(self, "提示", "摄像头连接成功")
            self.write_log("摄像头连接成功")
        else:
            QMessageBox.warning(self, "提示", "摄像头连接失败（检查网卡/MVS占用）")
            self.add_alarm("摄像头连接失败！请检查网卡或MVS占用")
        self.update_all_status()

    def do_close_camera(self):
        if self.camera.is_opened:
            self.camera.close_camera()
            self.timer.stop()
            self.video_label.clear()
            QMessageBox.information(self, "提示", "摄像头已断开")
            self.write_log("摄像头已断开连接")
        else:
            QMessageBox.information(self, "提示", "摄像头未连接，无需断开")
            self.write_log("尝试断开未连接的摄像头")
        self.update_all_status()

    def do_connect_plc(self):
        if self.plc.connect():
            QMessageBox.information(self, "提示", "Modbus连接成功")
            self.write_log("Modbus TCP连接成功")
        else:
            QMessageBox.warning(self, "提示", "Modbus连接失败")
            self.add_alarm("Modbus TCP连接失败！请检查PLC IP和端口")
        self.update_all_status()

    def do_disconnect_plc(self):
        if self.plc.connected:
            self.plc.close()
            QMessageBox.information(self, "提示", "Modbus已断开")
            self.write_log("Modbus TCP已断开连接")
        else:
            QMessageBox.information(self, "提示", "Modbus未连接，无需断开")
            self.write_log("尝试断开未连接的Modbus")
        self.update_all_status()

    def set_auto_mode(self):
        if not self.plc.connected:
            QMessageBox.warning(self, "提示", "请先连接PLC")
            self.add_alarm("自动模式设置失败：未连接PLC")
            return
        self.plc.set_auto_mode(True)
        QMessageBox.information(self, "OK", "自动模式已开启")
        self.write_log("自动模式已开启（线圈1=ON）")

    def set_emergency_stop(self):
        if not self.plc.connected:
            QMessageBox.warning(self, "提示", "请先连接PLC")
            self.add_alarm("急停设置失败：未连接PLC")
            return
        self.plc.set_emergency_stop(True)
        QMessageBox.information(self, "OK", "急停已触发")
        self.add_alarm("急停已触发！设备已停止运行")

    def set_reset(self):
        if not self.plc.connected:
            QMessageBox.warning(self, "提示", "请先连接PLC")
            self.add_alarm("复位失败：未连接PLC")
            return
        self.plc.reset()
        QMessageBox.information(self, "OK", "复位已完成")
        self.write_log("设备已复位（线圈3脉冲发送成功）")

    def set_dump(self):
        if not self.plc.connected:
            QMessageBox.warning(self, "提示", "请先连接PLC")
            self.add_alarm("倒料设置失败：未连接PLC")
            return
        self.plc.set_dump(True)
        QMessageBox.information(self, "OK", "倒料已启动")
        self.write_log("倒料已启动（线圈5=ON）")

    def toggle_start_mixer(self):
        if not self.plc.connected:
            QMessageBox.warning(self, "提示", "请先连接 Modbus！")
            self.add_alarm("启动失败：未连接Modbus")
            return
        state = self.plc.toggle_start()
        if state:
            QMessageBox.information(self, "提示", "启动保持已切换：运行")
            self.write_log("启动成功（线圈4=ON）")
        else:
            QMessageBox.warning(self, "提示", "启动失败：PLC未响应")
            self.add_alarm("启动失败：PLC未响应启动指令")

    def safe_stop_mixer(self):
        if not self.plc.connected:
            QMessageBox.warning(self, "提示", "请先连接 Modbus！")
            self.add_alarm("停止失败：未连接Modbus")
            return
        self.plc.stop()
        QMessageBox.information(self, "提示", "搅拌已停止")
        self.write_log("搅拌已停止（线圈4=OFF）")

    def auto_start_process(self):
        if not self.plc.connected:
            QMessageBox.warning(self, "提示", "请先连接PLC")
            self.add_alarm("自动流程启动失败：未连接PLC")
            return
        try:
            speed = int(self.speed_edit.text().strip())
            time_val = int(self.time_edit.text().strip())
        except:
            QMessageBox.warning(self,"错误","请输入转速和时间")
            self.add_alarm("自动流程启动失败：转速或时间输入不合法")
            return

        self.plc.auto_start_process(speed, time_val)
        QMessageBox.information(self, "✅ 成功", "自动流程已执行完成")
        self.write_log(f"自动流程执行完成（转速：{speed}，时间：{time_val}）")

    def manual_write_speed(self):
        try:
            speed = int(self.speed_edit.text().strip())
            self.plc.write_speed(speed)
            QMessageBox.information(self, "提示", f"转速{speed}已写入")
            self.write_log(f"手动写入转速：{speed}（寄存器1200）")
        except:
            QMessageBox.warning(self, "提示", "请输入合法转速数字")
            self.add_alarm("转速写入失败：请输入合法数字")

    def manual_write_time(self):
        try:
            time_val = int(self.time_edit.text().strip())
            self.plc.write_time(time_val)
            QMessageBox.information(self, "提示", f"时间{time_val}已写入")
            self.write_log(f"手动写入搅拌时间：{time_val}（寄存器1202）")
        except:
            QMessageBox.warning(self, "提示", "请输入合法时间数字")
            self.add_alarm("时间写入失败：请输入合法数字")

    def capture_image(self):
        frame = self.camera.get_frame()
        if frame is not None:
            t = QDateTime.currentDateTime().toString("yyyyMMdd_hhmmss")
            path = f"./capture_{t}.jpg"
            cv2.imwrite(path, frame)
            QMessageBox.information(self, "提示", "图片已保存")
            self.write_log(f"抓拍图片已保存：{path}")
        else:
            QMessageBox.warning(self, "提示", "未获取到画面")
            self.add_alarm("图片抓拍失败：未获取到相机画面")

    def do_start_run(self):
        try:
            speed = int(self.speed_edit.text().strip())
            time_val = int(self.time_edit.text().strip())
        except:
            QMessageBox.warning(self, "输入错误", "请输入合法数字")
            self.add_alarm("采集启动失败：转速或时间输入不合法")
            return

        if not self.camera.is_opened:
            QMessageBox.warning(self, "提示", "请先连接摄像头")
            self.add_alarm("采集启动失败：未连接摄像头")
            return
        if not self.plc.connected:
            QMessageBox.warning(self, "提示", "请先连接Modbus")
            self.add_alarm("采集启动失败：未连接Modbus")
            return
        if self.camera.is_recording:
            QMessageBox.warning(self, "提示", "正在采集中，请勿重复启动！")
            self.write_log("尝试重复启动采集（已忽略）")
            return

        self.plc.write_speed(speed)
        self.plc.write_time(time_val)
        self.plc.toggle_start()
        self.camera.start_record()
        self.ws.start_connect()

        QMessageBox.information(self, "提示", "开始运行")
        self.write_log(f"开始采集/录像（转速：{speed}，时间：{time_val}）")
        self.update_all_status()

    def do_stop_run(self):
        if self.camera.is_recording:
            self.plc.stop()
            self.camera.stop_record()
            self.ws.stop_connect()
            self.ws.save_data_to_local()
            QMessageBox.information(self, "完成", "已停止，数据已保存")
            self.write_log("采集/录像已停止，数据已保存")
        else:
            QMessageBox.information(self, "提示", "未在采集，无需停止")
            self.write_log("尝试停止未进行的采集（已忽略）")
        self.update_all_status()

    def update_video_frame(self):
        frame = self.camera.get_frame()
        if frame is None:
            self.video_status_label.setText("视频状态：未获取到画面")
            self.video_status_label.setStyleSheet("color: #FF8800; font-size: 14px;")
            return

        if self.camera.is_recording:
            self.camera.write_frame(frame)
            self.video_status_label.setText("视频状态：已连接（采集中）")
            self.video_status_label.setStyleSheet("color: #00C853; font-size: 14px;")

        try:
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            h, w, ch = rgb.shape
            bytes_per_line = ch * w
            q_img = QImage(rgb.data, w, h, bytes_per_line, QImage.Format_RGB888)
            pixmap = QPixmap.fromImage(q_img).scaled(640, 480, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            self.video_label.setPixmap(pixmap)
        except Exception as e:
            self.add_alarm(f"视频刷新失败：{str(e)}")
            self.write_log(f"视频刷新异常：{str(e)}")

    def closeEvent(self, event):
        self.timer.stop()
        self.status_timer.stop()
        self.camera.close_camera()
        self.plc.close()
        self.ws.stop_connect()
        self.write_log("系统已关闭")
        event.accept()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())