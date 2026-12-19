# wapl 的个人博客 · 前端

按你的 `personal_blog_web/frontend` 文件夹形式打包的版本。

## 文件夹里有什么

- `index.html` —— 博客本体，就是我做的那个版本：地球背景、可收缩导航栏、登录/注册门、鼠标动态反馈（光晕、倾斜、磁吸、回弹）。图片、样式、脚本都已经打包进这一个文件里了。
- `src/` —— Vue 预留：`App.vue`、`main.js`，现在还没用，以后改成真正的 Vue 版时从这里拆。
- `public/` —— 放图片等静态文件的地方，现在是空的。
- `package.json` / `vite.config.js` —— Vite 项目的清单和配置。
- `.vscode/` / `.gitignore` —— 编辑器设置和不用上传的文件列表。

注意：`node_modules` 没有打包进去，文件夹很大，你拿到后要自己装一次。

## 怎么跑起来

```bash
cd frontend
npm install
npm run dev
```

然后打开 http://localhost:5173/

也可以不用跑，直接双击 `index.html` 就能看。

## 正文内容

现在正文是空的，等你自己往里面加。

## 登录

登录/注册现在是本地临时的，刷新后账号就没了，要真正能保存账号，得接上 Node.js 后端。
