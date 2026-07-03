"""
智能家居模拟设备层
模拟真实的智能设备API，Agent通过function calling控制这些设备
"""

import json
import time
from enum import Enum


class DeviceType(Enum):
    LIGHT = "light"
    AC = "air_conditioner"
    CURTAIN = "curtain"
    LOCK = "door_lock"
    THERMOSTAT = "thermostat"


class DeviceStatus(Enum):
    ON = "on"
    OFF = "off"
    ERROR = "error"


# ============ 设备状态存储 ============
_device_state = {
    "living_room_light": {"name": "客厅灯", "type": "light", "status": "off", "brightness": 100, "color_temp": "neutral"},
    "bedroom_light": {"name": "卧室灯", "type": "light", "status": "off", "brightness": 80, "color_temp": "warm"},
    "kitchen_light": {"name": "厨房灯", "type": "light", "status": "off", "brightness": 100, "color_temp": "neutral"},
    "living_room_ac": {"name": "客厅空调", "type": "air_conditioner", "status": "off", "temperature": 26, "mode": "cool", "fan_speed": "auto"},
    "bedroom_ac": {"name": "卧室空调", "type": "air_conditioner", "status": "off", "temperature": 25, "mode": "cool", "fan_speed": "auto"},
    "living_room_curtain": {"name": "客厅窗帘", "type": "curtain", "status": "open", "position": 100},
    "bedroom_curtain": {"name": "卧室窗帘", "type": "curtain", "status": "open", "position": 100},
    "front_door_lock": {"name": "大门门锁", "type": "door_lock", "status": "locked"},
    "main_thermostat": {"name": "中央恒温器", "type": "thermostat", "status": "on", "temperature": 24, "target_temp": 24},
}

# 设备-区域映射（用于自然语言推理时的区域识别）
ROOM_DEVICES = {
    "客厅": ["living_room_light", "living_room_ac", "living_room_curtain"],
    "卧室": ["bedroom_light", "bedroom_ac", "bedroom_curtain"],
    "厨房": ["kitchen_light"],
    "大门": ["front_door_lock"],
    "全屋": list(_device_state.keys()),
}

ROOM_ALIASES = {
    "客厅": "客厅", "起居室": "客厅", "living room": "客厅",
    "卧室": "卧室", "房间": "卧室", "主卧": "卧室", "bedroom": "卧室",
    "厨房": "厨房", "kitchen": "厨房",
    "大门": "大门", "门口": "大门", "front door": "大门",
}


def resolve_room(room_text: str) -> str | None:
    """将用户描述的区域标准化"""
    for alias, room in ROOM_ALIASES.items():
        if alias in room_text:
            return room
    return None


def get_devices_in_room(room: str) -> list:
    """获取某个区域的所有设备"""
    devices = ROOM_DEVICES.get(room, [])
    return [{"id": did, **_device_state[did]} for did in devices if did in _device_state]


def get_all_devices() -> list:
    return [{"id": did, **state} for did, state in _device_state.items()]


def get_device_status_summary() -> str:
    """返回人类可读的设备状态摘要（用于构造system prompt）"""
    lines = []
    for did, state in _device_state.items():
        if state["type"] == "light":
            lines.append(f"- {state['name']}: {'开启' if state['status']=='on' else '关闭'}, 亮度{state['brightness']}%, 色温{state['color_temp']}")
        elif state["type"] == "air_conditioner":
            lines.append(f"- {state['name']}: {'开启' if state['status']=='on' else '关闭'}, {state['temperature']}°C, {state['mode']}模式")
        elif state["type"] == "curtain":
            lines.append(f"- {state['name']}: {'已打开' if state['status']=='open' else '已关闭'}, 开启{state['position']}%")
        elif state["type"] == "door_lock":
            lines.append(f"- {state['name']}: {'已上锁' if state['status']=='locked' else '未上锁'}")
        elif state["type"] == "thermostat":
            lines.append(f"- {state['name']}: {'运行中' if state['status']=='on' else '关闭'}, 当前{state['temperature']}°C, 目标{state['target_temp']}°C")
    return "\n".join(lines)


