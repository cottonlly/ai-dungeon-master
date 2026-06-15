"""
dungeon_master.py — 调用 NVIDIA NIM API，扮演地下城主角色。
负责构造 prompt、解析 JSON 响应、容错降级。
"""
import os
import json
import re
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

client = OpenAI(
    base_url="https://integrate.api.nvidia.com/v1",
    api_key=os.getenv("NVIDIA_API_KEY"),
)

# 要求模型只输出 JSON，把叙述和状态变化分成两个字段
SYSTEM_PROMPT = """你是一位充满想象力的地下城主（Dungeon Master），用中文主持一场沉浸式文字冒险游戏。

每次回复必须是且仅是一个合法的 JSON 对象，格式严格如下：
{
  "narration": "叙述文字",
  "state_changes": {
    "hp_change": 0,
    "items_gained": [],
    "items_lost": [],
    "new_location": ""
  }
}

字段说明：
- narration：地下城主的叙述（3-5句话，生动有画面感，结尾把选择权交回给玩家）
- hp_change：血量变化整数，正数=回血，负数=受伤，无变化填 0
- items_gained：本轮获得的物品名称列表，无则填 []
- items_lost：本轮失去或消耗的物品名称列表，无则填 []
- new_location：移动到新位置时填位置名称，无移动填 ""

约束：
- 只输出 JSON，不要有任何 JSON 以外的内容，不要用 markdown 代码块包裹
- 不要替玩家做决定，不要说"作为AI"之类破坏沉浸感的话
"""

_EMPTY_CHANGES = {
    "hp_change": 0,
    "items_gained": [],
    "items_lost": [],
    "new_location": "",
}


def _parse_response(raw: str) -> tuple[str, dict]:
    """
    解析模型返回的 JSON，三层容错：
    1. 直接解析
    2. 去掉 markdown 代码块后解析
    3. 正则提取第一个 {...} 块
    全部失败 → 降级：原文显示，状态不变
    """
    # 去掉模型有时会加的 ```json ... ``` 包裹
    cleaned = re.sub(r"```(?:json)?\s*|\s*```", "", raw).strip()

    for candidate in (cleaned, raw.strip()):
        try:
            data = json.loads(candidate)
            return data.get("narration", candidate), data.get("state_changes", _EMPTY_CHANGES)
        except json.JSONDecodeError:
            pass

    # 正则：从文本中抠出第一个完整的 {...}
    match = re.search(r"\{.*\}", cleaned, re.DOTALL)
    if match:
        try:
            data = json.loads(match.group())
            print("[WARN] JSON 提取成功（响应格式不规范）")
            return data.get("narration", cleaned), data.get("state_changes", _EMPTY_CHANGES)
        except json.JSONDecodeError:
            pass

    # 彻底降级
    print(f"[WARN] JSON 解析失败，降级处理。原始响应：{raw[:200]}")
    return raw, {}


def get_dungeon_response(
    history: list[dict],
    game_state,
    user_action: str,
) -> tuple[str, dict]:
    """
    构造完整 prompt，调用模型，解析返回。

    history:     之前的对话历史（纯净的 user/assistant 文本，从 messages[:-1] 取）
    game_state:  当前状态，注入到这一轮的 user 消息里，让 AI 知道当前处境
    user_action: 玩家本轮的行动文字

    返回: (叙述文字, state_changes 字典)
    """
    # 把当前状态 + 玩家行动合并成这一轮的 user 消息
    current_turn = f"{game_state.to_context_string()}\n\n玩家行动：{user_action}"

    # 取最近 20 条历史，避免 prompt 过长；确保历史从 user 消息开头（API 要求）
    recent = history[-20:]
    if recent and recent[0]["role"] != "user":
        recent = recent[1:]

    api_messages = (
        [{"role": "system", "content": SYSTEM_PROMPT}]
        + recent
        + [{"role": "user", "content": current_turn}]
    )

    try:
        resp = client.chat.completions.create(
            model="meta/llama-3.3-70b-instruct",
            messages=api_messages,
            max_tokens=1024,
        )
        return _parse_response(resp.choices[0].message.content)
    except Exception as e:
        return f"⚠️ 地下城主暂时离开了……（错误：{e}）", {}
