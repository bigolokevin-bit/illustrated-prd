# Seakoi Design 视觉规范（技能默认品牌）

本技能产出的原型默认遵循 **Seakoi Design**（`@seakoi/design`，基于 Ant Design 二次封装的公司控制台设计系统）。
本文件是静态 HTML 原子的视觉权威：生成者用这里的 token 与组件外观规则手写 CSS，**不引入 React/antd 库**（原型是离线单文件，交互为示意）。
权威来源：设计系统文档站「设计」节（colors/font/radius/shadow/layout），数值同 `tokens.ts designTokens`。文档站自身主题色（如 #0066FF）不是设计 token，勿用。

## 1. 色彩

### 功能色 ramp（每色相 1–10 阶；Normal=7、Active/Click=8、Hover=6、Light=1、Focus=2、Disable=4）
| 色相 | 1 Light | 2 Focus | 6 Hover | 7 Normal | 8 Active |
|---|---|---|---|---|---|
| Brand 品牌蓝 | #F0F6FF | #DCEAFF | #3D8BFF | **#005DF7** | #004BD1 |
| Warning 橙 | #FFF4EA | #FFEBDB | #FF8930 | **#F86F00** | #D45B00 |
| Error 红 | #FFF3F0 | #FFE1DE | #FF5447 | **#ED362C** | #C92824 |
| Success 绿 | #F0FFF6 | #DCF5E6 | #29B783 | **#00A86C** | #008A5D |

完整阶：Brand 3#BDD8FF 4#91BEFF 5#6CA8FF 9#0039A8 10#002878；Warning 3#FFD1AD 4#FFB982 5#FFA057 9#994000 10#5C2600；Error 3#FFB9B0 4#FF9285 5#FF6B61 9#881F1C 10#511E21；Success 3#A2E2C9 4#7AD3B2 5#51C59B 9#006D4F 10#004F40。
数据可视化拓展色（Normal7）：Cyan #01A3A9、Yellow #D99F00、Purple #8A42EF。

### 文字/图标色（黑透明度）
primary rgba(0,0,0,.90)、secondary rgba(0,0,0,.60)、placeholder rgba(0,0,0,.40)、disabled rgba(0,0,0,.26)、hover 底 rgba(0,0,0,.10)。反白：#FFF / .75 / .35 / .22。

### 中性色板（14 阶，越大越深）
Gray：1#F8F8F8 2#EEEEEE 3#E7E7E7 4#DDDDDD 5#C6C6C6 6#A6A6A6 7#8B8B8B 8#777777 9#5E5E5E 10#4B4B4B 11#393939 12#2C2C2C 13#242424 14#181818。
BlueGray：1#F6F6F7 2#EEEEF0 3#E7E8EB 4#DCDDE1 5#C4C6CD 6#A2A6B1 7#858A99 8#6F7686 9#535D6D 10#424A57 11#323843 12#272B34 13#20232B 14#15181D。White #FFFFFF。

### 语义→技能 token 映射（assets/tokens.css 的 24 变量取这些值）
| 技能变量 | Seakoi 值 | 来源 |
|---|---|---|
| --bg | #F6F6F7 | BlueGray1（页面底） |
| --surface | #FFFFFF | 容器 |
| --surface-2 | #F8F8F8 | Gray1（次级容器） |
| --text | rgba(0,0,0,.90) | Font Gy1 primary |
| --text-muted | rgba(0,0,0,.60) | Font Gy2 secondary |
| --border | #DDDDDD | Gray4 component-border |
| --accent | #005DF7 | Brand7 |
| --accent-soft | #F0F6FF | Brand1 Light |
| --success | #00A86C | Success7 |
| --success-soft | #F0FFF6 | Success1 |
| --warning | #F86F00 | Warning7 |
| --warning-soft | #FFF4EA | Warning1 |
| --danger | #ED362C | Error7 |
| --danger-soft | #FFF3F0 | Error1 |
| --space-1..6 | 4/8/12/16/24/32px | 间距沿用 antd 默认阶 |
| --radius | 8px | radius-large（卡片/容器；控件另用 4px，见 §3） |
| --topbar-h | 56px | 技能 chrome |
| --rail-w | 220px | 技能 chrome |
| --font | 系统 sans 栈（含 PingFang SC/Microsoft YaHei） | 沿用 antd 字体族 |

