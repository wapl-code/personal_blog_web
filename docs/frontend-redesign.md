# 前端重构：设计规范

本文是全站界面的唯一依据。代码里的取值在 `frontend/src/styles/tokens.css`，两者不一致时以代码为准并回来改文档。

## 1. 定位

**夜航灯火**：深夜书桌上的个人日志。画布是墨色，文字是纸白，只有一盏暖灯告诉你「现在在哪、什么正在发生」。

## 2. 原则

1. **一盏灯**：暖色 `--accent` 只表示状态（当前栏目、播放进度、当前歌词、阅读进度、选中、焦点）。它不是装饰色，也不用来涂大色块。
2. **主按钮是纸白色**，每个视图最多一个；其余是次级或幽灵按钮。
3. **图片是唯一的彩色**：封面、照片、夜空画本来就有颜色，界面不再加颜色。不用渐变色按钮、渐变文字和发光。
4. **用排版和留白分组**，其次用细线，最后才用卡片。卡片里不再套卡片。
5. **不用毛玻璃当材质**。只有浮在图片上的小控件可以用半透明墨色底。
6. **动效 150–300ms**，只用于反馈和换页。动效关闭时布局、信息、操作完全一样。

## 3. Tokens

| 类别 | 变量 | 值 | 用途 |
| --- | --- | --- | --- |
| 画布 | `--canvas` | `#0a0d13` | 页面底色 |
| 表面 | `--surface-1` / `-2` / `-3` | `#10141c` / `#161b25` / `#1f2531` | 卡片 / 输入框与悬停 / 按下与次级按钮 |
| 线 | `--line` / `--line-strong` | 白 8% / 15% | 分隔 / 控件边框 |
| 文字 | `--text-1` / `-2` / `-3` | `#eceef2` / `#aab1be` / `#8891a1` | 标题正文 / 次要 / 元信息 |
| 强调 | `--accent` / `--accent-soft` | `#ecb27a` / 14% | 状态与焦点 / 选中底色 |
| 语义 | `--danger` / `--success` | `#f0938a` / `#86c9a4` | 仅用于错误和成功 |
| 字号 | `--fs-xs … --fs-3xl` | 12 13 15 17 21 28 32–40 | 不写其他字号 |
| 间距 | `--sp-1 … --sp-9` | 4 8 12 16 24 32 48 64 96 | 不写其他间距（1–3px 微调除外） |
| 圆角 | `--r-sm` / `-md` / `-lg` | 6 / 10 / 14 | 标签 / 控件与小图 / 卡片与大图 |
| 圆形 | `--r-full` | 999px | 只用于头像、播放键、开关、进度条 |
| 阴影 | `--shadow-pop` | | 只给弹窗、菜单、浮动按钮；卡片不投影 |
| 动效 | `--dur-1` / `-2` / `-3` | 150 / 220 / 300ms | 颜色 / 位移 / 展开与换页 |
| 曲线 | `--ease` | `cubic-bezier(.2,.7,.2,1)` | 唯一曲线，不用回弹 |

字体：正文与标题 `--font-sans`（MiSans + Inter），代码和时钟 `--font-mono`。标题 600，控件 500，正文 400。日期和数字用 `tabular-nums`，不用等宽字体。

## 4. 共享件（`styles/ui.css` 与 `components/ui/`）

| 需要 | 用什么 |
| --- | --- |
| 页面骨架 | `.page` > `.page-inner`（1120px，`.is-narrow` 为 760px） |
| 页头 | `<PageHeader title lead>`，默认插槽放右侧操作 |
| 区块标题 | `.section-head`：`h2` 加一个 `.text-link` |
| 按钮 | `.btn` 配 `.btn-primary` / `.btn-secondary` / `.btn-ghost` / `.btn-danger`，小号 `.btn-sm`，图标按钮 `.icon-btn` |
| 提交按钮（忙碌/完成） | `<ActionButton>` |
| 表单 | `.field` > `.field-label`、`.input`、`.field-hint`、`.field-error` |
| 卡片 | `.card`（静态），`.card.is-link`（可点击） |
| 图片 | `.frame`，悬停放大加 `.is-zoom`，放在可点击父级 `.zoom-parent` 内 |
| 标签 / 筛选 / 状态 | `.tag` / `.chip`（`aria-pressed`） / `.badge` |
| 切换 | `.segmented` |
| 图标 | `<AppIcon name>`，线宽 1.6；平台图标用 `<PlatformIcon>`；不用 emoji |
| 头像 | `<InitialAvatar>` |
| 加载 | `.skeleton`，形状与最终内容一致 |
| 空状态 | `<EmptyState title text>`，插槽放一个操作 |
| 错误 | `<LoadError message busy @retry>` |
| 分页 | `<ListPager>` |
| 阅读版式 | `styles/reading.css` + `styles/markdown.css` |
| 入场 | `v-reveal="序号"`，每页只用在首屏主要区块和列表项 |

