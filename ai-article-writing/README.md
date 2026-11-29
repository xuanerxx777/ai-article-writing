# AI Article Writing V2.0
将整个 ai-article-writing 文件夹安装到 Codex 用户级 skills 目录（沿用现有安装位置，例如 ~/.agents/skills/）。替换同名旧版前先备份，勿改其他配置。开启新会话，输入 `$ai-article-writing 如何在 AI 时代保持学习力` 即可。默认交付完整图文 HTML 而非仅大纲。
本包包含流程说明、编辑规范、视觉与发布规范、验收清单及实际 HTML 构建脚本。图像生成与联网能力取决于调用环境；不可用时按 Skill 的降级规则执行。构建脚本使用 Python 3.9+ 标准库，可选 Pillow 增强图片解码检查。微信公众号后台兼容性须人工预览；禁止自动发布。
