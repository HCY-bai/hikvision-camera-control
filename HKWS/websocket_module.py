import threading
import websocket
import json
import os
import time
import config
import pandas as pd
class MixWebSocket:
    def __init__(self):
        self.ws = None
        self.running = False
        self.data_list = []
        os.makedirs(config.SAVE_DATA_DIR, exist_ok=True)

    def on_message(self, ws, msg):
        self.data_list.append(msg)
        print("收到服务器数据：", msg)

    def _run_ws(self):
        ws_app = websocket.WebSocketApp(
            config.WS_URL,
            on_message=self.on_message
        )
        self.ws = ws_app
        ws_app.run_forever()

    def start_connect(self):
        if self.running:
            return
        self.running = True
        threading.Thread(target=self._run_ws, daemon=True).start()

    def stop_connect(self):
        self.running = False
        if self.ws:
            self.ws.close()

    def save_data_to_local(self):
        t = time.strftime("%Y%m%d_%H%M%S")
        path = os.path.join(config.SAVE_DATA_DIR, f"data_{t}.xlsx")
        df = pd.DataFrame(self.data_list)
        df.to_excel(path, index=False)
        self.data_list.clear()