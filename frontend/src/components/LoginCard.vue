<template>
  <div class="login-wrap">
    <form
      class="page"
      :class="{ shake: shaking }"
      novalidate
      @submit.prevent="submit"
    >
      <!-- 大肥鱼 + 它说的话：整页唯一"活"的东西 -->
      <div class="fish-row">
        <button
          type="button"
          class="fish-btn"
          :class="{ spin: spinning }"
          aria-label="戳一下大肥鱼"
          @click="onFishClick"
        >
          <img class="fish-icon" src="/dafeiyu.webp" alt="" />
        </button>
        <p class="bubble" aria-live="polite">{{ say }}</p>
      </div>

      <h1>进入 wapl 的小站</h1>
      <p class="sub">在星空下翻开这本日志。</p>

      <div class="field">
        <label for="lc-user">署名</label>
        <input
          id="lc-user"
          v-model="username"
          autocomplete="username"
          placeholder="你的登录名"
          @focus="say = '叫什么都行，别太长。'"
        />
      </div>

      <div class="field">
        <label for="lc-pass">暗号</label>
        <input
          id="lc-pass"
          v-model="password"
          type="password"
          :autocomplete="mode === 'login' ? 'current-password' : 'new-password'"
          placeholder="你的密码"
          @focus="say = '暗号我不偷看。'"
        />
      </div>

      <div class="field" v-if="mode === 'register'">
        <label for="lc-confirm">再说一遍暗号</label>
        <input
          id="lc-confirm"
          v-model="confirm"
          type="password"
          autocomplete="new-password"
          placeholder="再输入一次"
          @focus="say = '确认一下，免得手滑。'"
        />
      </div>

      <button class="submit" type="submit" :disabled="loading">
        {{ loading ? '开门中……' : mode === 'login' ? '翻开日志' : '留下名字，翻开日志' }}
      </button>

      <button type="button" class="switch" @click="switchMode">
        {{ mode === 'login' ? '第一次来？去登记' : '已经登记过了？回去登录' }}
      </button>
    </form>
  </div>
</template>

<script setup>
import { ref } from 'vue'

const mode = ref('login')
const username = ref('')
const password = ref('')
const confirm = ref('')
const shaking = ref(false)
const spinning = ref(false)
const loading = ref(false)
const say = ref('来了？先报个名字。')

const emit = defineEmits(['login'])

const quips = [
  '别戳了，头晕。',
  '今晚星星挺多的。',
  '我是鱼，不是按钮。',
  '日志还没翻页呢。',
  '再戳我就游走了。'
]
let lastQuip = -1

function onFishClick() {
  spinning.value = true
  setTimeout(() => { spinning.value = false }, 600)
  let i
  do { i = Math.floor(Math.random() * quips.length) } while (i === lastQuip)
  lastQuip = i
  say.value = quips[i]
}

function switchMode() {
  mode.value = mode.value === 'login' ? 'register' : 'login'
  say.value = mode.value === 'login' ? '回来啦。' : '新面孔？那先登记一下。'
}

function fail(text) {
  say.value = text
  shaking.value = true
  setTimeout(() => { shaking.value = false }, 400)
}

function submit() {
  if (loading.value) return
  if (username.value.length < 2) return fail('名字起码两个字。')
  if (password.value.length < 4) return fail('暗号起码四位，太短我不放心。')
  if (mode.value === 'register' && password.value !== confirm.value) {
    return fail('两次暗号不一样，手滑了吧？')
  }
  loading.value = true
  say.value = '这就开门。'
  setTimeout(() => {
    loading.value = false
    emit('login', username.value)
  }, 500)
}
</script>

<style scoped>
.login-wrap {
  position: fixed;
  inset: 0;
  display: flex;
  align-items: center;
  justify-content: flex-end;
  padding: 24px 12% 24px 24px;
  overflow-y: auto;
}
@media (max-width: 768px) {
  .login-wrap {
    justify-content: center;
    padding-right: 24px;
  }
}

