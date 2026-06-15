"""
app.py — Streamlit 入口，负责界面渲染和用户交互。
运行方式：streamlit run app.py
"""
import os
import streamlit as st
from dungeon_master import get_dungeon_response
from game_state import GameState

st.set_page_config(
    page_title="AI 地下城主",
    page_icon="⚔️",
    layout="wide",
)

if not os.getenv("NVIDIA_API_KEY"):
    st.error("❌ 未找到 NVIDIA_API_KEY。请在 .env 文件中填入你的 NVIDIA NIM API 密钥。")
    st.stop()

WORLDS = {
    "⚔️ 奇幻王国": "一个剑与魔法并存的中世纪奇幻世界，有古老的城堡、神秘的精灵、贪婪的龙族，以及遗落在荒野中的上古遗迹。",
    "🚀 星际边疆": "公元2387年，人类在银河系建立殖民地。玩家是一名刚刚登陆未知星球的探险者，周围危机四伏。",
    "👻 都市诡异": "现代都市，普通生活之下隐藏着超自然的黑暗角落。玩家是一位灵异调查员，刚接到一桩奇怪的委托。",
}

# ── 初始化 session_state ──
if "messages" not in st.session_state:
    st.session_state.messages = []
if "stage" not in st.session_state:
    st.session_state.stage = "select_world"
if "game_state" not in st.session_state:
    st.session_state.game_state = None


def _render_sidebar(gs: GameState) -> None:
    """侧边栏：实时显示血量、位置、物品栏"""
    with st.sidebar:
        st.markdown("## 🗺️ 冒险者档案")

        # 血量：用进度条直观显示
        st.markdown("**❤️ 血量**")
        hp_ratio = gs.hp / gs.max_hp if gs.max_hp > 0 else 0
        st.progress(hp_ratio, text=f"{gs.hp} / {gs.max_hp}")
        if gs.hp == 0:
            st.error("💀 你已阵亡……")

        st.divider()

        st.markdown("**📍 当前位置**")
        st.markdown(f"> {gs.location}")

        st.divider()

        st.markdown("**🎒 物品栏**")
        if gs.inventory:
            for item in gs.inventory:
                st.markdown(f"- {item}")
        else:
            st.caption("空无一物")

        st.divider()
        if st.button("🔄 重新开始", use_container_width=True):
            st.session_state.clear()
            st.rerun()


# ══════════════════════════════════════════════════════════════════════════════
# 阶段一：世界选择
# ══════════════════════════════════════════════════════════════════════════════
if st.session_state.stage == "select_world":
    st.title("⚔️ AI 地下城主")
    st.markdown("欢迎来到文字冒险世界。选择一个设定，开始你的冒险……")
    st.divider()

    cols = st.columns(3)
    for i, (world_name, world_desc) in enumerate(WORLDS.items()):
        with cols[i]:
            st.markdown(f"**{world_name}**")
            st.caption(world_desc)
            if st.button("选择这个世界", key=f"world_{i}", use_container_width=True):
                opening_action = (
                    f"世界设定：【{world_name}】{world_desc}\n\n"
                    "请以地下城主的身份，用3-5句话生动描述玩家所处的初始场景，"
                    "结尾自然地给出第一个选择点。同时在 state_changes 里用 new_location 给出起始位置名称。"
                )
                st.session_state.messages = [{"role": "user", "content": opening_action}]
                st.session_state.game_state = GameState()
                st.session_state.stage = "playing"
                st.rerun()

    st.divider()
    st.markdown("**或者自定义你的世界：**")
    custom = st.text_input("用一两句话描述你想要的世界", placeholder="例如：蒸汽朋克城市，魔法被工业化……")
    if st.button("开始自定义冒险", disabled=not custom.strip()):
        opening_action = (
            f"世界设定：{custom.strip()}\n\n"
            "请以地下城主的身份，用3-5句话生动描述玩家所处的初始场景，"
            "结尾自然地给出第一个选择点。同时在 state_changes 里用 new_location 给出起始位置名称。"
        )
        st.session_state.messages = [{"role": "user", "content": opening_action}]
        st.session_state.game_state = GameState()
        st.session_state.stage = "playing"
        st.rerun()


# ══════════════════════════════════════════════════════════════════════════════
# 阶段二：游戏进行中
# ══════════════════════════════════════════════════════════════════════════════
elif st.session_state.stage == "playing":
    gs = st.session_state.game_state
    _render_sidebar(gs)
    st.title("⚔️ AI 地下城主")

    # 生成开场白：刚进入时 messages 里只有 1 条 user 消息（开场 prompt）
    if len(st.session_state.messages) == 1 and st.session_state.messages[0]["role"] == "user":
        with st.spinner("地下城主正在布置场景……"):
            narration, changes = get_dungeon_response(
                history=[],
                game_state=gs,
                user_action=st.session_state.messages[0]["content"],
            )
        gs.apply_changes(changes)
        # 存入的是纯叙述文字，不是原始 JSON
        st.session_state.messages.append({"role": "assistant", "content": narration})
        st.rerun()

    # 渲染历史消息（跳过 index 0 的开场初始化 prompt，玩家不需要看那条原始指令）
    for msg in st.session_state.messages[1:]:
        avatar = "🧙" if msg["role"] == "assistant" else "🧑‍💻"
        with st.chat_message(msg["role"], avatar=avatar):
            st.markdown(msg["content"])

    # 用户输入框
    if user_input := st.chat_input("你想做什么？"):
        # 立刻渲染用户消息，不等下次重跑
        with st.chat_message("user", avatar="🧑‍💻"):
            st.markdown(user_input)
        st.session_state.messages.append({"role": "user", "content": user_input})

        with st.chat_message("assistant", avatar="🧙"):
            with st.spinner("地下城主思考中……"):
                # history = 当前消息之前的所有历史（不含刚加入的 user_input）
                narration, changes = get_dungeon_response(
                    history=st.session_state.messages[:-1],
                    game_state=gs,
                    user_action=user_input,
                )
            # 先更新状态，再显示叙述（状态面板下次重跑时刷新）
            gs.apply_changes(changes)
            st.markdown(narration)

        st.session_state.messages.append({"role": "assistant", "content": narration})
