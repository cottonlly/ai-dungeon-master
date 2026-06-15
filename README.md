# ⚔️ AI 地下城主

用 Claude 驱动的中文文字冒险游戏。Claude 扮演地下城主，即兴推进剧情；你来决定每一步的行动。

## 快速开始

### 1. 配置 API 密钥

```bash
# 复制示例文件
cp .env.example .env
```

打开 `.env`，把 `your_api_key_here` 替换成你的 Anthropic API 密钥：

```
ANTHROPIC_API_KEY=sk-ant-xxxxxxxxxxxxxxxx
```

API 密钥在 [console.anthropic.com](https://console.anthropic.com/) → API Keys 页面获取。

### 2. 安装依赖

```bash
pip install -r requirements.txt
```

### 3. 运行游戏

```bash
streamlit run app.py
```

浏览器会自动打开 `http://localhost:8501`。

---

## 项目结构

```
ai-dungeon-master/
├── app.py              # Streamlit 界面（入口文件）
├── dungeon_master.py   # Claude API 调用层（地下城主引擎）
├── requirements.txt
├── .env.example        # API 密钥配置模板
└── README.md
```

> **下一步**：加入血量 / 物品栏 / 位置状态系统（`game_state.py`），让 Claude 返回结构化 JSON，由代码维护真实状态。

---

## 注意事项

- **不要**把 `.env` 文件提交到 Git（已在 `.gitignore` 中排除）
- 游戏状态保存在浏览器 session 中，刷新页面会重置