.page {
  position: relative;
  isolation: isolate;
  width: 100%;
  max-width: 340px;
  margin: auto 0;
  text-align: left;
  color: #fff;
  font-family: "Noto Serif SC", serif;
}
/* 回到你原本的径向遮罩背景，这个是最有味道、最不AI的地方，微调透明度 */
.page::before {
  content: "";
  position: absolute;
  inset: -56px -64px;
  z-index: -1;
  background: rgba(4, 9, 24, 0.65);
  backdrop-filter: blur(14px);
  -webkit-backdrop-filter: blur(14px);
  -webkit-mask-image: radial-gradient(ellipse at center, #000 48%, transparent 100%);
  mask-image: radial-gradient(ellipse at center, #000 48%, transparent 100%);
}
.page.shake {
  animation: shake 0.4s ease;
}
@keyframes shake {
  0%, 100% { transform: translateX(0); }
  25% { transform: translateX(-6px); }
  50% { transform: translateX(5px); }
  75% { transform: translateX(-2px); }
}

/* 大肥鱼：保留轻轻浮动，去掉多余脉动光圈，只留点击旋转 */
.fish-row {
  display: flex;
  align-items: center;
  gap: 14px;
  margin-bottom: 22px;
}
.fish-btn {
  flex: none;
  padding: 0;
  border: none;
  border-radius: 50%;
  background: none;
  cursor: pointer;
  animation: bob 4s ease-in-out infinite;
}
.fish-btn.spin {
  animation: spin 0.6s ease;
}
.fish-icon {
  display: block;
  width: 52px;
  height: 52px;
  border-radius: 50%;
  object-fit: cover;
  background: #fff;
  box-shadow: 0 0 0 2px rgba(255, 255, 255, 0.3);
}
@keyframes bob {
  0%, 100% { transform: translateY(0) rotate(-2deg); }
  50% { transform: translateY(-3px) rotate(2deg); }
}
@keyframes spin {
  to { transform: rotate(360deg); }
}

.bubble {
  margin: 0;
  padding: 8px 12px;
  border-radius: 4px 12px 12px 12px;
  background: rgba(255, 255, 255, 0.11);
  font-size: 13px;
  line-height: 1.5;
  color: rgba(255, 255, 255, 0.9);
}

/* 标题：克制，不要超大字、不要很重的发光阴影 */
h1 {
  margin: 0 0 6px;
  font-size: 26px;
  font-weight: 500;
  letter-spacing: 3px;
  line-height: 1.3;
  text-shadow: 0 1px 8px rgba(0, 0, 0, 0.45);
}
.sub {
  margin: 0 0 28px;
  font-size: 13px;
  letter-spacing: 2px;
  color: rgba(255, 255, 255, 0.7);
}

/* 输入框：保留你原来下划线思路，只做聚焦的线，不加花里胡哨浮动标签 */
.field {
  position: relative;
  margin-bottom: 22px;
}
.field label {
  display: block;
  margin-bottom: 2px;
  font-size: 12px;
  letter-spacing: 2px;
  color: rgba(255, 255, 255, 0.68);
}
.field input {
  width: 100%;
  box-sizing: border-box;
  padding: 8px 0 9px;
  border: none;
  border-bottom: 1px solid rgba(255, 255, 255, 0.3);
  border-radius: 0;
  background: transparent;
  color: #fff;
  font: inherit;
  font-size: 16px;
  outline: none;
}
.field input::placeholder {
  color: rgba(255, 255, 255, 0.33);
}
.field::after {
  content: "";
  position: absolute;
  left: 0;
  right: 0;
  bottom: 0;
  height: 1px;
  background: #a6dfff;
  transform: scaleX(0);
  transform-origin: left;
  transition: transform 0.3s ease;
}
.field:focus-within::after {
  transform: scaleX(1);
}

/* 按钮：朴素，弱化特效，hover 是柔和变化，不是突然一亮 */
.submit {
  display: block;
  width: 100%;
  margin-top: 28px;
  padding: 11px 0;
  border: 1px solid rgba(255, 255, 255, 0.45);
  border-radius: 2px;
  background: transparent;
  color: #fff;
  font: inherit;
  font-size: 15px;
  letter-spacing: 3px;
  cursor: pointer;
  transition: background 0.2s ease, border-color 0.2s ease, color 0.2s ease;
}
.submit:hover:not(:disabled) {
  background: rgba(255, 255, 255, 0.88);
  border-color: rgba(255, 255, 255, 0.88);
  color: #040918;
}
.submit:disabled {
  opacity: 0.6;
  cursor: wait;
}

.switch {
  display: block;
  margin: 16px 0 0;
  padding: 4px 0;
  border: none;
  background: none;
  color: rgba(255, 255, 255, 0.65);
  font: inherit;
  font-size: 13px;
  letter-spacing: 1px;
  text-decoration: underline;
  text-underline-offset: 4px;
  text-decoration-color: rgba(255, 255, 255, 0.3);
  cursor: pointer;
  transition: color 0.2s ease;
}
.switch:hover {
  color: #fff;
}

button:focus-visible {
  outline: 2px solid #a6dfff;
  outline-offset: 3px;
}

@media (prefers-reduced-motion: reduce) {
  .fish-btn,
  .page.shake {
    animation: none;
  }
  .field::after,
  .submit,
  .switch {
    transition: none;
  }
}
</style>
