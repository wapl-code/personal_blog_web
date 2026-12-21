# wapl 的小站前端

Vue 3 单页应用，使用 Vue Router 和 Pinia。入口为 `src/main.js`，页面视图位于 `src/views`，布局位于 `src/layouts`，组件位于 `src/components`，静态资源位于 `public`。

在本目录首次运行 `npm ci` 安装依赖，使用 `npm run dev` 启动开发服务器，使用 `npm run build` 构建到 `dist/`。

开发时 Vite 将 `/api` 请求代理到 `http://127.0.0.1:8000`。侧栏从需要登录的 `/api/site` 读取站点信息，离线时显示默认标题。生产部署需要为 `/api` 配置反向代理，并把未匹配的页面路径回退到 `index.html`。

登录、注册、验证码、找回密码、路由守卫和 `/admin` 权限控制已接入后端。未登录访问站内页面会跳转到登录页，普通用户访问后台会进入无权限页面。管理员账号通过后端 CLI 创建或提升。后端配置和完整启动步骤见[项目说明](../README.md)。
