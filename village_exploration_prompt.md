你是一个资深游戏开发者，精通Phaser3、Web游戏开发、AI Agent集成。请在单HTML文件中生成一个完整的「AI原生村落探索」游戏。

═══════════════════════════════════════
一、技术栈与约束
═══════════════════════════════════════

1. 单HTML文件，内联CSS+JS，零外部依赖（Phaser3从CDN加载）
2. Phaser3引擎，版本3.60.0，CDN: https://cdn.jsdelivr.net/npm/phaser@3.60.0/dist/phaser.min.js
3. 所有纹理必须用原生Canvas2D API生成（见第十六节「纹理生成规范」），不使用Phaser graphics.generateTexture()
4. 画面风格：像素风，TILE=32px，配色参考星露谷/Undertale
5. 画布：960×544逻辑像素（30×17 tile网格），canvas居中显示
6. LLM API调用用原生fetch，不引入任何SDK
7. 目标：60分钟内可交付的完整可玩体验

═══════════════════════════════════════
二、游戏核心概念
═══════════════════════════════════════

主题：玩家进入一个神秘村庄，通过与AI驱动的NPC对话、探索环境，发现村庄隐藏的秘密并完成任务。

AI-Native定义：AI不是装饰，而是核心玩法机制。NPC的性格、记忆、决策全部由LLM驱动。NPC会根据对话内容改变态度、提供不同信息、甚至拒绝交流。世界的某些变化也由AI生成。

核心游戏循环：
  探索村庄 → 发现NPC → 与NPC对话(调用LLM) → 获取线索/物品 → 解锁新区域/新对话 → 完成目标

═══════════════════════════════════════
三、地图设计（30×17网格）
═══════════════════════════════════════

村庄布局（从上到下）：

第0-1行：树林边界（不可通行）
第2行：  [空地] [铁匠铺 4×3] [空地] [药草园 3×2] [空地]
第3行：  [空地] [铁匠铺]    [空地] [药草园]    [空地]
第4行：  [小路] [铁匠铺]    [小路] [药草园]    [小路]
第5行：  [小路───────────────中心广场───────────────小路]
第6行：  [空地] [水井]      [广场] [公告栏]    [空地]
第7行：  [空地]             [广场]             [空地]
第8行：  [小路] [村长家 4×3] [小路] [酒馆 5×3]  [小路]
第9行：  [小路] [村长家]    [小路] [酒馆]      [小路]
第10行： [小路] [村长家]    [小路] [酒馆]      [小路]
第11行： [小路───────────────十字路口───────────────小路]
第12行： [空地] [仓库 3×2]  [小路] [神社 3×3]  [空地]
第13行： [空地] [仓库]      [小路] [神社]      [空地]
第14行： [空地]             [小路] [神社]      [空地]
第15行： [小路─────────────────出口───────────────小路]
第16行： 树林边界

地图用二维数组表示，数字含义：
  0=草地(可通行) 1=小路(可通行) 2=墙壁(不可通行) 3=门(可通行)
  4=水(不可通行) 5=树(不可通行) 6=铁砧/家具(不可通行)

草地有3种变体随机：深绿/浅绿/花
小路颜色：土黄#C4A46C
墙壁颜色：深棕#5C3A1E（木墙）/ 灰#7B7B7B（石墙）
屋顶颜色：红#8B3A3A / 蓝#3A3A8B / 绿#3A8B3A

程序化纹理生成要求：
  - 每种建筑有独特外观：铁匠铺有烟囱、酒馆有招牌、村长家最大、神社有鸟居
  - 草地有随机小花点缀
  - 小路有碎石纹理
  - 水面有波纹效果（用动画）

═══════════════════════════════════════
四、玩家系统
═══════════════════════════════════════

玩家角色：
  - 16×16像素小人，3色（肤色#FFD4A3、衣服#4A90D9、头发#3A2A1A）
  - 4方向行走（上下左右），WASD/方向键控制
  - 移动速度：120px/秒
  - 碰撞检测：与墙壁、水、树木碰撞
  - 交互键：E键或空格，与面前1格的NPC/物体交互
  - 面朝方向追踪：最后移动方向

玩家状态：
  - inventory: [] // 背包，最多6格
  - discoveredClues: [] // 发现的线索
  - npcRelations: {npcId: number} // NPC好感度0-100，初始50
  - questProgress: {} // 任务进度

