# astrbot_plugin_sexcom

Sex.com 图片获取与搜索插件 for AstrBot

## 功能

- 获取 Pin 图片（支持图片/GIF，不支持视频）
- 获取 Pin 信息
- 获取 Board 信息
- 获取用户信息
- 搜索图片
- 搜索 GIF
- 可配置图片打码（高斯模糊）
- 支持代理

## 命令

| 命令 | 说明 | 示例 |
|------|------|------|
| `/sexcom_pin <id>` | 获取 Pin 图片 | `/sexcom_pin 211634` |
| `/sexcom_pininfo <id>` | 获取 Pin 信息 | `/sexcom_pininfo 211634` |
| `/sexcom_board <path>` | 获取 Board 信息 | `/sexcom_board user/boardname` |
| `/sexcom_user <username>` | 获取用户信息 | `/sexcom_user username` |
| `/sexcom_search <keyword>` | 搜索图片 | `/sexcom_search keyword` |
| `/sexcom_searchgif <keyword>` | 搜索 GIF | `/sexcom_searchgif keyword` |

## 配置

| 配置项 | 说明 | 默认值 |
|--------|------|--------|
| `proxy` | 代理地址 | 空 |
| `blur_level` | 图片打码程度（0=不打码，数值越大越模糊） | 0 |

## 依赖

- sex_api
- Pillow

依赖会在插件初始化时自动安装。

## 注意

- 仅支持图片和 GIF，不支持视频下载
- 建议配置代理以确保访问稳定