文案：不写装饰性英文小标题，不解释显而易见的操作。

## 5. 页面布局

- **外壳**：左侧 232px 墨色侧栏（图标 + 文字，可收成 72px），底部是正在播放、动效开关和账户；≤900px 变为顶栏加抽屉。
- **首页**：①「窗」：夜空画，左下是头像、名字、简介、内容数量和一个主按钮；②左 2/3 最新文章（一篇大图 + 列表），右 1/3 正在播放（含两行歌词）和精选图片；③精选项目；④一行页脚。
- **列表页**：页头、筛选、内容。文章首篇加大，其余网格。
- **详情页**：正文栏 720px，目录在右侧，进度条 2px 强调色。
- **动态**：左侧日期，右侧内容，细线相连。
- **音乐**：左侧封面与控制，右侧歌词 / 播放列表；窄屏上下排列。
- **照片墙**：入口页是照片拼贴；照片球全屏，墨色背景加少量静态星点。
- **留言板 / 设置**：窄栏表单加列表，用细线分隔。
- **登录**：左侧地球图，右侧 460px 墨色面板；窄屏图片在上。
- **后台**：同一套 tokens，信息更密，行用细线分隔。

## 6. 保留与放弃

保留：夜空画、地球图、大肥鱼标志、听歌的鸭子（无封面时的音乐配图与错误页插画）、歌词、照片球、阅读进度与目录、封面飞入转场、启动页、动效开关。

放弃：液体玻璃、卡片倾斜与高光、全屏彩色背景、云朵侧栏背景、彩虹渐变、流星、头像光环、逐字打字效果、装饰性英文小标题、侧栏邮箱。

## 7. 必须覆盖的状态

加载、空、错误、长标题（两行截断或换行）、无封面、图片失败、空的 `display_name` / `bio`、未登录、无权限；宽度 360 / 390 / 768 / 1024 / 1440；动效开与关；键盘操作。触屏目标不小于 44px，正文对比度不低于 4.5:1。

## 8. 文件所有权

| 负责 | 文件（相对 `frontend/src`） |
| --- | --- |
| 主 agent | `styles/*`（`auth.css`、`admin.css` 除外）、`layouts/*`、`components/ui/*`、`Sidebar`、`BootScreen`、`ListPager`、`LoadError`、`ArticleSkeleton`、`PlatformIcon`、`router/*`、`stores/*`、`directives/*`、`utils/*`、`App.vue`、`main.js`、`index.html`；首页家族：`HomePanel`、`ProfileCard`、`MusicPlayer`、`LyricsDisplay`、`HomeGallery`、`HomeArticles`、`HomeProjects`、`HomeStatusBar` |
| B 阅读 | `views/site/PostListView`、`PostDetailView`、`AboutView`、`components/ArticleBody`、`TableOfContents`、`ReadingProgress`、`PostFilters`、`tests/reading/*` |
| C 内容 | `views/site/ProjectListView`、`ProjectDetailView`、`MomentListView`、`GuestbookView`、`SiteMessageView`、`SecretLinkView`、`components/community/PhotoViewer` |
| D 媒体与个人 | `views/site/MusicView`、`PhotoWallView`、`PhotoWallEntryView`、`AccountSettingsView`、`components/PhotoBall`、`components/account/*`、`tests/community/*` |
| E 认证与后台 | `views/auth/*`、`views/admin/*`、`components/MediaPicker`、`styles/admin.css`、`styles/auth.css` |

规则：只改自己的文件；需要共享改动时写进报告。媒体查询 `@media (prefers-reduced-motion: reduce)` 必须单独使用（构建时会改写成 `[data-motion='reduce']`，见 `vite.config.js`），里面不写 `@keyframes`；脚本里用 `utils/motion.js`。