═══════════════════════════════════════
五、NPC系统（AI核心，最关键部分）
═══════════════════════════════════════

5个NPC，每个有独特AI人格：

1. 铁匠·格罗姆 (Grom)
   位置：铁匠铺内
   外观：16×16，红胡子+围裙+锤子，colors:{hat:'#aa3a2a',body:'#aa3a2a',beard:'#aa6a2a',legs:'#3a3a3a'}
   性格：暴躁但善良，喜欢谈武器，讨厌被打扰工作
   好感度影响：低好感拒绝打造钥匙，高好感赠送特殊武器
   关键信息：知道仓库的密码

2. 药师·月影 (Moonshade)
   位置：药草园
   外观：16×16，紫色长袍+蘑菇帽
   性格：神秘、说话谜语，喜欢草药学
   好感度影响：低好感只给模糊提示，高好感直接告诉解药配方
   关键信息：知道治愈村长的草药位置

3. 村长·老陈 (Elder Chen)
   位置：村长家内
   外观：16×16，白发+长袍+拐杖
   性格：睿智但隐瞒秘密，焦虑不安
   好感度影响：低好感隐瞒村庄秘密，高好感透露真相
   关键信息：知道神社封印的真相

   特殊：村长生病了（一开始躺在床上），需要药师给的草药才能治愈，治愈后解锁关键对话

4. 酒馆老板·阿花 (Hana)
   位置：酒馆内
   外观：16×16，围裙+辫子
   性格：热情八卦，知道所有人的秘密
   好感度影响：低好感不透露消息，高好感告诉你所有NPC的弱点
   关键信息：知道铁匠的秘密（他暗恋药师），知道仓库藏了什么

5. 神秘旅人·无名 (Nameless)
   位置：神社前（初始不出现，完成2个NPC对话后出现）
   外观：16×16，黑色斗篷+面具
   性格：冷漠、观察者，说话简短有力
   好感度影响：低好感只给谜语，高好感直接指出最终目标
   关键信息：知道村庄诅咒的解法

NPC AI系统实现：

```javascript
// 每个NPC有独立的LLM对话上下文
class NPCAgent {
  constructor(id, name, personality, backstory, knowledge, location) {
    this.id = id;
    this.name = name;
    this.personality = personality; // 人格描述
    this.backstory = backstory;     // 背景故事
    this.knowledge = knowledge;     // 知道的信息列表
    this.location = location;
    this.conversationHistory = [];  // 对话历史（传给LLM作为上下文）
    this.relationship = 50;         // 好感度0-100
    this.mood = 'neutral';         // 情绪: neutral/happy/angry/sad/suspicious
    this.questsGiven = [];         // 已给出的任务
    this.state = 'idle';           // idle/talking/walking/working
  }

  // 构建发送给LLM的system prompt
  buildSystemPrompt() {
    return `你是一个游戏中的NPC角色。

【角色设定】
姓名：${this.name}
性格：${this.personality}
背景：${this.backstory}
当前情绪：${this.mood}
与玩家的关系值：${this.relationship}/100（0=敌对，50=中立，100=亲密）

【你掌握的信息】
${this.knowledge.map((k, i) => `${i+1}. ${k}`).join('\n')}

【行为规则】
1. 严格保持角色性格，不要跳出角色
2. 根据关系值调整态度：关系低时冷淡/拒绝，关系高时热情/帮助
3. 如果玩家提到你掌握的信息，根据关系值决定透露多少
4. 每次回复控制在2-4句话，像真人对话一样自然
5. 可以根据对话内容改变情绪
6. 如果玩家送你喜欢的物品，关系值+10~20
7. 如果玩家说冒犯的话，关系值-10~20

【特殊触发】
${this.getSpecialTriggers()}

