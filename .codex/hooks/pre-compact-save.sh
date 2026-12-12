#!/bin/bash

# PreCompact 只接受 JSON 提示；不自动写交接笔记或修改仓库。
printf '%s\n' '{"systemMessage":"上下文即将压缩：摘要应保留当前目标、已验证结果、待做事项和关键决策。接续时先核对 Git 状态、docs/roadmap/README.md 的当前阶段和相关 Spec（如有）；本地笔记只作参考。"}'
