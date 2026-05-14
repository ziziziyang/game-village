# 🌫️ 迷雾村庄 · AI原生探索

> 一个基于 Phaser 3 的像素风俯视角村庄探索游戏，支持 LLM API 驱动的 NPC 对话

## 🎮 在线体验

启动本地服务器即可运行：
```bash
python3 -m http.server 8080
```
然后访问 `http://localhost:8080/`

如需 LLM API 代理（解决浏览器跨域限制），使用附带的代理服务器：
```bash
python3 proxy_server.py 8080 .
```

## ✨ 特性

- **LLM 驱动 NPC**：支持接入兼容 OpenAI 格式的 LLM API，NPC 对话由大模型驱动，每个角色有独立人设
- **本地 Fallback**：无 API 时也能完整游玩，每个 NPC 有 90+ 条预设对话，按关键词匹配+好感度分层
- **5 个个性 NPC**：格罗姆（暴躁铁匠）、月影（神秘药师）、老陈（焦虑村长）、阿花（热情酒馆老板）、无名（冷漠旅人）
- **完整任务链**：5 个主线任务，从探索到解诅咒，有清晰的开始→过程→结局
- **好感度系统**：每次对话+1，送礼+15，好感度影响 NPC 态度和话题深度
- **智能引导**：方向箭头 + NPC 头顶提示 + 话题关键词匹配，确保玩家不迷路
- **探索交互**：7 个可交互物体（水井、公告栏、草药丛、宝箱、祭坛等）
- **音效系统**：Web Audio API 合成音效
- **小地图**：右上角实时 minimap
- **纯前端单文件**：零外部依赖（Phaser 3 从 CDN 加载），程序化纹理生成

## 🗺️ 任务流程

```
初来乍到 → 与 3 个 NPC 对话
  ↓
生病的村长 → 找月影药师获取月光草 → 治愈村长
  ↓
铁匠钥匙 → 找格罗姆获取仓库钥匙
  ↓
仓库的真相 → 开宝箱发现古卷
  ↓
解除诅咒 → 集齐月光草+古卷+护符，在祭坛完成仪式
```

## 🤖 配置 LLM API（可选）

点击标题页"设置 LLM API"按钮，填入 API URL、API Key、Model 即可。

需通过 `proxy_server.py` 启动服务以解决浏览器跨域限制，API 请求会经由本地代理转发。

不配置也能完整游玩（使用本地预设对话）。

## 🎮 操作

| 按键 | 功能 |
|------|------|
| WASD | 移动 |
| E | 与 NPC/物体交互 |
| Tab | 打开任务面板 |
| Esc | 关闭对话框 |

## 📁 文件结构

```
├── index.html                        # 游戏主文件（单文件，~65KB）
├── proxy_server.py                   # LLM API 代理服务器（解决 CORS）
├── village_exploration_prompt.md      # 生成模板用的提示词（含踩坑记录）
└── README.md
```

## 🛠️ 技术栈

- **Phaser 3.60.0** — 游戏引擎
- **Canvas2D API** — 程序化纹理生成（不使用 Phaser graphics.generateTexture，避免 WebGL 颜色格式 bug）
- **Web Audio API** — 音效合成
- **LLM API 代理** — 本地代理转发，解决浏览器 CORS 跨域限制

## ⚠️ 开发踩坑记录

详见 `village_exploration_prompt.md` 第十六~十八节，核心坑点：

1. **Phaser3 `graphics.generateTexture()` 纹理全黑** → 必须用 Canvas2D + `textures.addCanvas()`
2. **`graphics.fillStyle()` 必须用数值型颜色**（`0xRRGGBB`），字符串格式 `'#rrggbb'` 导致全黑
3. **NPC 必须放在可通行 tile 上**，放建筑内部玩家走不到
4. **`sendDialog()` 里变量名 `npc` vs `currentNpc` 不一致**会导致 JS 崩溃，物品永远给不了
5. **本地 fallback 必须根据玩家输入关键词匹配回复**，否则驴唇不对马嘴
6. **浏览器直接调用 LLM API 会被 CORS 拦截** → 必须通过本地代理服务器转发

## 📄 License

MIT