【输出格式】
你必须以JSON格式回复：
{
  "dialogue": "你的对话内容",
  "mood": "neutral/happy/angry/sad/suspicious",
  "relationshipChange": 0,
  "giveItem": null,
  "revealInfo": null,
  "questUpdate": null
}`;
  }

  // 异步调用LLM
  async chat(playerMessage, playerInventory) {
    this.conversationHistory.push({role: 'user', content: playerMessage});
    
    const messages = [
      {role: 'system', content: this.buildSystemPrompt()},
      ...this.conversationHistory.slice(-10) // 最近10轮对话
    ];

    try {
      const response = await fetch(LLM_API_URL, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${LLM_API_KEY}`
        },
        body: JSON.stringify({
          model: LLM_MODEL,
          messages: messages,
          temperature: 0.8,
          max_tokens: 200,
          response_format: { type: 'json_object' }
        })
      });
      const data = await response.json();
      const content = JSON.parse(data.choices[0].message.content);
      
      // 更新NPC状态
      this.relationship = Math.max(0, Math.min(100, this.relationship + (content.relationshipChange || 0)));
      this.mood = content.mood || this.mood;
      this.conversationHistory.push({role: 'assistant', content: JSON.stringify(content)});
      
      // 处理特殊效果
      if (content.giveItem) addToInventory(content.giveItem);
      if (content.revealInfo) addClue(content.revealInfo);
      if (content.questUpdate) updateQuest(content.questUpdate);
      
      return content.dialogue;
    } catch (e) {
      // LLM调用失败时的本地fallback
      return this.localFallback(playerMessage);
    }
  }

  // 本地fallback：当LLM不可用时，用预设对话
  localFallback(msg) {
    const responses = {
      low: ["我没空理你。", "走开。", "..."],
      mid: ["嗯，你说什么？", "也许我能帮你...", "有意思..."],
      high: ["朋友！让我帮你。", "我知道你想找什么。", "跟我来。"]
    };
    const tier = this.relationship < 30 ? 'low' : this.relationship < 70 ? 'mid' : 'high';
    const pool = responses[tier];
    return pool[Math.floor(Math.random() * pool.length)];
  }
}
```

═══════════════════════════════════════
六、对话UI系统
═══════════════════════════════════════

当玩家按E与NPC交互时：

1. 游戏暂停（场景physics暂停）
2. 弹出对话框，从底部滑入
3. 对话框布局：
   ┌─────────────────────────────────────┐
   │ [NPC头像] [NPC名字] [♥好感度条]     │
   │                                     │
   │  "对话文本，逐字显示效果"            │
   │  "每30ms显示一个字符"               │
   │                                     │
   │  ┌──────────────────────────────┐   │
   │  │ 玩家输入框                    │   │
   │  └──────────────────────────────┘   │
   │  [发送] [赠送物品▼] [结束对话]       │
   │                                     │
   │  [快捷回复1] [快捷回复2] [快捷回复3]  │
   └─────────────────────────────────────┘

4. 交互方式：
   - 自由输入：玩家在输入框打字，按Enter发送给LLM
   - 快捷回复：每次对话后，LLM返回3个建议回复选项
   - 赠送物品：从背包选择物品送给NPC（影响好感度）

5. LLM调用期间显示"思考中..."动画（NPC头顶冒泡）

6. 对话历史滚动查看（最多显示最近10条）

═══════════════════════════════════════
七、探索系统
═══════════════════════════════════════

可交互物体（按E交互）：
1. 水井 → 投入硬币许愿（消耗1金币，随机获得线索）
2. 公告栏 → 显示当前任务提示
3. 草药丛 → 随机采集草药（药师任务物品）
4. 宝箱（仓库内）→ 需要铁匠给的钥匙
5. 神社祭坛 → 最终任务点，需要特定物品组合
6. 酒馆菜单 → 查看可用食物/饮料（花金币购买，影响NPC好感）
7. 地上的脚印/痕迹 → 线索

区域锁定机制：
- 仓库：门锁着，需要铁匠打造的钥匙（好感度>60时铁匠同意打造）
- 村长家二楼：需要村长允许（治愈村长后解锁）
- 神社内部：需要收集3个线索后才能进入

═══════════════════════════════════════
八、任务系统
═══════════════════════════════════════

主线任务链（必须按顺序完成）：

任务1「初来乍到」
  触发：游戏开始自动
  目标：与3个不同NPC对话
  奖励：50金币
  完成条件：npcRelations中有3个NPC好感度≠50（即有过对话）

任务2「生病的村长」
  触发：与酒馆老板对话后
  目标：找到治愈村长的草药
  步骤：药师告知草药位置 → 在药草园找到月光草 → 送给村长
  奖励：村长好感度+30，解锁「村庄的秘密」
  完成条件：inventory中有moonlight_herb且与村长对话

任务3「铁匠的钥匙」
  触发：与治愈后的村长对话
  目标：让铁匠打造仓库钥匙
  步骤：提升铁匠好感度到60+ → 请求打造钥匙 → 等待（对话3次后完成）
  奖励：仓库钥匙
  完成条件：inventory中有warehouse_key

任务4「仓库的真相」
  触发：获得仓库钥匙后
  目标：进入仓库，找到村庄历史记录
  步骤：用钥匙开仓库 → 搜索找到古卷 → 阅读古卷
  奖励：解锁神社
  完成条件：discoveredClues中包含ancient_scroll

任务5「破除诅咒」（最终任务）
  触发：阅读古卷后
  目标：在神社解除村庄诅咒
  步骤：与神秘旅人对话获取仪式步骤 → 集齐3样祭品(月光草+古卷+铁匠的护符) → 在祭坛执行仪式
  奖励：游戏通关！
  完成条件：在神社祭坛使用3样物品

═══════════════════════════════════════
九、LLM API集成
═══════════════════════════════════════

API配置（游戏开始时弹出输入框让玩家填）：
  - API URL：默认 https://api.openai.com/v1/chat/completions
  - API Key：留空则使用本地fallback
  - Model：默认 gpt-4o-mini

备选API（自动检测可用性）：
  1. OpenAI兼容接口
  2. 本地mock模式（无API时自动启用，用预设对话树）

调用策略：
  - 每次NPC对话：1次API调用
  - 快捷回复选项生成：同一调用的扩展输出
  - NPC行为决策（是否移动/是否开门）：本地规则判断，不调API
  - 请求超时：5秒，超时用fallback
  - 对话上下文：最近10轮，超过则截断最早的

NPC之间的对话（纯本地）：
  - 当2个NPC距离<3格时，有30%概率触发对话
  - 对话内容从预设列表随机选择
  - 对话气泡显示3秒

═══════════════════════════════════════
十、UI/HUD设计
═══════════════════════════════════════

顶部HUD（半透明黑底）：
  左：金币数 | 任务进度 | 当前线索数
  右：背包图标（点击展开6格背包）

底部（对话时显示）：
  对话框如第六节所述

左侧（靠近可交互对象时）：
  浮动提示"按E交互"/"按E对话"

右上角小地图：
  5×3缩略图，玩家位置闪烁，NPC位置用彩色点标记

任务面板（按Tab键切换）：
  当前任务描述 + 进度 + 已收集线索

═══════════════════════════════════════
十一、音效系统
═══════════════════════════════════════

Web Audio API合成音效（与之前的塔防游戏相同方式）：
  - 脚步声：短促低频噪声
  - 对话开始：叮
  - 收到物品：升调叮咚
  - 任务完成：胜利和弦
  - 门打开：吱嘎声
  - 错误/拒绝：低沉嗡声

═══════════════════════════════════════
十二、启动流程
═══════════════════════════════════════

1. 显示标题画面：「迷雾村庄 · AI原生探索」
   - 像素风标题，村庄剪影背景
   - 「开始探索」按钮
   - 「设置LLM API」按钮（弹出配置面板）

2. 点击开始后：
   - 短暂淡入动画
   - 文字旁白："你来到了一个被迷雾笼罩的村庄...村民们似乎隐藏着什么秘密。"
   - 玩家从底部入口进入

3. 游戏结束时：
   - 通关画面：「诅咒已解除，村庄重获光明！」
   - 显示统计：对话次数、金币获得、好感度变化
   - 「再次探索」按钮

═══════════════════════════════════════
十三、代码结构
═══════════════════════════════════════

请按以下顺序组织代码（单文件内）：

1. HTML结构 + CSS样式
2. 常量配置（画布尺寸、颜色、API设置）
3. 地图数据（二维数组）
4. NPC数据定义（5个NPCAgent实例）
5. 任务数据定义
6. 物品数据定义
7. 纹理生成函数（所有程序化纹理）
8. LLM调用封装（NPCAgent类）
9. 全局游戏状态
10. Phaser场景类：
    - create(): 初始化地图、玩家、NPC、碰撞
    - update(): 玩家移动、NPC行为、交互检测
    - 对话系统方法
    - 物品/任务逻辑方法
11. UI管理函数（HUD更新、背包、任务面板）
12. 启动配置 + new Phaser.Game()

═══════════════════════════════════════
十四、关键实现注意事项
═══════════════════════════════════════

1. 所有LLM调用必须是异步的，不能阻塞游戏循环
2. API调用失败必须有优雅降级（本地fallback对话）
3. NPC对话时游戏暂停但不冻结UI（输入框仍可操作）
4. 好感度变化要有视觉反馈（心形动画、NPC表情变化）
5. 物品获取要有弹出动画
6. 区域解锁要有明显的视觉/音效反馈
7. 对话气泡逐字显示，可按空格跳过
8. 背包满时提示"背包已满"
9. 所有交互都有明确的视觉提示（高亮/闪烁）
10. 代码注释用中文，变量名用英文

═══════════════════════════════════════
十五、差异化亮点（时间允许时加入）
═══════════════════════════════════════

优先级从高到低：
1. NPC好感度系统（必做，AI-Native核心）
2. NPC记忆系统（LLM上下文传递）
3. 区域解锁机制
4. NPC之间互相提及玩家（"听铁匠说你来找过我？"）
5. 动态天气/昼夜（影响NPC位置和对话）
6. NPC行走AI（空闲时在区域内走动）
7. 程序化生成村庄布局（每次不同）

═══════════════════════════════════════
十六、纹理生成规范（⚠️ 最关键，踩过血坑）
═══════════════════════════════════════

【绝对禁止】使用 Phaser3 的 `graphics.generateTexture()` 方式生成纹理！

原因：Phaser3的 `graphics.fillStyle()` 方法对颜色格式极为敏感：
  ❌ graphics.fillStyle('#c4a46c') → 渲染为全黑（Phaser不认字符串格式）
  ❌ graphics.fillStyle(C.path)   → 即使C.path是0xc4a46c数值，在某些时序下仍全黑
  ❌ graphics.fillStyle(0xc4a46c) → 偶尔正常，但不稳定，可能因场景初始化时序而出问题

实测结果：用graphics.generateTexture()生成的纹理像素全是rgba(0,0,0,255)——纯黑。
即使运行时手动用相同参数重建纹理是正确的，create()中自动生成的仍然是黑的。
这是Phaser3的已知问题，与WebGL渲染管线和纹理上传时机有关。

【正确做法】用原生Canvas2D API生成纹理，再用 Phaser.textures.addCanvas() 注册：

```javascript
function makeCanvasTex(scene, key, w, h, drawFn) {
  const cv = document.createElement('canvas');
  cv.width = w; cv.height = h;
  const ctx = cv.getContext('2d');
  drawFn(ctx, w, h);  // 用原生Canvas2D绘制，fillStyle随便用字符串/数值都行
  scene.textures.addCanvas(key, cv);
}

