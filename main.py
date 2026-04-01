import os
import sounddevice as sd
import soundfile as sf
import numpy as np
from PyQt5.QtWidgets import (
    QApplication,
    QMainWindow,
    QPushButton,
    QVBoxLayout,
    QWidget,
    QLabel,
    QComboBox,
    QFileDialog,
    QMessageBox,
    QInputDialog,
    QHBoxLayout,
    QAction,
    QSplitter,
    QSizePolicy,
    QMenu,
    QSystemTrayIcon,
    QDialog,
    QCheckBox,
)
import sys
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QIcon
from pynput import keyboard
import threading
import logging
from setting import AppSettings
import utils
from components.group import MusicGroupWidget
from components.list import MusicListWidget
from constants import (
    APP_NAME,
    DEFAULT_GROUP_NAME,
    LOGO_PATH,
    SUPPORTED_AUDIO_FORMATS,
    AUDIO_FILE_FILTER,
    WINDOW_SIZE,
    TRAY_MESSAGE_DURATION,
    VBCABLE_DEVICE_NAME,
    VBCABLE_DOWNLOAD_URL,
    VIRTUAL_OUTPUT_TOOLTIP_NO_DEVICE,
)

log = logging.getLogger(__name__)


class MusicPlayerApp(QMainWindow):
    def __init__(self):
        super().__init__()

        self.settings = AppSettings(APP_NAME)
        self.last_device_id = self.settings.get("last_device_id", sd.default.device[0])
        self.vbcable_device_id = None
        self.stream = None
        self.virtual_stream = None
        self.virtual_output_enabled = False
        self.current_frame = 0
        self.data = None
        self.samplerate = None
        self.current_playing = None
        self.current_group = None
        self.playback_thread = None
        self.stop_playback_flag = threading.Event()

        self.init_ui()
        self.shortcuts = {}
        self.hotkey_listener = None
        self.load_settings()

        self.tray_icon = QSystemTrayIcon(self)
        self.tray_icon.setIcon(QIcon(utils.resource_path(LOGO_PATH)))
        self.tray_icon.setToolTip("MusicPlayer")

        tray_menu = QMenu()
        show_action = QAction("显示窗口", self)
        quit_action = QAction("退出", self)

        tray_menu.addAction(show_action)
        tray_menu.addSeparator()
        tray_menu.addAction(quit_action)

        self.tray_icon.setContextMenu(tray_menu)
        # 绑定菜单事件
        show_action.triggered.connect(self.show_window)
        quit_action.triggered.connect(self.quit)
        # 双击托盘图标显示窗口
        self.tray_icon.activated.connect(self.on_tray_activated)
        # 显示托盘图标
        self.tray_icon.show()

    def init_ui(self):
        self.setWindowTitle("音乐播放器")
        screen = QApplication.primaryScreen().geometry()
        window_width, window_height = WINDOW_SIZE
        x = (screen.width() - window_width) // 2
        y = (screen.height() - window_height) // 2
        self.setGeometry(x, y, window_width, window_height)
        self.create_menu_bar()
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        splitter = QSplitter(Qt.Horizontal)
        self.group_widget = MusicGroupWidget()
        self.group_widget.groupSelected.connect(self.on_group_selected)
        self.group_widget.groupDeleted.connect(self.on_group_deleted)
        self.group_widget.requestMoveMusic.connect(self.on_move_music_requested)
        self.music_list_widget = MusicListWidget()
        self.music_list_widget.shortcutRequested.connect(self.set_music_hotkey)
        self.music_list_widget.deleteRequested.connect(self.on_delete_music_requested)
        self.music_list_widget.moveRequested.connect(self.on_move_music_requested)
        self.music_list_widget.playRequested.connect(self.play_music)

        if not self.group_widget.get_all_groups():
            self.group_widget.add_group(DEFAULT_GROUP_NAME)

        splitter.addWidget(self.group_widget)
        splitter.addWidget(self.music_list_widget)
        splitter.setStretchFactor(1, 3)

        control_panel = QWidget()
        control_panel.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Maximum)
        control_layout = QHBoxLayout()
        control_panel.setLayout(control_layout)

        self.device_combo = QComboBox()
        self.refresh_audio_devices()

        self.virtual_output_checkbox = QCheckBox("启用虚拟输出")
        self.virtual_output_checkbox.stateChanged.connect(
            self.on_virtual_output_changed
        )

        self.play_btn = QPushButton("播放")
        self.play_btn.clicked.connect(self.play_selected_music)

        control_layout.addWidget(QLabel("播放设备:"))
        control_layout.addWidget(self.device_combo)
        control_layout.addWidget(self.virtual_output_checkbox)
        control_layout.addWidget(self.play_btn)

        main_layout = QVBoxLayout()
        main_layout.addWidget(splitter)
        main_layout.addWidget(control_panel)
        central_widget.setLayout(main_layout)

    def create_menu_bar(self):
        menubar = self.menuBar()
        file_menu = menubar.addMenu("文件")
        import_music_action = QAction("导入音乐", self)
        import_music_dir_action = QAction("导入文件夹", self)
        import_music_action.triggered.connect(self.import_music)
        import_music_dir_action.triggered.connect(self.import_music_dir)
        file_menu.addAction(import_music_action)
        file_menu.addAction(import_music_dir_action)

    def import_music(self):
        options = QFileDialog.Options()
        files, _ = QFileDialog.getOpenFileNames(
            self, "选择音乐文件", "", AUDIO_FILE_FILTER, options=options
        )

        if files:
            if not self.current_group:
                self.group_widget.add_group(DEFAULT_GROUP_NAME)
                self.current_group = DEFAULT_GROUP_NAME
            self.group_widget.groups[self.current_group].extend(files)
            self.music_list_widget.set_music_files(
                self.group_widget.groups[self.current_group]
            )
            self.group_widget.save_groups(self.settings)

    def import_music_dir(self):
        dir_path = QFileDialog.getExistingDirectory(self, "选择音乐文件夹")
        if dir_path:
            group_name = os.path.basename(dir_path)
            music_files = []

            for root, _, files in os.walk(dir_path):
                for file in files:
                    if file.lower().endswith(SUPPORTED_AUDIO_FORMATS):
                        music_files.append(os.path.join(root, file))

            if music_files:
                self.group_widget.add_group(group_name, music_files)
                self.on_group_selected(group_name)
        self.group_widget.save_groups(self.settings)

    def on_group_selected(self, group_name):
        self.current_group = group_name
        music_files = self.group_widget.get_music_files(group_name)
        self.music_list_widget.set_music_files(music_files)

    def on_group_deleted(self, group_name):
        if self.current_group == group_name:
            self.current_group = None
            self.music_list_widget.set_music_files([])

        if group_name in self.group_widget.groups:
            for music_path in self.group_widget.groups[group_name]:
                hotkey = self.music_list_widget.get_hotkey_for_music(music_path)
                if hotkey and hotkey in self.shortcuts:
                    del self.shortcuts[hotkey]

        self.group_widget.save_groups(self.settings)
        self.music_list_widget.save_hotkeys(self.settings)

    def on_delete_music_requested(self, music_path):
        if self.current_group:
            if music_path in self.group_widget.groups[self.current_group]:
                self.group_widget.groups[self.current_group].remove(music_path)
                self.music_list_widget.set_music_files(
                    self.group_widget.groups[self.current_group]
                )

                hotkey = self.music_list_widget.get_hotkey_for_music(music_path)
                if hotkey and hotkey in self.shortcuts:
                    del self.shortcuts[hotkey]

        self.start_global_hotkey_listener()
        self.group_widget.save_groups(self.settings)

    def on_move_music_requested(self, music_path):
        if not self.current_group:
            return

        groups = [
            g for g in self.group_widget.get_all_groups() if g != self.current_group
        ]

        if not groups:
            QMessageBox.information(self, "提示", "没有其他分组可供移动")
            return

        group_name, ok = QInputDialog.getItem(
            self, "移动到分组", "选择目标分组:", groups, 0, False
        )

        if ok and group_name:
            self.group_widget.groups[self.current_group].remove(music_path)
            self.group_widget.groups[group_name].append(music_path)
            self.music_list_widget.set_music_files(
                self.group_widget.groups[self.current_group]
            )
        self.group_widget.save_groups(self.settings)

    def record_hotkey_dialog(self, music_path, current_hotkey):
        dialog = QDialog(self)
        dialog.setWindowTitle("录制快捷键")
        layout = QVBoxLayout()

        self.keys_pressed = []
        self.formatted_keys = []

        label = QLabel(
            f"正在录制快捷键...\n请按下任意组合键后点击 确定 或按 Enter 确认\n当前快捷键: {current_hotkey or '无'}"
        )
        layout.addWidget(label)

        confirm_btn = QPushButton("确定")
        confirm_btn.clicked.connect(lambda: dialog.done(QDialog.Accepted))
        layout.addWidget(confirm_btn)

        dialog.setLayout(layout)
        dialog.setModal(True)

        def on_press(key):
            try:
                char_key = key.char.lower()
                if char_key not in self.formatted_keys:
                    self.keys_pressed.append(char_key)
                    self.formatted_keys.append(char_key)
                    label.setText(
                        f"已记录: {'+'.join(self.formatted_keys)}\n点击 确定 或按 Enter 完成"
                    )
            except AttributeError:
                special_keys = {
                    keyboard.Key.ctrl_l: "ctrl",
                    keyboard.Key.ctrl_r: "ctrl",
                    keyboard.Key.shift_l: "shift",
                    keyboard.Key.shift_r: "shift",
                    keyboard.Key.alt_l: "alt",
                    keyboard.Key.alt_r: "alt",
                    keyboard.Key.cmd_l: "cmd",
                    keyboard.Key.cmd_r: "cmd",
                    keyboard.Key.enter: "enter",
                    keyboard.Key.esc: "esc",
                    keyboard.Key.up: "up",
                    keyboard.Key.down: "down",
                    keyboard.Key.left: "left",
                    keyboard.Key.right: "right",
                    keyboard.Key.space: "space",
                    keyboard.Key.tab: "tab",
                    keyboard.Key.backspace: "backspace",
                }

                if key in special_keys:
                    k = special_keys[key]
                    if k not in self.formatted_keys:
                        self.formatted_keys.append(k)
                        label.setText(
                            f"已记录: {'+'.join(self.formatted_keys)}\n点击 确定 或按 Enter 完成"
                        )
                elif hasattr(key, "name"):
                    k = key.name.lower()
                    if k not in self.formatted_keys:
                        self.formatted_keys.append(k)
                        label.setText(
                            f"已记录: {'+'.join(self.formatted_keys)}\n点击 确定 或按 Enter 完成"
                        )

        def on_release(key):
            if key == keyboard.Key.enter:
                dialog.accept()
                return False
            elif key == keyboard.Key.esc:
                dialog.reject()
                return False

        listener = keyboard.Listener(
            on_press=on_press, on_release=on_release, daemon=True
        )
        listener.start()

        result = dialog.exec_()
        listener.stop()

        if result == QDialog.Accepted and self.formatted_keys:
            modifiers = ["ctrl", "shift", "alt", "cmd"]
            modifier_set = set()
            normal_keys = []

            for k in self.formatted_keys:
                if k in modifiers:
                    modifier_set.add(k)
                else:
                    normal_keys.append(k)

            ordered_modifiers = sorted(modifier_set, key=lambda x: modifiers.index(x))
            final_keys = ordered_modifiers + normal_keys

            formatted_string = "+".join(f"<{k}>" for k in final_keys)
            return formatted_string, True
        else:
            return None, False

    def set_music_hotkey(self, music_path, current_hotkey):
        hotkey, ok = self.record_hotkey_dialog(music_path, current_hotkey)

        if ok:
            # 检查快捷键是否已被占用
            if (
                hotkey
                and hotkey in self.shortcuts
                and self.shortcuts[hotkey] != music_path
            ):
                existing_music_path = self.shortcuts[hotkey]
                QMessageBox.warning(
                    self,
                    "警告",
                    f"快捷键 {hotkey} 已被 {os.path.basename(existing_music_path)} 占用!",
                )
                return

            # 移除旧的快捷键
            if current_hotkey in self.shortcuts:
                del self.shortcuts[current_hotkey]

            # 设置新的快捷键
            if hotkey:
                self.shortcuts[hotkey] = music_path
                # 保存到列表显示
                self.music_list_widget.set_hotkey(music_path, hotkey)
                self.start_global_hotkey_listener()
            else:
                # 清除快捷键
                self.music_list_widget.set_hotkey(music_path, "")

            # 重新启动全局快捷键监听器
            self.start_global_hotkey_listener()

            # 同步更新设置配置
            self.group_widget.save_groups(self.settings)

    def toggle_play_music(self, music_path):
        if self.current_playing == music_path and self.stream is not None:
            self.stop_music()
        else:
            self.play_music(music_path)

    def play_selected_music(self):
        selected_items = self.music_list_widget.music_list.selectedItems()
        if not selected_items:
            QMessageBox.warning(self, "警告", "请先选择要播放的音乐!")
            return

        item = selected_items[0]
        index = self.music_list_widget.music_list.row(item)
        music_path = self.music_list_widget.music_files[index]
        self.play_music(music_path)

    def play_music(self, music_path):
        try:
            # 如果已经在播放其他音乐，先停止
            if self.stream is not None:
                self.stop_music()

            # 获取选择的设备
            device_id = self.device_combo.currentData()
            self.last_device_id = device_id
            self.settings.set("last_device_id", device_id, save_immediately=True)

            # 读取音频文件
            self.data, self.samplerate = sf.read(music_path, dtype="float32")
            self.current_frame = 0
            self.current_playing = music_path

            # 确保数据是二维的 (frames, channels)
            if len(self.data.shape) == 1:
                self.data = self.data.reshape(-1, 1)

            # 双流播放模式：同时输出到主设备和 VB-Cable
            if self.virtual_output_enabled and self.vbcable_device_id is not None:
                try:
                    # 确保立体声（VB-Cable 要求）
                    if self.data.shape[1] == 1:
                        self.data = np.tile(self.data, (1, 2))

                    channels = 2
                    chunk_size = 1024

                    # 清除停止标志
                    self.stop_playback_flag.clear()

                    # 创建并启动两个输出流
                    self.stream = sd.OutputStream(
                        device=device_id, samplerate=self.samplerate, channels=channels
                    )
                    self.virtual_stream = sd.OutputStream(
                        device=self.vbcable_device_id,
                        samplerate=self.samplerate,
                        channels=channels,
                    )

                    self.stream.start()
                    self.virtual_stream.start()

                    # 使用阻塞式写入的双流播放
                    def dual_stream_playback():
                        try:
                            for i in range(0, len(self.data), chunk_size):
                                # 检查停止标志
                                if self.stop_playback_flag.is_set():
                                    break

                                chunk = self.data[i : i + chunk_size]

                                # 并行写入两个流
                                try:
                                    t1 = threading.Thread(
                                        target=self.stream.write, args=(chunk,)
                                    )
                                    t2 = threading.Thread(
                                        target=self.virtual_stream.write, args=(chunk,)
                                    )
                                    t1.start()
                                    t2.start()
                                    t1.join()
                                    t2.join()
                                except Exception as e:
                                    print(f"写入音频数据错误: {e}")
                                    break
                        except Exception as e:
                            print(f"双流播放错误: {e}")
                        finally:
                            # 播放完成后的清理
                            self.playback_finished()

                    # 在后台线程中执行双流播放
                    self.playback_thread = threading.Thread(
                        target=dual_stream_playback, daemon=True
                    )
                    self.playback_thread.start()

                    # 更新按钮状态
                    self.play_btn.setText("停止")
                    self.play_btn.clicked.disconnect()
                    self.play_btn.clicked.connect(self.stop_music)

                except Exception as e:
                    print(f"虚拟输出失败，降级到单设备播放: {e}")
                    # 清理已创建的流
                    if self.stream:
                        try:
                            self.stream.close()
                        except Exception:
                            pass
                        self.stream = None
                    if self.virtual_stream:
                        try:
                            self.virtual_stream.close()
                        except Exception:
                            pass
                        self.virtual_stream = None
                    # 降级到单设备播放
                    self._play_single_device(device_id)
            else:
                # 单设备播放模式（保留原有逻辑）
                self._play_single_device(device_id)

        except Exception as e:
            QMessageBox.critical(self, "错误", f"播放音乐时出错:\n{str(e)}")
            self.current_playing = None

    def _play_single_device(self, device_id):
        """单设备播放（使用 callback 模式）"""

        # 定义回调函数
        def callback(outdata, frames, time, status):
            if status:
                print(status)

            chunksize = min(len(self.data) - self.current_frame, frames)
            outdata[:chunksize] = self.data[
                self.current_frame : self.current_frame + chunksize
            ]

            if chunksize < frames:
                outdata[chunksize:] = 0
                raise sd.CallbackStop

            self.current_frame += chunksize

        # 开始播放
        self.stream = sd.OutputStream(
            device=device_id,
            samplerate=self.samplerate,
            channels=self.data.shape[1],
            callback=callback,
            finished_callback=self.playback_finished,
        )

        self.stream.start()

        # 更新按钮状态
        self.play_btn.setText("停止")
        self.play_btn.clicked.disconnect()
        self.play_btn.clicked.connect(self.stop_music)

    def playback_finished(self):
        # 播放完成后的回调
        self.current_frame = 0
        self.current_playing = None
        self.play_btn.setText("播放")
        self.play_btn.clicked.disconnect()
        self.play_btn.clicked.connect(self.play_selected_music)

    def stop_music(self):
        self.stop_playback_flag.set()

        if self.stream is not None:
            try:
                self.stream.stop()
                self.stream.close()
            except Exception:
                pass
            self.stream = None
            self.current_frame = 0
            self.current_playing = None

        if self.virtual_stream is not None:
            try:
                self.virtual_stream.stop()
                self.virtual_stream.close()
            except Exception:
                pass
            self.virtual_stream = None

        if self.playback_thread is not None:
            if self.playback_thread.is_alive():
                self.playback_thread.join(timeout=0.5)
            self.playback_thread = None

        self.play_btn.setText("播放")
        self.play_btn.clicked.disconnect()
        self.play_btn.clicked.connect(self.play_selected_music)

    def refresh_audio_devices(self):
        self.device_combo.clear()
        devices = sd.query_devices()
        default_output = sd.default.device[1]  # 默认输出设备

        for i, device in enumerate(devices):
            # 只显示输出设备
            if device["max_output_channels"] > 0:
                is_default = "(默认设备)" if i == default_output else ""
                self.device_combo.addItem(f"{device['name']} {is_default}", i)

                # 如果是上次选择的设备，设置为选中
                if i == self.last_device_id:
                    self.device_combo.setCurrentIndex(self.device_combo.count() - 1)

    def detect_vbcable(self):
        devices = sd.query_devices()
        for i, device in enumerate(devices):
            if (
                device["max_output_channels"] > 0
                and VBCABLE_DEVICE_NAME in device["name"]
            ):
                return i
        return None

    def load_settings(self):
        for i in range(self.device_combo.count()):
            if self.device_combo.itemData(i) == self.last_device_id:
                self.device_combo.setCurrentIndex(i)
                break

        self.vbcable_device_id = self.detect_vbcable()
        if self.vbcable_device_id is not None:
            self.virtual_output_checkbox.setEnabled(True)
            self.virtual_output_checkbox.setToolTip(
                "将音频同时输出到 VB-Cable 虚拟设备"
            )
        else:
            self.virtual_output_checkbox.setEnabled(False)
            self.virtual_output_checkbox.setToolTip(
                f"{VIRTUAL_OUTPUT_TOOLTIP_NO_DEVICE}\n下载地址: {VBCABLE_DOWNLOAD_URL}"
            )

        virtual_output = self.settings.get("virtual_output_enabled", False)
        self.virtual_output_enabled = virtual_output and (
            self.vbcable_device_id is not None
        )
        self.virtual_output_checkbox.setChecked(self.virtual_output_enabled)

        self.group_widget.load_groups(self.settings)
        self.music_list_widget.load_hotkeys(self.settings)

        for hotkey, music_path in self.music_list_widget.hotkeys.items():
            self.shortcuts[hotkey] = music_path

        self.start_global_hotkey_listener()

        # 选择第一个分组
        groups = self.group_widget.get_all_groups()
        if groups:
            self.group_widget.group_list.setCurrentRow(0)
            self.on_group_selected(groups[0])

    def on_virtual_output_changed(self, state):
        self.virtual_output_enabled = state == Qt.Checked
        self.settings.set(
            "virtual_output_enabled", self.virtual_output_enabled, save_immediately=True
        )

    def save_settings(self):
        # 保存设备设置
        self.settings.set("last_device_id", self.last_device_id)

        # 保存分组和音乐文件
        self.group_widget.save_groups(self.settings)

        # 保存快捷键设置
        self.music_list_widget.save_hotkeys(self.settings)
        # 保存所有设置
        self.settings.save()

    def closeEvent(self, event):
        event.ignore()
        self.hide()
        self.tray_icon.showMessage(
            "程序仍在运行",
            "点击托盘图标可重新打开窗口",
            QSystemTrayIcon.Information,
            TRAY_MESSAGE_DURATION,
        )

    def show_window(self):
        self.showNormal()
        self.activateWindow()

    def on_tray_activated(self, reason):
        if reason == QSystemTrayIcon.DoubleClick:
            self.show_window()

    def start_global_hotkey_listener(self):
        if self.hotkey_listener:
            try:
                self.hotkey_listener.stop()
            except Exception as e:
                log.warning(f"停止快捷键监听器失败: {e}")
            self.hotkey_listener = None

        if self.shortcuts:
            log.info("当前注册的快捷键: %s", self.shortcuts)
            # 创建新的监听器，并绑定对应的回调函数
            self.hotkey_listener = keyboard.GlobalHotKeys(
                {
                    hotkey: lambda hk=hotkey: self.toggle_play_music(self.shortcuts[hk])
                    for hotkey in self.shortcuts
                }
            )

            def for_thread():
                with self.hotkey_listener:
                    self.hotkey_listener.join()

            # 设置 daemon=True 表示该线程为守护线程，主程序退出时自动结束
            thread = threading.Thread(target=for_thread, daemon=True)
            thread.start()

    def quit(self):
        if self.hotkey_listener:
            self.hotkey_listener.stop()
        # 保存设置
        self.save_settings()
        # 停止播放并退出
        self.stop_music()
        QApplication.quit()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    player = MusicPlayerApp()
    player.show()
    sys.exit(app.exec_())
