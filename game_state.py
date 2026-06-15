"""
game_state.py — 游戏状态的数据结构和更新逻辑。
这份状态是唯一标准，不依赖 AI 记忆，由我们的代码负责更新。
"""
from dataclasses import dataclass, field


@dataclass
class GameState:
    hp: int = 100
    max_hp: int = 100
    inventory: list = field(default_factory=list)
    location: str = "探险起点"

    def apply_changes(self, changes: dict) -> None:
        """把 AI 返回的 state_changes 应用到状态上，带边界检查"""
        hp_delta = changes.get("hp_change", 0)
        if hp_delta:
            # 血量不能低于 0，也不能超过上限
            self.hp = max(0, min(self.max_hp, self.hp + hp_delta))

        for item in changes.get("items_gained", []):
            if item and item not in self.inventory:
                self.inventory.append(item)

        for item in changes.get("items_lost", []):
            if item in self.inventory:
                self.inventory.remove(item)

        new_loc = changes.get("new_location", "")
        if new_loc:
            self.location = new_loc

    def to_context_string(self) -> str:
        """生成供 AI 参考的状态摘要，每轮都注入到 prompt 里"""
        inv_text = "、".join(self.inventory) if self.inventory else "空"
        return (
            f"【当前游戏状态】\n"
            f"血量：{self.hp}/{self.max_hp}\n"
            f"物品栏：{inv_text}\n"
            f"当前位置：{self.location}"
        )
