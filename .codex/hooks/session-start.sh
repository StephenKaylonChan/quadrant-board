#!/bin/bash

# 只读 Git 状态；不查询本机服务，也不把本地笔记加进会话。
git --no-optional-locks status --short --branch | head -n 21
printf '\n要接续工作，请先读 docs/roadmap/README.md，再核对当前阶段和相关 Spec（如有）。\n'