## 2. 排印（字号/行高/字重；正文默认 14px/22px）
display 48/56·600｜pageTitle 36/44·600｜sectionTitle 28/36·600｜cardTitle 24/32·600｜modalTitle 20/28·600｜subtitle 18/26·600｜bodyLarge 16/24·400（strong 600/medium 500）｜**body 14/22·400（正文/表格内容）**｜**bodyMedium 14/22·500（按钮文字/表单标签/表头/选中页签）**｜bodyStrong 14/22·600｜caption 12/20·400（strong 600）。字重 400/500/600/700。

## 3. 圆角（按控件级别取，不要全局一个值）
small 3px（徽标/小标签/状态标记/小按钮/小输入）｜default 4px（复选框/中按钮/中输入）｜medium 6px（大按钮/大输入/全局提示）｜large 8px（卡片/下拉面板/轻量浮层/信息容器）｜extralarge 12px（弹窗/抽屉/重点面板/大容器）｜round 999px（胶囊按钮/圆形图标/头像/强调状态标签）。

## 4. 阴影
base `0 5px 15px 1px rgba(0,0,0,.10)`｜middle `0 3px 14px 2px rgba(0,0,0,.05),0 8px 10px 1px rgba(0,0,0,.06),0 5px 5px -3px rgba(0,0,0,.10)`｜top `0 6px 30px 5px rgba(0,0,0,.05),0 16px 24px 2px rgba(0,0,0,.04),0 8px 10px -5px rgba(0,0,0,.08)`。静态内容优先轻阴影（base）。

## 5. 组件外观（antd 形制＋Seakoi token；静态 CSS 复现）
- **Button**：五种 primary/default/dashed/text/link。primary＝底 #005DF7 白字、hover #3D8BFF、active #004BD1、disabled Brand4 #91BEFF；default＝白底 #DDDDDD 边 rgba(0,0,0,.90) 字、hover 边/字转 Brand；中按钮高 32px radius 4px、大 40px radius 6px、小 24px radius 3px；文字 bodyMedium 14/22·500。
- **Input/Select/DatePicker**：白底 #DDDDDD 边 radius 4px 高 32px，focus 边 #005DF7＋Brand1 底/光晕，placeholder rgba(0,0,0,.40)，error 边 #ED362C＋Error1 底。
- **Table**：表头 surface-2 底 bodyMedium·500 rgba(0,0,0,.90)，行白底 body 14/22，行分隔 #EEEEEE，hover 行 rgba(0,0,0,.04)，边框 #DDDDDD radius 8px 容器。
- **Card**：白底 radius 8px 边 #EEEEEE（或轻阴影 base），cardTitle 24/32·600（小卡 16/24·600）。
- **Tag/Badge/状态徽标**：小标签 radius 3px（强调态用 round 999px）；语义态用 soft 底＋Normal 字（审批中＝Warning1 底 #F86F00 字、已批准＝Success1 底 #00A86C 字、已驳回＝Error1 底 #ED362C 字）。
- **Empty/Alert**：空态居中插画＋secondary 文案＋primary CTA；Alert 用 soft 底＋Normal 左边条/图标。
- 栅格 antd 24 列；页面级 Container，表单/内容块 Space/Flex；间距走 4/8/12/16/24/32。

## 6. 纪律
- 原型是澄清级高保真静态稿：复现 Seakoi 视觉语言，交互为示意，**不接 React/antd/真实接口**。
- token 值以本文件为准（权威 tokens.ts）；勿用文档站主题色。
- 产品组件 CSS 全内联、scoped 到 #prototype，颜色/间距/圆角引用 token 变量或本文件值；深浅仅 Light Mode（本技能不做 dark）。