import sys
import cv2
from PyQt5.QtWidgets import *
from PyQt5.QtCore import *
from PyQt5.QtGui import *

from camera_module import MixCamera
from plc_module import MixPLC
from websocket_module import MixWebSocket
import config


class MainWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("混凝土搅拌视觉控制系统")
        self.resize(1100, 900)

        self.camera = MixCamera()
        self.plc = MixPLC()
        self.ws = MixWebSocket()

        self.timer = QTimer()
        self.timer.timeout.connect(self.update_video_frame)

        self.cam_status_timer = QTimer()
        self.cam_status_timer.timeout.connect(self.update_camera_info)
        self.cam_status_timer.start(500)

        self.init_ui()
        self.update_status()

    def init_ui(self):
        main_layout = QVBoxLayout()

        camera_group = QGroupBox("相机信息与参数调节")
        camera_layout = QFormLayout()

        self.label_cam_model = QLabel("未连接")
        self.label_cam_ip = QLabel("未连接")
        self.label_cam_res = QLabel("未连接")
        self.label_cam_fps = QLabel("未连接")
        self.label_cam_exposure = QLabel("未连接")
        self.label_cam_gain = QLabel("未连接")

        camera_layout.addRow("相机型号:", self.label_cam_model)
        camera_layout.addRow("相机IP:", self.label_cam_ip)
        camera_layout.addRow("分辨率:", self.label_cam_res)
        camera_layout.addRow("实时帧率:", self.label_cam_fps)
        camera_layout.addRow("实时曝光(us):", self.label_cam_exposure)
        camera_layout.addRow("实时增益(dB):", self.label_cam_gain)

        self.spin_fps = QSpinBox()
        self.spin_fps.setRange(1, 90)
        self.spin_fps.setValue(70)
        self.spin_fps.valueChanged.connect(self.set_cam_fps)

        self.spin_exposure = QDoubleSpinBox()
        self.spin_exposure.setRange(10, 100000)
        self.spin_exposure.setValue(8000)
        self.spin_exposure.valueChanged.connect(self.set_cam_exposure)

        self.spin_gain = QDoubleSpinBox()
        self.spin_gain.setRange(0, 24)
        self.spin_gain.setValue(0)
        self.spin_gain.valueChanged.connect(self.set_cam_gain)

        camera_layout.addRow("设置帧率:", self.spin_fps)
        camera_layout.addRow("设置曝光(us):", self.spin_exposure)
        camera_layout.addRow("设置增益(dB):", self.spin_gain)

        self.connect_cam_btn = QPushButton("连接视频")
        self.connect_cam_btn.clicked.connect(self.do_open_camera)
        self.disconnect_cam_btn = QPushButton("断开视频")
        self.disconnect_cam_btn.clicked.connect(self.do_close_camera)
        cam_btn_layout = QHBoxLayout()
        cam_btn_layout.addWidget(self.connect_cam_btn)
        cam_btn_layout.addWidget(self.disconnect_cam_btn)
        camera_layout.addRow(cam_btn_layout)

        camera_group.setLayout(camera_layout)
        main_layout.addWidget(camera_group)

        plc_group = QGroupBox("Modbus TCP配置")
        plc_layout = QVBoxLayout()
        self.plc_ip_edit = QLineEdit(config.PLC_IP)
        plc_layout.addWidget(QLabel("PLC IP:"))
        plc_layout.addWidget(self.plc_ip_edit)
        self.connect_plc_btn = QPushButton("连接Modbus")
        self.connect_plc_btn.clicked.connect(self.do_connect_plc)
        self.disconnect_plc_btn = QPushButton("断开Modbus")
        plc_btn_layout = QHBoxLayout()
        plc_btn_layout.addWidget(self.connect_plc_btn)
        plc_btn_layout.addWidget(self.disconnect_plc_btn)
        plc_layout.addLayout(plc_btn_layout)
        plc_group.setLayout(plc_layout)
        main_layout.addWidget(plc_group)

        control_group = QGroupBox("PLC读写与控制")
        control_layout = QFormLayout()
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
        main_layout.addWidget(control_group)

        video_group = QGroupBox("实时视频")
        video_layout = QVBoxLayout()
        self.video_label = QLabel()
        self.video_label.setFixedSize(640, 480)
        self.video_label.setStyleSheet("background-color:#000;")
        video_layout.addWidget(self.video_label)
        video_group.setLayout(video_layout)
        main_layout.addWidget(video_group)

        collect_layout = QHBoxLayout()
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

        status_group = QGroupBox("实时状态")
        status_layout = QVBoxLayout()
        self.status_label = QLabel("视频: 未连接\nTCP: 未连接\nModbus: 未连接\n采集状态: 空闲")
        status_layout.addWidget(self.status_label)
        status_group.setLayout(status_layout)
        main_layout.addWidget(status_group)

        self.setLayout(main_layout)

    def set_cam_fps(self, value):
        if self.camera.is_opened:
            self.camera.set_fps(value)

    def set_cam_exposure(self, value):
        if self.camera.is_opened:
            self.camera.set_exposure(value)

    def set_cam_gain(self, value):
        if self.camera.is_opened:
            self.camera.set_gain(value)

    def update_camera_info(self):
        if self.camera.is_opened:
            self.label_cam_model.setText(self.camera.model_name)
            self.label_cam_ip.setText(self.camera.camera_ip)
            self.label_cam_res.setText(f"{self.camera.max_width}x{self.camera.max_height}")
            self.label_cam_fps.setText(f"{self.camera.get_fps():.1f} FPS")
            self.label_cam_exposure.setText(f"{self.camera.get_exposure():.1f} us")
            self.label_cam_gain.setText(f"{self.camera.get_gain():.1f} dB")
        else:
            self.label_cam_model.setText("未连接")
            self.label_cam_ip.setText("未连接")
            self.label_cam_res.setText("未连接")
            self.label_cam_fps.setText("未连接")
            self.label_cam_exposure.setText("未连接")
            self.label_cam_gain.setText("未连接")

    def update_status(self):
        video_status = "已连接" if self.camera.is_opened else "未连接"
        tcp_status = "已连接" if self.ws.running else "未连接"
        modbus_status = "已连接" if self.plc.connected else "未连接"
        collect_status = "采集中" if self.camera.is_recording else "空闲"
        self.status_label.setText(
            f"视频: {video_status}\nTCP: {tcp_status}\nModbus: {modbus_status}\n采集状态: {collect_status}"
        )

    def do_open_camera(self):
        if self.camera.open_camera():
            self.timer.start(30)
            QMessageBox.information(self, "提示", "摄像头连接成功")
        else:
            QMessageBox.warning(self, "提示", "摄像头连接失败（检查网卡/MVS占用）")
        self.update_status()

    def do_close_camera(self):
        if self.camera.is_opened:
            self.camera.close_camera()
            self.timer.stop()
            self.video_label.clear()
            QMessageBox.information(self, "提示", "摄像头已断开")
        else:
            QMessageBox.information(self, "提示", "摄像头未连接，无需断开")
        self.update_status()

    def do_connect_plc(self):
        if self.plc.connect():
            QMessageBox.information(self, "提示", "Modbus连接成功")
        else:
            QMessageBox.warning(self, "提示", "Modbus连接失败")
        self.update_status()

    def do_disconnect_plc(self):
        if self.plc.connected:
            self.plc.close()
            QMessageBox.information(self, "提示", "Modbus已断开")
        else:
            QMessageBox.information(self, "提示", "Modbus未连接，无需断开")
        self.update_status()

    def set_auto_mode(self):
        if not self.plc.connected:
            QMessageBox.warning(self, "提示", "请先连接PLC")
            return
        self.plc.set_auto_mode(True)
        QMessageBox.information(self, "OK", "自动模式已开启")

    def set_emergency_stop(self):
        if not self.plc.connected:
            QMessageBox.warning(self, "提示", "请先连接PLC")
            return
        self.plc.set_emergency_stop(True)
        QMessageBox.information(self, "OK", "急停已触发")

    def set_reset(self):
        if not self.plc.connected:
            QMessageBox.warning(self, "提示", "请先连接PLC")
            return
        self.plc.reset()
        QMessageBox.information(self, "OK", "复位已完成")

    def set_dump(self):
        if not self.plc.connected:
            QMessageBox.warning(self, "提示", "请先连接PLC")
            return
        self.plc.set_dump(True)
        QMessageBox.information(self, "OK", "倒料已启动")

    def toggle_start_mixer(self):
        if not self.plc.connected:
            QMessageBox.warning(self, "提示", "请先连接 Modbus！")
            return
        self.plc.toggle_start()
        QMessageBox.information(self, "提示", "启动保持已开启")

    def safe_stop_mixer(self):
        if not self.plc.connected:
            QMessageBox.warning(self, "提示", "请先连接 Modbus！")
            return
        self.plc.stop()
        QMessageBox.information(self, "提示", "搅拌已停止")

    def auto_start_process(self):
        if not self.plc.connected:
            QMessageBox.warning(self, "提示", "请先连接PLC")
            return
        try:
            speed = int(self.speed_edit.text().strip())
            time_val = int(self.time_edit.text().strip())
        except:
            QMessageBox.warning(self,"错误","请输入转速和时间")
            return

        self.plc.auto_start_process(speed, time_val)
        QMessageBox.information(self, "✅ 成功", "自动流程已执行完成")

    def manual_write_speed(self):
        try:
            speed = int(self.speed_edit.text().strip())
            self.plc.write_speed(speed)
            QMessageBox.information(self, "提示", f"转速{speed}已写入")
        except:
            QMessageBox.warning(self, "提示", "请输入合法转速数字")

    def manual_write_time(self):
        try:
            time_val = int(self.time_edit.text().strip())
            self.plc.write_time(time_val)
            QMessageBox.information(self, "提示", f"时间{time_val}已写入")
        except:
            QMessageBox.warning(self, "提示", "请输入合法时间数字")

    def capture_image(self):
        frame = self.camera.get_frame()
        if frame is not None:
            t = QDateTime.currentDateTime().toString("yyyyMMdd_hhmmss")
            path = f"./capture_{t}.jpg"
            cv2.imwrite(path, frame)
            QMessageBox.information(self, "提示", "图片已保存")
        else:
            QMessageBox.warning(self, "提示", "未获取到画面")

    def do_start_run(self):
        try:
            speed = int(self.speed_edit.text().strip())
            time_val = int(self.time_edit.text().strip())
        except:
            QMessageBox.warning(self, "输入错误", "请输入合法数字")
            return

        if not self.camera.is_opened:
            QMessageBox.warning(self, "提示", "请先连接摄像头")
            return
        if not self.plc.connected:
            QMessageBox.warning(self, "提示", "请先连接Modbus")
            return
        if self.camera.is_recording:
            QMessageBox.warning(self, "提示", "正在采集中，请勿重复启动！")
            return

        self.plc.write_speed(speed)
        self.plc.write_time(time_val)
        self.plc.toggle_start()
        frame = self.camera.get_frame()

        if frame is not None:
            self.camera.start_record(frame)
        self.ws.start_connect()

        QMessageBox.information(self, "提示", "开始运行")
        self.update_status()

    def do_stop_run(self):
        if self.camera.is_recording:
            self.plc.stop()
            self.camera.stop_record()
            self.ws.stop_connect()
            self.ws.save_data_to_local()
            QMessageBox.information(self, "完成", "已停止，数据已保存")
        else:
            QMessageBox.information(self, "提示", "未在采集，无需停止")
        self.update_status()

    def update_video_frame(self):
        frame = self.camera.get_frame()
        if frame is None:
            return

        if self.camera.is_recording:
            self.camera.write_frame(frame)

        try:
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            h, w, ch = rgb.shape
            bytes_per_line = ch * w
            q_img = QImage(rgb.data, w, h, bytes_per_line, QImage.Format_RGB888)
            pixmap = QPixmap.fromImage(q_img).scaled(640, 480, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            self.video_label.setPixmap(pixmap)
        except:
            pass

    def closeEvent(self, event):
        self.timer.stop()
        self.camera.close_camera()
        self.plc.close()
        self.ws.stop_connect()
        event.accept()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())