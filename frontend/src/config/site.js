// 前端后备默认值；登录后实际显示以数据库中的站点设置为准。
export const siteConfig = {
  // 首页底部“稳定运行”的起始时间，默认取项目第一次提交的时间。
  startedAt: '2026-12-19T22:33:41+08:00',
  // 后续需要显示备案信息时，可在这里添加 { label, url }。
  footerLinks: [],
  statusBadges: [
    { label: 'Vue 3', tone: 'vue' },
    { label: 'FastAPI', tone: 'api' },
    { label: 'PostgreSQL', tone: 'db' }
  ]
}
