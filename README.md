# RP-Bar

**RP-Hub 的 Android 客户端** · 把本地优先的角色扮演对话、角色卡工坊与小说工具装进手机。

[![Android](https://img.shields.io/badge/Android-7.0%2B%20(API%2024)-3DDC84.svg?logo=android&logoColor=white)](https://developer.android.com)
[![Capacitor](https://img.shields.io/badge/Capacitor-8-119EFF.svg?logo=capacitor&logoColor=white)](https://capacitorjs.com)
[![Vue](https://img.shields.io/badge/Vue-3-4FC08D.svg?logo=vue.js&logoColor=white)](https://vuejs.org)
[![License: CC BY-NC 4.0](https://img.shields.io/badge/License-CC%20BY--NC%204.0-lightgrey.svg)](https://creativecommons.org/licenses/by-nc/4.0/)

<img src="shot1.png" width="300" alt="RP-Bar 运行截图">

> RP-Bar 基于 [RP-Hub](https://github.com/STA1N156/RP-Hub) 封装，是非官方衍生版本。聊天记录、角色卡与 API 密钥都保存在设备本地，不经过任何中转服务器。

---

## 简介

RP-Bar 用 Capacitor 8 把 RP-Hub 的网页端打包成原生 Android 应用。它保留网页版完整的角色扮演体验，同时针对移动端做了三件事：

- **资源全本地化**：Vue、Tailwind、DaisyUI、Marked、DOMPurify 等依赖随 APK 一起分发，断网也能打开界面。
- **原生网络兜底**：`fetch` 因网络层错误失败时，自动改走 Capacitor 原生 HTTP 请求重试，减少 WebView 的网络限制。
- **移动端适配**：移除 Google Fonts 依赖，适配手机屏幕与输入法弹起时的可视区域。

数据层使用 IndexedDB（localforage），卸载应用或清除应用数据会一并删除本地聊天与角色卡，请自行做好备份。

## 功能

- **角色扮演对话**：流式回复、消息分支、重新生成、楼层管理与上下文裁剪。
- **角色卡**：导入 JSON / PNG 角色卡，支持角色卡工坊创建、修改、导出并一键导入游玩。
- **小说工具**：独立的生成与编辑页面，可同步 RP-Hub 的提供商与模型配置。
- **记忆系统**：基础模式按轮生成总结；增强模式在总结之上生成向量坐标，按相似度召回历史记忆。
- **工具调用**：关键词检索、Tavily 联网搜索、随机生成，支持自适应与强制两种调用方式。
- **多提供商配置**：按提供商分别保存聊天、总结、向量、生图等模型，切换提供商自动恢复对应配置。
- **云端备份（可选）**：配合 `presence-server` 按内容哈希增量备份角色卡与聊天，15 天有效期。
- **主题与界面**：内置明暗主题、多种 UI 模板与移动端导航。

更完整的功能说明（记忆压缩规则、工具调用细节、Gemini 抗截断等）请参考上游的 [RP-Hub README](https://github.com/STA1N156/RP-Hub)。

## 下载与安装

1. 在 [Releases](../../releases) 下载最新的 `RP-Bar-*.apk`。
2. 在手机上允许“安装未知来源应用”后安装。
3. 首次启动按引导完成个性化设置，然后到 **设置** 填写 API 地址与密钥。

当前版本：**1.1.0**（versionCode 2，minSdk 24 / targetSdk 36）。

## 从源码构建

### 环境要求

| 依赖 | 版本 |
| --- | --- |
| Node.js | 20.11 或更高（`scripts/build-web.mjs` 使用 `import.meta.dirname`） |
| JDK | 21 或更高 |
| Android SDK | Platform 36、Build-Tools 36.x，并配置 `ANDROID_HOME` |
| Gradle | 由 wrapper 自动下载 8.14.3 |

### 构建步骤

```powershell
npm install
npm run build:web        # 生成 www/，并把 CDN 依赖改写为本地 /vendor/*
npx cap sync android     # 同步网页资源与 Capacitor 配置
cd android
.\gradlew.bat assembleDebug
```

产物位于 `android/app/build/outputs/apk/debug/app-debug.apk`。

也可以用一条命令串起全流程：

```powershell
npm run build:apk
```

> `android/gradle/wrapper/gradle-wrapper.properties` 默认使用腾讯云镜像下载 Gradle。如在其他网络环境构建，可把 `distributionUrl` 换回 `https://services.gradle.org/distributions/gradle-8.14.3-bin.zip`。

## 配置说明

- **API 地址填到版本根路径**：例如 `https://example.com/v1`。程序会自动拼接 `/models`、`/chat/completions`；不要填完整的 `/chat/completions` 或 `/models` 地址，否则会出现 404。
- **接口需兼容 OpenAI Chat Completions**。自定义服务商只要兼容该协议即可使用。
- **CORS**：网页版要求接口允许浏览器跨域；Android 版在网络错误时会尝试原生请求兜底，但仍建议服务端正确配置。
- **更新检查**：`index.html` 的 `rphub-update-api` 指向可选的 `presence-server`。自建仓库时请同步修改 `presence-server/server.js` 里的 `versionSourceUrl`，否则会收到上游项目的更新提醒；留空该配置即可关闭检查。

## 目录结构

```text
RP-Bar/
├── index.html                  # 主界面入口（开发时可直接用浏览器打开）
├── character/index.html        # 角色卡工坊
├── novel/index.html            # 小说生成与编辑
├── assets/
│   ├── css/                    # 主样式与主题变量
│   └── js/                     # 业务逻辑、API 层、存储与 UI 组件
├── android/                    # Capacitor 生成的 Android 工程
├── scripts/
│   ├── build-web.mjs           # 生成 www/ 并本地化 CDN 依赖
│   └── make-icons.py           # 生成应用图标
├── vendor/                     # 随包分发的第三方前端库
├── www/                        # build:web 产物（已被 Android 工程引用）
├── presence-server/            # 可选的更新检测与云端备份服务
├── capacitor.config.json       # 应用 ID com.rphub.app、webDir 等
└── package.json                # 构建脚本与 Capacitor 依赖
```

## 与上游 RP-Hub 的差异

本仓库专注 Android 封装与移动端体验，相对上游的主要改动：

- 新增 `android/` 工程、`capacitor.config.json` 与 APK 构建脚本。
- `scripts/build-web.mjs` 将 CDN 依赖替换为 `vendor/` 本地文件，并移除 Google Fonts。
- `assets/js/api-utils.js` 增加 `isNetworkFailure` / `requestNative`，在 `fetch` 网络失败时改用 Capacitor 原生 HTTP 重试；修正 `parsePayload` 对 `{"code":0,"message":"OK"}` 的误判。
- `assets/js/app.js` 增加按提供商保存与恢复模型配置（`settings.apiProviderModels`）。
- 版本号、应用名与图标调整为 RP-Bar。

## 许可证与声明

本项目基于 **[CC BY-NC 4.0（Creative Commons Attribution-NonCommercial 4.0 International）](./LICENSE)** 发布，原项目为 [RP-Hub](https://github.com/STA1N156/RP-Hub)，原作者保留署名权。

- **允许**：复制、分发、修改并以本作品为基础进行创作。
- **必须**：注明原作者与许可证链接，并说明是否作了修改。
- **禁止**：任何形式的商业使用，包括收费服务、付费产品打包、广告盈利等。

如需商业授权，请联系原项目作者。详细条款见 [`LICENSE`](./LICENSE)。

## 致谢

- [RP-Hub](https://github.com/STA1N156/RP-Hub) —— 原始项目与全部核心功能。
- [Capacitor](https://capacitorjs.com)、[Vue 3](https://vuejs.org)、[Tailwind CSS](https://tailwindcss.com)、[DaisyUI](https://daisyui.com) 及所有第三方库的作者。