# ============ 函数/工具定义（用于function calling）============

FUNCTIONS = [
    {
        "type": "function",
        "function": {
            "name": "turn_on_light",
            "description": "打开指定位置的灯",
            "parameters": {
                "type": "object",
                "properties": {
                    "device_id": {"type": "string", "description": "设备ID，如living_room_light"},
                    "room": {"type": "string", "description": "房间名，如客厅"},
                },
                "required": ["device_id"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "turn_off_light",
            "description": "关闭指定位置的灯",
            "parameters": {
                "type": "object",
                "properties": {
                    "device_id": {"type": "string", "description": "设备ID"},
                    "room": {"type": "string", "description": "房间名"},
                },
                "required": ["device_id"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "set_light_brightness",
            "description": "调节灯的亮度",
            "parameters": {
                "type": "object",
                "properties": {
                    "device_id": {"type": "string", "description": "设备ID"},
                    "brightness": {"type": "integer", "description": "亮度百分比 0-100"},
                },
                "required": ["device_id", "brightness"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "set_ac_temperature",
            "description": "设置空调温度",
            "parameters": {
                "type": "object",
                "properties": {
                    "device_id": {"type": "string", "description": "设备ID"},
                    "temperature": {"type": "integer", "description": "目标温度 16-30°C"},
                },
                "required": ["device_id", "temperature"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "turn_on_ac",
            "description": "打开空调",
            "parameters": {
                "type": "object",
                "properties": {
                    "device_id": {"type": "string", "description": "设备ID"},
                    "room": {"type": "string", "description": "房间名"},
                },
                "required": ["device_id"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "turn_off_ac",
            "description": "关闭空调",
            "parameters": {
                "type": "object",
                "properties": {
                    "device_id": {"type": "string", "description": "设备ID"},
                    "room": {"type": "string", "description": "房间名"},
                },
                "required": ["device_id"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "open_curtain",
            "description": "打开窗帘",
            "parameters": {
                "type": "object",
                "properties": {
                    "device_id": {"type": "string", "description": "设备ID"},
                    "room": {"type": "string", "description": "房间名"},
                },
                "required": ["device_id"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "close_curtain",
            "description": "关闭窗帘",
            "parameters": {
                "type": "object",
                "properties": {
                    "device_id": {"type": "string", "description": "设备ID"},
                    "room": {"type": "string", "description": "房间名"},
                },
                "required": ["device_id"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "lock_door",
            "description": "锁门",
            "parameters": {
                "type": "object",
                "properties": {
                    "device_id": {"type": "string", "description": "设备ID", "default": "front_door_lock"},
                },
                "required": []
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "unlock_door",
            "description": "解锁门",
            "parameters": {
                "type": "object",
                "properties": {
                    "device_id": {"type": "string", "description": "设备ID"},
                },
                "required": ["device_id"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_device_status",
            "description": "查询指定房间或设备的状态",
            "parameters": {
                "type": "object",
                "properties": {
                    "scope": {"type": "string", "description": "查询范围，如'客厅'或具体设备ID"},
                },
                "required": ["scope"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "query_knowledge_base",
            "description": "查询HomeMate产品使用手册，获取设备使用说明、常见问题排查、安装指南等信息",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "用户关于产品使用的问题，如'空调不制冷怎么办'、'如何安装智能门锁'"}
                },
                "required": ["query"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "set_scene",
            "description": "设置场景模式，一键控制多个设备",
            "parameters": {
                "type": "object",
                "properties": {
                    "scene_name": {
                        "type": "string",
                        "description": "场景名称: goodnight(晚安)/movie(观影)/leave_home(离家)/arrive_home(回家)",
                        "enum": ["goodnight", "movie", "leave_home", "arrive_home"]
                    }
                },
                "required": ["scene_name"]
            }
        }
    },
]

FUNCTION_MAP = {}


# ============ 函数实现 ============

def turn_on_light(device_id: str, **kwargs) -> str:
    if device_id in _device_state and _device_state[device_id]["type"] == "light":
        _device_state[device_id]["status"] = "on"
        return f"✅ {_device_state[device_id]['name']} 已打开"
    return f"❌ 设备 {device_id} 不存在或不是灯"


def turn_off_light(device_id: str, **kwargs) -> str:
    if device_id in _device_state and _device_state[device_id]["type"] == "light":
        _device_state[device_id]["status"] = "off"
        return f"✅ {_device_state[device_id]['name']} 已关闭"
    return f"❌ 设备 {device_id} 不存在或不是灯"


def set_light_brightness(device_id: str, brightness: int, **kwargs) -> str:
    brightness = max(0, min(100, int(brightness)))
    if device_id in _device_state and _device_state[device_id]["type"] == "light":
        _device_state[device_id]["status"] = "on" if brightness > 0 else "off"
        _device_state[device_id]["brightness"] = brightness
        return f"✅ {_device_state[device_id]['name']} 亮度已调至 {brightness}%"
    return f"❌ 设备 {device_id} 不存在或不是灯"


def set_ac_temperature(device_id: str, temperature: int, **kwargs) -> str:
    temperature = max(16, min(30, int(temperature)))
    if device_id in _device_state and _device_state[device_id]["type"] == "air_conditioner":
        _device_state[device_id]["temperature"] = temperature
        if _device_state[device_id]["status"] == "off":
            _device_state[device_id]["status"] = "on"
        return f"✅ {_device_state[device_id]['name']} 温度已设为 {temperature}°C"
    return f"❌ 设备 {device_id} 不存在或不是空调"


def turn_on_ac(device_id: str, **kwargs) -> str:
    if device_id in _device_state and _device_state[device_id]["type"] == "air_conditioner":
        _device_state[device_id]["status"] = "on"
        return f"✅ {_device_state[device_id]['name']} 已开启，当前设置为 {_device_state[device_id]['temperature']}°C"
    return f"❌ 设备 {device_id} 不存在或不是空调"


def turn_off_ac(device_id: str, **kwargs) -> str:
    if device_id in _device_state and _device_state[device_id]["type"] == "air_conditioner":
        _device_state[device_id]["status"] = "off"
        return f"✅ {_device_state[device_id]['name']} 已关闭"
    return f"❌ 设备 {device_id} 不存在或不是空调"


def open_curtain(device_id: str, **kwargs) -> str:
    if device_id in _device_state and _device_state[device_id]["type"] == "curtain":
        _device_state[device_id]["status"] = "open"
        _device_state[device_id]["position"] = 100
        return f"✅ {_device_state[device_id]['name']} 已打开"
    return f"❌ 设备 {device_id} 不存在或不是窗帘"


def close_curtain(device_id: str, **kwargs) -> str:
    if device_id in _device_state and _device_state[device_id]["type"] == "curtain":
        _device_state[device_id]["status"] = "closed"
        _device_state[device_id]["position"] = 0
        return f"✅ {_device_state[device_id]['name']} 已关闭"
    return f"❌ 设备 {device_id} 不存在或不是窗帘"


def lock_door(**kwargs) -> str:
    device_id = kwargs.get("device_id", "front_door_lock")
    if device_id in _device_state and _device_state[device_id]["type"] == "door_lock":
        _device_state[device_id]["status"] = "locked"
        return f"✅ {_device_state[device_id]['name']} 已上锁"
    return f"❌ 设备 {device_id} 不存在"


def unlock_door(device_id: str, **kwargs) -> str:
    if device_id in _device_state and _device_state[device_id]["type"] == "door_lock":
        _device_state[device_id]["status"] = "unlocked"
        return f"✅ {_device_state[device_id]['name']} 已解锁"
    return f"❌ 设备 {device_id} 不存在"


def get_device_status(scope: str, **kwargs) -> str:
    room = resolve_room(scope)
    if room:
        devices = get_devices_in_room(room)
        return f"【{room}】设备状态:\n" + "\n".join(
            f"  {d['name']}: {'开启' if d['status']=='on' else '关闭' if d['status']=='off' else d['status']}"
            for d in devices
        )
    elif scope in _device_state:
        d = _device_state[scope]
        return json.dumps({"id": scope, **d}, ensure_ascii=False)
    return f"未找到区域或设备: {scope}"


def query_knowledge_base(query: str, **kwargs) -> str:
    """查询产品手册知识库"""
    try:
        from rag_knowledge import query_manual
        result = query_manual(query)
        return result
    except Exception as e:
        return f"知识库查询失败: {str(e)}。请检查 API Key 配置和网络连接。"


def set_scene(scene_name: str, **kwargs) -> str:
    results = []
    if scene_name == "goodnight":
        for did in ["living_room_light", "bedroom_light", "living_room_ac"]:
            _device_state[did]["status"] = "off"
        _device_state["bedroom_light"]["status"] = "on"
        _device_state["bedroom_light"]["brightness"] = 20
        _device_state["bedroom_curtain"]["status"] = "closed"
        _device_state["bedroom_curtain"]["position"] = 0
        _device_state["front_door_lock"]["status"] = "locked"
        results = ["卧室灯调至睡眠模式(20%)", "客厅灯关闭", "厨房灯关闭", "卧室窗帘关闭", "大门已上锁"]
    elif scene_name == "movie":
        _device_state["living_room_light"]["status"] = "on"
        _device_state["living_room_light"]["brightness"] = 20
        _device_state["living_room_curtain"]["status"] = "closed"
        _device_state["living_room_ac"]["status"] = "on"
        _device_state["living_room_ac"]["temperature"] = 24
        results = ["客厅灯调至20%", "客厅窗帘关闭", "客厅空调设为24°C"]
    elif scene_name == "leave_home":
        for did in _device_state:
            if _device_state[did]["type"] in ("light", "ac", "curtain"):
                _device_state[did]["status"] = "off"
            if _device_state[did]["type"] == "curtain":
                _device_state[did]["position"] = 0
        _device_state["front_door_lock"]["status"] = "locked"
        results = ["所有灯光关闭", "所有空调关闭", "所有窗帘关闭", "大门已上锁"]
    elif scene_name == "arrive_home":
        _device_state["living_room_light"]["status"] = "on"
        _device_state["living_room_light"]["brightness"] = 80
        _device_state["living_room_ac"]["status"] = "on"
        _device_state["living_room_ac"]["temperature"] = 26
        _device_state["front_door_lock"]["status"] = "unlocked"
        results = ["客厅灯已打开(80%)", "客厅空调开启(26°C)", "大门已解锁"]
    return f"🎬 场景「{scene_name}」已执行:\n" + "\n".join(f"  ✅ {r}" for r in results)


# ============ 注册函数映射 ============
FUNCTION_MAP["turn_on_light"] = turn_on_light
FUNCTION_MAP["turn_off_light"] = turn_off_light
FUNCTION_MAP["set_light_brightness"] = set_light_brightness
FUNCTION_MAP["set_ac_temperature"] = set_ac_temperature
FUNCTION_MAP["turn_on_ac"] = turn_on_ac
FUNCTION_MAP["turn_off_ac"] = turn_off_ac
FUNCTION_MAP["open_curtain"] = open_curtain
FUNCTION_MAP["close_curtain"] = close_curtain
FUNCTION_MAP["lock_door"] = lock_door
FUNCTION_MAP["unlock_door"] = unlock_door
FUNCTION_MAP["get_device_status"] = get_device_status
FUNCTION_MAP["query_knowledge_base"] = query_knowledge_base
FUNCTION_MAP["set_scene"] = set_scene
