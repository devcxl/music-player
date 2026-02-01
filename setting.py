import os
import json
import platform
from pathlib import Path
from typing import Dict, Any, Optional, List

class AppSettings:
    def __init__(self, app_name: str, default_settings: Optional[Dict[str, Any]] = None):
        """
        初始化跨平台设置类
        
        :param app_name: 应用程序名称，将作为配置文件夹名
        :param default_settings: 默认配置字典
        """
        self.app_name = app_name
        self.config_dir = self._get_config_dir()
        self.config_file = self.config_dir / "settings.json"
        self.settings = default_settings or {}
        
        # QSettings 兼容接口需要的内部状态
        self._array_stack: List[tuple] = []  # 栈结构，支持嵌套数组
        self._current_array_key: Optional[str] = None
        self._current_array_data: List[Dict] = []
        self._current_index: int = 0
        
        # 确保配置目录存在
        os.makedirs(self.config_dir, exist_ok=True)
        
        # 如果配置文件存在，则加载
        if self.config_file.exists():
            self.load()
    
    def _get_config_dir(self) -> Path:
        """根据操作系统返回适当的配置目录"""
        system = platform.system()
        
        if system == "Windows":
            base_dir = Path(os.environ.get("APPDATA", Path.home()))
        elif system == "Darwin":  # macOS
            base_dir = Path.home() / "Library" / "Application Support"
        else:  # Linux和其他Unix-like系统
            base_dir = Path.home()
            # 遵循XDG规范
            xdg_config = os.environ.get("XDG_CONFIG_HOME")
            if xdg_config:
                base_dir = Path(xdg_config)
            else:
                base_dir = base_dir / ".config"
        
        return base_dir / self.app_name
    
    def load(self) -> None:
        """从配置文件加载设置"""
        try:
            with open(self.config_file, "r", encoding="utf-8") as f:
                self.settings.update(json.load(f))
        except (json.JSONDecodeError, IOError) as e:
            print(f"Warning: Failed to load settings: {e}")
    
    def save(self) -> None:
        """保存当前设置到配置文件"""
        try:
            with open(self.config_file, "w", encoding="utf-8") as f:
                json.dump(self.settings, f, indent=4, ensure_ascii=False)
        except IOError as e:
            print(f"Error: Failed to save settings: {e}")
    
    def get(self, key: str, default: Any = None) -> Any:
        """获取设置值"""
        return self.settings.get(key, default)
    
    def set(self, key: str, value: Any, save_immediately: bool = False) -> None:
        """设置值"""
        self.settings[key] = value
        if save_immediately:
            self.save()
    
    def update(self, new_settings: Dict[str, Any], save_immediately: bool = False) -> None:
        """批量更新设置"""
        self.settings.update(new_settings)
        if save_immediately:
            self.save()
    
    def reset_to_defaults(self) -> None:
        """重置为默认设置"""
        self.settings = {}
        self.save()
    
    @property
    def config_file_path(self) -> str:
        """返回配置文件完整路径"""
        return str(self.config_file)
    
    # ========== QSettings 兼容接口 ==========
    
    def beginWriteArray(self, key: str, size: int = 0) -> None:
        """
        开始写入数组 (QSettings 兼容接口)
        
        :param key: 数组的键名
        :param size: 预期数组大小 (可选，仅用于优化)
        """
        # 保存当前上下文到栈
        if self._current_array_key is not None:
            self._array_stack.append((
                self._current_array_key,
                self._current_array_data,
                self._current_index
            ))
        
        self._current_array_key = key
        self._current_array_data = []
        self._current_index = 0
    
    def setArrayIndex(self, index: int) -> None:
        """
        设置当前数组索引 (QSettings 兼容接口)
        
        :param index: 数组索引
        """
        # 确保数组足够大
        while len(self._current_array_data) <= index:
            self._current_array_data.append({})
        self._current_index = index
    
    def setValue(self, key: str, value: Any) -> None:
        """
        设置当前数组元素的值 (QSettings 兼容接口)
        
        :param key: 键名
        :param value: 值
        """
        if self._current_array_key is not None:
            # 在数组写入模式下
            self._current_array_data[self._current_index][key] = value
        else:
            # 普通模式，等同于 set()
            self.settings[key] = value
    
    def endArray(self) -> None:
        """
        结束数组写入 (QSettings 兼容接口)
        """
        if self._current_array_key is None:
            return
        
        # 将数组数据保存到 settings
        if self._array_stack:
            # 嵌套数组：保存到父数组的当前元素
            parent_key, parent_data, parent_index = self._array_stack[-1]
            parent_data[parent_index][self._current_array_key] = self._current_array_data
        else:
            # 顶层数组：直接保存到 settings
            self.settings[self._current_array_key] = self._current_array_data
        
        # 恢复上一层上下文
        if self._array_stack:
            self._current_array_key, self._current_array_data, self._current_index = self._array_stack.pop()
        else:
            self._current_array_key = None
            self._current_array_data = []
            self._current_index = 0
    
    def beginReadArray(self, key: str) -> int:
        """
        开始读取数组 (QSettings 兼容接口)
        
        :param key: 数组的键名
        :return: 数组大小
        """
        # 保存当前上下文到栈
        if self._current_array_key is not None:
            self._array_stack.append((
                self._current_array_key,
                self._current_array_data,
                self._current_index
            ))
        
        self._current_array_key = key
        
        # 从 settings 中读取数组数据
        if self._array_stack:
            # 嵌套数组：从父数组的当前元素读取
            parent_key, parent_data, parent_index = self._array_stack[-1]
            self._current_array_data = parent_data[parent_index].get(key, [])
        else:
            # 顶层数组：从 settings 读取
            self._current_array_data = self.settings.get(key, [])
        
        self._current_index = 0
        return len(self._current_array_data)
    
    def value(self, key: str, default: Any = None) -> Any:
        """
        获取当前数组元素的值 (QSettings 兼容接口)
        
        :param key: 键名
        :param default: 默认值
        :return: 值
        """
        if self._current_array_key is not None and self._current_array_data:
            # 在数组读取模式下
            if self._current_index < len(self._current_array_data):
                return self._current_array_data[self._current_index].get(key, default)
            return default
        else:
            # 普通模式，等同于 get()
            return self.settings.get(key, default)