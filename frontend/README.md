# wapl 的小站前端

Vue 3 单页应用。入口为 `src/main.js`，组件位于 `src/components`，静态资源位于 `public`。

在本目录首次运行 `npm ci` 安装依赖，使用 `npm run dev` 启动开发服务器，使用 `npm run build` 构建到 `dist/`。

开发时 Vite 将 `/api` 请求代理到 `http://127.0.0.1:8000`。侧栏从 `/api/site` 读取站点信息，离线时显示默认标题。生产部署需要为 `/api` 配置反向代理。

登录和注册仍为前端演示。后端配置和完整启动步骤见[项目说明](../README.md)。