// 使用示例
makeCanvasTex(scene, 'path', 32, 32, (ctx, w, h) => {
  ctx.fillStyle = '#c4a46c';    // ✅ Canvas2D完全支持字符串颜色
  ctx.fillRect(0, 0, w, h);
  ctx.fillStyle = '#a88a4c';
  for (let n = 0; n < 5; n++) {
    ctx.fillRect(Math.random()*w, Math.random()*h, 2, 2);
  }
});
```

优势：
1. Canvas2D的fillStyle同时支持字符串('#c4a46c')和数值格式，零兼容问题
2. 纹理通过addCanvas一次性上传，不存在时序问题
3. 调试方便——可以直接把canvas元素append到DOM查看
4. 所有CSS颜色名、rgba、hex格式都支持

【注意】
- drawFn中的ctx是原生CanvasRenderingContext2D，不是Phaser的Graphics对象
- 绘制命令用ctx.fillRect()而不是g.fillRect()——虽然方法名相同，但是不同的API
- ctx.fillStyle支持所有CSS颜色格式，包括'rgba(58,106,42,0.8)'、'#3a6a2a'、'red'
- textures.addCanvas(key, canvas) 会在Phaser内部将Canvas转为WebGL纹理

═══════════════════════════════════════
十七、踩坑清单（反向补充——不要犯这些错）
═══════════════════════════════════════

【坑1】Phaser graphics.fillStyle颜色格式 ⚠️⚠️⚠️ 致命
  现象：所有纹理渲染为纯黑，像素rgba(0,0,0,255)
  根因：Phaser3 graphics.fillStyle()不接受CSS字符串颜色('#c4a46c')
        即使改用数值格式(0xc4a46c)，在create()中仍可能因WebGL时序问题渲染为黑色
  修复：改用Canvas2D + textures.addCanvas()，见第十六节

【坑2】Python http.server默认返回index.html
  现象：在目录下启动http.server后，访问根路径/返回的是index.html而非village.html
  根因：http.server的默认首页是index.html
  修复：在目录中创建子目录或确保游戏文件名就是index.html
        或者在提示测试URL时明确写/village.html

【坑3】Canvas2D vs Phaser Graphics API混淆
  现象：在纹理生成函数中混用了两种API的方法
  根因：Canvas2D的ctx和Phaser的graphics对象方法名相似但不同
  修复：明确区分——纹理生成只用Canvas2D的ctx，游戏逻辑用Phaser的API

【坑4】NPC数据中颜色引用
  现象：NPC颜色需要同时在纹理生成（Canvas2D字符串）和小地图（Canvas2D字符串）中使用
  根因：如果NPC颜色用Phaser数值格式(0xaa3a2a)，小地图Canvas2D不能直接用
  修复：NPC颜色统一用字符串格式('#aa3a2a')存储，纹理生成和小地图都直接用
        如果必须用数值格式，小地图中转换：`'#'+n.color.toString(16).padStart(6,'0')`

【坑5】对话输入框与Phaser键盘冲突
  现象：在输入框打字时，WASD键同时触发游戏移动
  根因：Phaser键盘监听不区分焦点元素
  修复：对话打开时设置dialogOpen=true，update()中检查`if(dialogOpen) return;`
        输入框获得焦点时也可以临时禁用Phaser键盘

【坑6】浏览器缓存导致改了代码但不生效
  现象：修改了HTML文件后刷新浏览器，仍然看到旧版本
  根因：浏览器缓存了旧的JS/CSS
  修复：HTML中加<meta http-equiv="Cache-Control" content="no-cache, no-store, must-revalidate">
        或URL加查询参数?v=2强制刷新

【坑7】NPC放在不可通行位置 ⚠️⚠️ 严重
  现象：玩家找不到NPC，无法交互，卡死任务链
  根因：NPC坐标放在建筑内部的墙/家具tile上，玩家走不到
  修复：NPC必须放在小路/草地/门上（tile值0/1/3），最好在建筑门口
        格罗姆→铁匠铺门口的小路上，而非建筑内部

【坑8】无指引系统导致玩家迷路 ⚠️⚠️ 严重
  现象：玩家和NPC聊完天不知道下一步去哪
  根因：没有方向箭头、没有任务提示、NPC不说去哪找谁
  修复：3层引导——方向箭头+NPC头顶提示+NPC对话中指引下一步

【坑9】本地fallback对话太蠢 ⚠️ 中等
  现象：没有LLM API时，NPC只说"嗯""走开"，无法推进任务
  根因：localFallback()返回通用回复，不根据任务阶段变化
  修复：在localFallback中根据NPC ID+任务进度返回有意义的预设对话

【坑10】函数内变量名与参数名冲突 ⚠️⚠️⚠️ 致命
  现象：对话时JS崩溃，sendDialog()报"xxx is not defined"，物品永远拿不到
  根因：在sendDialog()函数内引用了npc.id，但该函数作用域内没有npc变量，只有currentNpc
  修复：所有对话相关函数中，当前对话NPC统一用currentNpc引用，不要用npc
        搜索所有函数内\b npc \b引用，确保不是来自函数参数的都要改成currentNpc

═══════════════════════════════════════
十八、正向补充——确保成功的最佳实践
═══════════════════════════════════════

1. 【纹理先行】先写一个最简单的makeCanvasTex测试用例，确认颜色渲染正确后再写全部纹理
   ```javascript
   makeCanvasTex(scene, 'test', 32, 32, (ctx) => {
     ctx.fillStyle = '#ff0000'; ctx.fillRect(0, 0, 32, 32);
   });
   scene.add.image(100, 100, 'test'); // 应该看到一个红色方块
   ```

2. 【增量开发】按以下顺序逐步验证：
   a) 先渲染地图（确认纹理颜色正确）
   b) 加入玩家移动（确认碰撞检测）
   c) 加入NPC（确认位置、外观）
   d) 加入对话系统（先测本地fallback，再接LLM）
   e) 加入物品/任务系统
   f) 打磨UI和音效

3. 【LLM容错】始终提供本地fallback对话，不要让游戏因为API问题而无法体验
   - 5秒超时保护
   - catch异常后返回预设对话
   - API未配置时自动使用本地模式

4. 【碰撞检测】用"面朝方向+1格"检测交互目标，比遍历全场景高效
   ```javascript
   getFacingTile(player) {
     let c = Math.floor(player.x/TILE), r = Math.floor(player.y/TILE);
     if(player.facing==='up') r--;
     // ...
     return {c, r};
   }
   ```

5. 【任务触发】NPC触发检查应放在对话结束后，根据NPC ID + 好感度 + 任务状态综合判断
   不要把触发逻辑放在LLM返回结果中——LLM可能格式错误

6. 【调试工具】在window上暴露关键对象方便console调试：
   ```javascript
   window.gameState = gameState;
   window.npcs = npcs;
   window.giveItem = (id) => { gameState.inventory.push(id); updateInventory(); };
   ```

7. 【性能】30×17地图=510个tile sprite，加上NPC和交互物体约530个对象
   Phaser3处理这个数量完全没问题，不需要担心性能

8. 【NPC必须在可通行位置】⚠️ 极易犯的错
   NPC的坐标(r,c)必须放在玩家能走到的tile上（0=草地、1=小路、3=门）
   ❌ 把NPC放在建筑内部的墙(2)/家具(6)上 → 玩家走不到NPC旁边，无法交互
   ✅ 把NPC放在建筑门口的小路上 → 玩家走到NPC面前按E即可对话
   验证方法：MAP[npc.r][npc.c] 必须是 0/1/3

9. 【智能指引系统】玩家不知道该去哪 = 游戏体验断裂
   必须实现以下3个机制：
   a) 方向箭头：根据任务进度，在玩家头顶显示⬆⬇⬅➡指向目标NPC
   b) 提示文字：在目标NPC头顶显示闪烁文字如"去找格罗姆对话"
   c) NPC主动引导：对话中NPC告诉玩家下一步去哪找谁
      示例：阿花说"村长病了，去找月影药师，她在药草园"
      示例：村长说"去找格罗姆要钥匙"
   
   方向箭头实现：
   ```javascript
   updateQuestGuide() {
     // 根据任务进度确定目标NPC
     let target = null, hintMsg = '';
     if(!qp.sick_elder) { target = hana; hintMsg = '去酒馆找阿花'; }
     else if(!qp.sick_elder_done && !hasItem('moonlight_herb')) { target = moonshade; hintMsg = '找月影要月光草'; }
     // ... 以此类推
     
     // 计算方向
     const dx = target.x - player.x, dy = target.y - player.y;
     const dir = Math.abs(dx) > Math.abs(dy) ? (dx>0?'right':'left') : (dy>0?'down':'up');
     arrowEl.textContent = {up:'⬆',down:'⬇',left:'⬅',right:'➡'}[dir];
   }
   ```

10. 【智能快捷回复】不要总显示"你好/再见"这种无用选项
    根据当前任务阶段+NPC身份动态生成：
    - 对月影且村长生病时 → "村长生病了，有药能治吗？"
    - 对格罗姆且需要钥匙时 → "你能帮我打造一把钥匙吗？"
    - 对格罗姆且有古卷时 → "我需要你的护符来解除诅咒"
    否则用默认："关于这个村庄..."、"你有什么能帮我的？"、"再见"

11. 【好感度要容易涨】不要让玩家刷好感度刷到崩溃
    - 每次对话自动+3好感（本地fallback模式也涨）
    - 送礼+15，远比对话高但不是必须
    - 关键道具的好感门槛设低：钥匙40，护符55（不要设60/80那么高）
    - 3-4次对话就能触发关键道具给予

12. 【本地fallback要智能】无LLM API时也要能完整通关
    根据NPC ID + 任务进度返回有意义的预设对话：
    ```javascript
    localFallback() {
      if(this.id==='hana' && !qp.sick_elder)
        return '村长病了，去找月影药师要月光草';
      if(this.id==='grom' && qp.sick_elder_done && !hasItem('warehouse_key'))
        return '好吧，这把钥匙你拿去';
      // 通用回复...
    }
    ```
    关键：本地模式下每条对话都要推动任务进展，不能只说"嗯"

13. 【变量名一致性检查】⚠️ 必做
    新增功能时极易引用错误变量名，导致运行时崩溃：
    - openDialog(npc) 中npc是函数参数 → 函数内用npc没问题
    - sendDialog() 中没有npc参数 → 必须用currentNpc
    - 发版前全局搜索所有\bnpc\b引用，确认每个都在正确作用域内
